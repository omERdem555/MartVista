from typing import Generic, Optional, TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase


ModelT = TypeVar("ModelT", bound=DeclarativeBase)


class BaseRepository(Generic[ModelT]):
    """Base repository providing common database operations."""

    def __init__(
        self,
        session: AsyncSession,
        model: type[ModelT],
    ) -> None:
        self.session = session
        self.model = model

    async def get_by_id(
        self,
        entity_id: UUID,
    ) -> Optional[ModelT]:
        result = await self.session.execute(
            select(self.model).where(
                self.model.id == entity_id,
            )
        )

        return result.scalar_one_or_none()

    async def list(self) -> list[ModelT]:
        result = await self.session.execute(
            select(self.model)
        )

        return list(result.scalars().all())

    async def add(
        self,
        entity: ModelT,
    ) -> ModelT:
        self.session.add(entity)

        await self.session.flush()

        return entity

    async def delete(
        self,
        entity: ModelT,
    ) -> None:
        await self.session.delete(entity)