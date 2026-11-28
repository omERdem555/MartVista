from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship, synonym

from app.models.base import (
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)

class PreparationStation(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    SoftDeleteMixin,
    Base,
):
    __tablename__ = "hazirlama_istasyonlari"

    kod: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        unique=True,
    )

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
        back_populates="preparation_station",
        lazy="selectin",
    )