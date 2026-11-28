"""add cart and order tables

Revision ID: 69cc537fbc2f
Revises: 0abd18af5a4e
Create Date: 2026-08-26 15:02:59.898441

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa



# revision identifiers, used by Alembic.
revision: str = '69cc537fbc2f'
down_revision: Union[str, Sequence[str], None] = '0abd18af5a4e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'musteri_oturumlari',
        sa.Column('masa_oturum_id', sa.UUID(), nullable=False),
        sa.Column('oturum_anahtari_hash', sa.String(length=128), nullable=False),
        sa.Column('durum', sa.String(length=20), nullable=False),
        sa.Column('son_kullanma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['masa_oturum_id'], ['masa_oturumlari.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('oturum_anahtari_hash'),
        sa.CheckConstraint("durum IN ('AKTIF', 'SURE_DOLMUS', 'SONLANDIRILDI')", name='ck_musteri_oturumu_durum'),
    )
    op.create_table(
        'sepetler',
        sa.Column('musteri_oturum_id', sa.UUID(), nullable=False),
        sa.Column('durum', sa.String(length=20), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['musteri_oturum_id'], ['musteri_oturumlari.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('musteri_oturum_id'),
        sa.CheckConstraint("durum IN ('AKTIF', 'GONDERILDI', 'TERKEDILDI')", name='ck_sepet_durum'),
    )
    op.create_table(
        'sepet_kalemleri',
        sa.Column('sepet_id', sa.UUID(), nullable=False),
        sa.Column('urun_id', sa.UUID(), nullable=False),
        sa.Column('adet', sa.Integer(), nullable=False),
        sa.Column('musteri_notu', sa.Text(), nullable=True),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['sepet_id'], ['sepetler.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['urun_id'], ['urunler.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('sepet_id', 'urun_id'),
        sa.CheckConstraint('adet > 0', name='ck_sepet_kalemi_adet'),
    )
    op.create_table(
        'siparisler',
        sa.Column('masa_oturum_id', sa.UUID(), nullable=False),
        sa.Column('kaynak', sa.String(length=20), nullable=False),
        sa.Column('durum', sa.String(length=20), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['masa_oturum_id'], ['masa_oturumlari.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint("kaynak IN ('QR', 'GARSON')", name='ck_siparis_kaynak'),
        sa.CheckConstraint("durum IN ('YENI', 'HAZIRLANIYOR', 'HAZIR', 'TESLIM_EDILDI', 'IPTAL')", name='ck_siparis_durum'),
    )
    op.create_table(
        'siparis_kalemleri',
        sa.Column('siparis_id', sa.UUID(), nullable=False),
        sa.Column('urun_id', sa.UUID(), nullable=False),
        sa.Column('urun_adi', sa.String(length=150), nullable=False),
        sa.Column('birim_fiyat', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('adet', sa.Integer(), nullable=False),
        sa.Column('musteri_notu', sa.Text(), nullable=True),
        sa.Column('hazirlama_istasyonu_id', sa.UUID(), nullable=False),
        sa.Column('durum', sa.String(length=20), nullable=False),
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('olusturma_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('guncelleme_tarihi', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['siparis_id'], ['siparisler.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['urun_id'], ['urunler.id']),
        sa.ForeignKeyConstraint(['hazirlama_istasyonu_id'], ['hazirlama_istasyonlari.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.CheckConstraint('adet > 0', name='ck_siparis_kalemi_adet'),
        sa.CheckConstraint("durum IN ('YENI', 'HAZIRLANIYOR', 'HAZIR', 'TESLIM_EDILDI', 'IPTAL')", name='ck_siparis_kalemi_durum'),
    )


def downgrade() -> None:
    op.drop_table('siparis_kalemleri')
    op.drop_table('siparisler')
    op.drop_table('sepet_kalemleri')
    op.drop_table('sepetler')
    op.drop_table('musteri_oturumlari')