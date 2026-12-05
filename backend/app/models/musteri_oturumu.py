from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String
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
    personel_onayli_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="false",
    )
    son_kullanma_tarihi: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    masa_oturumu: Mapped["MasaOturumu"] = relationship(
        "MasaOturumu",
        foreign_keys=[masa_oturum_id],
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "durum IN ('AKTIF', 'SURE_DOLMUS', 'SONLANDIRILDI')",
        ),
        Index(
            "idx_musteri_oturumlari_masa_oturumu",
            "masa_oturum_id",
        ),
        Index(
            "idx_musteri_oturumlari_son_kullanma",
            "son_kullanma_tarihi",
        ),
    )
