"""Allow multiple submitted carts per customer session."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d8a4c6f019b2"
down_revision: Union[str, Sequence[str], None] = "b46f7d2c19a8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "sepetler_musteri_oturum_id_key",
        "sepetler",
        type_="unique",
    )
    op.create_index(
        "uq_aktif_sepet_musteri_oturumu",
        "sepetler",
        ["musteri_oturum_id"],
        unique=True,
        postgresql_where=sa.text("durum = 'AKTIF'"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_aktif_sepet_musteri_oturumu",
        table_name="sepetler",
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM sepetler
                GROUP BY musteri_oturum_id
                HAVING COUNT(*) > 1
            ) THEN
                RAISE EXCEPTION
                    'Multiple carts exist for a customer session; consolidate before downgrade.';
            END IF;
        END
        $$
        """
    )
    op.create_unique_constraint(
        "sepetler_musteri_oturum_id_key",
        "sepetler",
        ["musteri_oturum_id"],
    )
