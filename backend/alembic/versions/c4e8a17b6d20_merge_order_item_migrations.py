"""Merge order item change request and quantity migrations."""
from typing import Sequence, Union


revision: str = "c4e8a17b6d20"
down_revision: Union[str, Sequence[str], None] = (
    "af31d7c9e205",
    "b7a91c4d2e60",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
