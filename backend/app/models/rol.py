from sqlalchemy import Boolean, CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Rol(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "roller"

    kod: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    ad: Mapped[str] = mapped_column(String(100), nullable=False)
    aktif_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
    )

    kullanicilar: Mapped[list["Kullanici"]] = relationship(
        "Kullanici",
        secondary="kullanici_rolleri",
        back_populates="roller",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint(
            "kod IN ('GARSON', 'BAR', 'MUTFAK', 'KASA', 'YONETICI', 'MUDUR')",
        ),
    )
