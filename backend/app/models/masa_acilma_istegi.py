from datetime import datetime
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.masa import Masa


class MasaAcilmaIstegi(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "masa_acilma_istekleri"

    masa_id: Mapped[UUID] = mapped_column(
        ForeignKey("masalar.id"),
        nullable=False,
    )
    durum: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="BEKLIYOR",
    )
    karar_veren_kullanici_id: Mapped[Optional[UUID]] = mapped_column(
        ForeignKey("kullanicilar.id"),
        nullable=True,
    )
    karar_tarihi: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    masa: Mapped["Masa"] = relationship(
        "Masa",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "durum IN ('BEKLIYOR', 'ONAYLANDI', 'REDDEDILDI', 'OTURUM_ACILDI')",
            name="ck_masa_acilma_istekleri_durum",
        ),
        Index(
            "uq_bekleyen_masa_acilma_istegi",
            "masa_id",
            unique=True,
            postgresql_where=(durum == "BEKLIYOR"),
        ),
        Index(
            "idx_masa_acilma_istekleri_durum_tarih",
            "durum",
            "olusturma_tarihi",
        ),
    )
