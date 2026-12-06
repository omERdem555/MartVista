from uuid import UUID

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Cart, CartItem, MasaOturumu, MusteriOturumu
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

    async def masa_oturumunu_kilitle(
        self,
        masa_oturumu_id: UUID,
    ) -> Optional[MasaOturumu]:
        result = await self.session.execute(
            select(MasaOturumu)
            .where(MasaOturumu.id == masa_oturumu_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def musteri_oturumunu_kilitle(
        self,
        musteri_oturumu_id: UUID,
    ) -> Optional[MusteriOturumu]:
        result = await self.session.execute(
            select(MusteriOturumu)
            .where(MusteriOturumu.id == musteri_oturumu_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def sepeti_kilitle(self, sepet_id: UUID) -> Optional[Cart]:
        result = await self.session.execute(
            select(Cart)
            .options(
                selectinload(Cart.kalemler).selectinload(CartItem.secenekler),
                selectinload(Cart.kalemler).selectinload(CartItem.urun),
                selectinload(Cart.musteri_oturumu),
            )
            .where(Cart.id == sepet_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()
