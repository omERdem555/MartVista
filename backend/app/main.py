import logging

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import configure_logging
from app.core.rate_limit import (
    KIMLIK_RATE_LIMITLERI,
    QR_OTURUM_RATE_LIMITI,
    InMemoryRateLimiter,
)
from app.core.urun_gorselleri import urun_gorsel_dizini
from app.db.session import AsyncSessionLocal, get_db_session
from app.models import SistemEtkinligi


settings = get_settings()

configure_logging()

logger = logging.getLogger(__name__)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)

rate_limiter = InMemoryRateLimiter()


app.include_router(api_router)
app.mount(
    "/api/medya/urunler",
    StaticFiles(directory=urun_gorsel_dizini(), check_dir=False),
    name="urun-gorselleri",
)


@app.middleware("http")
async def kimlik_isteklerini_sinirla(
    request: Request,
    call_next,
) -> Response:
    if request.method != "POST":
        return await call_next(request)

    rule = KIMLIK_RATE_LIMITLERI.get(request.url.path)
    if (
        rule is None
        and request.url.path.startswith("/api/musteri/qr/")
        and request.url.path.endswith("/oturum")
    ):
        rule = QR_OTURUM_RATE_LIMITI
    if rule is None:
        return await call_next(request)

    istemci_adresi = (
        request.client.host if request.client is not None else "bilinmiyor"
    )
    anahtar = (request.url.path, istemci_adresi)
    reservation, retry_after = await rate_limiter.reserve(anahtar, rule)
    if reservation is None:
        return JSONResponse(
            status_code=429,
            content={"detail": rule.message},
            headers={"Retry-After": str(retry_after)},
        )

    response = await call_next(request)
    if (
        request.url.path == "/api/kimlik/giris"
        and response.status_code < 400
    ):
        await rate_limiter.release(anahtar, reservation)
    return response


@app.middleware("http")
async def sistem_etkinliklerini_kaydet(
    request: Request,
    call_next,
) -> Response:
    response = await call_next(request)
    yol = request.url.path
    if (
        not yol.startswith("/api/")
        or yol.startswith("/api/medya/")
        or yol == "/api/yonetim/etkinlikler"
        or get_db_session in app.dependency_overrides
        or (request.method == "GET" and response.status_code < 400)
    ):
        return response

    kullanici = getattr(request.state, "kullanici", None)
    rol_kodu = getattr(request.state, "aktif_rol", None)
    istasyon = rol_kodu or (
        "MUSTERI" if yol.startswith("/api/musteri/") else "SISTEM"
    )
    kayit = SistemEtkinligi(
        kullanici_id=getattr(kullanici, "id", None),
        kullanici_adi=getattr(kullanici, "kullanici_adi", None),
        ad_soyad=getattr(kullanici, "ad_soyad", None),
        rol_kodu=rol_kodu,
        istasyon=istasyon,
        yontem=request.method,
        yol=yol[:500],
        sonuc_kodu=response.status_code,
        sonuc="BASARILI" if response.status_code < 400 else "BASARISIZ",
    )
    try:
        async with AsyncSessionLocal() as session:
            session.add(kayit)
            await session.commit()
    except Exception:
        logger.exception("Sistem etkinliği kaydedilemedi: %s %s", request.method, yol)
        raise
    return response


@app.exception_handler(AppException)
async def app_exception_handler(
    request: Request,
    exc: AppException,
) -> JSONResponse:
    logger.warning(
        "Application error: %s %s - %s",
        request.method,
        request.url.path,
        exc.message,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,
        },
    )


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {
        "status": "ok",
    }


@app.get("/health/database")
async def database_health_check() -> dict[str, str]:
    async with AsyncSessionLocal() as session:
        await session.execute(text("SELECT 1"))

    return {
        "status": "ok",
    }