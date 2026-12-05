from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym

from app.models.base import (
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)

class Product(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    SoftDeleteMixin,
    Base,
):
    __tablename__ = "urunler"

    kategori_id: Mapped[UUID] = mapped_column(
        ForeignKey("kategoriler.id"),
        nullable=False,
    )

    hazirlama_istasyonu_id: Mapped[UUID] = mapped_column(
        ForeignKey("hazirlama_istasyonlari.id"),
        nullable=False,
    )

    ad: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    aciklama: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    gorsel_yolu: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
    )

    fiyat: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    aktif_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
    )

    category_id = synonym("kategori_id")
    preparation_station_id = synonym("hazirlama_istasyonu_id")
    name = synonym("ad")
    description = synonym("aciklama")
    price = synonym("fiyat")
    is_active = synonym("aktif_mi")

    __table_args__ = (
        CheckConstraint("fiyat >= 0"),
        Index("idx_urunler_kategori", "kategori_id"),
        Index("idx_urunler_istasyon", "hazirlama_istasyonu_id"),
        Index(
            "idx_urunler_aktif",
            "aktif_mi",
            postgresql_where=(aktif_mi.is_(True)),
        ),
    )

    category: Mapped["Category"] = relationship(
        "Category",
        back_populates="products",
        lazy="selectin",
    )

    preparation_station: Mapped["PreparationStation"] = relationship(
        "PreparationStation",
        back_populates="products",
        lazy="selectin",
    )