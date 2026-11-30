from decimal import Decimal

from app.models import CartItem, Category, Order, OrderItem, Product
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
from tests.test_helpers import (
    create_test_cart,
    create_test_session_factory,
    create_test_table,
    get_test_station,
)


async def test_category_repository() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            category = Category(ad="Repository Category")
            repository = CategoryRepository(session)
            await repository.add(category)
            loaded_category = await repository.get_by_id(category.id)
            assert loaded_category is not None
            assert loaded_category.id == category.id
            assert loaded_category.ad == "Repository Category"
    finally:
        await engine.dispose()


async def test_product_repository_list_active_by_category() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            category = Category(ad="Product Repository Category")
            station = await get_test_station(session)
            session.add(category)
            await session.flush()
            active_product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Active Product",
                fiyat=Decimal("100.00"),
                aktif_mi=True,
            )
            inactive_product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Inactive Product",
                fiyat=Decimal("200.00"),
                aktif_mi=False,
            )
            session.add_all([active_product, inactive_product])
            await session.flush()

            products = await ProductRepository(session).list_active_by_category(
                category.id,
            )
            product_ids = {product.id for product in products}
            assert active_product.id in product_ids
            assert inactive_product.id not in product_ids
    finally:
        await engine.dispose()


async def test_table_repository_list_active() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            active_table = create_test_table("Active Table")
            inactive_table = create_test_table(
                "Inactive Table",
                is_active=False,
            )
            session.add_all([active_table, inactive_table])
            await session.flush()

            tables = await TableRepository(session).list_active()
            table_ids = {table.id for table in tables}
            assert active_table.id in table_ids
            assert inactive_table.id not in table_ids
    finally:
        await engine.dispose()


async def test_cart_repository_get_active_by_table() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Cart Repository Table")
            category = Category(ad="Cart Repository Category")
            station = await get_test_station(session)
            session.add_all([table, category])
            await session.flush()
            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Cart Product",
                fiyat=Decimal("75.00"),
            )
            session.add(product)
            await session.flush()
            cart = await create_test_cart(session, table, CartStatus.ACTIVE)
            cart_item = CartItem(
                sepet_id=cart.id,
                urun_id=product.id,
                adet=2,
                musteri_notu="No sugar",
            )
            session.add(cart_item)
            await session.flush()

            loaded_cart = await CartRepository(session).get_active_by_table(
                table.id,
            )
            assert loaded_cart is not None
            assert loaded_cart.id == cart.id
            assert loaded_cart.durum == CartStatus.ACTIVE
            assert len(loaded_cart.kalemler) == 1
            assert loaded_cart.kalemler[0].adet == 2
            assert loaded_cart.kalemler[0].musteri_notu == "No sugar"
    finally:
        await engine.dispose()


async def test_order_repository_get_with_items() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Order Repository Table")
            category = Category(ad="Order Repository Category")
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
                musteri_notu="Less ice",
                durum=OrderItemStatus.NEW,
                hazirlama_istasyonu_id=station.id,
            )
            session.add(order_item)
            await session.flush()

            loaded_order = await OrderRepository(session).get_with_items(
                order.id,
            )
            assert loaded_order is not None
            assert loaded_order.id == order.id
            assert loaded_order.kaynak == OrderSource.QR
            assert loaded_order.durum == OrderStatus.NEW
            assert len(loaded_order.kalemler) == 1
            loaded_item = loaded_order.kalemler[0]
            assert loaded_item.urun_adi == "Order Product"
            assert loaded_item.birim_fiyat == Decimal("125.50")
            assert loaded_item.adet == 2
            assert loaded_item.musteri_notu == "Less ice"
            assert loaded_item.durum == OrderItemStatus.NEW
    finally:
        await engine.dispose()


async def test_order_repository_list_by_table() -> None:
    engine, session_factory = create_test_session_factory()
    try:
        async with session_factory() as session:
            table = create_test_table("Order List Table")
            category = Category(ad="Order List Category")
            station = await get_test_station(session)
            session.add_all([table, category])
            await session.flush()
            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad="Order List Product",
                fiyat=Decimal("50.00"),
            )
            session.add(product)
            await session.flush()
            cart = await create_test_cart(session, table)
            masa_oturum_id = cart.musteri_oturumu.masa_oturum_id
            first_order = Order(
                masa_oturum_id=masa_oturum_id,
                kaynak=OrderSource.QR,
                durum=OrderStatus.NEW,
            )
            second_order = Order(
                masa_oturum_id=masa_oturum_id,
                kaynak=OrderSource.WAITER,
                durum=OrderStatus.NEW,
            )
            session.add_all([first_order, second_order])
            await session.flush()
            session.add_all(
                [
                    OrderItem(
                        siparis_id=first_order.id,
                        urun_id=product.id,
                        urun_adi=product.ad,
                        birim_fiyat=product.fiyat,
                        adet=1,
                        durum=OrderItemStatus.NEW,
                        hazirlama_istasyonu_id=station.id,
                    ),
                    OrderItem(
                        siparis_id=second_order.id,
                        urun_id=product.id,
                        urun_adi=product.ad,
                        birim_fiyat=product.fiyat,
                        adet=2,
                        durum=OrderItemStatus.NEW,
                        hazirlama_istasyonu_id=station.id,
                    ),
                ]
            )
            await session.flush()

            orders = await OrderRepository(session).list_by_table(table.id)
            order_ids = {loaded_order.id for loaded_order in orders}
            assert first_order.id in order_ids
            assert second_order.id in order_ids
            loaded_orders = {loaded_order.id: loaded_order for loaded_order in orders}
            assert len(loaded_orders[first_order.id].kalemler) == 1
            assert len(loaded_orders[second_order.id].kalemler) == 1
    finally:
        await engine.dispose()
