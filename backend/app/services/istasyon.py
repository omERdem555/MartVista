from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import AppException
from app.db.session import queue_realtime_event
from app.models import (
    DenetimKaydi,
    Masa,
    MasaOturumu,
    Order,
    OrderItem,
    PreparationStation,
)


class IstasyonService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def siparisleri_listele(self, istasyon_kodu: str) -> list[dict[str, object]]:
        if istasyon_kodu not in {"BAR", "MUTFAK"}:
            raise AppException("Geçersiz hazırlama istasyonu.", 422)

        sonuc = await self.session.execute(
            select(OrderItem, Order, Masa)
            .join(Order, OrderItem.siparis_id == Order.id)
            .join(MasaOturumu, Order.masa_oturum_id == MasaOturumu.id)
            .join(Masa, MasaOturumu.masa_id == Masa.id)
            .join(
                PreparationStation,
                OrderItem.hazirlama_istasyonu_id == PreparationStation.id,
            )
            .options(
                selectinload(OrderItem.secenekler),
                selectinload(OrderItem.degisiklik_istekleri),
            )
            .where(
                PreparationStation.kod == istasyon_kodu,
                MasaOturumu.durum == "ACIK",
                Order.durum != "TESLIM_EDILDI",
            )
            .order_by(Order.olusturma_tarihi, OrderItem.olusturma_tarihi)
        )

        siparisler: dict[UUID, dict[str, object]] = {}
        for kalem, siparis, masa in sonuc:
            siparis_cevabi = siparisler.setdefault(
                siparis.id,
                {
                    "id": siparis.id,
                    "masa_numarasi": masa.numara,
                    "kaynak": siparis.kaynak,
                    "durum": siparis.durum,
                    "olusturma_tarihi": siparis.olusturma_tarihi,
                    "kalemler": [],
                },
            )
            siparis_cevabi["kalemler"].append({
                "id": kalem.id,
                "urun_adi": kalem.urun_adi,
                "adet": kalem.adet,
                "durum": kalem.durum,
                "musteri_notu": kalem.musteri_notu,
                "secenekler": [secenek.secenek_adi for secenek in kalem.secenekler],
                "degisiklikler": [
                    istek.aciklama
                    for istek in kalem.degisiklik_istekleri
                    if istek.durum == "KABUL_EDILDI"
                ],
            })

        return list(siparisler.values())

    async def kalem_durumunu_guncelle(
        self,
        istasyon_kodu: str,
        kalem_id: UUID,
        yeni_durum: str,
        kullanici_id: UUID,
    ) -> dict[str, object]:
        if istasyon_kodu not in {"BAR", "MUTFAK"}:
            raise AppException("Geçersiz hazırlama istasyonu.", 422)

        kalem_bilgisi = await self.session.execute(
            select(OrderItem.siparis_id, OrderItem.hazirlama_istasyonu_id)
            .where(OrderItem.id == kalem_id)
        )
        satir = kalem_bilgisi.one_or_none()
        if satir is None:
            raise AppException("Sipariş kalemi bulunamadı.", 404)
        siparis_id, hazirlama_istasyonu_id = satir

        istasyon = await self.session.scalar(
            select(PreparationStation.kod).where(
                PreparationStation.id == hazirlama_istasyonu_id
            )
        )
        if istasyon != istasyon_kodu:
            raise AppException("Bu ürün başka bir istasyona yönlendirilmiş.", 403)

        siparis = await self.session.scalar(
            select(Order)
            .options(
                selectinload(Order.masa_oturumu),
                selectinload(Order.kalemler),
            )
            .where(Order.id == siparis_id)
            .with_for_update()
        )
        if siparis is None:
            raise AppException("Sipariş bulunamadı.", 404)
        if siparis.masa_oturumu.durum != "ACIK":
            raise AppException("Masa oturumu artık açık değil.", 409)

        kalem = next((item for item in siparis.kalemler if item.id == kalem_id), None)
        if kalem is None or kalem.durum == "IPTAL":
            raise AppException("İptal edilen ürünün durumu değiştirilemez.", 409)

        beklenen_durum = {
            "YENI": "HAZIRLANIYOR",
            "HAZIRLANIYOR": "HAZIR",
        }.get(kalem.durum)
        if beklenen_durum != yeni_durum:
            raise AppException(
                "Ürün yalnızca bir sonraki hazırlık aşamasına geçirilebilir.",
                409,
            )

        eski_durum = str(getattr(kalem.durum, "value", kalem.durum))
        kalem.durum = yeni_durum
        eski_siparis_durumu = str(getattr(siparis.durum, "value", siparis.durum))
        siparis.durum = self._siparis_durumunu_hesapla(siparis)
        self.session.add(DenetimKaydi(
            islem_yapan_kullanici_id=kullanici_id,
            varlik_turu="SIPARIS_KALEMI",
            varlik_id=kalem.id,
            islem="DURUM_DEGISTI",
            eski_deger={"durum": eski_durum},
            yeni_deger={"durum": yeni_durum, "istasyon": istasyon_kodu},
        ))
        # One item update can complete an order whose remaining items were
        # delivered by the waiter; keep all existing item audit history too.
        if siparis.durum != eski_siparis_durumu:
            self.session.add(DenetimKaydi(
                islem_yapan_kullanici_id=kullanici_id,
                varlik_turu="SIPARIS",
                varlik_id=siparis.id,
                islem="DURUM_DEGISTI",
                eski_deger={"durum": eski_siparis_durumu},
                yeni_deger={"durum": siparis.durum},
            ))
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "order.item.status_changed",
            roles={"GARSON", "MUDUR", "BAR", "MUTFAK", "KASA"},
            table_session_id=siparis.masa_oturumu.id,
            actor_user_id=kullanici_id,
            actor_type=istasyon_kodu,
            payload={
                "order_id": str(siparis.id),
                "order_item_id": str(kalem.id),
                "table_session_id": str(siparis.masa_oturumu.id),
                "masa_numarasi": siparis.masa_oturumu.masa.numara,
                "product_name": kalem.urun_adi,
                "station": istasyon_kodu,
                "status": yeni_durum,
                "order_status": siparis.durum,
            },
        )
        if siparis.durum == "HAZIR" and eski_siparis_durumu != "HAZIR":
            queue_realtime_event(
                self.session,
                "order.ready",
                roles={"GARSON", "MUDUR"},
                table_session_id=siparis.masa_oturumu.id,
                actor_user_id=kullanici_id,
                actor_type=istasyon_kodu,
                payload={
                    "order_id": str(siparis.id),
                    "table_session_id": str(siparis.masa_oturumu.id),
                },
            )
        return {
            "id": kalem.id,
            "durum": kalem.durum,
            "siparis_durumu": siparis.durum,
        }

    @staticmethod
    def _siparis_durumunu_hesapla(siparis: Order) -> str:
        if siparis.durum == "IPTAL":
            return "IPTAL"
        aktif_kalemler = [
            kalem for kalem in siparis.kalemler if kalem.durum != "IPTAL"
        ]
        if not aktif_kalemler:
            return "IPTAL"
        durumlar = [kalem.durum for kalem in aktif_kalemler]
        if all(durum == "TESLIM_EDILDI" for durum in durumlar):
            return "TESLIM_EDILDI"
        if all(durum in {"HAZIR", "TESLIM_EDILDI"} for durum in durumlar):
            return "HAZIR"
        if any(
            durum in {"HAZIRLANIYOR", "HAZIR", "TESLIM_EDILDI"}
            for durum in durumlar
        ):
            return "HAZIRLANIYOR"
        return "YENI"
