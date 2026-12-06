from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import AppException
from app.core.guvenlik import (
    erisim_tokeni_olustur,
    parola_dogrula,
    parola_hashle,
)
from app.db.session import queue_realtime_event
from app.models import Kullanici
from app.repositories.kullanici import KullaniciRepository


class KimlikService:
    KAYIT_ISTENEBILECEK_ROLLER = {
        "GARSON",
        "BAR",
        "MUTFAK",
        "KASA",
        "MUDUR",
    }

    def __init__(self, repository: KullaniciRepository) -> None:
        self.repository = repository

    async def giris_yap(
        self,
        kullanici_adi: str,
        parola: str,
    ) -> tuple[str, int]:
        kullanici = await self.repository.kullanici_adiyla_getir(
            kullanici_adi,
        )
        if (
            kullanici is None
            or not parola_dogrula(kullanici.parola_hash, parola)
            or not any(rol.aktif_mi for rol in kullanici.roller)
        ):
            raise AppException(
                "Kullanıcı adı veya parola hatalı.",
                status_code=401,
            )
        return erisim_tokeni_olustur(kullanici.id)

    async def etkin_kullaniciyi_getir(
        self,
        kullanici_id: UUID,
    ) -> Kullanici:
        kullanici = await self.repository.kimlikle_getir(kullanici_id)
        if kullanici is None:
            raise AppException(
                "Oturum geçersiz veya kullanıcı etkin değil.",
                status_code=401,
            )
        return kullanici

    async def kullanicilari_listele(self) -> list[Kullanici]:
        return await self.repository.tumunu_getir()

    async def kullanici_olustur(
        self,
        kullanici_adi: str,
        ad_soyad: str,
        parola: str,
        rol_kodlari: list[str],
    ) -> Kullanici:
        kullanici_adi = kullanici_adi.strip().lower()
        if await self.repository.kullanici_adi_kullaniliyor(kullanici_adi):
            raise AppException("Bu kullanıcı adı zaten kullanılıyor.", 409)

        roller = await self.repository.rol_kodlariyla_getir(
            set(rol_kodlari),
        )
        if {rol.kod for rol in roller} != set(rol_kodlari):
            raise AppException("Bir veya daha fazla rol geçersiz.", 400)

        kullanici = Kullanici(
            kullanici_adi=kullanici_adi,
            ad_soyad=ad_soyad,
            parola_hash=parola_hashle(parola),
            roller=roller,
        )
        try:
            return await self.repository.ekle(kullanici)
        except IntegrityError as error:
            await self.repository.session.rollback()
            if getattr(error.orig, "sqlstate", None) == "23505":
                raise AppException(
                    "Bu kullanıcı adı zaten kullanılıyor.",
                    status_code=409,
                ) from error
            raise

    async def kayit_basvurusu_olustur(
        self,
        kullanici_adi: str,
        ad_soyad: str,
        parola: str,
        rol_kodlari: list[str],
    ) -> None:
        kullanici_adi = kullanici_adi.strip().lower()
        istenen_roller = {rol.strip().upper() for rol in rol_kodlari}
        if (
            not istenen_roller
            or not istenen_roller.issubset(self.KAYIT_ISTENEBILECEK_ROLLER)
        ):
            raise AppException("İstenen roller kayıt için uygun değil.", 422)
        if await self.repository.kullanici_adi_kullaniliyor(kullanici_adi):
            raise AppException("Bu kullanıcı adı zaten kullanılıyor.", 409)

        roller = await self.repository.rol_kodlariyla_getir(istenen_roller)
        if {rol.kod for rol in roller} != istenen_roller:
            raise AppException(
                "Seçilen rollerden biri şu anda kullanılamıyor.",
                422,
            )

        kullanici = Kullanici(
            kullanici_adi=kullanici_adi,
            ad_soyad=ad_soyad,
            parola_hash=parola_hashle(parola),
            aktif_mi=False,
            onay_bekliyor=True,
            roller=roller,
        )
        try:
            await self.repository.ekle(kullanici)
            queue_realtime_event(
                self.repository.session,
                "staff.registration.created",
                roles={"YONETICI"},
                actor_user_id=kullanici.id,
                actor_type="KULLANICI",
                payload={"user_id": str(kullanici.id)},
            )
        except IntegrityError as error:
            await self.repository.session.rollback()
            if getattr(error.orig, "sqlstate", None) == "23505":
                raise AppException(
                    "Bu kullanıcı adı zaten kullanılıyor.",
                    status_code=409,
                ) from error
            raise

    async def onay_bekleyen_kullanicilari_listele(self) -> list[Kullanici]:
        return await self.repository.onay_bekleyenleri_getir()

    async def kullanici_kayit_basvurusunu_onayla(
        self,
        kullanici_id: UUID,
    ) -> Kullanici:
        kullanici = await self.repository.onay_bekleyeni_kilitle(kullanici_id)
        if kullanici is None:
            raise AppException(
                "Onay bekleyen kullanıcı başvurusu bulunamadı.",
                404,
            )
        kullanici.onay_bekliyor = False
        kullanici.aktif_mi = True
        await self.repository.session.flush()
        queue_realtime_event(
            self.repository.session,
            "staff.registration.resolved",
            roles={"YONETICI"},
            payload={"user_id": str(kullanici.id), "status": "ONAYLANDI"},
        )
        return kullanici

    async def kullanici_kayit_basvurusunu_reddet(
        self,
        kullanici_id: UUID,
    ) -> Kullanici:
        kullanici = await self.repository.kayit_basvurusunu_kilitle(
            kullanici_id,
        )
        if kullanici is None:
            raise AppException(
                "Onay bekleyen kullanıcı başvurusu bulunamadı.",
                404,
            )
        kullanici.onay_bekliyor = False
        kullanici.aktif_mi = False
        await self.repository.session.flush()
        queue_realtime_event(
            self.repository.session,
            "staff.registration.resolved",
            roles={"YONETICI"},
            payload={"user_id": str(kullanici.id), "status": "REDDEDILDI"},
        )
        return kullanici

    async def kullanici_rollerini_degistir(
        self,
        kullanici_id: UUID,
        rol_kodlari: list[str],
    ) -> Kullanici:
        kullanici = await self.repository.yonetim_icin_getir(
            kullanici_id,
            kilitle=True,
        )
        if kullanici is None:
            raise AppException("Kullanıcı bulunamadı.", 404)

        roller = await self.repository.rol_kodlariyla_getir(
            set(rol_kodlari),
        )
        if {rol.kod for rol in roller} != set(rol_kodlari):
            raise AppException("Bir veya daha fazla rol geçersiz.", 400)

        yonetici_rolu_var = any(
            rol.kod == "YONETICI" and rol.aktif_mi
            for rol in kullanici.roller
        )
        yonetici_rolu_isteniyor = any(
            rol.kod == "YONETICI" for rol in roller
        )
        if (
            kullanici.aktif_mi
            and yonetici_rolu_var
            and not yonetici_rolu_isteniyor
        ):
            if await self.repository.aktif_yonetici_sayisi() <= 1:
                raise AppException(
                    "Sistemde en az bir etkin yönetici bulunmalıdır.",
                    status_code=409,
                )

        kullanici.roller = roller
        await self.repository.session.flush()
        return kullanici

    async def kullanici_parolasini_degistir(
        self,
        kullanici_id: UUID,
        parola: str,
    ) -> Kullanici:
        kullanici = await self.repository.yonetim_icin_getir(
            kullanici_id,
            kilitle=True,
        )
        if kullanici is None:
            raise AppException("Kullanıcı bulunamadı.", 404)
        kullanici.parola_hash = parola_hashle(parola)
        await self.repository.session.flush()
        return kullanici

    async def kullaniciyi_sil(
        self,
        kullanici_id: UUID,
        islemi_yapan_id: UUID,
    ) -> None:
        kullanici = await self.repository.yonetim_icin_getir(
            kullanici_id,
            kilitle=True,
        )
        if kullanici is None:
            raise AppException("Kullanıcı bulunamadı.", 404)
        if kullanici.id == islemi_yapan_id:
            raise AppException(
                "Kendi yönetici hesabınızı silemezsiniz.",
                status_code=409,
            )

        yonetici_rolu_var = any(
            rol.kod == "YONETICI" and rol.aktif_mi
            for rol in kullanici.roller
        )
        if (
            kullanici.aktif_mi
            and yonetici_rolu_var
            and await self.repository.aktif_yonetici_sayisi() <= 1
        ):
            raise AppException(
                "Sistemde en az bir etkin yönetici bulunmalıdır.",
                status_code=409,
            )

        kullanici.aktif_mi = False
        kullanici.onay_bekliyor = False
        kullanici.silinme_tarihi = datetime.now(timezone.utc)
        await self.repository.session.flush()
