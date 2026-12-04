from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)

if TYPE_CHECKING:
    from app.models.urun import Product


class Category(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    SoftDeleteMixin,
    Base,
):
    __tablename__ = "kategoriler"

    ad: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    sira: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default="0",
    )

    aktif_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
    )

    products: Mapped[list["Product"]] = relationship(
        "Product",
        back_populates="category",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("sira >= 0", name="ck_kategoriler_sira"),
        Index("idx_kategoriler_sira", "sira", "ad"),
    )