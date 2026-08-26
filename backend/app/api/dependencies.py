from collections.abc import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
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


async def get_category_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[CategoryService, None]:
    repository = CategoryRepository(session)

    yield CategoryService(
        repository=repository,
    )


async def get_product_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[ProductService, None]:
    repository = ProductRepository(session)

    yield ProductService(
        repository=repository,
    )


async def get_table_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[TableService, None]:
    repository = TableRepository(session)

    yield TableService(
        repository=repository,
    )


async def get_cart_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[CartService, None]:
    repository = CartRepository(session)

    yield CartService(
        repository=repository,
    )


async def get_order_service(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[OrderService, None]:
    cart_repository = CartRepository(session)
    product_repository = ProductRepository(session)
    order_repository = OrderRepository(session)

    yield OrderService(
        cart_repository=cart_repository,
        product_repository=product_repository,
        order_repository=order_repository,
    )