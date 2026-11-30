from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class UrunSecenegi(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "urun_secenekleri"

    urun_id: Mapped[UUID] = mapped_column(
        ForeignKey("urunler.id"),
        nullable=False,
    )
    ad: Mapped[str] = mapped_column(String(150), nullable=False)
    ek_fiyat: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        nullable=False,
        server_default="0",
    )
    aktif_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
    )
    silinme_tarihi: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint("ek_fiyat >= 0"),
    )
