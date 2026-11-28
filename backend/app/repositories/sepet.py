from uuid import UUID

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Cart, MasaOturumu, MusteriOturumu
from app.models.enumlar import CartStatus
from app.repositories.base import BaseRepository


class CartRepository(BaseRepository[Cart]):
    """Repository for Cart entities."""

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        super().__init__(
            session=session,
            model=Cart,
        )

    async def get_active_by_table(
        self,
        table_id: UUID,
    ) -> Optional[Cart]:
        result = await self.session.execute(
            select(Cart)
            .join(
                MusteriOturumu,
                MusteriOturumu.id == Cart.musteri_oturum_id,
            )
            .join(
                MasaOturumu,
                MasaOturumu.id == MusteriOturumu.masa_oturum_id,
            )
            .options(
                selectinload(Cart.kalemler),
            )
            .where(
                MasaOturumu.masa_id == table_id,
                Cart.durum == CartStatus.AKTIF,
            )
        )

        return result.scalar_one_or_none()