from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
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
    Product,
    SiparisDegisiklikIstegi,
    SiparisKalemSecenegi,
    UrunSecenegi,
)
from app.models.enumlar import OrderSource
from app.schemas.garson import GarsonSiparisKalemiYazIste


_SIFIR = Decimal("0")
class GarsonService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def masalari_listele(self) -> list[dict[str, object]]:
        oturumlar = await self.session.execute(
            select(MasaOturumu)
            .options(selectinload(MasaOturumu.masa))
            .where(MasaOturumu.durum == "ACIK")
            .order_by(MasaOturumu.acilis_tarihi)
        )
        acik_oturumlar = list(oturumlar.scalars().all())
        if not acik_oturumlar:
            return []

        oturum_idleri = [oturum.id for oturum in acik_oturumlar]
        siparis_sonuclari = await self.session.execute(
            select(Order)
            .where(Order.masa_oturum_id.in_(oturum_idleri))
        )
        siparisler: dict[UUID, list[Order]] = {}
        for siparis in siparis_sonuclari.scalars().all():
            siparisler.setdefault(siparis.masa_oturum_id, []).append(siparis)

        return [
            {
                "masa_oturumu_id": oturum.id,
                "masa_id": oturum.masa.id,
                "masa_numarasi": oturum.masa.numara,
                "masa_adi": oturum.masa.ad,
                "bolge": oturum.masa.bolge,
                "acilis_tarihi": oturum.acilis_tarihi,
                "siparis_sayisi": len(siparisler.get(oturum.id, [])),
                "hazir_siparis_sayisi": sum(
                    siparis.durum == "HAZIR"
                    for siparis in siparisler.get(oturum.id, [])
                ),
            }
            for oturum in acik_oturumlar
        ]

    async def masa_detayini_getir(
        self,
        masa_oturumu_id: UUID,
    ) -> dict[str, object]:
        oturum = await self._acik_oturumu_getir(masa_oturumu_id)
        siparisler = await self._oturum_siparislerini_getir(masa_oturumu_id)
        return {
            "masa_oturumu_id": oturum.id,
            "masa_id": oturum.masa.id,
            "masa_numarasi": oturum.masa.numara,
            "masa_adi": oturum.masa.ad,
            "bolge": oturum.masa.bolge,
            "acilis_tarihi": oturum.acilis_tarihi,
            "siparis_sayisi": len(siparisler),
            "hazir_siparis_sayisi": sum(
                siparis.durum == "HAZIR" for siparis in siparisler
            ),
            "siparisler": [
                self._siparis_cevabina_donustur(siparis)
                for siparis in siparisler
            ],
        }

    async def manuel_siparis_olustur(
        self,
        masa_oturumu_id: UUID,
        kalemler: list[GarsonSiparisKalemiYazIste],
        kullanici_id: Optional[UUID] = None,
    ) -> dict[str, object]:
        oturum = await self._acik_oturumu_getir(masa_oturumu_id, kilitle=True)
        siparis = Order(
            masa_oturum_id=oturum.id,
            musteri_oturum_id=None,
            kaynak=OrderSource.GARSON,
            durum="YENI",
            kalemler=[],
        )
        self.session.add(siparis)
        await self.session.flush()
        for kalem in kalemler:
            siparis.kalemler.append(
                await self._siparis_kalemi_olustur(kalem)
            )
        await self.session.flush()
        await self.session.refresh(
            siparis,
            attribute_names=["masa_oturumu", "kalemler"],
        )
        await self.session.refresh(siparis.masa_oturumu, attribute_names=["masa"])
        for kaydedilen_kalem in siparis.kalemler:
            await self.session.refresh(
                kaydedilen_kalem,
                attribute_names=["secenekler", "degisiklik_istekleri"],
            )
        self.session.add(DenetimKaydi(
            varlik_turu="SIPARIS",
            varlik_id=siparis.id,
            islem="OLUSTURULDU",
            eski_deger=None,
            yeni_deger={"durum": "YENI", "kaynak": "GARSON"},
        ))
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "order.created",
            roles={"GARSON", "MUDUR", "BAR", "MUTFAK"},
            table_session_id=oturum.id,
            actor_user_id=kullanici_id,
            actor_type="GARSON",
            payload={"order_id": str(siparis.id), "table_session_id": str(oturum.id), "table_id": str(oturum.masa_id), "masa_numarasi": oturum.masa.numara, "source": "GARSON"},
        )
        return self._siparis_cevabina_donustur(siparis)

    async def siparisi_duzenle(
        self,
        siparis_id: UUID,
        kalemler: list[GarsonSiparisKalemiYazIste],
    ) -> dict[str, object]:
        siparis = await self._siparisi_getir(siparis_id, kilitle=True)
        if siparis.durum != "YENI":
            raise AppException(
                "Sipariş yalnızca hazırlık başlamadan düzenlenebilir.",
                409,
            )
        if siparis.masa_oturumu.durum != "ACIK":
            raise AppException("Masa oturumu açık değil.", 409)

        eski_durum = str(getattr(siparis.durum, "value", siparis.durum))
        for mevcut_kalem in siparis.kalemler:
            if mevcut_kalem.durum != "IPTAL":
                mevcut_kalem.durum = "IPTAL"
                mevcut_kalem.degisiklik_istekleri = []
        for kalem in kalemler:
            siparis.kalemler.append(
                await self._siparis_kalemi_olustur(kalem)
            )
        self.session.add(DenetimKaydi(
            varlik_turu="SIPARIS",
            varlik_id=siparis.id,
            islem="DUZENLENDI",
            eski_deger={"durum": eski_durum},
            yeni_deger={"durum": "YENI", "kalem_sayisi": len(kalemler)},
        ))
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "order.updated",
            roles={"GARSON", "MUDUR", "BAR", "MUTFAK", "KASA"},
            table_session_id=siparis.masa_oturumu.id,
            payload={"order_id": str(siparis.id), "table_session_id": str(siparis.masa_oturumu.id)},
        )
        return self._siparis_cevabina_donustur(siparis)

    async def siparisi_iptal_et(
        self,
        siparis_id: UUID,
        kullanici_id: Optional[UUID] = None,
    ) -> None:
        siparis = await self._siparisi_getir(siparis_id, kilitle=True)
        if siparis.durum != "YENI":
            raise AppException(
                "Sipariş yalnızca hazırlık başlamadan iptal edilebilir.",
                409,
            )
        eski_durum = str(getattr(siparis.durum, "value", siparis.durum))
        siparis.durum = "IPTAL"
        for kalem in siparis.kalemler:
            if kalem.durum != "IPTAL":
                kalem.durum = "IPTAL"
        self.session.add(DenetimKaydi(
            varlik_turu="SIPARIS",
            varlik_id=siparis.id,
            islem="IPTAL_EDILDI",
            eski_deger={"durum": eski_durum},
            yeni_deger={"durum": "IPTAL"},
        ))
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "order.cancelled",
            roles={"GARSON", "MUDUR", "BAR", "MUTFAK", "KASA"},
            table_session_id=siparis.masa_oturumu.id,
            actor_user_id=kullanici_id,
            actor_type="GARSON",
            payload={"order_id": str(siparis.id), "table_session_id": str(siparis.masa_oturumu.id), "masa_numarasi": siparis.masa_oturumu.masa.numara},
        )

    async def hazir_siparisi_teslim_et(
        self,
        siparis_id: UUID,
        kullanici_id: Optional[UUID] = None,
    ) -> dict[str, object]:
        siparis = await self._siparisi_getir(siparis_id, kilitle=True)
        aktif_kalemler = [
            kalem for kalem in siparis.kalemler if kalem.durum != "IPTAL"
        ]
        if siparis.durum != "HAZIR" or not aktif_kalemler or any(
            kalem.durum != "HAZIR" for kalem in aktif_kalemler
        ):
            raise AppException(
                "Yalnızca hazır siparişler teslim edildi olarak işaretlenebilir.",
                409,
            )
        eski_durum = str(getattr(siparis.durum, "value", siparis.durum))
        siparis.durum = "TESLIM_EDILDI"
        for kalem in siparis.kalemler:
            if kalem.durum != "IPTAL":
                kalem.durum = "TESLIM_EDILDI"
        self.session.add(DenetimKaydi(
            varlik_turu="SIPARIS",
            varlik_id=siparis.id,
            islem="TESLIM_EDILDI",
            eski_deger={"durum": eski_durum},
            yeni_deger={"durum": "TESLIM_EDILDI"},
        ))
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "order.delivered",
            roles={"GARSON", "MUDUR"},
            table_session_id=siparis.masa_oturumu.id,
            actor_user_id=kullanici_id,
            actor_type="GARSON",
            payload={"order_id": str(siparis.id), "table_session_id": str(siparis.masa_oturumu.id)},
        )
        return self._siparis_cevabina_donustur(siparis)

    async def degisiklik_isteklerini_listele(
        self,
    ) -> list[dict[str, object]]:
        sonuc = await self.session.execute(
            select(SiparisDegisiklikIstegi, Order, MasaOturumu, Masa, OrderItem)
            .join(Order, SiparisDegisiklikIstegi.siparis_id == Order.id)
            .join(MasaOturumu, Order.masa_oturum_id == MasaOturumu.id)
            .join(Masa, MasaOturumu.masa_id == Masa.id)
            .outerjoin(
                OrderItem,
                SiparisDegisiklikIstegi.siparis_kalemi_id == OrderItem.id,
            )
            .where(
                SiparisDegisiklikIstegi.durum == "BEKLIYOR",
                Order.durum == "YENI",
                MasaOturumu.durum == "ACIK",
            )
            .order_by(SiparisDegisiklikIstegi.olusturma_tarihi)
        )
        return [
            {
                "id": istek.id,
                "siparis_id": siparis.id,
                "masa_oturumu_id": oturum.id,
                "masa_numarasi": masa.numara,
                "masa_adi": masa.ad,
                "aciklama": istek.aciklama,
                "urun_adi": kalem.urun_adi if kalem else "Sipariş ürünü",
                "durum": istek.durum,
                "olusturma_tarihi": istek.olusturma_tarihi,
            }
            for istek, siparis, oturum, masa, kalem in sonuc
        ]

    async def degisiklik_istegine_karar_ver(
        self,
        istek_id: UUID,
        kullanici_id: UUID,
        karar: str,
    ) -> None:
        istek = await self.session.scalar(
            select(SiparisDegisiklikIstegi)
            .where(SiparisDegisiklikIstegi.id == istek_id)
            .with_for_update()
        )
        if istek is None:
            raise AppException("Değişiklik isteği bulunamadı.", 404)
        if istek.durum != "BEKLIYOR":
            raise AppException("Bu değişiklik isteği daha önce yanıtlanmış.", 409)

        siparis = await self._siparisi_getir(istek.siparis_id, kilitle=True)
        if siparis.durum != "YENI" or siparis.masa_oturumu.durum != "ACIK":
            raise AppException(
                "Hazırlığı başlamış siparişin değişiklik isteği yanıtlanamaz.",
                409,
            )
        istek.durum = (
            "KABUL_EDILDI" if karar == "KABUL_ET" else "REDDEDILDI"
        )
        istek.karara_baglanma_tarihi = datetime.now(timezone.utc)
        istek.karara_baglayan_kullanici_id = kullanici_id
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "order.change_request.resolved",
            roles={"GARSON", "MUDUR", "KASA"},
            table_session_id=siparis.masa_oturumu.id,
            payload={"order_id": str(siparis.id), "table_session_id": str(siparis.masa_oturumu.id), "request_id": str(istek.id)},
        )
        queue_realtime_event(
            self.session,
            "order.updated",
            roles={"GARSON", "MUDUR", "BAR", "MUTFAK"},
            table_session_id=siparis.masa_oturumu.id,
            payload={"order_id": str(siparis.id), "table_session_id": str(siparis.masa_oturumu.id)},
        )

    async def musteri_degisim_istegi_olustur(
        self,
        siparis_id: UUID,
        siparis_kalemi_id: Optional[UUID],
        musteri_oturum_id: UUID,
        aciklama: str,
    ) -> dict[str, object]:
        siparis = await self._siparisi_getir(siparis_id, kilitle=True)
        if (
            siparis.musteri_oturum_id != musteri_oturum_id
            or siparis.masa_oturumu.durum != "ACIK"
        ):
            raise AppException("Sipariş bu müşteri oturumuna ait değil.", 404)
        if siparis.durum != "YENI":
            raise AppException(
                "Sipariş değişiklik isteği yalnızca hazırlık başlamadan gönderilebilir.",
                409,
            )

        aktif_kalemler = [kalem for kalem in siparis.kalemler if kalem.durum != "IPTAL"]
        if siparis_kalemi_id is None and len(aktif_kalemler) == 1:
            siparis_kalemi_id = aktif_kalemler[0].id
        if siparis_kalemi_id is None or not any(
            kalem.id == siparis_kalemi_id for kalem in aktif_kalemler
        ):
            raise AppException("Ürün bu siparişin aktif kalemlerinden değil.", 422)

        bekleyen = await self.session.scalar(
            select(SiparisDegisiklikIstegi)
            .where(
                SiparisDegisiklikIstegi.siparis_id == siparis_id,
                SiparisDegisiklikIstegi.siparis_kalemi_id == siparis_kalemi_id,
                SiparisDegisiklikIstegi.musteri_oturum_id
                == musteri_oturum_id,
                SiparisDegisiklikIstegi.durum == "BEKLIYOR",
            )
            .with_for_update()
        )
        if bekleyen is None:
            bekleyen = SiparisDegisiklikIstegi(
                siparis_id=siparis_id,
                siparis_kalemi_id=siparis_kalemi_id,
                musteri_oturum_id=musteri_oturum_id,
                aciklama=aciklama,
                durum="BEKLIYOR",
            )
            self.session.add(bekleyen)
            await self.session.flush()
        queue_realtime_event(
            self.session,
            "order.change_request.created",
            roles={"GARSON", "MUDUR", "KASA"},
            table_session_id=siparis.masa_oturumu.id,
            actor_type="MUSTERI",
            payload={"order_id": str(siparis.id), "table_session_id": str(siparis.masa_oturumu.id), "masa_numarasi": siparis.masa_oturumu.masa.numara, "request_id": str(bekleyen.id)},
        )
        return {
            "id": bekleyen.id,
            "siparis_id": bekleyen.siparis_id,
            "durum": bekleyen.durum,
            "aciklama": bekleyen.aciklama,
            "olusturma_tarihi": bekleyen.olusturma_tarihi,
        }

    async def musteri_degisim_isteklerini_getir(
        self,
        musteri_oturum_id: UUID,
    ) -> dict[UUID, str]:
        sonuc = await self.session.execute(
            select(
                SiparisDegisiklikIstegi.siparis_id,
                SiparisDegisiklikIstegi.durum,
            )
            .join(Order, SiparisDegisiklikIstegi.siparis_id == Order.id)
            .where(
                Order.musteri_oturum_id == musteri_oturum_id,
            )
            .order_by(SiparisDegisiklikIstegi.olusturma_tarihi.desc())
        )
        son_durumlar: dict[UUID, str] = {}
        for siparis_id, durum in sonuc:
            son_durumlar.setdefault(siparis_id, durum)
        return son_durumlar

    async def _acik_oturumu_getir(
        self,
        masa_oturumu_id: UUID,
        kilitle: bool = False,
    ) -> MasaOturumu:
        sorgu = (
            select(MasaOturumu)
            .options(selectinload(MasaOturumu.masa))
            .where(
                MasaOturumu.id == masa_oturumu_id,
                MasaOturumu.durum == "ACIK",
            )
        )
        if kilitle:
            sorgu = sorgu.with_for_update()
        oturum = await self.session.scalar(sorgu)
        if oturum is None:
            raise AppException("Açık masa oturumu bulunamadı.", 404)
        return oturum

    async def _siparisi_getir(
        self,
        siparis_id: UUID,
        kilitle: bool = False,
    ) -> Order:
        sorgu = (
            select(Order)
            .options(
                selectinload(Order.masa_oturumu).selectinload(
                    MasaOturumu.masa
                ),
                selectinload(Order.kalemler).selectinload(
                    OrderItem.secenekler
                ),
                selectinload(Order.kalemler).selectinload(
                    OrderItem.degisiklik_istekleri
                ),
            )
            .where(Order.id == siparis_id)
        )
        if kilitle:
            sorgu = sorgu.with_for_update()
        siparis = await self.session.scalar(sorgu)
        if siparis is None:
            raise AppException("Sipariş bulunamadı.", 404)
        return siparis

    async def _oturum_siparislerini_getir(
        self,
        masa_oturumu_id: UUID,
    ) -> list[Order]:
        sonuc = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.masa_oturumu).selectinload(
                    MasaOturumu.masa
                ),
                selectinload(Order.kalemler).selectinload(
                    OrderItem.secenekler
                ),
                selectinload(Order.kalemler).selectinload(
                    OrderItem.degisiklik_istekleri
                ),
            )
            .where(Order.masa_oturum_id == masa_oturumu_id)
            .order_by(Order.olusturma_tarihi.desc())
        )
        return list(sonuc.scalars().all())

    async def _siparis_kalemi_olustur(
        self,
        kalem: GarsonSiparisKalemiYazIste,
    ) -> OrderItem:
        if not 1 <= kalem.adet <= 99:
            raise AppException("Ürün adedi 1 ile 99 arasında olmalıdır.", 422)
        if len(set(kalem.urun_secenegi_idleri)) != len(
            kalem.urun_secenegi_idleri
        ):
            raise AppException("Aynı ürün seçeneği iki kez seçilemez.", 422)
        urun = await self.session.scalar(
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.id == kalem.urun_id)
        )
        if (
            urun is None
            or not urun.aktif_mi
            or urun.silinme_tarihi is not None
            or not urun.category.aktif_mi
            or urun.category.silinme_tarihi is not None
        ):
            raise AppException("Ürün bulunamadı veya siparişe kapalı.", 404)

        secenekler: list[UrunSecenegi] = []
        if kalem.urun_secenegi_idleri:
            secenek_sonucu = await self.session.execute(
                select(UrunSecenegi).where(
                    UrunSecenegi.id.in_(kalem.urun_secenegi_idleri),
                    UrunSecenegi.urun_id == urun.id,
                    UrunSecenegi.aktif_mi.is_(True),
                    UrunSecenegi.silinme_tarihi.is_(None),
                )
            )
            secenekler = list(secenek_sonucu.scalars().all())
            if len(secenekler) != len(kalem.urun_secenegi_idleri):
                raise AppException(
                    "Ürün seçeneklerinden biri geçersiz veya kapalı.",
                    422,
                )

        return OrderItem(
            urun_id=urun.id,
            urun_adi=urun.ad,
            birim_fiyat=urun.fiyat,
            adet=kalem.adet,
            musteri_notu=kalem.musteri_notu,
            durum="YENI",
            hazirlama_istasyonu_id=urun.hazirlama_istasyonu_id,
            secenekler=[
                SiparisKalemSecenegi(
                    urun_secenegi_id=secenek.id,
                    secenek_adi=secenek.ad,
                    ek_fiyat=secenek.ek_fiyat,
                )
                for secenek in secenekler
            ],
        )

    @classmethod
    def _siparis_cevabina_donustur(
        cls,
        siparis: Order,
    ) -> dict[str, object]:
        masa = siparis.masa_oturumu.masa
        kalemler = [
            {
                "id": kalem.id,
                "urun_id": kalem.urun_id,
                "urun_adi": kalem.urun_adi,
                "birim_fiyat": kalem.birim_fiyat,
                "adet": kalem.adet,
                "musteri_notu": kalem.musteri_notu,
                "degisiklikler": [
                    {
                        "id": istek.id,
                        "aciklama": istek.aciklama,
                        "durum": istek.durum,
                        "olusturma_tarihi": istek.olusturma_tarihi,
                    }
                    for istek in (kalem.__dict__.get("degisiklik_istekleri") or [])
                    if istek.durum in {"BEKLIYOR", "KABUL_EDILDI"}
                ],
                "durum": kalem.durum,
                "secenekler": [
                    {
                        "urun_secenegi_id": secenek.urun_secenegi_id,
                        "ad": secenek.secenek_adi,
                        "ek_fiyat": secenek.ek_fiyat,
                    }
                    for secenek in kalem.secenekler
                ],
            }
            for kalem in siparis.kalemler
        ]
        toplam = sum(
            (
                (
                    kalem.birim_fiyat
                    + sum(
                        (secenek.ek_fiyat for secenek in kalem.secenekler),
                        _SIFIR,
                    )
                )
                * kalem.adet
                for kalem in siparis.kalemler
                if kalem.durum != "IPTAL"
            ),
            _SIFIR,
        )
        return {
            "id": siparis.id,
            "masa_oturumu_id": siparis.masa_oturum_id,
            "masa_numarasi": masa.numara,
            "masa_adi": masa.ad,
            "kaynak": siparis.kaynak,
            "durum": siparis.durum,
            "olusturma_tarihi": siparis.olusturma_tarihi,
            "toplam": toplam,
            "kalemler": kalemler,
        }
