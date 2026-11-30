from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin


class HesapIstegi(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "hesap_istekleri"

    masa_oturum_id: Mapped[UUID] = mapped_column(
        ForeignKey("masa_oturumlari.id"),
        nullable=False,
    )
    talep_eden_musteri_oturum_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("musteri_oturumlari.id"),
        nullable=True,
    )
    durum: Mapped[str] = mapped_column(String(20), nullable=False)
    talep_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    isleme_tarihi: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    isleyen_kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id"),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            "durum IN ('ISTENDI', 'ISLENDI', 'IPTAL')",
        ),
        CheckConstraint(
            "(durum = 'ISTENDI' AND isleme_tarihi IS NULL) "
            "OR (durum IN ('ISLENDI', 'IPTAL') AND isleme_tarihi IS NOT NULL)"
        ),
        Index("idx_hesap_istekleri_oturum", "masa_oturum_id"),
        Index("idx_hesap_istekleri_durum", "durum"),
    )
