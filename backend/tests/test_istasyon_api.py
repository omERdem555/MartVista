from decimal import Decimal
from uuid import uuid4

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.guvenlik import erisim_tokeni_olustur
from app.db.session import get_db_session
from app.main import app
from app.models import Category, Kullanici, Order, OrderItem, PreparationStation, Product, Rol
from app.models.enumlar import OrderSource, OrderStatus
from tests.test_helpers import create_table_session, create_test_table


async def test_station_can_advance_order_item_status() -> None:
    engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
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
            station = await session.scalar(
                select(PreparationStation).where(
                    PreparationStation.kod == "BAR"
                )
            )
            assert station is not None
            role = await session.scalar(
                select(Rol).where(Rol.kod == "BAR")
            )
            assert role is not None
            table = create_test_table(f"Station API {uuid4().hex}")
            category = Category(ad=f"Station Category {uuid4().hex}")
            session.add_all([table, category])
            await session.flush()
            product = Product(
                kategori_id=category.id,
                hazirlama_istasyonu_id=station.id,
                ad=f"Station product {uuid4().hex}",
                aciklama="Station API test",
                fiyat=Decimal("25.00"),
                aktif_mi=True,
            )
            waiter = Kullanici(
                kullanici_adi=f"station-{uuid4().hex}",
                parola_hash="test-hash",
                ad_soyad="Bar test",
                aktif_mi=True,
                roller=[role],
            )
            session.add_all([product, waiter])
            await session.flush()
            table_session = await create_table_session(session, table)
            order = Order(
                masa_oturum_id=table_session.id,
                kaynak=OrderSource.QR,
                durum=OrderStatus.NEW,
            )
            session.add(order)
            await session.flush()
            item = OrderItem(
                siparis_id=order.id,
                urun_id=product.id,
                urun_adi=product.ad,
                birim_fiyat=product.fiyat,
                adet=1,
                hazirlama_istasyonu_id=station.id,
                durum="YENI",
            )
            session.add(item)
            await session.flush()
            token, _ = erisim_tokeni_olustur(waiter.id)

            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                response = await client.patch(
                    f"/api/istasyon/siparis-kalemleri/{item.id}/durum",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "X-Aktif-Rol": "BAR",
                    },
                    json={"durum": "HAZIRLANIYOR"},
                )

            assert response.status_code == 200, response.text
            assert response.json()["durum"] == "HAZIRLANIYOR"
            assert response.json()["siparis_durumu"] == "HAZIRLANIYOR"
            assert item.durum == "HAZIRLANIYOR"
            queued_events = session.info.get("realtime_events", [])
            status_event = next(
                event for event in queued_events
                if event["event"] == "order.item.status_changed"
            )
            assert status_event["payload"]["order_id"] == str(order.id)
            assert status_event["payload"]["order_item_id"] == str(item.id)
            assert status_event["payload"]["order_status"] == "HAZIRLANIYOR"
    finally:
        app.dependency_overrides.pop(get_db_session, None)
        await transaction.rollback()
        await connection.close()
        await engine.dispose()
