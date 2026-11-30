from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin


class SiparisKalemSecenegi(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "siparis_kalem_secenekleri"

    siparis_kalem_id: Mapped[UUID] = mapped_column(
        ForeignKey("siparis_kalemleri.id", ondelete="CASCADE"),
        nullable=False,
    )
    urun_secenegi_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("urun_secenekleri.id"),
        nullable=True,
    )
    secenek_adi: Mapped[str] = mapped_column(String(150), nullable=False)
    ek_fiyat: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    olusturma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint("ek_fiyat >= 0"),
    )
