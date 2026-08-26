from uuid import UUID

from app.models import Category
from app.repositories import CategoryRepository


class CategoryService:
    """Service layer for Category business operations."""

    def __init__(
        self,
        repository: CategoryRepository,
    ) -> None:
        self.repository = repository

    async def get_by_id(
        self,
        category_id: UUID,
    ) -> Category:
        category = await self.repository.get_by_id(
            category_id,
        )

        if category is None:
            raise ValueError("Category not found.")

        return category

    async def list(self) -> list[Category]:
        return await self.repository.list()

    async def create(
        self,
        name: str,
    ) -> Category:
        category = Category(
            name=name,
        )

        return await self.repository.add(category)