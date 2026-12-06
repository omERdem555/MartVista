from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import AppException
from app.db.session import queue_realtime_event
from app.models import (
    HesapIstegi,
    DenetimKaydi,
    Kullanici,
    Masa,
    MasaOturumu,
    MusteriOturumu,
    Odeme,
    Order,
    OrderItem,
)


_SIFIR = Decimal("0")
_SIPARIS_DURUM_GECISLERI = {
    "YENI": "HAZIRLANIYOR",
    "HAZIRLANIYOR": "HAZIR",
    "HAZIR": "TESLIM_EDILDI",
}


class OperasyonService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def siparisleri_listele(self) -> list[dict[str, object]]:
        sonuc = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.masa_oturumu).selectinload(
                    MasaOturumu.masa
                ),
                selectinload(Order.kalemler).selectinload(
                    OrderItem.secenekler
                ),
            )
            .order_by(Order.olusturma_tarihi.desc())
        )
        return [
            self._siparis_cevabina_donustur(siparis)
            for siparis in sonuc.scalars().all()
        ]

    async def siparis_durumunu_guncelle(
        self,
        siparis_id: UUID,
        yeni_durum: str,
    ) -> dict[str, object]:
        sonuc = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.masa_oturumu).selectinload(
                    MasaOturumu.masa
                ),
                selectinload(Order.kalemler).selectinload(
                    OrderItem.secenekler
                ),
            )
            .where(Order.id == siparis_id)
            .with_for_update()
        )
        siparis = sonuc.scalar_one_or_none()
        if siparis is None:
            raise AppException("Sipariş bulunamadı.", 404)
        if _SIPARIS_DURUM_GECISLERI.get(siparis.durum) != yeni_durum:
            raise AppException(
                "Sipariş durumu yalnızca bir sonraki aşamaya geçirilebilir.",
                409,
            )

        eski_durum = str(getattr(siparis.durum, "value", siparis.durum))
        siparis.durum = yeni_durum
        for kalem in siparis.kalemler:
            if kalem.durum != "IPTAL":
                kalem.durum = yeni_durum
        self.session.add(DenetimKaydi(
            varlik_turu="SIPARIS",
            varlik_id=siparis.id,
            islem="DURUM_DEGISTI",
            eski_deger={"durum": eski_durum},
            yeni_deger={"durum": yeni_durum},
        ))
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "order.status_changed",
            roles={"GARSON", "MUDUR", "BAR", "MUTFAK", "KASA"},
            table_session_id=siparis.masa_oturumu_id,
            payload={"order_id": str(siparis.id), "table_session_id": str(siparis.masa_oturumu_id), "status": yeni_durum},
        )
        return self._siparis_cevabina_donustur(siparis)

    async def acik_masalari_listele(self) -> list[dict[str, object]]:
        sonuc = await self.session.execute(
            select(MasaOturumu)
            .options(selectinload(MasaOturumu.masa))
            .where(MasaOturumu.durum == "ACIK")
            .order_by(MasaOturumu.acilis_tarihi)
        )
        oturumlar = list(sonuc.scalars().all())
        oturum_idleri = [oturum.id for oturum in oturumlar]
        siparisler = await self._oturum_siparislerini_getir(oturum_idleri)
        tahsilatlar = await self._tahsilat_toplamlarini_getir(oturum_idleri)

        cevaplar = []
        for oturum in oturumlar:
            siparis_toplami = sum(
                (
                    self._siparis_tutari(siparis)
                    for siparis in siparisler.get(oturum.id, [])
                ),
                _SIFIR,
            )
            tahsil_edilen = tahsilatlar.get(oturum.id, _SIFIR)
            cevaplar.append(
                {
                    "masa_oturumu_id": oturum.id,
                    "masa_id": oturum.masa.id,
                    "masa_numarasi": oturum.masa.numara,
                    "masa_adi": oturum.masa.ad,
                    "acilis_tarihi": oturum.acilis_tarihi,
                    "siparis_toplami": siparis_toplami,
                    "tahsil_edilen": tahsil_edilen,
                    "kalan_tutar": max(_SIFIR, siparis_toplami - tahsil_edilen),
                }
            )
        return cevaplar

    async def gelir_raporu(self, donem: str) -> list[dict[str, object]]:
        simdi = datetime.now(timezone.utc)
        if donem == "gunluk":
            baslangic = simdi - timedelta(days=30)
            grup_alani = func.date_trunc("day", Odeme.odeme_tarihi)
        elif donem == "aylik":
            baslangic = simdi - timedelta(days=365)
            grup_alani = func.date_trunc("month", Odeme.odeme_tarihi)
        else:
            raise AppException("Rapor dönemi geçersiz.", 422)

        sonuc = await self.session.execute(
            select(
                grup_alani.label("donem"),
                func.sum(Odeme.tutar).label("toplam"),
            )
            .where(
                Odeme.durum == "TAMAMLANDI",
                Odeme.odeme_tarihi >= baslangic,
            )
            .group_by(grup_alani)
            .order_by(grup_alani)
        )
        return [
            {
                "donem": kayit.donem.isoformat(),
                "toplam": kayit.toplam,
            }
            for kayit in sonuc
        ]

    async def personeli_listele(self) -> list[Kullanici]:
        sonuc = await self.session.execute(
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(
                Kullanici.aktif_mi.is_(True),
                Kullanici.silinme_tarihi.is_(None),
                Kullanici.onay_bekliyor.is_(False),
            )
            .order_by(Kullanici.ad_soyad)
        )
        return list(sonuc.scalars().all())

    async def hesap_isteklerini_listele(self) -> list[dict[str, object]]:
        sonuc = await self.session.execute(
            select(HesapIstegi, MasaOturumu, Masa)
            .join(
                MasaOturumu,
                HesapIstegi.masa_oturum_id == MasaOturumu.id,
            )
            .join(MasaOturumu.masa)
            .where(
                HesapIstegi.durum == "ISTENDI",
                MasaOturumu.durum == "ACIK",
            )
            .order_by(HesapIstegi.talep_tarihi)
        )
        return [
            {
                "id": istek.id,
                "masa_oturumu_id": oturum.id,
                "masa_numarasi": masa.numara,
                "masa_adi": masa.ad,
                "talep_tarihi": istek.talep_tarihi,
                "durum": istek.durum,
            }
            for istek, oturum, masa in sonuc
        ]

    async def tahsilat_yap(
        self,
        masa_oturumu_id: UUID,
        kullanici_id: UUID,
        tutar: Decimal,
        yontem: str,
        hesap_istegi_id: Optional[UUID] = None,
    ) -> dict[str, object]:
        oturum_sonucu = await self.session.execute(
            select(MasaOturumu)
            .where(
                MasaOturumu.id == masa_oturumu_id,
                MasaOturumu.durum == "ACIK",
            )
            .with_for_update()
        )
        oturum = oturum_sonucu.scalar_one_or_none()
        if oturum is None:
            raise AppException("Açık masa oturumu bulunamadı.", 404)

        if hesap_istegi_id is not None:
            istek_sonucu = await self.session.execute(
                select(HesapIstegi)
                .where(
                    HesapIstegi.id == hesap_istegi_id,
                    HesapIstegi.masa_oturum_id == masa_oturumu_id,
                    HesapIstegi.durum == "ISTENDI",
                )
                .with_for_update()
            )
            hesap_istegi = istek_sonucu.scalar_one_or_none()
            if hesap_istegi is None:
                raise AppException(
                    "İşlenebilir hesap isteği bulunamadı.",
                    404,
                )
        else:
            hesap_istegi = None

        siparisler = await self._oturum_siparislerini_getir([masa_oturumu_id])
        siparis_toplami = sum(
            (
                self._siparis_tutari(siparis)
                for siparis in siparisler.get(masa_oturumu_id, [])
            ),
            _SIFIR,
        )
        tahsil_edilen = (
            await self._tahsilat_toplamlarini_getir([masa_oturumu_id])
        ).get(masa_oturumu_id, _SIFIR)
        kalan_tutar = siparis_toplami - tahsil_edilen
        if tutar > kalan_tutar:
            raise AppException(
                "Tahsilat kalan tutardan fazla olamaz.",
                422,
            )
        if kalan_tutar <= _SIFIR:
            raise AppException("Tahsil edilecek bakiye bulunmuyor.", 409)

        odeme = Odeme(
            masa_oturum_id=masa_oturumu_id,
            tahsil_eden_kullanici_id=kullanici_id,
            yontem=yontem,
            tutar=tutar,
            durum="TAMAMLANDI",
        )
        self.session.add(odeme)
        kalan_tutar -= tutar

        masa_kapandi = kalan_tutar == _SIFIR
        if masa_kapandi:
            islenen_istekler = await self.session.execute(
                select(HesapIstegi)
                .where(
                    HesapIstegi.masa_oturum_id == masa_oturumu_id,
                    HesapIstegi.durum == "ISTENDI",
                )
                .with_for_update()
            )
            for islenen_istek in islenen_istekler.scalars():
                islenen_istek.durum = "ISLENDI"
                islenen_istek.isleme_tarihi = datetime.now(timezone.utc)
                islenen_istek.isleyen_kullanici_id = kullanici_id
            oturum.durum = "KAPALI"
            oturum.kapanis_tarihi = datetime.now(timezone.utc)
            musteri_oturumlari = await self.session.execute(
                select(MusteriOturumu)
                .where(
                    MusteriOturumu.masa_oturum_id == masa_oturumu_id,
                    MusteriOturumu.durum == "AKTIF",
                )
                .with_for_update()
            )
            for musteri_oturumu in musteri_oturumlari.scalars():
                musteri_oturumu.durum = "SONLANDIRILDI"
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "payment.recorded",
            roles={"KASA", "GARSON", "MUDUR"},
            table_session_id=masa_oturumu_id,
            actor_user_id=kullanici_id,
            actor_type="KASA",
            payload={
                "payment_id": str(odeme.id),
                "table_session_id": str(masa_oturumu_id),
                "total_amount": str(siparis_toplami),
                "paid_amount": str(tahsil_edilen + tutar),
                "remaining_amount": str(kalan_tutar),
                "table_closed": masa_kapandi,
            },
        )
        if masa_kapandi:
            queue_realtime_event(
                self.session,
                "table.closed",
                roles={"KASA", "GARSON", "MUDUR"},
                table_session_id=masa_oturumu_id,
                actor_user_id=kullanici_id,
                actor_type="KASA",
                payload={"table_session_id": str(masa_oturumu_id)},
            )
        return {
            "id": odeme.id,
            "masa_oturumu_id": masa_oturumu_id,
            "yontem": odeme.yontem,
            "tutar": odeme.tutar,
            "durum": odeme.durum,
            "kalan_tutar": kalan_tutar,
            "masa_kapandi": masa_kapandi,
        }

    async def _oturum_siparislerini_getir(
        self,
        oturum_idleri: list[UUID],
    ) -> dict[UUID, list[Order]]:
        if not oturum_idleri:
            return {}
        sonuc = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.kalemler).selectinload(
                    OrderItem.secenekler
                )
            )
            .where(Order.masa_oturum_id.in_(oturum_idleri))
        )
        siparisler: dict[UUID, list[Order]] = {}
        for siparis in sonuc.scalars().all():
            siparisler.setdefault(siparis.masa_oturum_id, []).append(siparis)
        return siparisler

    async def _tahsilat_toplamlarini_getir(
        self,
        oturum_idleri: list[UUID],
    ) -> dict[UUID, Decimal]:
        if not oturum_idleri:
            return {}
        sonuc = await self.session.execute(
            select(
                Odeme.masa_oturum_id,
                func.sum(Odeme.tutar),
            )
            .where(
                Odeme.masa_oturum_id.in_(oturum_idleri),
                Odeme.durum == "TAMAMLANDI",
            )
            .group_by(Odeme.masa_oturum_id)
        )
        return {oturum_id: toplam for oturum_id, toplam in sonuc}

    @staticmethod
    def _siparis_tutari(siparis: Order) -> Decimal:
        if siparis.durum == "IPTAL":
            return _SIFIR
        toplam = _SIFIR
        for kalem in siparis.kalemler:
            if kalem.durum == "IPTAL":
                continue
            secenek_toplami = sum(
                (secenek.ek_fiyat for secenek in kalem.secenekler),
                _SIFIR,
            )
            toplam += (kalem.birim_fiyat + secenek_toplami) * kalem.adet
        return toplam

    @classmethod
    def _siparis_cevabina_donustur(
        cls,
        siparis: Order,
    ) -> dict[str, object]:
        masa = siparis.masa_oturumu.masa
        kalemler = [
            {
                "id": kalem.id,
                "urun_adi": kalem.urun_adi,
                "birim_fiyat": kalem.birim_fiyat,
                "adet": kalem.adet,
                "musteri_notu": kalem.musteri_notu,
                "durum": kalem.durum,
                "secenekler": [
                    {
                        "ad": secenek.secenek_adi,
                        "ek_fiyat": secenek.ek_fiyat,
                    }
                    for secenek in kalem.secenekler
                ],
            }
            for kalem in siparis.kalemler
        ]
        return {
            "id": siparis.id,
            "masa_numarasi": masa.numara,
            "masa_adi": masa.ad,
            "durum": siparis.durum,
            "olusturma_tarihi": siparis.olusturma_tarihi,
            "toplam": cls._siparis_tutari(siparis),
            "kalemler": kalemler,
        }
