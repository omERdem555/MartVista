import hashlib
from decimal import Decimal
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.db.session import get_db_session
from app.main import app
from app.models import CartItem, Category, Order, OrderItem, Product
from app.models.enumlar import (
    CartStatus,
    OrderItemStatus,
    OrderSource,
    OrderStatus,
)
from tests.test_helpers import create_test_cart, create_test_table, get_test_station


async def test_create_order_from_cart_api() -> None:
    engine = create_async_engine(
        get_settings().database_url,
        pool_pre_ping=True,
    )
    connection = await engine.connect()
    transaction = await connection.begin()
    session_factory = async_sessionmaker(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    try:
        async with session_factory() as session:
            async def override_get_db_session():
                yield session

            app.dependency_overrides[get_db_session] = override_get_db_session
            table = create_test_table(f"API Order Table {uuid4().hex}")
            category = Category(ad=f"API Order Category {uuid4().hex}")
            station = await get_test_station(session)
            session.add_all([table, category])
            await session.flush()
            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad=f"API Order Product {uuid4().hex}",
                aciklama="API test product",
                fiyat=Decimal("150.00"),
                aktif_mi=True,
            )
            session.add(product)
            await session.flush()
            cart = await create_test_cart(session, table)
            musteri_anahtari = "test-order-customer-session"
            cart.musteri_oturumu.oturum_anahtari_hash = hashlib.sha256(
                musteri_anahtari.encode("utf-8")
            ).hexdigest()
            session.add(
                CartItem(
                    sepet_id=cart.id,
                    urun_id=product.id,
                    adet=2,
                    musteri_notu="No ice",
                )
            )
            await session.flush()

            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport,
                base_url="http://test",
            ) as client:
                response = await client.post(
                    f"/api/siparisler/sepetten/{cart.id}",
                    headers={"X-Musteri-Oturum": musteri_anahtari},
                )

            assert response.status_code == 201
            response_data = response.json()
            assert response_data["masa_oturum_id"] == str(
                cart.musteri_oturumu.masa_oturum_id
            )
            assert response_data["kaynak"] == OrderSource.QR.value
            assert response_data["durum"] == OrderStatus.NEW.value
            assert "id" in response_data

            order = await session.get(Order, response_data["id"])
            assert order is not None
            assert order.masa_oturum_id == cart.musteri_oturumu.masa_oturum_id
            assert order.kaynak == OrderSource.QR
            assert order.durum == OrderStatus.NEW
            order_item = await session.scalar(
                select(OrderItem).where(OrderItem.siparis_id == order.id)
            )
            assert order_item is not None
            assert order_item.urun_id == product.id
            assert order_item.urun_adi == product.ad
            assert order_item.birim_fiyat == Decimal("150.00")
            assert order_item.adet == 2
            assert order_item.musteri_notu == "No ice"
            assert order_item.durum == OrderItemStatus.NEW
            assert order_item.hazirlama_istasyonu_id == station.id
            await session.refresh(cart)
            assert cart.durum == CartStatus.SUBMITTED
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await transaction.rollback()
        await connection.close()
        await engine.dispose()


async def test_create_order_from_nonexistent_cart_api() -> None:
    engine = create_async_engine(
        get_settings().database_url,
        pool_pre_ping=True,
    )
    connection = await engine.connect()
    transaction = await connection.begin()
    session_factory = async_sessionmaker(
        bind=connection,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )
    try:
        async with session_factory() as session:
            async def override_get_db_session():
                yield session

            app.dependency_overrides[get_db_session] = override_get_db_session
            table = create_test_table(f"Missing Cart {uuid4().hex[:8]}")
            session.add(table)
            await session.flush()
            cart = await create_test_cart(session, table)
            musteri_anahtari = "test-missing-cart-session"
            cart.musteri_oturumu.oturum_anahtari_hash = hashlib.sha256(
                musteri_anahtari.encode("utf-8")
            ).hexdigest()
            await session.flush()
            transport = ASGITransport(app=app)
            async with AsyncClient(
                transport=transport,
                base_url="http://test",
            ) as client:
                response = await client.post(
                    f"/api/siparisler/sepetten/{uuid4()}",
                    headers={"X-Musteri-Oturum": musteri_anahtari},
                )

            assert response.status_code == 404
            assert response.json() == {"detail": "Sepet bulunamadı."}
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await transaction.rollback()
        await connection.close()
        await engine.dispose()
