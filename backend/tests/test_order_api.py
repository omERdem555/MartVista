from decimal import Decimal
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.main import app
from app.models import (
    Cart,
    CartItem,
    Category,
    Order,
    OrderItem,
    PreparationStation,
    Product,
    Table,
)
from app.models.enumlar import (
    CartStatus,
    OrderItemStatus,
    OrderSource,
    OrderStatus,
)


def create_test_session_factory() -> tuple:
    settings = get_settings()

    engine = create_async_engine(
        settings.database_url,
        pool_pre_ping=True,
    )

    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    return engine, session_factory


async def test_create_order_from_cart_api() -> None:
    engine, session_factory = create_test_session_factory()

    suffix = uuid4().hex

    try:
        async with session_factory() as session:
            table = Table(
                name=f"API Order Table {suffix}",
            )

            category = Category(
                name=f"API Order Category {suffix}",
            )

            preparation_station = PreparationStation(
                name=f"API Order Station {suffix}",
            )

            session.add_all([
                table,
                category,
                preparation_station,
            ])

            await session.flush()

            product = Product(
                category_id=category.id,
                preparation_station_id=preparation_station.id,
                name=f"API Order Product {suffix}",
                description="API test product",
                price=Decimal("150.00"),
                is_active=True,
            )

            session.add(product)

            await session.flush()

            cart = Cart(
                table_id=table.id,
                status=CartStatus.ACTIVE,
            )

            session.add(cart)

            await session.flush()

            cart_item = CartItem(
                cart_id=cart.id,
                product_id=product.id,
                quantity=2,
                customer_note="No ice",
            )

            session.add(cart_item)

            await session.commit()

            cart_id = cart.id
            table_id = table.id
            product_id = product.id
            preparation_station_id = preparation_station.id

        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as client:
            response = await client.post(
                f"/api/orders/from-cart/{cart_id}",
            )

        assert response.status_code == 201

        response_data = response.json()

        assert response_data["table_id"] == str(table_id)
        assert response_data["source"] == OrderSource.QR.value
        assert response_data["status"] == OrderStatus.NEW.value
        assert "id" in response_data

        order_id = response_data["id"]

        async with session_factory() as session:
            result = await session.execute(
                select(Order).where(
                    Order.id == order_id,
                )
            )

            order = result.scalar_one()

            assert order.table_id == table_id
            assert order.source == OrderSource.QR
            assert order.status == OrderStatus.NEW

            result = await session.execute(
                select(OrderItem).where(
                    OrderItem.order_id == order.id,
                )
            )

            order_item = result.scalar_one()

            assert order_item.product_id == product_id
            assert order_item.product_name == f"API Order Product {suffix}"
            assert order_item.unit_price == Decimal("150.00")
            assert order_item.quantity == 2
            assert order_item.customer_note == "No ice"
            assert order_item.status == OrderItemStatus.NEW
            assert (
                order_item.preparation_station_id
                == preparation_station_id
            )

            result = await session.execute(
                select(Cart).where(
                    Cart.id == cart_id,
                )
            )

            loaded_cart = result.scalar_one()

            assert loaded_cart.status == CartStatus.SUBMITTED

    finally:
        await engine.dispose()


async def test_create_order_from_nonexistent_cart_api() -> None:
    cart_id = uuid4()

    transport = ASGITransport(app=app)

    async with AsyncClient(
        transport=transport,
        base_url="http://test",
    ) as client:
        response = await client.post(
            f"/api/orders/from-cart/{cart_id}",
        )

    assert response.status_code == 400
    assert response.json() == {
        "detail": "Cart not found.",
    }