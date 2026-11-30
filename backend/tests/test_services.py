from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.exceptions import AppException
from app.models import CartItem, Category, OrderItem, Product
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
from app.services import (
    CartService,
    CategoryService,
    OrderService,
    ProductService,
    TableService,
)
from tests.test_helpers import (
    create_test_cart,
    create_test_session_factory,
    create_test_table,
    get_test_station,
)


async def test_category_service_get_by_id() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            category = Category(ad="Service Category")
            session.add(category)
            await session.flush()
            loaded_category = await CategoryService(
                CategoryRepository(session)
            ).get_by_id(category.id)
            assert loaded_category.id == category.id
            assert loaded_category.ad == "Service Category"
    finally:
        await engine.dispose()


async def test_category_service_get_by_id_not_found() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            service = CategoryService(CategoryRepository(session))
            with pytest.raises(ValueError, match="Category not found."):
                await service.get_by_id(uuid4())
    finally:
        await engine.dispose()


async def test_product_service_list_active_by_category() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            category = Category(ad="Product Service Category")
            station = await get_test_station(session)
            session.add(category)
            await session.flush()
            active_product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Active Service Product",
                fiyat=Decimal("100.00"),
                aktif_mi=True,
            )
            inactive_product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Inactive Service Product",
                fiyat=Decimal("200.00"),
                aktif_mi=False,
            )
            session.add_all([active_product, inactive_product])
            await session.flush()
            products = await ProductService(
                ProductRepository(session)
            ).list_active_by_category(category.id)
            product_ids = {product.id for product in products}
            assert active_product.id in product_ids
            assert inactive_product.id not in product_ids
    finally:
        await engine.dispose()


async def test_table_service_list_active() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            active_table = create_test_table("Active Service Table")
            inactive_table = create_test_table(
                "Inactive Service Table",
                is_active=False,
            )
            session.add_all([active_table, inactive_table])
            await session.flush()
            tables = await TableService(
                TableRepository(session)
            ).list_active()
            table_ids = {table.id for table in tables}
            assert active_table.id in table_ids
            assert inactive_table.id not in table_ids
    finally:
        await engine.dispose()


async def test_cart_service_get_active_by_table() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Service Cart Table")
            session.add(table)
            await session.flush()
            cart = await create_test_cart(session, table, CartStatus.ACTIVE)
            loaded_cart = await CartService(
                CartRepository(session)
            ).get_active_by_table(table.id)
            assert loaded_cart is not None
            assert loaded_cart.id == cart.id
            assert loaded_cart.durum == CartStatus.ACTIVE
    finally:
        await engine.dispose()


async def test_cart_service_get_active_by_table_not_found() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            loaded_cart = await CartService(
                CartRepository(session)
            ).get_active_by_table(uuid4())
            assert loaded_cart is None
    finally:
        await engine.dispose()


async def test_order_service_create_order_from_cart() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Order Service Table")
            category = Category(ad="Order Service Category")
            station = await get_test_station(session)
            session.add_all([table, category])
            await session.flush()
            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Order Service Product",
                fiyat=Decimal("125.50"),
                aktif_mi=True,
            )
            session.add(product)
            await session.flush()
            cart = await create_test_cart(session, table)
            cart_item = CartItem(
                sepet_id=cart.id,
                urun_id=product.id,
                adet=2,
                musteri_notu="No onions",
            )
            session.add(cart_item)
            await session.flush()

            order = await OrderService(
                cart_repository=CartRepository(session),
                product_repository=ProductRepository(session),
                order_repository=OrderRepository(session),
            ).create_order_from_cart(cart.id)
            await session.refresh(cart)
            assert order.id is not None
            assert order.masa_oturum_id == cart.musteri_oturumu.masa_oturum_id
            assert order.kaynak == OrderSource.QR
            assert order.durum == OrderStatus.NEW
            assert cart.durum == CartStatus.SUBMITTED
            result = await session.execute(
                select(OrderItem).where(OrderItem.siparis_id == order.id)
            )
            order_item = result.scalar_one()
            assert order_item.urun_id == product.id
            assert order_item.urun_adi == "Order Service Product"
            assert order_item.birim_fiyat == Decimal("125.50")
            assert order_item.adet == 2
            assert order_item.musteri_notu == "No onions"
            assert order_item.durum == OrderItemStatus.NEW
            assert order_item.hazirlama_istasyonu_id == station.id
    finally:
        await engine.dispose()


async def test_order_service_rejects_empty_cart() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Empty Cart Table")
            session.add(table)
            await session.flush()
            cart = await create_test_cart(session, table)
            service = OrderService(
                cart_repository=CartRepository(session),
                product_repository=ProductRepository(session),
                order_repository=OrderRepository(session),
            )
            with pytest.raises(AppException, match="Sepet boş."):
                await service.create_order_from_cart(cart.id)
    finally:
        await engine.dispose()


async def test_order_service_rejects_submitted_cart() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Submitted Cart Table")
            session.add(table)
            await session.flush()
            cart = await create_test_cart(session, table, CartStatus.SUBMITTED)
            service = OrderService(
                cart_repository=CartRepository(session),
                product_repository=ProductRepository(session),
                order_repository=OrderRepository(session),
            )
            with pytest.raises(AppException, match="Sepet aktif değil."):
                await service.create_order_from_cart(cart.id)
    finally:
        await engine.dispose()


async def test_order_service_rejects_inactive_product() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Inactive Product Table")
            category = Category(ad="Inactive Product Category")
            station = await get_test_station(session)
            session.add_all([table, category])
            await session.flush()
            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Inactive Product",
                fiyat=Decimal("50.00"),
                aktif_mi=False,
            )
            session.add(product)
            await session.flush()
            cart = await create_test_cart(session, table)
            session.add(
                CartItem(
                    sepet_id=cart.id,
                    urun_id=product.id,
                    adet=1,
                )
            )
            await session.flush()
            service = OrderService(
                cart_repository=CartRepository(session),
                product_repository=ProductRepository(session),
                order_repository=OrderRepository(session),
            )
            with pytest.raises(AppException, match="Ürün aktif değil"):
                await service.create_order_from_cart(cart.id)
    finally:
        await engine.dispose()
