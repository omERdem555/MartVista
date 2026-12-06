"""Limit order item quantities to the cart and API maximum.

Revision ID: af31d7c9e205
Revises: f0a7c12d9e64
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "af31d7c9e205"
down_revision: Union[str, Sequence[str], None] = "f0a7c12d9e64"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    existing = {
        constraint["name"]
        for constraint in sa.inspect(op.get_bind()).get_check_constraints(
            "siparis_kalemleri"
        )
    }
    for name in (
        "ck_siparis_kalemi_adet",
        "siparis_kalemleri_adet_check",
        "ck_siparis_kalemleri_adet",
    ):
        if name in existing:
            op.drop_constraint(name, "siparis_kalemleri", type_="check")
    op.create_check_constraint(
        "ck_siparis_kalemleri_adet",
        "siparis_kalemleri",
        "adet > 0 AND adet <= 99",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_siparis_kalemleri_adet", "siparis_kalemleri", type_="check"
    )
    op.drop_constraint(
        "ck_siparis_kalemi_adet", "siparis_kalemleri", type_="check"
    )
    op.create_check_constraint(
        "ck_siparis_kalemi_adet", "siparis_kalemleri", "adet > 0"
    )
