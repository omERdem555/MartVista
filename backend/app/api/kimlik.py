from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import mevcut_kullaniciyi_getir, gerektir_roller
from app.db.session import get_db_session
from app.models import Kullanici
from app.repositories.kullanici import KullaniciRepository
from app.schemas.kimlik import (
    ErisimTokeniCevap,
    GirisIste,
    KullaniciCevap,
    KullaniciOlusturIste,
    KullaniciRolleriniDegistirIste,
)
from app.services.kimlik import KimlikService


router = APIRouter(prefix="/kimlik", tags=["Kimlik doğrulama"])
kullanicilar_router = APIRouter(prefix="/kullanicilar", tags=["Kullanıcı yönetimi"])


def _kullanici_service(session: AsyncSession) -> KimlikService:
    return KimlikService(KullaniciRepository(session))


@router.post("/giris", response_model=ErisimTokeniCevap)
async def giris_yap(
    istek: GirisIste,
    session: AsyncSession = Depends(get_db_session),
) -> ErisimTokeniCevap:
    token, gecerlilik_suresi = await _kullanici_service(session).giris_yap(
        istek.kullanici_adi,
        istek.parola,
    )
    return ErisimTokeniCevap(
        erisim_tokeni=token,
        gecerlilik_suresi_saniye=gecerlilik_suresi,
    )


@router.get("/ben", response_model=KullaniciCevap)
async def kendi_kullanici_bilgim(
    kullanici: Kullanici = Depends(mevcut_kullaniciyi_getir),
) -> Kullanici:
    return kullanici


@kullanicilar_router.get(
    "",
    response_model=list[KullaniciCevap],
    dependencies=[Depends(gerektir_roller("YONETICI", "MUDUR"))],
)
async def kullanicilari_listele(
    session: AsyncSession = Depends(get_db_session),
) -> list[Kullanici]:
    return await _kullanici_service(session).kullanicilari_listele()


@kullanicilar_router.post(
    "",
    response_model=KullaniciCevap,
    status_code=status.HTTP_201_CREATED,
)
async def kullanici_olustur(
    istek: KullaniciOlusturIste,
    session: AsyncSession = Depends(get_db_session),
    _: Kullanici = Depends(gerektir_roller("YONETICI")),
) -> Kullanici:
    return await _kullanici_service(session).kullanici_olustur(
        kullanici_adi=istek.kullanici_adi,
        ad_soyad=istek.ad_soyad,
        parola=istek.parola,
        rol_kodlari=istek.rol_kodlari,
    )


@kullanicilar_router.put(
    "/{kullanici_id}/roller",
    response_model=KullaniciCevap,
)
async def kullanici_rollerini_degistir(
    kullanici_id: UUID,
    istek: KullaniciRolleriniDegistirIste,
    session: AsyncSession = Depends(get_db_session),
    _: Kullanici = Depends(gerektir_roller("YONETICI")),
) -> Kullanici:
    return await _kullanici_service(session).kullanici_rollerini_degistir(
        kullanici_id,
        istek.rol_kodlari,
    )
