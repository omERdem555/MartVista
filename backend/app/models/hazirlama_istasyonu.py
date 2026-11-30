from sqlalchemy import Boolean, CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class PreparationStation(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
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

    __table_args__ = (
        CheckConstraint(
            "kod IN ('DOGRUDAN', 'BAR', 'MUTFAK')",
        ),
    )

    products: Mapped[list["Product"]] = relationship(
        "Product",
        back_populates="preparation_station",
        lazy="selectin",
    )