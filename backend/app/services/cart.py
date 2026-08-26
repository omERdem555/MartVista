from typing import Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Cart
from app.repositories import CartRepository


class CartService:
    """Service layer for Cart business operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.repository = CartRepository(session)

    async def get_active_by_table(
        self,
        table_id: UUID,
    ) -> Optional[Cart]:
        return await self.repository.get_active_by_table(
            table_id,
        )