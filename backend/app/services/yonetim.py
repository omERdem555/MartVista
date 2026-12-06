from datetime import datetime, timezone
from typing import Optional, TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from app.core.exceptions import AppException
from app.db.session import queue_realtime_event
from app.models import (
    Category,
    Kullanici,
    PreparationStation,
    Product,
    Rol,
    Table,
    UrunSecenegi,
)
from app.repositories.yonetim import YonetimRepository


VarlikT = TypeVar("VarlikT")


class YonetimService:
    def __init__(self, repository: YonetimRepository) -> None:
        self.repository = repository
        self.session = repository.session

    async def _getir(
        self,
        model: type[VarlikT],
        varlik_id: UUID,
        varlik_adi: str,
    ) -> VarlikT:
        varlik = await self.repository.getir(model, varlik_id)
        if varlik is None or (
            hasattr(varlik, "silinme_tarihi")
            and getattr(varlik, "silinme_tarihi") is not None
        ):
            raise AppException(f"{varlik_adi} bulunamadı.", 404)
        return varlik

    async def _flush(self) -> None:
        try:
            await self.repository.kaydet()
        except IntegrityError as error:
            await self.session.rollback()
            durum_kodu = getattr(error.orig, "sqlstate", None)
            if durum_kodu == "23505":
                raise AppException(
                    "Bu kayıt başka bir kayıtla çakışıyor.",
                    409,
                ) from error
            if durum_kodu in {"23503", "23514"}:
                raise AppException(
                    "Kayıt veritabanı kurallarını karşılamıyor.",
                    409,
                ) from error
            raise

    async def _aktif_kategori_ve_istasyonu_dogrula(
        self,
        kategori_id: UUID,
        istasyon_id: UUID,
    ) -> None:
        kategori = await self._getir(Category, kategori_id, "Kategori")
        if not kategori.aktif_mi:
            raise AppException("Etkin olmayan kategori kullanılamaz.", 409)
        istasyon = await self._getir(
            PreparationStation,
            istasyon_id,
            "Hazırlama istasyonu",
        )
        if not istasyon.aktif_mi:
            raise AppException(
                "Etkin olmayan hazırlama istasyonu kullanılamaz.",
                409,
            )

    def _alanlari_guncelle(
        self,
        varlik: object,
        alanlar: dict[str, object],
        bos_olamaz: set[str],
    ) -> None:
        if not alanlar:
            raise AppException("En az bir alan gönderilmelidir.", 422)
        for alan, deger in alanlar.items():
            if deger is None and alan in bos_olamaz:
                raise AppException(f"{alan} boş bırakılamaz.", 422)
            setattr(varlik, alan, deger)

    async def kategorileri_listele(
        self,
        pasifleri_goster: bool,
    ) -> list[Category]:
        return await self.repository.listele(Category, pasifleri_goster)

    async def kategori_olustur(
        self,
        ad: str,
        sira: int,
        aktif_mi: bool,
    ) -> Category:
        kategori = Category(ad=ad, sira=sira, aktif_mi=aktif_mi)
        await self.repository.ekle(kategori)
        await self._flush()
        return kategori

    async def kategori_guncelle(
        self,
        kategori_id: UUID,
        alanlar: dict[str, object],
    ) -> Category:
        kategori = await self._getir(Category, kategori_id, "Kategori")
        if alanlar.get("aktif_mi") is False:
            if await self.repository.etkin_urun_sayisi(
                kategori_id=kategori_id,
            ):
                raise AppException(
                    "Önce bu kategorideki etkin ürünleri devre dışı bırakın.",
                    409,
                )
        self._alanlari_guncelle(kategori, alanlar, {"ad", "aktif_mi"})
        await self._flush()
        return kategori

    async def kategori_arsivle(self, kategori_id: UUID) -> None:
        kategori = await self._getir(Category, kategori_id, "Kategori")
        if await self.repository.etkin_urun_sayisi(kategori_id=kategori_id):
            raise AppException(
                "Önce bu kategorideki etkin ürünleri devre dışı bırakın.",
                409,
            )
        kategori.aktif_mi = False
        kategori.silinme_tarihi = datetime.now(timezone.utc)
        await self._flush()

    async def urunleri_listele(
        self,
        pasifleri_goster: bool,
    ) -> list[Product]:
        return await self.repository.listele(Product, pasifleri_goster)

    async def urun_olustur(self, alanlar: dict[str, object]) -> Product:
        await self._aktif_kategori_ve_istasyonu_dogrula(
            alanlar["kategori_id"],
            alanlar["hazirlama_istasyonu_id"],
        )
        urun = Product(**alanlar)
        await self.repository.ekle(urun)
        await self._flush()
        return urun

    async def urun_guncelle(
        self,
        urun_id: UUID,
        alanlar: dict[str, object],
    ) -> Product:
        urun = await self._getir(Product, urun_id, "Ürün")
        if not alanlar:
            raise AppException("En az bir alan gönderilmelidir.", 422)
        kategori_id = alanlar.get("kategori_id", urun.kategori_id)
        istasyon_id = alanlar.get(
            "hazirlama_istasyonu_id",
            urun.hazirlama_istasyonu_id,
        )
        if kategori_id is None or istasyon_id is None:
            raise AppException("Kategori ve istasyon zorunludur.", 422)
        if alanlar.get("aktif_mi") is True or {
            "kategori_id",
            "hazirlama_istasyonu_id",
        }.intersection(alanlar):
            await self._aktif_kategori_ve_istasyonu_dogrula(
                kategori_id,
                istasyon_id,
            )
        self._alanlari_guncelle(
            urun,
            alanlar,
            {
                "kategori_id",
                "hazirlama_istasyonu_id",
                "ad",
                "fiyat",
                "aktif_mi",
            },
        )
        await self._flush()
        return urun

    async def urun_arsivle(self, urun_id: UUID) -> None:
        urun = await self._getir(Product, urun_id, "Ürün")
        urun.aktif_mi = False
        urun.silinme_tarihi = datetime.now(timezone.utc)
        await self._flush()

    async def urun_gorselini_guncelle(
        self,
        urun_id: UUID,
        gorsel_yolu: Optional[str],
    ) -> Product:
        urun = await self._getir(Product, urun_id, "Ürün")
        urun.gorsel_yolu = gorsel_yolu
        await self._flush()
        return urun

    async def urun_seceneklerini_listele(
        self,
        pasifleri_goster: bool,
    ) -> list[UrunSecenegi]:
        return await self.repository.listele(
            UrunSecenegi,
            pasifleri_goster,
        )

    async def urun_secenegi_olustur(
        self,
        alanlar: dict[str, object],
    ) -> UrunSecenegi:
        urun = await self._getir(Product, alanlar["urun_id"], "Ürün")
        if not urun.aktif_mi:
            raise AppException("Etkin olmayan ürüne seçenek eklenemez.", 409)
        secenek = UrunSecenegi(**alanlar)
        await self.repository.ekle(secenek)
        await self._flush()
        return secenek

    async def urun_secenegi_guncelle(
        self,
        secenek_id: UUID,
        alanlar: dict[str, object],
    ) -> UrunSecenegi:
        secenek = await self._getir(
            UrunSecenegi,
            secenek_id,
            "Ürün seçeneği",
        )
        self._alanlari_guncelle(
            secenek,
            alanlar,
            {"ad", "ek_fiyat", "aktif_mi"},
        )
        await self._flush()
        return secenek

    async def urun_secenegi_arsivle(self, secenek_id: UUID) -> None:
        secenek = await self._getir(
            UrunSecenegi,
            secenek_id,
            "Ürün seçeneği",
        )
        secenek.aktif_mi = False
        secenek.silinme_tarihi = datetime.now(timezone.utc)
        await self._flush()

    async def istasyonlari_listele(
        self,
        pasifleri_goster: bool,
    ) -> list[PreparationStation]:
        return await self.repository.listele(
            PreparationStation,
            pasifleri_goster,
        )

    async def istasyon_olustur(
        self,
        kod: str,
        ad: str,
        aktif_mi: bool,
    ) -> PreparationStation:
        if kod not in {"DOGRUDAN", "BAR", "MUTFAK"}:
            raise AppException(
                "İstasyon kodu DOGRUDAN, BAR veya MUTFAK olmalıdır.",
                422,
            )
        istasyon = PreparationStation(
            kod=kod,
            ad=ad,
            aktif_mi=aktif_mi,
        )
        await self.repository.ekle(istasyon)
        await self._flush()
        return istasyon

    async def istasyon_guncelle(
        self,
        istasyon_id: UUID,
        alanlar: dict[str, object],
    ) -> PreparationStation:
        istasyon = await self._getir(
            PreparationStation,
            istasyon_id,
            "Hazırlama istasyonu",
        )
        if not alanlar:
            raise AppException("En az bir alan gönderilmelidir.", 422)
        if alanlar.get("aktif_mi") is False and await (
            self.repository.etkin_urun_sayisi(istasyon_id=istasyon_id)
        ):
            raise AppException(
                "Önce bu istasyondaki etkin ürünleri başka istasyona alın "
                "veya devre dışı bırakın.",
                409,
            )
        self._alanlari_guncelle(istasyon, alanlar, {"ad", "aktif_mi"})
        await self._flush()
        return istasyon

    async def masalari_listele(self, pasifleri_goster: bool) -> list[Table]:
        return await self.repository.listele(Table, pasifleri_goster)

    async def masa_olustur(self, alanlar: dict[str, object]) -> Table:
        masa = Table(**alanlar, aktif_mi=False)
        await self.repository.ekle(masa)
        await self._flush()
        return masa

    async def masa_guncelle(
        self,
        masa_id: UUID,
        alanlar: dict[str, object],
    ) -> Table:
        masa = await self._getir(Table, masa_id, "Masa")
        if alanlar.get("aktif_mi") is False and await (
            self.repository.acik_masa_oturumu_var(masa_id)
        ):
            raise AppException(
                "Açık oturumu bulunan masa devre dışı bırakılamaz.",
                409,
            )
        self._alanlari_guncelle(
            masa,
            alanlar,
            {"numara", "ad", "kapasite", "aktif_mi"},
        )
        await self._flush()
        return masa

    async def masa_arsivle(self, masa_id: UUID) -> None:
        masa = await self._getir(Table, masa_id, "Masa")
        if await self.repository.acik_masa_oturumu_var(masa_id):
            raise AppException(
                "Açık oturumu bulunan masa arşivlenemez.",
                409,
            )
        masa.aktif_mi = False
        masa.silinme_tarihi = datetime.now(timezone.utc)
        await self._flush()

    async def rolleri_listele(self) -> list[Rol]:
        return await self.repository.listele(Rol, pasifleri_goster=True)

    async def rol_durumunu_guncelle(
        self,
        rol_kodu: str,
        aktif_mi: bool,
    ) -> Rol:
        sonuc = await self.session.execute(
            select(Rol).where(Rol.kod == rol_kodu)
        )
        rol = sonuc.scalar_one_or_none()
        if rol is None:
            raise AppException("Rol bulunamadı.", 404)
        if rol.kod == "YONETICI" and not aktif_mi:
            raise AppException("YONETICI rolü devre dışı bırakılamaz.", 409)
        rol.aktif_mi = aktif_mi
        await self._flush()
        return rol

    async def kullanici_durumunu_guncelle(
        self,
        kullanici_id: UUID,
        aktif_mi: bool,
    ) -> Kullanici:
        sonuc = await self.session.execute(
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(
                Kullanici.id == kullanici_id,
                Kullanici.silinme_tarihi.is_(None),
            )
        )
        kullanici = sonuc.scalar_one_or_none()
        if kullanici is None:
            raise AppException("Kullanıcı bulunamadı.", 404)
        if (
            not aktif_mi
            and any(rol.kod == "YONETICI" and rol.aktif_mi for rol in kullanici.roller)
            and await self.repository.etkin_yonetici_sayisi() <= 1
        ):
            raise AppException(
                "Sistemde en az bir etkin yönetici bulunmalıdır.",
                409,
            )
        kullanici.aktif_mi = aktif_mi
        if aktif_mi:
            kullanici.onay_bekliyor = False
        await self._flush()
        if not aktif_mi:
            queue_realtime_event(
                self.session,
                "staff.access_revoked",
                payload={"user_id": str(kullanici_id)},
            )
        return kullanici
