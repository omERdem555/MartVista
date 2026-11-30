from decimal import Decimal

from sqlalchemy import inspect, select, text
from sqlalchemy.orm import selectinload

from app.models import (
    Base,
    Cart,
    CartItem,
    Category,
    Order,
    OrderItem,
    Product,
)
from app.models.enumlar import (
    CartStatus,
    OrderItemStatus,
    OrderSource,
    OrderStatus,
)
from tests.test_helpers import (
    create_test_cart,
    create_test_session_factory,
    create_test_table,
    get_test_station,
)


async def test_database_connection() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            result = await session.execute(text("SELECT 1"))
            assert result.scalar_one() == 1
    finally:
        await engine.dispose()


async def test_orm_schema_matches_database_tables_and_columns() -> None:
    engine, _ = create_test_session_factory()
    try:
        async with engine.connect() as connection:
            def read_schema(sync_connection):
                inspector = inspect(sync_connection)
                return {
                    table_name: {
                        column["name"]
                        for column in inspector.get_columns(table_name)
                    }
                    for table_name in inspector.get_table_names()
                    if table_name != "alembic_version"
                }

            database_schema = await connection.run_sync(read_schema)

        model_schema = {
            table_name: set(table.columns.keys())
            for table_name, table in Base.metadata.tables.items()
        }
        assert database_schema == model_schema
    finally:
        await engine.dispose()


async def test_category_product_relationship() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            category = Category(ad="Test Category")
            station = await get_test_station(session)
            session.add(category)
            await session.flush()

            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Test Product",
                aciklama="Test description",
                fiyat=Decimal("125.50"),
            )
            session.add(product)
            await session.flush()

            result = await session.execute(
                select(Category)
                .options(selectinload(Category.products))
                .where(Category.id == category.id)
            )
            loaded_category = result.scalar_one()
            assert len(loaded_category.products) == 1
            loaded_product = loaded_category.products[0]
            assert loaded_product.id == product.id
            assert loaded_product.ad == "Test Product"
            assert loaded_product.aciklama == "Test description"
            assert loaded_product.fiyat == Decimal("125.50")

            result = await session.execute(
                select(Product)
                .options(selectinload(Product.preparation_station))
                .where(Product.id == product.id)
            )
            loaded_product = result.scalar_one()
            assert loaded_product.preparation_station.id == station.id
            assert loaded_product.preparation_station.ad == station.ad
    finally:
        await engine.dispose()


async def test_cart_and_cart_item_relationship() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Test Table")
            category = Category(ad="Test Category")
            station = await get_test_station(session)
            session.add_all([table, category])
            await session.flush()

            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Test Product",
                fiyat=Decimal("125.50"),
            )
            session.add(product)
            await session.flush()

            cart = await create_test_cart(session, table)
            cart_item = CartItem(
                sepet_id=cart.id,
                urun_id=product.id,
                adet=2,
                musteri_notu="No ice",
            )
            session.add(cart_item)
            await session.flush()

            assert cart.durum == CartStatus.ACTIVE
            assert cart_item.sepet_id == cart.id
            assert cart_item.urun_id == product.id
            assert cart_item.adet == 2
            assert cart_item.musteri_notu == "No ice"

            result = await session.execute(
                select(Cart)
                .options(selectinload(Cart.kalemler))
                .where(Cart.id == cart.id)
            )
            loaded_cart = result.scalar_one()
            assert loaded_cart.durum == CartStatus.ACTIVE
            assert len(loaded_cart.kalemler) == 1
            loaded_item = loaded_cart.kalemler[0]
            assert loaded_item.id == cart_item.id
            assert loaded_item.adet == 2
            assert loaded_item.musteri_notu == "No ice"

            result = await session.execute(
                select(type(cart_item))
                .options(selectinload(type(cart_item).urun))
                .where(type(cart_item).id == cart_item.id)
            )
            loaded_item = result.scalar_one()
            assert loaded_item.urun.id == product.id
            assert loaded_item.urun.ad == "Test Product"
            assert loaded_item.urun.fiyat == Decimal("125.50")
    finally:
        await engine.dispose()


async def test_order_and_order_item_relationship() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Test Order Table")
            category = Category(ad="Order Category")
            station = await get_test_station(session)
            session.add_all([table, category])
            await session.flush()

            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Order Product",
                fiyat=Decimal("125.50"),
            )
            session.add(product)
            await session.flush()

            cart = await create_test_cart(session, table)
            order = Order(
                masa_oturum_id=cart.musteri_oturumu.masa_oturum_id,
                kaynak=OrderSource.QR,
                durum=OrderStatus.NEW,
            )
            session.add(order)
            await session.flush()

            order_item = OrderItem(
                siparis_id=order.id,
                urun_id=product.id,
                urun_adi=product.ad,
                birim_fiyat=product.fiyat,
                adet=2,
                musteri_notu="No onions",
                hazirlama_istasyonu_id=station.id,
                durum=OrderItemStatus.NEW,
            )
            session.add(order_item)
            await session.flush()

            assert order.kaynak == OrderSource.QR
            assert order.durum == OrderStatus.NEW
            assert order_item.urun_adi == "Order Product"
            assert order_item.birim_fiyat == Decimal("125.50")
            assert order_item.adet == 2

            result = await session.execute(
                select(Order)
                .options(selectinload(Order.kalemler))
                .where(Order.id == order.id)
            )
            loaded_order = result.scalar_one()
            assert loaded_order.kaynak == OrderSource.QR
            assert loaded_order.durum == OrderStatus.NEW
            assert len(loaded_order.kalemler) == 1
            assert loaded_order.kalemler[0].id == order_item.id
    finally:
        await engine.dispose()
