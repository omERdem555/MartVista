from datetime import datetime
from typing import Optional, TypeVar
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase, selectinload

from app.models import (
    Cart,
    CartItem,
    Category,
    MasaAcilmaIstegi,
    MasaOturumu,
    MusteriOturumu,
    Order,
    OrderItem,
    PreparationStation,
    Product,
    Table,
    UrunSecenegi,
)
from app.models.enumlar import CartStatus

ModelT = TypeVar("ModelT", bound=DeclarativeBase)


class MusteriRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def masa_qr_tokenuna_gore_getir(
        self,
        qr_token: str,
    ) -> Optional[Table]:
        sonuc = await self.session.execute(
            select(Table).where(
                Table.qr_token == qr_token,
                Table.silinme_tarihi.is_(None),
            )
        )
        return sonuc.scalar_one_or_none()

    async def masa_kilitle(self, masa_id: UUID) -> Optional[Table]:
        sonuc = await self.session.execute(
            select(Table)
            .where(
                Table.id == masa_id,
                Table.silinme_tarihi.is_(None),
            )
            .with_for_update()
        )
        return sonuc.scalar_one_or_none()

    async def acik_masa_oturumu_getir(
        self,
        masa_id: UUID,
    ) -> Optional[MasaOturumu]:
        sonuc = await self.session.execute(
            select(MasaOturumu)
            .where(
                MasaOturumu.masa_id == masa_id,
                MasaOturumu.durum == "ACIK",
            )
            .with_for_update()
        )
        return sonuc.scalar_one_or_none()

    async def bekleyen_istegi_getir(
        self,
        masa_id: UUID,
    ) -> Optional[MasaAcilmaIstegi]:
        sonuc = await self.session.execute(
            select(MasaAcilmaIstegi).where(
                MasaAcilmaIstegi.masa_id == masa_id,
                MasaAcilmaIstegi.durum == "BEKLIYOR",
            )
        )
        return sonuc.scalar_one_or_none()

    async def istek_getir(
        self,
        istek_id: UUID,
        kilitle: bool = False,
    ) -> Optional[MasaAcilmaIstegi]:
        sorgu = select(MasaAcilmaIstegi).where(
            MasaAcilmaIstegi.id == istek_id
        )
        if kilitle:
            sorgu = sorgu.with_for_update()
        sonuc = await self.session.execute(sorgu)
        return sonuc.scalar_one_or_none()

    async def bekleyen_istekleri_listele(
        self,
    ) -> list[MasaAcilmaIstegi]:
        sonuc = await self.session.execute(
            select(MasaAcilmaIstegi)
            .options(selectinload(MasaAcilmaIstegi.masa))
            .where(MasaAcilmaIstegi.durum == "BEKLIYOR")
            .order_by(MasaAcilmaIstegi.olusturma_tarihi)
        )
        return list(sonuc.scalars().all())

    async def istek_durumunu_getir(
        self,
        istek_id: UUID,
    ) -> Optional[MasaAcilmaIstegi]:
        return await self.session.get(MasaAcilmaIstegi, istek_id)

    async def kategorileri_listele(self) -> list[Category]:
        sonuc = await self.session.execute(
            select(Category)
            .where(
                Category.aktif_mi.is_(True),
                Category.silinme_tarihi.is_(None),
            )
            .order_by(Category.sira, Category.ad)
        )
        return list(sonuc.scalars().all())

    async def urunleri_listele(
        self,
        kategori_id: UUID,
    ) -> list[Product]:
        sonuc = await self.session.execute(
            select(Product)
            .join(Category, Product.kategori_id == Category.id)
            .join(
                PreparationStation,
                Product.hazirlama_istasyonu_id == PreparationStation.id,
            )
            .where(
                Product.kategori_id == kategori_id,
                Product.aktif_mi.is_(True),
                Product.silinme_tarihi.is_(None),
                Category.aktif_mi.is_(True),
                Category.silinme_tarihi.is_(None),
                PreparationStation.aktif_mi.is_(True),
            )
            .order_by(Product.ad)
        )
        return list(sonuc.scalars().all())

    async def secenekleri_listele(
        self,
        urun_idleri: list[UUID],
    ) -> list[UrunSecenegi]:
        if not urun_idleri:
            return []
        sonuc = await self.session.execute(
            select(UrunSecenegi)
            .where(
                UrunSecenegi.urun_id.in_(urun_idleri),
                UrunSecenegi.aktif_mi.is_(True),
                UrunSecenegi.silinme_tarihi.is_(None),
            )
            .order_by(UrunSecenegi.ad)
        )
        return list(sonuc.scalars().all())

    async def urunu_getir(self, urun_id: UUID) -> Optional[Product]:
        sonuc = await self.session.execute(
            select(Product)
            .join(Category, Product.kategori_id == Category.id)
            .join(
                PreparationStation,
                Product.hazirlama_istasyonu_id == PreparationStation.id,
            )
            .where(
                Product.id == urun_id,
                Product.aktif_mi.is_(True),
                Product.silinme_tarihi.is_(None),
                Category.aktif_mi.is_(True),
                Category.silinme_tarihi.is_(None),
                PreparationStation.aktif_mi.is_(True),
            )
        )
        return sonuc.scalar_one_or_none()

    async def urun_seceneklerini_getir(
        self,
        urun_id: UUID,
        secenek_idleri: list[UUID],
    ) -> list[UrunSecenegi]:
        if not secenek_idleri:
            return []
        sonuc = await self.session.execute(
            select(UrunSecenegi).where(
                UrunSecenegi.id.in_(secenek_idleri),
                UrunSecenegi.urun_id == urun_id,
                UrunSecenegi.aktif_mi.is_(True),
                UrunSecenegi.silinme_tarihi.is_(None),
            )
        )
        return list(sonuc.scalars().all())

    async def musteri_oturumunu_getir(
        self,
        anahtar_hashi: str,
        simdi: datetime,
    ) -> Optional[MusteriOturumu]:
        sonuc = await self.session.execute(
            select(MusteriOturumu)
            .join(
                MasaOturumu,
                MusteriOturumu.masa_oturum_id == MasaOturumu.id,
            )
            .join(Table, MasaOturumu.masa_id == Table.id)
            .options(
                selectinload(MusteriOturumu.masa_oturumu).selectinload(
                    MasaOturumu.masa
                )
            )
            .where(
                MusteriOturumu.oturum_anahtari_hash == anahtar_hashi,
                MusteriOturumu.durum == "AKTIF",
                MusteriOturumu.personel_onayli_mi.is_(True),
                MusteriOturumu.son_kullanma_tarihi > simdi,
                MasaOturumu.durum == "ACIK",
                Table.aktif_mi.is_(True),
                Table.silinme_tarihi.is_(None),
            )
        )
        return sonuc.scalar_one_or_none()

    async def musteri_oturumunu_kilitle(
        self,
        musteri_oturum_id: UUID,
        simdi: datetime,
    ) -> Optional[MusteriOturumu]:
        sonuc = await self.session.execute(
            select(MusteriOturumu)
            .where(
                MusteriOturumu.id == musteri_oturum_id,
                MusteriOturumu.durum == "AKTIF",
                MusteriOturumu.personel_onayli_mi.is_(True),
                MusteriOturumu.son_kullanma_tarihi > simdi,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return sonuc.scalar_one_or_none()

    async def sepeti_getir(
        self,
        musteri_oturum_id: UUID,
    ) -> Optional[Cart]:
        sonuc = await self.session.execute(
            select(Cart)
            .options(
                selectinload(Cart.kalemler).selectinload(CartItem.urun),
                selectinload(Cart.kalemler).selectinload(
                    CartItem.secenekler
                ),
            )
            .where(
                Cart.musteri_oturum_id == musteri_oturum_id,
                Cart.durum == CartStatus.AKTIF,
            )
            .execution_options(populate_existing=True)
        )
        return sonuc.scalar_one_or_none()

    async def sepet_kalemini_getir(
        self,
        sepet_id: UUID,
        kalem_id: UUID,
    ) -> Optional[CartItem]:
        sonuc = await self.session.execute(
            select(CartItem)
            .options(
                selectinload(CartItem.urun),
                selectinload(CartItem.secenekler),
            )
            .where(
                CartItem.id == kalem_id,
                CartItem.sepet_id == sepet_id,
            )
        )
        return sonuc.scalar_one_or_none()

    async def siparisleri_listele(
        self,
        musteri_oturum_id: UUID,
    ) -> list[Order]:
        sonuc = await self.session.execute(
            select(Order)
            .options(
                selectinload(Order.kalemler).selectinload(
                    OrderItem.secenekler
                )
            )
            .where(Order.musteri_oturum_id == musteri_oturum_id)
            .order_by(Order.olusturma_tarihi.desc())
        )
        return list(sonuc.scalars().all())

    async def ekle(self, varlik: ModelT) -> ModelT:
        self.session.add(varlik)
        await self.session.flush()
        return varlik
