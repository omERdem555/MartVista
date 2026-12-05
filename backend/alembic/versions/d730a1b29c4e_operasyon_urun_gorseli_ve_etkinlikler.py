"""Add product image paths and system activity events."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "d730a1b29c4e"
down_revision: Union[str, Sequence[str], None] = "a187c9e64d20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "urunler",
        sa.Column("gorsel_yolu", sa.String(length=500), nullable=True),
    )
    op.create_table(
        "sistem_etkinlikleri",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("kullanici_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("kullanici_adi", sa.String(length=100), nullable=True),
        sa.Column("ad_soyad", sa.String(length=150), nullable=True),
        sa.Column("rol_kodu", sa.String(length=20), nullable=True),
        sa.Column("istasyon", sa.String(length=40), nullable=False),
        sa.Column("yontem", sa.String(length=10), nullable=False),
        sa.Column("yol", sa.String(length=500), nullable=False),
        sa.Column("sonuc_kodu", sa.Integer(), nullable=False),
        sa.Column("sonuc", sa.String(length=20), nullable=False),
        sa.Column(
            "olusturma_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["kullanici_id"],
            ["kullanicilar.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "sonuc IN ('BASARILI', 'BASARISIZ')",
            name="ck_sistem_etkinlikleri_sonuc",
        ),
    )
    op.create_index(
        "idx_sistem_etkinlikleri_tarih",
        "sistem_etkinlikleri",
        ["olusturma_tarihi"],
    )
    op.create_index(
        "idx_sistem_etkinlikleri_kullanici_tarih",
        "sistem_etkinlikleri",
        ["kullanici_id", "olusturma_tarihi"],
    )
    op.create_index(
        "idx_sistem_etkinlikleri_istasyon_tarih",
        "sistem_etkinlikleri",
        ["istasyon", "olusturma_tarihi"],
    )


def downgrade() -> None:
    op.drop_index(
        "idx_sistem_etkinlikleri_istasyon_tarih",
        table_name="sistem_etkinlikleri",
    )
    op.drop_index(
        "idx_sistem_etkinlikleri_kullanici_tarih",
        table_name="sistem_etkinlikleri",
    )
    op.drop_index(
        "idx_sistem_etkinlikleri_tarih",
        table_name="sistem_etkinlikleri",
    )
    op.drop_table("sistem_etkinlikleri")
    op.drop_column("urunler", "gorsel_yolu")
