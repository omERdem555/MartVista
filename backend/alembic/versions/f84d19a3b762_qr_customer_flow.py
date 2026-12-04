"""Add customer QR sessions, opening requests and cart option snapshots."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "f84d19a3b762"
down_revision: Union[str, Sequence[str], None] = "e25f7a30c102"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "masalar",
        "aktif_mi",
        server_default=sa.text("false"),
    )
    op.drop_constraint(
        "sepet_kalemleri_sepet_id_urun_id_key",
        "sepet_kalemleri",
        type_="unique",
    )
    op.create_table(
        "sepet_kalem_secenekleri",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "sepet_kalemi_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "urun_secenegi_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column("secenek_adi", sa.String(length=150), nullable=False),
        sa.Column("ek_fiyat", sa.Numeric(10, 2), nullable=False),
        sa.Column(
            "olusturma_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "guncelleme_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "ek_fiyat >= 0",
            name="ck_sepet_kalem_secenekleri_ek_fiyat",
        ),
        sa.ForeignKeyConstraint(
            ["sepet_kalemi_id"],
            ["sepet_kalemleri.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["urun_secenegi_id"],
            ["urun_secenekleri.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "sepet_kalemi_id",
            "urun_secenegi_id",
            name="uq_sepet_kalemi_urun_secenegi",
        ),
    )
    op.add_column(
        "siparisler",
        sa.Column(
            "musteri_oturum_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.create_foreign_key(
        "fk_siparisler_musteri_oturum_id",
        "siparisler",
        "musteri_oturumlari",
        ["musteri_oturum_id"],
        ["id"],
    )
    op.create_index(
        "idx_siparisler_musteri_oturumu",
        "siparisler",
        ["musteri_oturum_id"],
    )
    op.create_table(
        "masa_acilma_istekleri",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("masa_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "durum",
            sa.String(length=20),
            server_default="BEKLIYOR",
            nullable=False,
        ),
        sa.Column(
            "karar_veren_kullanici_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column(
            "karar_tarihi",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            "olusturma_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "guncelleme_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "durum IN ('BEKLIYOR', 'ONAYLANDI', 'REDDEDILDI')",
            name="ck_masa_acilma_istekleri_durum",
        ),
        sa.ForeignKeyConstraint(["masa_id"], ["masalar.id"]),
        sa.ForeignKeyConstraint(
            ["karar_veren_kullanici_id"],
            ["kullanicilar.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_bekleyen_masa_acilma_istegi",
        "masa_acilma_istekleri",
        ["masa_id"],
        unique=True,
        postgresql_where=sa.text("durum = 'BEKLIYOR'"),
    )
    op.create_index(
        "idx_masa_acilma_istekleri_durum_tarih",
        "masa_acilma_istekleri",
        ["durum", "olusturma_tarihi"],
    )


def downgrade() -> None:
    op.drop_index(
        "idx_masa_acilma_istekleri_durum_tarih",
        table_name="masa_acilma_istekleri",
    )
    op.drop_index(
        "uq_bekleyen_masa_acilma_istegi",
        table_name="masa_acilma_istekleri",
    )
    op.drop_table("masa_acilma_istekleri")
    op.drop_index(
        "idx_siparisler_musteri_oturumu",
        table_name="siparisler",
    )
    op.drop_constraint(
        "fk_siparisler_musteri_oturum_id",
        "siparisler",
        type_="foreignkey",
    )
    op.drop_column("siparisler", "musteri_oturum_id")
    op.drop_table("sepet_kalem_secenekleri")
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM sepet_kalemleri
                GROUP BY sepet_id, urun_id
                HAVING COUNT(*) > 1
            ) THEN
                RAISE EXCEPTION
                    'Duplicate product cart lines exist; merge them before downgrade.';
            END IF;
        END
        $$
        """
    )
    op.create_unique_constraint(
        "sepet_kalemleri_sepet_id_urun_id_key",
        "sepet_kalemleri",
        ["sepet_id", "urun_id"],
    )
    op.alter_column(
        "masalar",
        "aktif_mi",
        server_default=sa.text("true"),
    )
