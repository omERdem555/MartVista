from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.models import (
    Cart,
    CartItem,
    Category,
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

from app.services import (
    CartService,
    CategoryService,
    ProductService,
    TableService,
    OrderService,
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


async def test_category_service_get_by_id() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            category = Category(
                name="Service Category",
            )

            session.add(category)
            await session.flush()

            service = CategoryService(
                CategoryRepository(session),
            )

            loaded_category = await service.get_by_id(
                category.id,
            )

            assert loaded_category.id == category.id
            assert loaded_category.name == "Service Category"

    finally:
        await engine.dispose()


async def test_category_service_get_by_id_not_found() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            service = CategoryService(
                CategoryRepository(session),
            )

            try:
                await service.get_by_id(uuid4())
                assert False, "Expected ValueError"
            except ValueError as exc:
                assert str(exc) == "Category not found."

    finally:
        await engine.dispose()


async def test_product_service_list_active_by_category() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            category = Category(
                name="Product Service Category",
            )

            preparation_station = PreparationStation(
                name="Product Service Station",
            )

            session.add_all([
                category,
                preparation_station,
            ])

            await session.flush()

            active_product = Product(
                category_id=category.id,
                preparation_station_id=preparation_station.id,
                name="Active Service Product",
                price=Decimal("100.00"),
                is_active=True,
            )

            inactive_product = Product(
                category_id=category.id,
                preparation_station_id=preparation_station.id,
                name="Inactive Service Product",
                price=Decimal("200.00"),
                is_active=False,
            )

            session.add_all([
                active_product,
                inactive_product,
            ])

            await session.flush()

            service = ProductService(
                ProductRepository(session),
            )

            products = await service.list_active_by_category(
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


async def test_table_service_list_active() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            active_table = Table(
                name="Active Service Table",
                is_active=True,
            )

            inactive_table = Table(
                name="Inactive Service Table",
                is_active=False,
            )

            session.add_all([
                active_table,
                inactive_table,
            ])

            await session.flush()

            service = TableService(
                TableRepository(session),
            )

            tables = await service.list_active()

            table_ids = {
                table.id
                for table in tables
            }

            assert active_table.id in table_ids
            assert inactive_table.id not in table_ids

    finally:
        await engine.dispose()


async def test_cart_service_get_active_by_table() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Service Cart Table",
            )

            session.add(table)
            await session.flush()

            cart = Cart(
                table_id=table.id,
                status=CartStatus.ACTIVE,
            )

            session.add(cart)
            await session.flush()

            service = CartService(
                CartRepository(session),
            )

            loaded_cart = await service.get_active_by_table(
                table.id,
            )

            assert loaded_cart is not None
            assert loaded_cart.id == cart.id
            assert loaded_cart.table_id == table.id
            assert loaded_cart.status == CartStatus.ACTIVE

    finally:
        await engine.dispose()


async def test_cart_service_get_active_by_table_not_found() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            service = CartService(
                CartRepository(session),
            )

            loaded_cart = await service.get_active_by_table(
                uuid4(),
            )

            assert loaded_cart is None

    finally:
        await engine.dispose()


async def test_order_service_create_order_from_cart() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Order Service Table",
            )

            category = Category(
                name="Order Service Category",
            )

            preparation_station = PreparationStation(
                name="Order Service Station",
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
                name="Order Service Product",
                price=Decimal("125.50"),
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
                customer_note="No onions",
            )

            session.add(cart_item)

            await session.flush()

            service = OrderService(
                cart_repository=CartRepository(session),
                product_repository=ProductRepository(session),
                order_repository=OrderRepository(session),
            )

            order = await service.create_order_from_cart(
                cart.id,
            )

            await session.refresh(cart)

            assert order.id is not None
            assert order.table_id == table.id
            assert order.source == OrderSource.QR
            assert order.status == OrderStatus.NEW

            assert cart.status == CartStatus.SUBMITTED

            result = await session.execute(
                select(OrderItem).where(
                    OrderItem.order_id == order.id,
                )
            )

            order_item = result.scalar_one()

            assert order_item.product_id == product.id
            assert order_item.product_name == "Order Service Product"
            assert order_item.unit_price == Decimal("125.50")
            assert order_item.quantity == 2
            assert order_item.customer_note == "No onions"
            assert order_item.status == OrderItemStatus.NEW
            assert (
                order_item.preparation_station_id
                == preparation_station.id
            )

    finally:
        await engine.dispose()


async def test_order_service_rejects_empty_cart() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Empty Cart Table",
            )

            session.add(table)

            await session.flush()

            cart = Cart(
                table_id=table.id,
                status=CartStatus.ACTIVE,
            )

            session.add(cart)

            await session.flush()

            service = OrderService(
                cart_repository=CartRepository(session),
                product_repository=ProductRepository(session),
                order_repository=OrderRepository(session),
            )

            with pytest.raises(AppException, match="Cart is empty."):
                await service.create_order_from_cart(
                    cart.id,
                )

    finally:
        await engine.dispose()


async def test_order_service_rejects_submitted_cart() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Submitted Cart Table",
            )

            session.add(table)

            await session.flush()

            cart = Cart(
                table_id=table.id,
                status=CartStatus.SUBMITTED,
            )

            session.add(cart)

            await session.flush()

            service = OrderService(
                cart_repository=CartRepository(session),
                product_repository=ProductRepository(session),
                order_repository=OrderRepository(session),
            )

            with pytest.raises(
                AppException,
                match="Cart is not active.",
            ):
                await service.create_order_from_cart(
                    cart.id,
                )

    finally:
        await engine.dispose()


async def test_order_service_rejects_inactive_product() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            table = Table(
                name="Inactive Product Table",
            )

            category = Category(
                name="Inactive Product Category",
            )

            preparation_station = PreparationStation(
                name="Inactive Product Station",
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
                name="Inactive Product",
                price=Decimal("50.00"),
                is_active=False,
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
                quantity=1,
            )

            session.add(cart_item)

            await session.flush()

            service = OrderService(
                cart_repository=CartRepository(session),
                product_repository=ProductRepository(session),
                order_repository=OrderRepository(session),
            )

            with pytest.raises(
                AppException,
                match="Product is inactive",
            ):
                await service.create_order_from_cart(
                    cart.id,
                )

    finally:
        await engine.dispose()