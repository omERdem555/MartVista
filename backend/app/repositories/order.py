from uuid import UUID

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Order
from app.repositories.base import BaseRepository


class OrderRepository(BaseRepository[Order]):
    """Repository for Order entities."""

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        super().__init__(
            session=session,
            model=Order,
        )

    async def get_with_items(
        self,
        order_id: UUID,
    ) -> Optional[Order]:
        result = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.items),
            )
            .where(
                Order.id == order_id,
            )
        )

        return result.scalar_one_or_none()

    async def list_by_table(
        self,
        table_id: UUID,
    ) -> list[Order]:
        result = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.items),
            )
            .where(
                Order.table_id == table_id,
            )
        )

        return list(result.scalars().all())