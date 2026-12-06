from collections.abc import AsyncGenerator

import json
from json import JSONDecodeError
from typing import Optional

import jwt
from fastapi import (
    Depends,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketException,
    status,
)
from starlette.websockets import WebSocketDisconnect
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.core.guvenlik import erisim_tokeni_olustur, erisim_tokenini_coz
from app.db.session import get_db_session
from app.models import Kullanici
from app.repositories import (
    CartRepository,
    CategoryRepository,
    OrderRepository,
    ProductRepository,
    TableRepository,
)
from app.repositories.kullanici import KullaniciRepository
from app.repositories.musteri import MusteriRepository
from app.repositories.yonetim import YonetimRepository
from app.services import (
    CartService,
    CategoryService,
    OrderService,
    ProductService,
    TableService,
)
from app.services.kimlik import KimlikService
from app.services.musteri import MusteriService
from app.services.garson import GarsonService
from app.services.operasyon import OperasyonService
from app.services.yonetim import YonetimService


_bearer_bilgisi = HTTPBearer(auto_error=False)


async def mevcut_kullaniciyi_getir(
    request: Request,
    response: Response,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(
        _bearer_bilgisi,
    ),
    session: AsyncSession = Depends(get_db_session),
) -> Kullanici:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kimlik doğrulaması gerekli.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        kullanici_id = erisim_tokenini_coz(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Erişim belirteci geçersiz veya süresi dolmuş.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    try:
        kullanici = await KimlikService(
            KullaniciRepository(session),
        ).etkin_kullaniciyi_getir(kullanici_id)
        request.state.kullanici = kullanici
        secili_rol = request.headers.get("X-Aktif-Rol")
        etkin_rol_kodlari = {
            rol.kod for rol in kullanici.roller if rol.aktif_mi
        }
        request.state.aktif_rol = (
            secili_rol if secili_rol in etkin_rol_kodlari else None
        )
        if request.headers.get("X-Session-Activity", "true").lower() not in {
            "false",
            "0",
        }:
            yenilenen_token, _ = erisim_tokeni_olustur(kullanici.id)
            response.headers["X-Session-Token"] = yenilenen_token
        return kullanici
    except AppException as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=error.message,
            headers={"WWW-Authenticate": "Bearer"},
        ) from error


def gerektir_roller(*izinli_roller: str):
    async def rol_kontrolu(
        request: Request,
        kullanici: Kullanici = Depends(mevcut_kullaniciyi_getir),
    ) -> Kullanici:
        kullanici_rolleri = {
            rol.kod for rol in kullanici.roller if rol.aktif_mi
        }
        secili_rol = request.headers.get("X-Aktif-Rol")
        if secili_rol is not None:
            if secili_rol not in kullanici_rolleri:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Seçilen rol hesabınıza atanmış değil.",
                )
            if secili_rol not in izinli_roller:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Bu işlem seçili rolünüz için yetkili değil.",
                )
            request.state.aktif_rol = secili_rol
            return kullanici
        if not kullanici_rolleri.intersection(izinli_roller):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Bu işlem için yetkiniz yok.",
            )
        return kullanici

    return rol_kontrolu


async def websocket_kullanicisini_dogrula(
    websocket: WebSocket,
    session: AsyncSession,
) -> Kullanici:
    await websocket.accept()
    try:
        ilk_mesaj = await websocket.receive_text()
        kimlik_bilgisi = json.loads(ilk_mesaj)
    except (JSONDecodeError, WebSocketDisconnect):
        await websocket.close(code=4401)
        raise WebSocketException(code=4401) from None

    if (
        not isinstance(kimlik_bilgisi, dict)
        or not isinstance(kimlik_bilgisi.get("erisim_tokeni"), str)
    ):
        await websocket.close(code=4401)
        raise WebSocketException(code=4401)

    try:
        kullanici_id = erisim_tokenini_coz(kimlik_bilgisi["erisim_tokeni"])
    except (jwt.InvalidTokenError, ValueError):
        await websocket.close(code=4401)
        raise WebSocketException(code=4401) from None

    kullanici = await KullaniciRepository(session).kimlikle_getir(kullanici_id)
    if kullanici is None:
        await websocket.close(code=4401)
        raise WebSocketException(code=4401)
    return kullanici


async def websocket_rollerini_gerektir(
    websocket: WebSocket,
    kullanici: Kullanici,
    *izinli_roller: str,
) -> None:
    kullanici_rolleri = {
        rol.kod for rol in kullanici.roller if rol.aktif_mi
    }
    if not kullanici_rolleri.intersection(izinli_roller):
        await websocket.close(code=4403)
        raise WebSocketException(code=4403)


async def get_category_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[CategoryService, None]:
    repository = CategoryRepository(session)

    yield CategoryService(
        repository=repository,
    )


async def get_product_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[ProductService, None]:
    repository = ProductRepository(session)

    yield ProductService(
        repository=repository,
    )


async def get_table_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[TableService, None]:
    repository = TableRepository(session)

    yield TableService(
        repository=repository,
    )


async def get_cart_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[CartService, None]:
    repository = CartRepository(session)

    yield CartService(
        repository=repository,
    )


async def get_order_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[OrderService, None]:
    cart_repository = CartRepository(session)
    product_repository = ProductRepository(session)
    order_repository = OrderRepository(session)

    yield OrderService(
        cart_repository=cart_repository,
        product_repository=product_repository,
        order_repository=order_repository,
    )


async def get_yonetim_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[YonetimService, None]:
    yield YonetimService(YonetimRepository(session))


async def get_musteri_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[MusteriService, None]:
    yield MusteriService(MusteriRepository(session))


async def get_operasyon_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[OperasyonService, None]:
    yield OperasyonService(session)


async def get_garson_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[GarsonService, None]:
    yield GarsonService(session)
