from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MusteriOturumu(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "musteri_oturumlari"

    masa_oturum_id: Mapped[UUID] = mapped_column(
        ForeignKey("masa_oturumlari.id"),
        nullable=False,
    )
    oturum_anahtari_hash: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        unique=True,
    )
    durum: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    son_kullanma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    masa_oturumu: Mapped["MasaOturumu"] = relationship(
        "MasaOturumu",
        foreign_keys=[masa_oturum_id],
        lazy="selectin",
    )
