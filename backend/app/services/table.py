from uuid import UUID

from app.models import Table
from app.repositories import TableRepository


class TableService:
    """Service layer for Table business operations."""

    def __init__(
        self,
        repository: TableRepository,
    ) -> None:
        self.repository = repository

    async def get_by_id(
        self,
        table_id: UUID,
    ) -> Table:
        table = await self.repository.get_by_id(
            table_id,
        )

        if table is None:
            raise ValueError("Table not found.")

        return table

    async def list_active(self) -> list[Table]:
        return await self.repository.list_active()