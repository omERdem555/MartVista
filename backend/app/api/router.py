from fastapi import APIRouter

from app.api.siparisler import old_router, router as order_router


api_router = APIRouter(prefix="/api")


api_router.include_router(order_router)
api_router.include_router(old_router)