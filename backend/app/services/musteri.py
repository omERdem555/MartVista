import hashlib
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select

from app.core.exceptions import AppException
from app.db.session import queue_realtime_event
from app.models import (
    Cart,
    CartItem,
    Category,
    HesapIstegi,
    MasaAcilmaIstegi,
    MasaOturumu,
    MusteriOturumu,
    Odeme,
    Order,
    SepetKalemSecenegi,
    Table,
)
from app.models.enumlar import CartStatus
from app.repositories.musteri import MusteriRepository


@dataclass(frozen=True)
class MusteriBaglami:
    oturum: MusteriOturumu
    sepet: Cart


class MusteriService:
    def __init__(self, repository: MusteriRepository) -> None:
        self.repository = repository
        self.session = repository.session

    @staticmethod
    def _anahtari_hashle(anahtar: str) -> str:
        return hashlib.sha256(anahtar.encode("utf-8")).hexdigest()

    async def qr_kodundan_masa_oturumuna_al(
        self,
        qr_token: str,
        istek_id: Optional[UUID] = None,
    ) -> tuple[Optional[MasaAcilmaIstegi], Optional[dict[str, object]]]:
        masa = await self.repository.masa_qr_tokenuna_gore_getir(qr_token)
        if masa is None:
            raise AppException("Masa bulunamadı.", 404)

        if istek_id is not None:
            istek = await self.repository.istek_getir(istek_id, kilitle=True)
            if istek is None or istek.masa_id != masa.id:
                raise AppException("Masa onay isteği bulunamadı.", 404)
            if istek.durum == "BEKLIYOR":
                return istek, None
            if istek.durum != "ONAYLANDI":
                raise AppException(
                    "Bu masa onay isteği daha önce kullanılmış veya reddedilmiş.",
                    409,
                )

            masa = await self.repository.masa_kilitle(masa.id)
            if masa is None:
                raise AppException("Masa bulunamadı.", 404)
            if not masa.aktif_mi:
                raise AppException(
                    "Onaylanan masa henüz etkinleştirilmemiş.",
                    409,
                )
            musteri_oturumu = await self._musteri_oturumu_olustur(masa)
            istek.durum = "OTURUM_ACILDI"
            await self.repository.ekle(istek)
            return None, musteri_oturumu

        masa = await self.repository.masa_kilitle(masa.id)
        if masa is None:
            raise AppException("Masa bulunamadı.", 404)
        istek = await self.repository.bekleyen_istegi_getir(masa.id)
        if istek is None:
            istek = MasaAcilmaIstegi(masa_id=masa.id)
            await self.repository.ekle(istek)
            queue_realtime_event(
                self.session,
                "table.open_request.created",
                roles={"GARSON", "KASA", "MUDUR", "YONETICI"},
                table_id=masa.id,
                actor_type="MUSTERI",
                payload={"request_id": str(istek.id), "table_id": str(masa.id)},
            )
        return istek, None

    async def _musteri_oturumu_olustur(
        self,
        masa: Table,
    ) -> dict[str, object]:
        masa_oturumu = await self.repository.acik_masa_oturumu_getir(masa.id)
        if masa_oturumu is None:
            masa_oturumu = MasaOturumu(
                masa_id=masa.id,
                durum="ACIK",
            )
            await self.repository.ekle(masa_oturumu)
            queue_realtime_event(
                self.session,
                "table.opened",
                roles={"GARSON", "KASA", "MUDUR"},
                table_session_id=masa_oturumu.id,
                payload={"table_session_id": str(masa_oturumu.id), "table_id": str(masa.id)},
            )

        musteri_anahtari = secrets.token_urlsafe(32)
        musteri_oturumu = MusteriOturumu(
            masa_oturum_id=masa_oturumu.id,
            oturum_anahtari_hash=self._anahtari_hashle(musteri_anahtari),
            durum="AKTIF",
            personel_onayli_mi=True,
            son_kullanma_tarihi=(
                datetime.now(timezone.utc) + timedelta(hours=12)
            ),
        )
        await self.repository.ekle(musteri_oturumu)
        sepet = Cart(
            musteri_oturum_id=musteri_oturumu.id,
            durum=CartStatus.AKTIF,
            kalemler=[],
        )
        await self.repository.ekle(sepet)
        return {
            "durum": "ERISIME_ACIK",
            "musteri_oturumu_anahtari": musteri_anahtari,
            "masa_id": masa.id,
            "masa_numarasi": masa.numara,
            "masa_adi": masa.ad,
            "sepet_id": sepet.id,
        }

    async def masa_acma_istegini_getir(
        self,
        istek_id: UUID,
    ) -> MasaAcilmaIstegi:
        istek = await self.repository.istek_durumunu_getir(istek_id)
        if istek is None:
            raise AppException("Masa açma isteği bulunamadı.", 404)
        return istek

    async def bekleyen_masa_acma_isteklerini_listele(
        self,
    ) -> list[MasaAcilmaIstegi]:
        return await self.repository.bekleyen_istekleri_listele()

    async def masa_acma_istegine_karar_ver(
        self,
        istek_id: UUID,
        karar: str,
        kullanici_id: UUID,
    ) -> MasaAcilmaIstegi:
        istek = await self.repository.istek_getir(istek_id, kilitle=True)
        if istek is None:
            raise AppException("Masa açma isteği bulunamadı.", 404)
        if istek.durum != "BEKLIYOR":
            raise AppException(
                "Bu masa açma isteği daha önce sonuçlandırılmış.",
                409,
            )

        masa = await self.repository.masa_kilitle(istek.masa_id)
        if masa is None:
            raise AppException("Masa bulunamadı.", 404)
        istek.masa = masa
        if karar == "ONAYLA":
            masa.aktif_mi = True
            masa_oturumu = await self.repository.acik_masa_oturumu_getir(
                masa.id
            )
            if masa_oturumu is None:
                masa_oturumu = MasaOturumu(
                    masa_id=masa.id,
                    durum="ACIK",
                )
                await self.repository.ekle(masa_oturumu)
            istek.durum = "ONAYLANDI"
        else:
            istek.durum = "REDDEDILDI"
        istek.karar_veren_kullanici_id = kullanici_id
        istek.karar_tarihi = datetime.now(timezone.utc)
        await self.repository.ekle(istek)
        queue_realtime_event(
            self.session,
            "table.open_request.resolved",
            roles={"GARSON", "KASA", "MUDUR", "YONETICI"},
            table_id=masa.id,
            payload={"request_id": str(istek.id), "table_id": str(masa.id), "status": istek.durum},
        )
        return istek

    async def kategorileri_listele(self) -> list[Category]:
        return await self.repository.kategorileri_listele()

    async def urunleri_listele(
        self,
        kategori_id: UUID,
    ) -> list[dict[str, object]]:
        urunler = await self.repository.urunleri_listele(kategori_id)
        secenekler = await self.repository.secenekleri_listele(
            [urun.id for urun in urunler]
        )
        secenekleri_urunlere_gore: dict[UUID, list[dict[str, object]]] = {}
        for secenek in secenekler:
            secenekleri_urunlere_gore.setdefault(
                secenek.urun_id,
                [],
            ).append(
                {
                    "id": secenek.id,
                    "ad": secenek.ad,
                    "ek_fiyat": secenek.ek_fiyat,
                }
            )
        return [
            {
                "id": urun.id,
                "kategori_id": urun.kategori_id,
                "ad": urun.ad,
                "aciklama": urun.aciklama,
                "gorsel_yolu": urun.gorsel_yolu,
                "fiyat": urun.fiyat,
                "secenekler": secenekleri_urunlere_gore.get(urun.id, []),
            }
            for urun in urunler
        ]

    async def musteri_baglamini_getir(
        self,
        musteri_anahtari: str,
    ) -> MusteriBaglami:
        oturum = await self.repository.musteri_oturumunu_getir(
            self._anahtari_hashle(musteri_anahtari),
            datetime.now(timezone.utc),
        )
        if oturum is None:
            raise AppException(
                "Müşteri oturumu geçersiz, kapalı veya süresi dolmuş.",
                401,
            )
        sepet = await self.repository.sepeti_getir(oturum.id)
        if sepet is None:
            kilitli_oturum = await self.repository.musteri_oturumunu_kilitle(
                oturum.id,
                datetime.now(timezone.utc),
            )
            if kilitli_oturum is None:
                raise AppException(
                    "Müşteri oturumu geçersiz, kapalı veya süresi dolmuş.",
                    401,
                )
            sepet = await self.repository.sepeti_getir(oturum.id)
            if sepet is None:
                sepet = Cart(
                    musteri_oturum_id=oturum.id,
                    durum=CartStatus.AKTIF,
                    kalemler=[],
                )
                await self.repository.ekle(sepet)
        return MusteriBaglami(oturum=oturum, sepet=sepet)

    @staticmethod
    def sepet_cevabini_hazirla(sepet: Cart) -> dict[str, object]:
        kalemler: list[dict[str, object]] = []
        genel_toplam = Decimal("0")
        for kalem in sepet.kalemler:
            secenek_toplami = sum(
                (secenek.ek_fiyat for secenek in kalem.secenekler),
                Decimal("0"),
            )
            satir_toplami = (
                kalem.urun.fiyat + secenek_toplami
            ) * kalem.adet
            genel_toplam += satir_toplami
            kalemler.append(
                {
                    "id": kalem.id,
                    "urun_id": kalem.urun_id,
                    "urun_adi": kalem.urun.ad,
                    "birim_fiyat": kalem.urun.fiyat,
                    "adet": kalem.adet,
                    "musteri_notu": kalem.musteri_notu,
                    "secenekler": [
                        {
                            "urun_secenegi_id": secenek.urun_secenegi_id,
                            "ad": secenek.secenek_adi,
                            "ek_fiyat": secenek.ek_fiyat,
                        }
                        for secenek in kalem.secenekler
                    ],
                    "satir_toplami": satir_toplami,
                }
            )
        return {
            "sepet_id": sepet.id,
            "kalemler": kalemler,
            "toplam": genel_toplam,
            "durum": sepet.durum,
        }

    async def sepet_kalemini_ekle(
        self,
        baglam: MusteriBaglami,
        urun_id: UUID,
        adet: int,
        musteri_notu: Optional[str],
        urun_secenegi_idleri: list[UUID],
    ) -> Cart:
        self._sepeti_duzenlemeye_acik_dogrula(baglam.sepet)
        if adet < 1 or adet > 99:
            raise AppException("Ürün adedi 1 ile 99 arasında olmalıdır.", 422)
        urun = await self.repository.urunu_getir(urun_id)
        if urun is None:
            raise AppException("Ürün bulunamadı veya siparişe kapalı.", 404)
        if len(set(urun_secenegi_idleri)) != len(urun_secenegi_idleri):
            raise AppException("Aynı ürün seçeneği iki kez seçilemez.", 422)
        secenekler = await self.repository.urun_seceneklerini_getir(
            urun_id,
            urun_secenegi_idleri,
        )
        if len(secenekler) != len(urun_secenegi_idleri):
            raise AppException(
                "Bir veya daha fazla ürün seçeneği geçersiz veya kapalı.",
                422,
            )
        kalem = CartItem(
            sepet_id=baglam.sepet.id,
            urun_id=urun.id,
            adet=adet,
            musteri_notu=musteri_notu,
            secenekler=[
                SepetKalemSecenegi(
                    urun_secenegi_id=secenek.id,
                    secenek_adi=secenek.ad,
                    ek_fiyat=secenek.ek_fiyat,
                )
                for secenek in secenekler
            ],
        )
        await self.repository.ekle(kalem)
        sepet = await self.repository.sepeti_getir(baglam.oturum.id)
        if sepet is None:
            raise AppException("Müşteri sepeti bulunamadı.", 404)
        return sepet

    async def sepet_kalemini_guncelle(
        self,
        baglam: MusteriBaglami,
        kalem_id: UUID,
        alanlar: dict[str, object],
    ) -> Cart:
        self._sepeti_duzenlemeye_acik_dogrula(baglam.sepet)
        kalem = await self.repository.sepet_kalemini_getir(
            baglam.sepet.id,
            kalem_id,
        )
        if kalem is None:
            raise AppException("Sepet kalemi bulunamadı.", 404)
        if not alanlar:
            raise AppException("En az bir alan gönderilmelidir.", 422)

        yeni_adet = alanlar.get("adet")
        if yeni_adet is not None and not 1 <= int(yeni_adet) <= 99:
            raise AppException("Ürün adedi 1 ile 99 arasında olmalıdır.", 422)

        if "urun_secenegi_idleri" in alanlar:
            secenek_idleri = alanlar.pop("urun_secenegi_idleri")
            if secenek_idleri is None:
                secenek_idleri = []
            if len(set(secenek_idleri)) != len(secenek_idleri):
                raise AppException(
                    "Aynı ürün seçeneği iki kez seçilemez.",
                    422,
                )
            secenekler = await self.repository.urun_seceneklerini_getir(
                kalem.urun_id,
                secenek_idleri,
            )
            if len(secenekler) != len(secenek_idleri):
                raise AppException(
                    "Bir veya daha fazla ürün seçeneği geçersiz veya kapalı.",
                    422,
                )
            kalem.secenekler = [
                SepetKalemSecenegi(
                    urun_secenegi_id=secenek.id,
                    secenek_adi=secenek.ad,
                    ek_fiyat=secenek.ek_fiyat,
                )
                for secenek in secenekler
            ]
        for alan, deger in alanlar.items():
            setattr(kalem, alan, deger)
        await self.repository.ekle(kalem)
        sepet = await self.repository.sepeti_getir(baglam.oturum.id)
        if sepet is None:
            raise AppException("Müşteri sepeti bulunamadı.", 404)
        return sepet

    async def sepet_kalemini_sil(
        self,
        baglam: MusteriBaglami,
        kalem_id: UUID,
    ) -> Cart:
        self._sepeti_duzenlemeye_acik_dogrula(baglam.sepet)
        kalem = await self.repository.sepet_kalemini_getir(
            baglam.sepet.id,
            kalem_id,
        )
        if kalem is None:
            raise AppException("Sepet kalemi bulunamadı.", 404)
        await self.session.delete(kalem)
        await self.session.flush()
        sepet = await self.repository.sepeti_getir(baglam.oturum.id)
        if sepet is None:
            raise AppException("Müşteri sepeti bulunamadı.", 404)
        return sepet

    async def siparisleri_listele(
        self,
        baglam: MusteriBaglami,
    ) -> list[Order]:
        return await self.repository.siparisleri_listele(
            baglam.oturum.masa_oturum_id,
        )

    async def masa_hesap_ozetini_getir(
        self,
        baglam: MusteriBaglami,
    ) -> dict[str, Decimal]:
        siparisler = await self.siparisleri_listele(baglam)
        masa_toplami = Decimal("0")
        for siparis in siparisler:
            if siparis.durum == "IPTAL":
                continue
            for kalem in siparis.kalemler:
                if kalem.durum == "IPTAL":
                    continue
                secenek_toplami = sum(
                    (secenek.ek_fiyat for secenek in kalem.secenekler),
                    Decimal("0"),
                )
                masa_toplami += (
                    kalem.birim_fiyat + secenek_toplami
                ) * kalem.adet

        tahsil_edilen = await self.session.scalar(
            select(func.coalesce(func.sum(Odeme.tutar), 0)).where(
                Odeme.masa_oturum_id == baglam.oturum.masa_oturum_id,
                Odeme.durum == "TAMAMLANDI",
            )
        )
        tahsil_edilen = Decimal(tahsil_edilen or 0)
        return {
            "masa_toplami": masa_toplami,
            "tahsil_edilen": tahsil_edilen,
            "kalan_tutar": max(Decimal("0"), masa_toplami - tahsil_edilen),
        }

    async def hesap_istegi_olustur(
        self,
        baglam: MusteriBaglami,
    ) -> HesapIstegi:
        sonuc = await self.session.execute(
            select(MasaOturumu)
            .where(
                MasaOturumu.id == baglam.oturum.masa_oturum_id,
                MasaOturumu.durum == "ACIK",
            )
            .with_for_update()
        )
        masa_oturumu = sonuc.scalar_one_or_none()
        if masa_oturumu is None:
            raise AppException("Masa oturumu açık değil.", 409)

        bekleyen_sonucu = await self.session.execute(
            select(HesapIstegi)
            .where(
                HesapIstegi.masa_oturum_id == masa_oturumu.id,
                HesapIstegi.durum == "ISTENDI",
            )
            .with_for_update()
        )
        hesap_istegi = bekleyen_sonucu.scalar_one_or_none()
        if hesap_istegi is not None:
            return hesap_istegi

        hesap_istegi = HesapIstegi(
            masa_oturum_id=masa_oturumu.id,
            talep_eden_musteri_oturum_id=baglam.oturum.id,
            durum="ISTENDI",
        )
        self.session.add(hesap_istegi)
        await self.session.flush()
        queue_realtime_event(
            self.session,
            "bill.requested",
            roles={"KASA", "GARSON"},
            table_session_id=masa_oturumu.id,
            actor_type="MUSTERI",
            payload={"request_id": str(hesap_istegi.id), "table_session_id": str(masa_oturumu.id)},
        )
        return hesap_istegi

    async def hesap_istegi_bekliyor(
        self,
        baglam: MusteriBaglami,
    ) -> bool:
        istek_id = await self.session.scalar(
            select(HesapIstegi.id).where(
                HesapIstegi.masa_oturum_id == baglam.oturum.masa_oturum_id,
                HesapIstegi.durum == "ISTENDI",
            )
        )
        return istek_id is not None

    @staticmethod
    def _sepeti_duzenlemeye_acik_dogrula(sepet: Cart) -> None:
        if sepet.durum != CartStatus.AKTIF:
            raise AppException("Sepet aktif değil.", 409)
