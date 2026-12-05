from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.models import (
    Cart,
    CustomerSession,
    MasaOturumu,
    PreparationStation,
    Table,
)
from app.models.enumlar import CartStatus


def create_test_session_factory() -> tuple:
    engine = create_async_engine(
        get_settings().database_url,
        pool_pre_ping=True,
    )
    return engine, async_sessionmaker(engine, expire_on_commit=False)


def create_test_table(name: str, is_active: bool = True) -> Table:
    return Table(
        numara=(uuid4().int % 2_000_000_000) + 10,
        ad=name,
        kapasite=4,
        aktif_mi=is_active,
    )


async def get_test_station(session) -> PreparationStation:
    station = await session.scalar(
        select(PreparationStation).where(PreparationStation.kod == "BAR")
    )
    if station is None:
        station = PreparationStation(kod="BAR", ad="Test Bar")
        session.add(station)
        await session.flush()
    return station


async def create_table_session(session, table: Table) -> MasaOturumu:
    masa_oturumu = MasaOturumu(
        masa_id=table.id,
        durum="ACIK",
    )
    session.add(masa_oturumu)
    await session.flush()
    return masa_oturumu


async def create_test_cart(
    session,
    table: Table,
    status: CartStatus = CartStatus.ACTIVE,
) -> Cart:
    masa_oturumu = await create_table_session(session, table)
    musteri_oturumu = CustomerSession(
        masa_oturum_id=masa_oturumu.id,
        oturum_anahtari_hash=uuid4().hex,
        durum="AKTIF",
        personel_onayli_mi=True,
        son_kullanma_tarihi=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    session.add(musteri_oturumu)
    await session.flush()

    cart = Cart(
        musteri_oturum_id=musteri_oturumu.id,
        durum=status,
        musteri_oturumu=musteri_oturumu,
    )
    session.add(cart)
    await session.flush()
    return cart
