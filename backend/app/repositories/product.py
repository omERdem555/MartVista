from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Product
from app.repositories.base import BaseRepository


class ProductRepository(BaseRepository[Product]):
    """Repository for Product entities."""

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        super().__init__(
            session=session,
            model=Product,
        )

    async def list_active_by_category(
        self,
        category_id: UUID,
    ) -> list[Product]:
        result = await self.session.execute(
            select(Product)
            .where(
                Product.category_id == category_id,
                Product.is_active.is_(True),
            )
        )

        return list(result.scalars().all())