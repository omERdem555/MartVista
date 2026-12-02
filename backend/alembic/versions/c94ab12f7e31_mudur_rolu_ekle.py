"""Add operational manager role.

Revision ID: c94ab12f7e31
Revises: f31a9d8b27c4
"""
from typing import Sequence, Union

from alembic import op


revision: str = "c94ab12f7e31"
down_revision: Union[str, Sequence[str], None] = "f31a9d8b27c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("roller_kod_check", "roller", type_="check")
    op.create_check_constraint(
        None,
        "roller",
        "kod IN ('GARSON', 'BAR', 'MUTFAK', 'KASA', 'YONETICI', 'MUDUR')",
    )
    op.execute(
        """
        INSERT INTO roller (kod, ad)
        VALUES ('MUDUR', 'Operasyon Müdürü')
        ON CONFLICT (kod) DO NOTHING
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM kullanici_rolleri kr
                JOIN roller r ON r.id = kr.rol_id
                WHERE r.kod = 'MUDUR'
            ) THEN
                RAISE EXCEPTION
                    'MUDUR rolü kullanıcılara atanmış; önce atamaları kaldırın.';
            END IF;
        END
        $$
        """
    )
    op.execute("DELETE FROM roller WHERE kod = 'MUDUR'")
    op.drop_constraint("roller_kod_check", "roller", type_="check")
    op.create_check_constraint(
        None,
        "roller",
        "kod IN ('GARSON', 'BAR', 'MUTFAK', 'KASA', 'YONETICI')",
    )
