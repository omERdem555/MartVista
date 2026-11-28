from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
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


async def test_database_connection() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            result = await session.execute(text("SELECT 1"))

            assert result.scalar_one() == 1
    finally:
        await engine.dispose()


async def test_category_product_relationship() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            category = Category(
                name="Test Category",
            )

            preparation_station = PreparationStation(
                name="Test Station",
            )

            session.add_all([
                category,
                preparation_station,
            ])

            await session.flush()

            product = Product(
                category_id=category.id,
                preparation_station_id=preparation_station.id,
                name="Test Product",
                description="Test description",
                price=Decimal("125.50"),
            )

            session.add(product)
            await session.flush()

            assert category.id is not None
            assert preparation_station.id is not None
            assert product.id is not None

            assert product.category_id == category.id
            assert product.preparation_station_id == preparation_station.id

            result = await session.execute(
                select(Category)
                .options(selectinload(Category.products))
                .where(Category.id == category.id)
            )

            loaded_category = result.scalar_one()

            assert len(loaded_category.products) == 1

            loaded_product = loaded_category.products[0]

            assert loaded_product.id == product.id
            assert loaded_product.category_id == loaded_category.id
            assert loaded_product.name == "Test Product"
            assert loaded_product.description == "Test description"
            assert loaded_product.price == Decimal("125.50")

            result = await session.execute(
                select(Product)
                .options(selectinload(Product.preparation_station))
                .where(Product.id == product.id)
            )

            loaded_product = result.scalar_one()

            assert loaded_product.preparation_station.id == (
                preparation_station.id
            )

            assert loaded_product.preparation_station.name == "Test Station"

    finally:
        await engine.dispose()


async def test_cart_and_cart_item_relationship() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Test Table",
            )

            category = Category(
                name="Test Category",
            )

            preparation_station = PreparationStation(
                name="Test Station",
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
                name="Test Product",
                description="Test description",
                price=Decimal("125.50"),
            )

            session.add(product)
            await session.flush()

            cart = Cart(
                table_id=table.id,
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
            await session.flush()

            assert cart.id is not None
            assert cart_item.id is not None

            assert cart.table_id == table.id
            assert cart_item.cart_id == cart.id
            assert cart_item.product_id == product.id
            assert cart_item.quantity == 2
            assert cart_item.customer_note == "No ice"

            assert cart.status == CartStatus.ACTIVE

            result = await session.execute(
                select(Cart)
                .options(
                    selectinload(Cart.items),
                )
                .where(Cart.id == cart.id)
            )

            loaded_cart = result.scalar_one()

            assert loaded_cart.table_id == table.id
            assert loaded_cart.status == CartStatus.ACTIVE
            assert len(loaded_cart.items) == 1

            loaded_item = loaded_cart.items[0]

            assert loaded_item.id == cart_item.id
            assert loaded_item.product_id == product.id
            assert loaded_item.quantity == 2
            assert loaded_item.customer_note == "No ice"

            result = await session.execute(
                select(CartItem)
                .options(selectinload(CartItem.product))
                .where(CartItem.id == cart_item.id)
            )

            loaded_item = result.scalar_one()

            assert loaded_item.product.id == product.id
            assert loaded_item.product.name == "Test Product"
            assert loaded_item.product.price == Decimal("125.50")

    finally:
        await engine.dispose()


async def test_order_and_order_item_relationship() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Test Table",
            )

            category = Category(
                name="Test Category",
            )

            preparation_station = PreparationStation(
                name="Test Station",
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
                name="Test Product",
                description="Test description",
                price=Decimal("125.50"),
            )

            session.add(product)
            await session.flush()

            order = Order(
                table_id=table.id,
                source=OrderSource.QR,
            )

            session.add(order)
            await session.flush()

            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=2,
                customer_note="No onions",
                preparation_station_id=preparation_station.id,
            )

            session.add(order_item)
            await session.flush()

            assert order.id is not None
            assert order_item.id is not None

            assert order.table_id == table.id
            assert order.source == OrderSource.QR
            assert order.status == OrderStatus.NEW

            assert order_item.order_id == order.id
            assert order_item.product_id == product.id
            assert order_item.product_name == "Test Product"
            assert order_item.unit_price == Decimal("125.50")
            assert order_item.quantity == 2
            assert order_item.customer_note == "No onions"
            assert order_item.preparation_station_id == (
                preparation_station.id
            )
            assert order_item.status == OrderItemStatus.NEW

            result = await session.execute(
                select(Order)
                .options(selectinload(Order.items))
                .where(Order.id == order.id)
            )

            loaded_order = result.scalar_one()

            assert loaded_order.table_id == table.id
            assert loaded_order.source == OrderSource.QR
            assert loaded_order.status == OrderStatus.NEW
            assert len(loaded_order.items) == 1

            loaded_item = loaded_order.items[0]

            assert loaded_item.id == order_item.id
            assert loaded_item.order_id == loaded_order.id
            assert loaded_item.product_id == product.id
            assert loaded_item.product_name == "Test Product"
            assert loaded_item.unit_price == Decimal("125.50")
            assert loaded_item.quantity == 2
            assert loaded_item.customer_note == "No onions"
            assert loaded_item.preparation_station_id == (
                preparation_station.id
            )
            assert loaded_item.status == OrderItemStatus.NEW

            result = await session.execute(
                select(OrderItem)
                .options(selectinload(OrderItem.product))
                .where(OrderItem.id == order_item.id)
            )

            loaded_item = result.scalar_one()

            assert loaded_item.product.id == product.id
            assert loaded_item.product.name == "Test Product"
            assert loaded_item.product.price == Decimal("125.50")

    finally:
        await engine.dispose()