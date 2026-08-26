from uuid import UUID

from app.core.exceptions import AppException
from app.models import Cart, Order, OrderItem
from app.models.enums import (
    CartStatus,
    OrderItemStatus,
    OrderSource,
    OrderStatus,
)
from app.repositories.cart import CartRepository
from app.repositories.order import OrderRepository
from app.repositories.product import ProductRepository


class OrderService:
    """Service responsible for creating orders from carts."""

    def __init__(
        self,
        cart_repository: CartRepository,
        product_repository: ProductRepository,
        order_repository: OrderRepository,
    ) -> None:
        self.cart_repository = cart_repository
        self.product_repository = product_repository
        self.order_repository = order_repository

    async def create_order_from_cart(
        self,
        cart_id: UUID,
    ) -> Order:
        cart = await self.cart_repository.get_by_id(cart_id)

        if cart is None:
            raise AppException("Cart not found.")

        if cart.status != CartStatus.ACTIVE:
            raise AppException("Cart is not active.")

        if not cart.items:
            raise AppException("Cart is empty.")

        order = Order(
            table_id=cart.table_id,
            source=OrderSource.QR,
            status=OrderStatus.NEW,
        )

        await self.order_repository.add(order)

        for cart_item in cart.items:
            product = await self.product_repository.get_by_id(
                cart_item.product_id,
            )

            if product is None:
                raise AppException(
                    f"Product not found: {cart_item.product_id}",
                )

            if not product.is_active:
                raise AppException(
                    f"Product is inactive: {product.id}",
                )

            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=cart_item.quantity,
                customer_note=cart_item.customer_note,
                status=OrderItemStatus.NEW,
                preparation_station_id=(
                    product.preparation_station_id
                ),
            )

            await self.order_repository.add(order_item)

        cart.status = CartStatus.SUBMITTED

        await self.cart_repository.add(cart)

        return order