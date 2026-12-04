from typing import Optional, TypeVar
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.models import (
    Kullanici,
    MasaOturumu,
    Product,
    Rol,
)


VarlikT = TypeVar("VarlikT", bound=DeclarativeBase)


class YonetimRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def getir(
        self,
        model: type[VarlikT],
        varlik_id: UUID,
    ) -> Optional[VarlikT]:
        return await self.session.get(model, varlik_id)

    async def listele(
        self,
        model: type[VarlikT],
        pasifleri_goster: bool,
    ) -> list[VarlikT]:
        sorgu = select(model)
        if hasattr(model, "silinme_tarihi"):
            sorgu = sorgu.where(getattr(model, "silinme_tarihi").is_(None))
        if not pasifleri_goster and hasattr(model, "aktif_mi"):
            sorgu = sorgu.where(getattr(model, "aktif_mi").is_(True))
        if hasattr(model, "sira"):
            sorgu = sorgu.order_by(
                getattr(model, "sira"),
                getattr(model, "ad"),
            )
        elif hasattr(model, "ad"):
            sorgu = sorgu.order_by(getattr(model, "ad"))
        elif hasattr(model, "numara"):
            sorgu = sorgu.order_by(getattr(model, "numara"))
        elif hasattr(model, "kod"):
            sorgu = sorgu.order_by(getattr(model, "kod"))
        sonuc = await self.session.execute(sorgu)
        return list(sonuc.scalars().all())

    async def ekle(self, varlik: VarlikT) -> VarlikT:
        self.session.add(varlik)
        return varlik

    async def kaydet(self) -> None:
        await self.session.flush()

    async def etkin_urun_sayisi(
        self,
        kategori_id: Optional[UUID] = None,
        istasyon_id: Optional[UUID] = None,
    ) -> int:
        sorgu = select(func.count(Product.id)).where(
            Product.aktif_mi.is_(True),
            Product.silinme_tarihi.is_(None),
        )
        if kategori_id is not None:
            sorgu = sorgu.where(Product.kategori_id == kategori_id)
        if istasyon_id is not None:
            sorgu = sorgu.where(
                Product.hazirlama_istasyonu_id == istasyon_id
            )
        sonuc = await self.session.execute(sorgu)
        return sonuc.scalar_one()

    async def acik_masa_oturumu_var(self, masa_id: UUID) -> bool:
        sonuc = await self.session.execute(
            select(MasaOturumu.id)
            .where(
                MasaOturumu.masa_id == masa_id,
                MasaOturumu.durum == "ACIK",
            )
            .limit(1)
        )
        return sonuc.scalar_one_or_none() is not None

    async def etkin_yonetici_sayisi(self) -> int:
        sonuc = await self.session.execute(
            select(func.count(func.distinct(Kullanici.id)))
            .join(Kullanici.roller)
            .where(
                Kullanici.aktif_mi.is_(True),
                Kullanici.silinme_tarihi.is_(None),
                Rol.aktif_mi.is_(True),
                Rol.kod == "YONETICI",
            )
        )
        return sonuc.scalar_one()
