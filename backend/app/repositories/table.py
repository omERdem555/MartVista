from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Table
from app.repositories.base import BaseRepository


class TableRepository(BaseRepository[Table]):
    """Repository for Table entities."""

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        super().__init__(
            session=session,
            model=Table,
        )

    async def list_active(self) -> list[Table]:
        result = await self.session.execute(
            select(Table)
            .where(
                Table.is_active.is_(True),
            )
        )

        return list(result.scalars().all())