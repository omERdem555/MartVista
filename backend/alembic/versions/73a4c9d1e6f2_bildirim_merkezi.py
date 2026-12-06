"""Complete persistent staff notifications."""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "73a4c9d1e6f2"
down_revision: Union[str, Sequence[str], None] = "c4e8a17b6d20"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "bildirimler",
        sa.Column(
            "uretici_kullanici_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("kullanicilar.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "bildirimler",
        sa.Column(
            "uretici_turu",
            sa.String(length=20),
            server_default="SISTEM",
            nullable=False,
        ),
    )
    op.add_column(
        "bildirimler",
        sa.Column(
            "olay_id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
    )
    op.add_column(
        "bildirimler",
        sa.Column("baslik", sa.String(length=150), nullable=True),
    )
    op.add_column(
        "bildirimler",
        sa.Column("mesaj", sa.Text(), nullable=True),
    )
    op.add_column(
        "bildirimler",
        sa.Column("kaynak_varlik_turu", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "bildirimler",
        sa.Column(
            "kaynak_varlik_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
    )
    op.add_column(
        "bildirimler",
        sa.Column(
            "okundu_tarihi",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )
    op.execute(
        "UPDATE bildirimler "
        "SET baslik = COALESCE(icerik->>'baslik', 'Bildirim'), "
        "mesaj = COALESCE(icerik->>'mesaj', icerik->>'message', ''), "
        "okundu_tarihi = CASE WHEN okundu_mu THEN olusturma_tarihi ELSE NULL END"
    )
    op.alter_column("bildirimler", "baslik", nullable=False)
    op.alter_column("bildirimler", "mesaj", nullable=False)
    op.create_unique_constraint(
        "uq_bildirimler_olay_alici",
        "bildirimler",
        ["olay_id", "alici_kullanici_id"],
    )
    op.create_index(
        "idx_bildirimler_alici_tarih",
        "bildirimler",
        ["alici_kullanici_id", "olusturma_tarihi"],
    )


def downgrade() -> None:
    op.drop_index("idx_bildirimler_alici_tarih", table_name="bildirimler")
    op.drop_constraint(
        "uq_bildirimler_olay_alici",
        "bildirimler",
        type_="unique",
    )
    for column in (
        "okundu_tarihi",
        "kaynak_varlik_id",
        "kaynak_varlik_turu",
        "mesaj",
        "baslik",
        "olay_id",
        "uretici_turu",
        "uretici_kullanici_id",
    ):
        op.drop_column("bildirimler", column)
