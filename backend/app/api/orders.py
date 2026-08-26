from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.dependencies import get_order_service
from app.schemas import OrderResponse
from app.services import OrderService


router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@router.post(
    "/from-cart/{cart_id}",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order_from_cart(
    cart_id: UUID,
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = await service.create_order_from_cart(
        cart_id,
    )

    return OrderResponse.model_validate(order)