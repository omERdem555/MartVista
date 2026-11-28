"""add category and product tables

Revision ID: 2c80e73898f8
Revises: 2d2d237c618f
Create Date: 2026-08-26 14:14:03.493808

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



# revision identifiers, used by Alembic.
revision: str = '2c80e73898f8'
down_revision: Union[str, Sequence[str], None] = '2d2d237c618f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'kategoriler',
        sa.Column('ad', sa.String(length=100), nullable=False),
        sa.Column('aktif_mi', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('silinme_tarihi', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_table(
        'urunler',
        sa.Column('kategori_id', sa.UUID(), nullable=False),
        sa.Column('ad', sa.String(length=150), nullable=False),
        sa.Column('aciklama', sa.Text(), nullable=True),
        sa.Column('fiyat', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('aktif_mi', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('silinme_tarihi', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['kategori_id'], ['kategoriler.id']),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('urunler')
    op.drop_table('kategoriler')