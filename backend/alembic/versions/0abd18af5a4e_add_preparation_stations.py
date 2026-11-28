"""add preparation stations

Revision ID: 0abd18af5a4e
Revises: 2c80e73898f8
Create Date: 2026-08-26 14:47:22.378085

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



# revision identifiers, used by Alembic.
revision: str = '0abd18af5a4e'
down_revision: Union[str, Sequence[str], None] = '2c80e73898f8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'hazirlama_istasyonlari',
        sa.Column('kod', sa.String(length=20), nullable=False),
        sa.Column('ad', sa.String(length=100), nullable=False),
        sa.Column('aktif_mi', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('silinme_tarihi', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('kod'),
        sa.CheckConstraint("kod IN ('DOGRUDAN', 'BAR', 'MUTFAK')", name='ck_hazirlama_istasyonu_kod'),
    )
    op.add_column(
        'urunler',
        sa.Column('hazirlama_istasyonu_id', sa.UUID(), nullable=False),
    )
    op.create_foreign_key(
        None,
        'urunler',
        'hazirlama_istasyonlari',
        ['hazirlama_istasyonu_id'],
        ['id'],
    )


def downgrade() -> None:
    op.drop_constraint(None, 'urunler', type_='foreignkey')
    op.drop_column('urunler', 'hazirlama_istasyonu_id')
    op.drop_table('hazirlama_istasyonlari')