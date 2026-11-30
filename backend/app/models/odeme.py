from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Odeme(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "odemeler"

    masa_oturum_id: Mapped[UUID] = mapped_column(
        ForeignKey("masa_oturumlari.id"),
        nullable=False,
    )
    tahsil_eden_kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id"),
        nullable=True,
    )
    yontem: Mapped[str] = mapped_column(String(20), nullable=False)
    tutar: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    durum: Mapped[str] = mapped_column(String(20), nullable=False)
    odeme_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "yontem IN ('NAKIT', 'KART', 'DIGER')",
        ),
        CheckConstraint("tutar > 0"),
        CheckConstraint(
            "durum IN ('TAMAMLANDI', 'IPTAL', 'IADE')",
        ),
        Index("idx_odemeler_oturum", "masa_oturum_id"),
        Index("idx_odemeler_durum", "durum"),
        Index("idx_odemeler_tarih", "olusturma_tarihi"),
    )
