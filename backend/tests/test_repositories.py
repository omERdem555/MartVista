from decimal import Decimal

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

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
from app.repositories import (
    CartRepository,
    CategoryRepository,
    OrderRepository,
    ProductRepository,
    TableRepository,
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


async def test_category_repository() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            repository = CategoryRepository(session)

            category = Category(
                name="Repository Category",
            )

            await repository.add(category)

            loaded_category = await repository.get_by_id(
                category.id,
            )

            assert loaded_category is not None
            assert loaded_category.id == category.id
            assert loaded_category.name == "Repository Category"

    finally:
        await engine.dispose()


async def test_product_repository_list_active_by_category() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            category = Category(
                name="Product Repository Category",
            )

            preparation_station = PreparationStation(
                name="Product Repository Station",
            )

            session.add_all([
                category,
                preparation_station,
            ])

            await session.flush()

            active_product = Product(
                category_id=category.id,
                preparation_station_id=preparation_station.id,
                name="Active Product",
                price=Decimal("100.00"),
                is_active=True,
            )

            inactive_product = Product(
                category_id=category.id,
                preparation_station_id=preparation_station.id,
                name="Inactive Product",
                price=Decimal("200.00"),
                is_active=False,
            )

            session.add_all([
                active_product,
                inactive_product,
            ])

            await session.flush()

            repository = ProductRepository(session)

            products = await repository.list_active_by_category(
                category.id,
            )

            product_ids = {
                product.id
                for product in products
            }

            assert active_product.id in product_ids
            assert inactive_product.id not in product_ids

    finally:
        await engine.dispose()


async def test_table_repository_list_active() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            active_table = Table(
                name="Active Table",
                is_active=True,
            )

            inactive_table = Table(
                name="Inactive Table",
                is_active=False,
            )

            session.add_all([
                active_table,
                inactive_table,
            ])

            await session.flush()

            repository = TableRepository(session)

            tables = await repository.list_active()

            table_ids = {
                table.id
                for table in tables
            }

            assert active_table.id in table_ids
            assert inactive_table.id not in table_ids

    finally:
        await engine.dispose()


async def test_cart_repository_get_active_by_table() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Cart Repository Table",
            )

            category = Category(
                name="Cart Repository Category",
            )

            preparation_station = PreparationStation(
                name="Cart Repository Station",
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
                name="Cart Product",
                price=Decimal("75.00"),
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
                customer_note="No sugar",
            )

            session.add(cart_item)

            await session.flush()

            repository = CartRepository(session)

            loaded_cart = await repository.get_active_by_table(
                table.id,
            )

            assert loaded_cart is not None
            assert loaded_cart.id == cart.id
            assert loaded_cart.table_id == table.id
            assert loaded_cart.status == CartStatus.ACTIVE

            assert len(loaded_cart.items) == 1
            assert loaded_cart.items[0].id == cart_item.id
            assert loaded_cart.items[0].quantity == 2
            assert loaded_cart.items[0].customer_note == "No sugar"

    finally:
        await engine.dispose()


async def test_order_repository_get_with_items() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Order Repository Table",
            )

            category = Category(
                name="Order Repository Category",
            )

            preparation_station = PreparationStation(
                name="Order Repository Station",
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
                name="Order Product",
                price=Decimal("125.50"),
            )

            session.add(product)

            await session.flush()

            order = Order(
                table_id=table.id,
                source=OrderSource.QR,
                status=OrderStatus.NEW,
            )

            session.add(order)

            await session.flush()

            order_item = OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=2,
                customer_note="Less ice",
                status=OrderItemStatus.NEW,
                preparation_station_id=preparation_station.id,
            )

            session.add(order_item)

            await session.flush()

            repository = OrderRepository(session)

            loaded_order = await repository.get_with_items(
                order.id,
            )

            assert loaded_order is not None
            assert loaded_order.id == order.id
            assert loaded_order.table_id == table.id
            assert loaded_order.source == OrderSource.QR
            assert loaded_order.status == OrderStatus.NEW

            assert len(loaded_order.items) == 1

            loaded_item = loaded_order.items[0]

            assert loaded_item.id == order_item.id
            assert loaded_item.product_id == product.id
            assert loaded_item.product_name == "Order Product"
            assert loaded_item.unit_price == Decimal("125.50")
            assert loaded_item.quantity == 2
            assert loaded_item.customer_note == "Less ice"
            assert loaded_item.status == OrderItemStatus.NEW
            assert (
                loaded_item.preparation_station_id
                == preparation_station.id
            )

    finally:
        await engine.dispose()


async def test_order_repository_list_by_table() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Order List Table",
            )

            category = Category(
                name="Order List Category",
            )

            preparation_station = PreparationStation(
                name="Order List Station",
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
                name="Order List Product",
                price=Decimal("50.00"),
            )

            session.add(product)

            await session.flush()

            first_order = Order(
                table_id=table.id,
                source=OrderSource.QR,
                status=OrderStatus.NEW,
            )

            second_order = Order(
                table_id=table.id,
                source=OrderSource.WAITER,
                status=OrderStatus.NEW,
            )

            session.add_all([
                first_order,
                second_order,
            ])

            await session.flush()

            first_item = OrderItem(
                order_id=first_order.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=1,
                status=OrderItemStatus.NEW,
                preparation_station_id=preparation_station.id,
            )

            second_item = OrderItem(
                order_id=second_order.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=2,
                status=OrderItemStatus.NEW,
                preparation_station_id=preparation_station.id,
            )

            session.add_all([
                first_item,
                second_item,
            ])

            await session.flush()

            repository = OrderRepository(session)

            orders = await repository.list_by_table(
                table.id,
            )

            order_ids = {
                loaded_order.id
                for loaded_order in orders
            }

            assert first_order.id in order_ids
            assert second_order.id in order_ids

            loaded_orders = {
                loaded_order.id: loaded_order
                for loaded_order in orders
            }

            assert len(loaded_orders[first_order.id].items) == 1
            assert len(loaded_orders[second_order.id].items) == 1

    finally:
        await engine.dispose()