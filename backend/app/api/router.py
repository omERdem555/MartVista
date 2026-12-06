from fastapi import APIRouter

from app.api.kimlik import kullanicilar_router, router as kimlik_router
from app.api.musteri import router as musteri_router
from app.api.garson import router as garson_router
from app.api.istasyon import router as istasyon_router
from app.api.operasyon import kasa_router, operasyon_router
from app.api.siparisler import old_router, router as order_router
from app.api.yonetim import router as yonetim_router
from app.api.realtime import router as realtime_router
from app.api.bildirim import router as bildirim_router


api_router = APIRouter(prefix="/api")


api_router.include_router(order_router)
api_router.include_router(old_router)
api_router.include_router(kimlik_router)
api_router.include_router(kullanicilar_router)
api_router.include_router(yonetim_router)
api_router.include_router(musteri_router)
api_router.include_router(garson_router)
api_router.include_router(istasyon_router)
api_router.include_router(operasyon_router)
api_router.include_router(kasa_router)
api_router.include_router(realtime_router)
api_router.include_router(bildirim_router)
