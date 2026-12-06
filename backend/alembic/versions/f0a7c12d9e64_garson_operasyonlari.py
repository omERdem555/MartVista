"""Add waiter order changes and customer change requests."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "f0a7c12d9e64"
down_revision: Union[str, Sequence[str], None] = "d8a4c6f019b2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "siparis_degisiklik_istekleri",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("siparis_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "musteri_oturum_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("aciklama", sa.Text(), nullable=False),
        sa.Column(
            "durum",
            sa.String(length=20),
            server_default="BEKLIYOR",
            nullable=False,
        ),
        sa.Column(
            "olusturma_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "karara_baglanma_tarihi",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "karara_baglayan_kullanici_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["siparis_id"],
            ["siparisler.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["musteri_oturum_id"],
            ["musteri_oturumlari.id"],
        ),
        sa.ForeignKeyConstraint(
            ["karara_baglayan_kullanici_id"],
            ["kullanicilar.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "durum IN ('BEKLIYOR', 'KABUL_EDILDI', 'REDDEDILDI')",
            name="ck_siparis_degisiklik_istekleri_durum",
        ),
    )
    op.create_index(
        "idx_siparis_degisiklik_istekleri_durum",
        "siparis_degisiklik_istekleri",
        ["durum"],
    )
    op.create_index(
        "idx_siparis_degisiklik_istekleri_siparis",
        "siparis_degisiklik_istekleri",
        ["siparis_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "idx_siparis_degisiklik_istekleri_siparis",
        table_name="siparis_degisiklik_istekleri",
    )
    op.drop_index(
        "idx_siparis_degisiklik_istekleri_durum",
        table_name="siparis_degisiklik_istekleri",
    )
    op.drop_table("siparis_degisiklik_istekleri")
