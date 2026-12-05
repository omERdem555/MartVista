import secrets
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Integer,
    SmallInteger,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import (
    Base,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDPrimaryKeyMixin,
)


class Masa(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    SoftDeleteMixin,
    Base,
):
    __tablename__ = "masalar"

    numara: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        unique=True,
    )

    qr_token: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=lambda: secrets.token_urlsafe(32),
    )

    ad: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    bolge: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    kapasite: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    aktif_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="false",
    )

    __table_args__ = (
        CheckConstraint("numara > 0"),
        CheckConstraint("kapasite > 0"),
        UniqueConstraint("qr_token", name="uq_masalar_qr_token"),
    )

Table = Masa