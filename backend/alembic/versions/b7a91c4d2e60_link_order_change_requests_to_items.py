"""Link customer change requests to their order item."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "b7a91c4d2e60"
down_revision: Union[str, Sequence[str], None] = "f0a7c12d9e64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "siparis_degisiklik_istekleri",
        sa.Column("siparis_kalemi_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_siparis_degisiklik_istekleri_siparis_kalemi",
        "siparis_degisiklik_istekleri",
        "siparis_kalemleri",
        ["siparis_kalemi_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "idx_siparis_degisiklik_istekleri_kalem",
        "siparis_degisiklik_istekleri",
        ["siparis_kalemi_id"],
    )
    op.execute(
        sa.text(
            """
            UPDATE siparis_degisiklik_istekleri AS istek
            SET siparis_kalemi_id = (
                SELECT kalem.id
                FROM siparis_kalemleri AS kalem
                WHERE kalem.siparis_id = istek.siparis_id
                LIMIT 1
            )
            WHERE istek.siparis_kalemi_id IS NULL
              AND (
                SELECT count(*)
                FROM siparis_kalemleri AS kalem
                WHERE kalem.siparis_id = istek.siparis_id
              ) = 1
            """
        )
    )


def downgrade() -> None:
    op.drop_index(
        "idx_siparis_degisiklik_istekleri_kalem",
        table_name="siparis_degisiklik_istekleri",
    )
    op.drop_constraint(
        "fk_siparis_degisiklik_istekleri_siparis_kalemi",
        "siparis_degisiklik_istekleri",
        type_="foreignkey",
    )
    op.drop_column("siparis_degisiklik_istekleri", "siparis_kalemi_id")
