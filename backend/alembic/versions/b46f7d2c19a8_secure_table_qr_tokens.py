"""Use unguessable QR tokens for customer table access."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b46f7d2c19a8"
down_revision: Union[str, Sequence[str], None] = "d730a1b29c4e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "musteri_oturumlari",
        sa.Column(
            "personel_onayli_mi",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )
    op.drop_constraint(
        "ck_masa_acilma_istekleri_durum",
        "masa_acilma_istekleri",
        type_="check",
    )
    op.create_check_constraint(
        "ck_masa_acilma_istekleri_durum",
        "masa_acilma_istekleri",
        "durum IN ('BEKLIYOR', 'ONAYLANDI', 'REDDEDILDI', 'OTURUM_ACILDI')",
    )
    op.add_column(
        "masalar",
        sa.Column("qr_token", sa.String(length=64), nullable=True),
    )
    op.execute(
        """
        UPDATE masalar
        SET qr_token = replace(gen_random_uuid()::text, '-', '')
        WHERE qr_token IS NULL
        """
    )
    op.alter_column(
        "masalar",
        "qr_token",
        existing_type=sa.String(length=64),
        nullable=False,
    )
    op.create_unique_constraint(
        "uq_masalar_qr_token",
        "masalar",
        ["qr_token"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_masalar_qr_token",
        "masalar",
        type_="unique",
    )
    op.drop_column("masalar", "qr_token")
    op.drop_constraint(
        "ck_masa_acilma_istekleri_durum",
        "masa_acilma_istekleri",
        type_="check",
    )
    op.execute(
        """
        UPDATE masa_acilma_istekleri
        SET durum = 'ONAYLANDI'
        WHERE durum = 'OTURUM_ACILDI'
        """
    )
    op.create_check_constraint(
        "ck_masa_acilma_istekleri_durum",
        "masa_acilma_istekleri",
        "durum IN ('BEKLIYOR', 'ONAYLANDI', 'REDDEDILDI')",
    )
    op.drop_column("musteri_oturumlari", "personel_onayli_mi")
