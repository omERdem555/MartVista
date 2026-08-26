from uuid import UUID

from app.models import Product
from app.repositories import ProductRepository


class ProductService:
    """Service layer for Product business operations."""

    def __init__(
        self,
        repository: ProductRepository,
    ) -> None:
        self.repository = repository

    async def get_by_id(
        self,
        product_id: UUID,
    ) -> Product:
        product = await self.repository.get_by_id(
            product_id,
        )

        if product is None:
            raise ValueError("Product not found.")

        return product

    async def list_active_by_category(
        self,
        category_id: UUID,
    ) -> list[Product]:
        return await self.repository.list_active_by_category(
            category_id,
        )