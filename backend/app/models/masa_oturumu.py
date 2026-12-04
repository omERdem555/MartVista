from datetime import datetime
from typing import Optional, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.masa import Masa


class MasaOturumu(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "masa_oturumlari"

    masa_id: Mapped[UUID] = mapped_column(
        ForeignKey("masalar.id"),
        nullable=False,
    )
    durum: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    acilis_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    kapanis_tarihi: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    masa: Mapped["Masa"] = relationship(
        "Masa",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "durum IN ('ACIK', 'KAPALI')",
        ),
        CheckConstraint(
            "(durum = 'ACIK' AND kapanis_tarihi IS NULL)"
            " OR (durum = 'KAPALI' AND kapanis_tarihi IS NOT NULL)"
        ),
        Index("idx_masa_oturumlari_masa", "masa_id"),
        Index("idx_masa_oturumlari_durum", "durum"),
        Index(
            "uq_bir_acik_masa_oturumu",
            "masa_id",
            unique=True,
            postgresql_where=(durum == "ACIK"),
        ),
    )
