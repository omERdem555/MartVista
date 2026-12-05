from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import (
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class Kullanici(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    SoftDeleteMixin,
    Base,
):
    __tablename__ = "kullanicilar"

    kullanici_adi: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
    )
    parola_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    ad_soyad: Mapped[str] = mapped_column(String(150), nullable=False)
    aktif_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
    )
    onay_bekliyor: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="false",
    )

    roller: Mapped[list["Rol"]] = relationship(
        "Rol",
        secondary="kullanici_rolleri",
        back_populates="kullanicilar",
        lazy="selectin",
    )
