from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.core.exceptions import AppException
from app.api.musteri import musteri_baglamini_getir
from app.api.dependencies import get_order_service
from app.schemas import OrderResponse
from app.services.musteri import MusteriBaglami
from app.services import OrderService


router = APIRouter(
    prefix="/siparisler",
    tags=["Siparişler"],
)
old_router = APIRouter(
    prefix="/orders",
    tags=["Uyumluluk"],
)


@router.post(
    "/sepetten/{sepet_id}",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order_from_cart(
    sepet_id: UUID,
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    if baglam.sepet.id != sepet_id:
        raise AppException("Sepet bulunamadı.", 404)
    order = await service.sepetten_siparis_olustur(
        sepet_id,
    )

    return OrderResponse.model_validate(order)


@old_router.post(
    "/from-cart/{sepet_id}",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
async def create_order_from_cart_compat(
    sepet_id: UUID,
    baglam: MusteriBaglami = Depends(musteri_baglamini_getir),
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    if baglam.sepet.id != sepet_id:
        raise AppException("Sepet bulunamadı.", 404)
    order = await service.create_order_from_cart(sepet_id)
    return OrderResponse.model_validate(order)