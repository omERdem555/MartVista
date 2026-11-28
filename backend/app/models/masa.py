from sqlalchemy import Boolean, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, synonym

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

    ad: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    kapasite: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
    )

    aktif_mi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        server_default="true",
    )

    name = synonym("ad")
    is_active = synonym("aktif_mi")


Table = Masa