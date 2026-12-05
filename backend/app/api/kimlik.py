from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import mevcut_kullaniciyi_getir, gerektir_roller
from app.db.session import get_db_session
from app.models import Kullanici
from app.repositories.kullanici import KullaniciRepository
from app.schemas.kimlik import (
    ErisimTokeniCevap,
    GirisIste,
    KayitBasvuruCevap,
    KayitIste,
    KullaniciParolasiniDegistirIste,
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


@router.post(
    "/kayit",
    response_model=KayitBasvuruCevap,
    status_code=status.HTTP_202_ACCEPTED,
)
async def kayit_basvurusu_olustur(
    istek: KayitIste,
    session: AsyncSession = Depends(get_db_session),
) -> KayitBasvuruCevap:
    await _kullanici_service(session).kayit_basvurusu_olustur(
        kullanici_adi=istek.kullanici_adi,
        ad_soyad=istek.ad_soyad,
        parola=istek.parola,
        rol_kodlari=istek.rol_kodlari,
    )
    return KayitBasvuruCevap(
        mesaj=(
            "Başvurunuz alındı. Seçtiğiniz roller yönetici tarafından "
            "onaylandıktan sonra giriş yapabilirsiniz."
        )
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


@kullanicilar_router.get(
    "/onay-bekleyenler",
    response_model=list[KullaniciCevap],
    dependencies=[Depends(gerektir_roller("YONETICI"))],
)
async def onay_bekleyen_kullanicilari_listele(
    session: AsyncSession = Depends(get_db_session),
) -> list[Kullanici]:
    return await _kullanici_service(
        session,
    ).onay_bekleyen_kullanicilari_listele()


@kullanicilar_router.post(
    "/{kullanici_id}/onayla",
    response_model=KullaniciCevap,
)
async def kullanici_kayit_basvurusunu_onayla(
    kullanici_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: Kullanici = Depends(gerektir_roller("YONETICI")),
) -> Kullanici:
    return await _kullanici_service(
        session,
    ).kullanici_kayit_basvurusunu_onayla(kullanici_id)


@kullanicilar_router.post(
    "/{kullanici_id}/reddet",
    response_model=KullaniciCevap,
)
async def kullanici_kayit_basvurusunu_reddet(
    kullanici_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    _: Kullanici = Depends(gerektir_roller("YONETICI")),
) -> Kullanici:
    return await _kullanici_service(
        session,
    ).kullanici_kayit_basvurusunu_reddet(kullanici_id)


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


@kullanicilar_router.patch(
    "/{kullanici_id}/parola",
    response_model=KullaniciCevap,
)
async def kullanici_parolasini_degistir(
    kullanici_id: UUID,
    istek: KullaniciParolasiniDegistirIste,
    session: AsyncSession = Depends(get_db_session),
    _: Kullanici = Depends(gerektir_roller("YONETICI")),
) -> Kullanici:
    return await _kullanici_service(session).kullanici_parolasini_degistir(
        kullanici_id,
        istek.parola,
    )


@kullanicilar_router.delete(
    "/{kullanici_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def kullaniciyi_sil(
    kullanici_id: UUID,
    session: AsyncSession = Depends(get_db_session),
    yonetici: Kullanici = Depends(gerektir_roller("YONETICI")),
) -> Response:
    await _kullanici_service(session).kullaniciyi_sil(
        kullanici_id,
        yonetici.id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
