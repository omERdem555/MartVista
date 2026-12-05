"""Add pending administrator approval for public account requests."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a187c9e64d20"
down_revision: Union[str, Sequence[str], None] = "f84d19a3b762"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "kullanicilar",
        sa.Column(
            "onay_bekliyor",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("kullanicilar", "onay_bekliyor")
