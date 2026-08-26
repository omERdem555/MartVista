from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.dependencies import (
    get_cart_service,
    get_category_service,
    get_order_service,
    get_product_service,
    get_table_service,
)
from app.core.config import get_settings
from app.services import (
    CartService,
    CategoryService,
    OrderService,
    ProductService,
    TableService,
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


async def get_dependency_value(dependency):
    return await dependency.__anext__()


async def test_category_service_dependency() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            dependency = get_category_service(session)

            service = await get_dependency_value(dependency)

            assert isinstance(service, CategoryService)
            assert service.repository.session is session

    finally:
        await engine.dispose()


async def test_product_service_dependency() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            dependency = get_product_service(session)

            service = await get_dependency_value(dependency)

            assert isinstance(service, ProductService)
            assert service.repository.session is session

    finally:
        await engine.dispose()


async def test_table_service_dependency() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            dependency = get_table_service(session)

            service = await get_dependency_value(dependency)

            assert isinstance(service, TableService)
            assert service.repository.session is session

    finally:
        await engine.dispose()


async def test_cart_service_dependency() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            dependency = get_cart_service(session)

            service = await get_dependency_value(dependency)

            assert isinstance(service, CartService)
            assert service.repository.session is session

    finally:
        await engine.dispose()


async def test_order_service_dependency() -> None:
    engine, session_factory = create_test_session_factory()

    try:
        async with session_factory() as session:
            dependency = get_order_service(session)

            service = await get_dependency_value(dependency)

            assert isinstance(service, OrderService)

            assert service.cart_repository.session is session
            assert service.product_repository.session is session
            assert service.order_repository.session is session

    finally:
        await engine.dispose()