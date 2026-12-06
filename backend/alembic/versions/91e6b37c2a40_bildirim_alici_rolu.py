"""Scope notifications to the receiving staff role."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "91e6b37c2a40"
down_revision: Union[str, Sequence[str], None] = "73a4c9d1e6f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint(
        "uq_bildirimler_olay_alici",
        "bildirimler",
        type_="unique",
    )
    op.add_column(
        "bildirimler",
        sa.Column("alici_rol_kodu", sa.String(length=20), nullable=True),
    )
    op.create_unique_constraint(
        "uq_bildirimler_olay_alici_rol",
        "bildirimler",
        ["olay_id", "alici_kullanici_id", "alici_rol_kodu"],
    )
    op.create_index(
        "idx_bildirimler_alici_rol_okundu",
        "bildirimler",
        ["alici_kullanici_id", "alici_rol_kodu", "okundu_mu"],
    )


def downgrade() -> None:
    op.drop_index("idx_bildirimler_alici_rol_okundu", table_name="bildirimler")
    op.drop_constraint(
        "uq_bildirimler_olay_alici_rol",
        "bildirimler",
        type_="unique",
    )
    op.drop_column("bildirimler", "alici_rol_kodu")
    op.create_unique_constraint(
        "uq_bildirimler_olay_alici",
        "bildirimler",
        ["olay_id", "alici_kullanici_id"],
    )
