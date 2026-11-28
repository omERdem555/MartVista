from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym

from app.models.base import (
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)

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

    aktif_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
    )

    name = synonym("ad")
    is_active = synonym("aktif_mi")

    products: Mapped[list["Product"]] = relationship(
        "Product",
        back_populates="category",
        lazy="selectin",
    )