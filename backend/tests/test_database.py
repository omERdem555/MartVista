from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.models import Category, PreparationStation, Product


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