"""add tables table

Revision ID: 2d2d237c618f
Revises: 4e8958427e7e
Create Date: 2026-08-26 13:42:04.116826

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



# revision identifiers, used by Alembic.
revision: str = '2d2d237c618f'
down_revision: Union[str, Sequence[str], None] = '4e8958427e7e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'masalar',
        sa.Column('numara', sa.Integer(), nullable=False),
        sa.Column('ad', sa.String(length=50), nullable=False),
        sa.Column('kapasite', sa.SmallInteger(), nullable=False),
        sa.Column('aktif_mi', sa.Boolean(), server_default='true', nullable=False),
        sa.Column('silinme_tarihi', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('numara'),
        sa.CheckConstraint('numara > 0', name='ck_masalar_numara'),
        sa.CheckConstraint('kapasite > 0', name='ck_masalar_kapasite'),
    )

    op.create_table(
        'masa_oturumlari',
        sa.Column('masa_id', sa.UUID(), nullable=False),
        sa.Column('durum', sa.String(length=20), nullable=False),
        sa.Column('acilis_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('kapanis_tarihi', sa.DateTime(timezone=True), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['masa_id'], ['masalar.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("durum IN ('ACIK', 'KAPALI')", name='ck_masa_oturumu_durum'),
    )
    op.create_index(
        'uq_bir_acik_masa_oturumu',
        'masa_oturumlari',
        ['masa_id'],
        unique=True,
        postgresql_where=sa.text("durum = 'ACIK'"),
    )


def downgrade() -> None:
    op.drop_table('masa_oturumlari')
    op.drop_table('masalar')