from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Kullanici, Rol


class KullaniciRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def kullanici_adiyla_getir(
        self,
        kullanici_adi: str,
    ) -> Optional[Kullanici]:
        result = await self.session.execute(
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(
                func.lower(Kullanici.kullanici_adi)
                == kullanici_adi.lower(),
                Kullanici.aktif_mi.is_(True),
                Kullanici.silinme_tarihi.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def kullanici_adi_kullaniliyor(self, kullanici_adi: str) -> bool:
        result = await self.session.execute(
            select(Kullanici.id).where(
                func.lower(Kullanici.kullanici_adi)
                == kullanici_adi.lower(),
            )
        )
        return result.scalar_one_or_none() is not None

    async def kimlikle_getir(self, kullanici_id: UUID) -> Optional[Kullanici]:
        result = await self.session.execute(
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(
                Kullanici.id == kullanici_id,
                Kullanici.aktif_mi.is_(True),
                Kullanici.silinme_tarihi.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def tumunu_getir(self) -> list[Kullanici]:
        result = await self.session.execute(
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(Kullanici.silinme_tarihi.is_(None))
            .order_by(Kullanici.kullanici_adi)
        )
        return list(result.scalars().all())

    async def yonetim_icin_getir(
        self,
        kullanici_id: UUID,
        kilitle: bool = False,
    ) -> Optional[Kullanici]:
        sorgu = (
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(
                Kullanici.id == kullanici_id,
                Kullanici.silinme_tarihi.is_(None),
            )
        )
        if kilitle:
            sorgu = sorgu.with_for_update()
        result = await self.session.execute(sorgu)
        return result.scalar_one_or_none()

    async def onay_bekleyenleri_getir(self) -> list[Kullanici]:
        result = await self.session.execute(
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(
                Kullanici.onay_bekliyor.is_(True),
                Kullanici.aktif_mi.is_(False),
                Kullanici.silinme_tarihi.is_(None),
            )
            .order_by(Kullanici.kullanici_adi)
        )
        return list(result.scalars().all())

    async def onay_bekleyeni_kilitle(
        self,
        kullanici_id: UUID,
    ) -> Optional[Kullanici]:
        result = await self.session.execute(
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(
                Kullanici.id == kullanici_id,
                Kullanici.onay_bekliyor.is_(True),
                Kullanici.aktif_mi.is_(False),
                Kullanici.silinme_tarihi.is_(None),
            )
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def kayit_basvurusunu_kilitle(
        self,
        kullanici_id: UUID,
    ) -> Optional[Kullanici]:
        result = await self.session.execute(
            select(Kullanici)
            .options(selectinload(Kullanici.roller))
            .where(
                Kullanici.id == kullanici_id,
                Kullanici.onay_bekliyor.is_(True),
                Kullanici.aktif_mi.is_(False),
                Kullanici.silinme_tarihi.is_(None),
            )
            .with_for_update()
        )
        return result.scalar_one_or_none()

    async def rol_kodlariyla_getir(
        self,
        rol_kodlari: set[str],
    ) -> list[Rol]:
        result = await self.session.execute(
            select(Rol).where(
                Rol.kod.in_(rol_kodlari),
                Rol.aktif_mi.is_(True),
            )
        )
        return list(result.scalars().all())

    async def aktif_yonetici_sayisi(self) -> int:
        result = await self.session.execute(
            select(func.count(func.distinct(Kullanici.id)))
            .join(Kullanici.roller)
            .where(
                Kullanici.aktif_mi.is_(True),
                Kullanici.silinme_tarihi.is_(None),
                Rol.aktif_mi.is_(True),
                Rol.kod == "YONETICI",
            )
        )
        return result.scalar_one()

    async def ekle(self, kullanici: Kullanici) -> Kullanici:
        self.session.add(kullanici)
        await self.session.flush()
        return kullanici
