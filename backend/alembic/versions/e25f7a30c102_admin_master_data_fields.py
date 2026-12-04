"""Add category ordering and table area fields for administration."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e25f7a30c102"
down_revision: Union[str, Sequence[str], None] = "c94ab12f7e31"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "kategoriler",
        sa.Column(
            "sira",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_kategoriler_sira",
        "kategoriler",
        "sira >= 0",
    )
    op.create_index(
        "idx_kategoriler_sira",
        "kategoriler",
        ["sira", "ad"],
    )
    op.add_column(
        "masalar",
        sa.Column("bolge", sa.String(length=100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("masalar", "bolge")
    op.drop_index("idx_kategoriler_sira", table_name="kategoriler")
    op.drop_constraint(
        "ck_kategoriler_sira",
        "kategoriler",
        type_="check",
    )
    op.drop_column("kategoriler", "sira")
