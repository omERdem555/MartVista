"""Bring the Alembic-created schema in line with Hafta 6 DDL.

Revision ID: f31a9d8b27c4
Revises: 69cc537fbc2f
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "f31a9d8b27c4"
down_revision: Union[str, Sequence[str], None] = "69cc537fbc2f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_MEVCUT_TABLOLAR = (
    "kategoriler",
    "hazirlama_istasyonlari",
    "urunler",
    "masalar",
    "masa_oturumlari",
    "musteri_oturumlari",
    "sepetler",
    "sepet_kalemleri",
    "siparisler",
    "siparis_kalemleri",
)


def _tarih_sutunlari() -> tuple:
    return (
        sa.Column(
            "olusturma_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "guncelleme_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.drop_column("hazirlama_istasyonlari", "silinme_tarihi")
    op.alter_column(
        "musteri_oturumlari",
        "son_kullanma_tarihi",
        existing_type=sa.DateTime(timezone=True),
        server_default=None,
    )
    for table_name in _MEVCUT_TABLOLAR:
        op.alter_column(
            table_name,
            "id",
            existing_type=postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
        )

    op.create_check_constraint(
        "ck_masa_oturumlari_kapanis_tarihi",
        "masa_oturumlari",
        "(durum = 'ACIK' AND kapanis_tarihi IS NULL) "
        "OR (durum = 'KAPALI' AND kapanis_tarihi IS NOT NULL)",
    )
    op.create_check_constraint(
        "ck_urunler_fiyat",
        "urunler",
        "fiyat >= 0",
    )
    op.create_check_constraint(
        "ck_siparis_kalemleri_birim_fiyat",
        "siparis_kalemleri",
        "birim_fiyat >= 0",
    )

    op.create_table(
        "urun_secenekleri",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("urun_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ad", sa.String(length=150), nullable=False),
        sa.Column(
            "ek_fiyat",
            sa.Numeric(precision=10, scale=2),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "aktif_mi",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("silinme_tarihi", sa.DateTime(timezone=True), nullable=True),
        *_tarih_sutunlari(),
        sa.CheckConstraint("ek_fiyat >= 0"),
        sa.ForeignKeyConstraint(["urun_id"], ["urunler.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "roller",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("kod", sa.String(length=20), nullable=False),
        sa.Column("ad", sa.String(length=100), nullable=False),
        sa.Column(
            "aktif_mi",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        *_tarih_sutunlari(),
        sa.CheckConstraint("kod IN ('GARSON', 'BAR', 'MUTFAK', 'KASA', 'YONETICI')"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("kod"),
    )
    op.create_table(
        "kullanicilar",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("kullanici_adi", sa.String(length=100), nullable=False),
        sa.Column("parola_hash", sa.String(length=255), nullable=False),
        sa.Column("ad_soyad", sa.String(length=150), nullable=False),
        sa.Column(
            "aktif_mi",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column("silinme_tarihi", sa.DateTime(timezone=True), nullable=True),
        *_tarih_sutunlari(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("kullanici_adi"),
    )
    op.create_table(
        "kullanici_rolleri",
        sa.Column("kullanici_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rol_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(["kullanici_id"], ["kullanicilar.id"]),
        sa.ForeignKeyConstraint(["rol_id"], ["roller.id"]),
        sa.PrimaryKeyConstraint("kullanici_id", "rol_id"),
    )
    op.create_table(
        "siparis_kalem_secenekleri",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "siparis_kalem_id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
        ),
        sa.Column(
            "urun_secenegi_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("secenek_adi", sa.String(length=150), nullable=False),
        sa.Column("ek_fiyat", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column(
            "olusturma_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("ek_fiyat >= 0"),
        sa.ForeignKeyConstraint(
            ["siparis_kalem_id"],
            ["siparis_kalemleri.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["urun_secenegi_id"], ["urun_secenekleri.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "hesap_istekleri",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("masa_oturum_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "talep_eden_musteri_oturum_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("durum", sa.String(length=20), nullable=False),
        sa.Column(
            "talep_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("isleme_tarihi", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "isleyen_kullanici_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.CheckConstraint("durum IN ('ISTENDI', 'ISLENDI', 'IPTAL')"),
        sa.CheckConstraint(
            "(durum = 'ISTENDI' AND isleme_tarihi IS NULL) "
            "OR (durum IN ('ISLENDI', 'IPTAL') AND isleme_tarihi IS NOT NULL)"
        ),
        sa.ForeignKeyConstraint(["isleyen_kullanici_id"], ["kullanicilar.id"]),
        sa.ForeignKeyConstraint(
            ["masa_oturum_id"],
            ["masa_oturumlari.id"],
        ),
        sa.ForeignKeyConstraint(
            ["talep_eden_musteri_oturum_id"],
            ["musteri_oturumlari.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "odemeler",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("masa_oturum_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "tahsil_eden_kullanici_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("yontem", sa.String(length=20), nullable=False),
        sa.Column("tutar", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("durum", sa.String(length=20), nullable=False),
        sa.Column(
            "odeme_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        *_tarih_sutunlari(),
        sa.CheckConstraint("yontem IN ('NAKIT', 'KART', 'DIGER')"),
        sa.CheckConstraint("tutar > 0"),
        sa.CheckConstraint("durum IN ('TAMAMLANDI', 'IPTAL', 'IADE')"),
        sa.ForeignKeyConstraint(
            ["masa_oturum_id"],
            ["masa_oturumlari.id"],
        ),
        sa.ForeignKeyConstraint(
            ["tahsil_eden_kullanici_id"],
            ["kullanicilar.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "bildirimler",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "alici_kullanici_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("olay_turu", sa.String(length=100), nullable=False),
        sa.Column(
            "icerik",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "okundu_mu",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "olusturma_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["alici_kullanici_id"],
            ["kullanicilar.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "denetim_kayitlari",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "islem_yapan_kullanici_id",
            postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("varlik_turu", sa.String(length=100), nullable=False),
        sa.Column("varlik_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("islem", sa.String(length=100), nullable=False),
        sa.Column(
            "eski_deger",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            "yeni_deger",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            "olusturma_tarihi",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["islem_yapan_kullanici_id"],
            ["kullanicilar.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index("idx_urunler_kategori", "urunler", ["kategori_id"])
    op.create_index(
        "idx_urunler_istasyon",
        "urunler",
        ["hazirlama_istasyonu_id"],
    )
    op.create_index(
        "idx_urunler_aktif",
        "urunler",
        ["aktif_mi"],
        postgresql_where=sa.text("aktif_mi = TRUE"),
    )
    op.create_index("idx_masa_oturumlari_masa", "masa_oturumlari", ["masa_id"])
    op.create_index(
        "idx_masa_oturumlari_durum",
        "masa_oturumlari",
        ["durum"],
    )
    op.create_index(
        "idx_musteri_oturumlari_masa_oturumu",
        "musteri_oturumlari",
        ["masa_oturum_id"],
    )
    op.create_index(
        "idx_musteri_oturumlari_son_kullanma",
        "musteri_oturumlari",
        ["son_kullanma_tarihi"],
    )
    op.create_index(
        "idx_sepet_kalemleri_sepet",
        "sepet_kalemleri",
        ["sepet_id"],
    )
    op.create_index(
        "idx_siparisler_masa_oturumu",
        "siparisler",
        ["masa_oturum_id"],
    )
    op.create_index("idx_siparisler_durum", "siparisler", ["durum"])
    op.create_index("idx_siparisler_tarih", "siparisler", ["olusturma_tarihi"])
    op.create_index("idx_siparisler_kaynak", "siparisler", ["kaynak"])
    op.create_index(
        "idx_siparis_kalemleri_siparis",
        "siparis_kalemleri",
        ["siparis_id"],
    )
    op.create_index(
        "idx_siparis_kalemleri_durum",
        "siparis_kalemleri",
        ["durum"],
    )
    op.create_index(
        "idx_siparis_kalemleri_istasyon_durum",
        "siparis_kalemleri",
        ["hazirlama_istasyonu_id", "durum"],
    )
    op.create_index(
        "idx_siparis_kalemleri_tarih",
        "siparis_kalemleri",
        ["olusturma_tarihi"],
    )
    op.create_index(
        "idx_hesap_istekleri_oturum",
        "hesap_istekleri",
        ["masa_oturum_id"],
    )
    op.create_index(
        "idx_hesap_istekleri_durum",
        "hesap_istekleri",
        ["durum"],
    )
    op.create_index("idx_odemeler_oturum", "odemeler", ["masa_oturum_id"])
    op.create_index("idx_odemeler_durum", "odemeler", ["durum"])
    op.create_index("idx_odemeler_tarih", "odemeler", ["olusturma_tarihi"])
    op.create_index(
        "idx_bildirimler_alici_okundu",
        "bildirimler",
        ["alici_kullanici_id", "okundu_mu"],
    )
    op.create_index(
        "idx_bildirimler_tarih",
        "bildirimler",
        ["olusturma_tarihi"],
    )
    op.create_index(
        "idx_denetim_varlik",
        "denetim_kayitlari",
        ["varlik_turu", "varlik_id"],
    )
    op.create_index(
        "idx_denetim_islem_yapan",
        "denetim_kayitlari",
        ["islem_yapan_kullanici_id"],
    )
    op.create_index(
        "idx_denetim_tarih",
        "denetim_kayitlari",
        ["olusturma_tarihi"],
    )

    op.execute(
        """
        INSERT INTO hazirlama_istasyonlari (kod, ad) VALUES
            ('DOGRUDAN', 'Doğrudan Teslim'),
            ('BAR', 'Bar'),
            ('MUTFAK', 'Mutfak')
        ON CONFLICT (kod) DO NOTHING
        """
    )
    op.execute(
        """
        INSERT INTO kategoriler (ad)
        SELECT veri.ad
        FROM (VALUES ('İçecekler'), ('Yiyecekler')) AS veri(ad)
        WHERE NOT EXISTS (
            SELECT 1 FROM kategoriler mevcut WHERE mevcut.ad = veri.ad
        )
        """
    )
    op.execute(
        """
        INSERT INTO masalar (numara, ad, kapasite) VALUES
            (1, 'Masa 1', 4),
            (2, 'Masa 2', 6),
            (3, 'Masa 3', 2)
        ON CONFLICT (numara) DO NOTHING
        """
    )
    op.execute(
        """
        INSERT INTO roller (kod, ad) VALUES
            ('GARSON', 'Garson'),
            ('BAR', 'Bar'),
            ('MUTFAK', 'Mutfak'),
            ('KASA', 'Kasa'),
            ('YONETICI', 'Yönetici')
        ON CONFLICT (kod) DO NOTHING
        """
    )
    op.execute(
        """
        INSERT INTO urunler (kategori_id, hazirlama_istasyonu_id, ad, fiyat)
        SELECT k.id, hi.id, 'Türk Kahvesi', 120.00
        FROM kategoriler k
        JOIN hazirlama_istasyonlari hi ON hi.kod = 'BAR'
        WHERE k.ad = 'İçecekler'
          AND NOT EXISTS (
              SELECT 1 FROM urunler mevcut
              WHERE mevcut.ad = 'Türk Kahvesi' AND mevcut.kategori_id = k.id
          )
        """
    )
    op.execute(
        """
        INSERT INTO urunler (kategori_id, hazirlama_istasyonu_id, ad, fiyat)
        SELECT k.id, hi.id, 'Van Balığı', 350.00
        FROM kategoriler k
        JOIN hazirlama_istasyonlari hi ON hi.kod = 'MUTFAK'
        WHERE k.ad = 'Yiyecekler'
          AND NOT EXISTS (
              SELECT 1 FROM urunler mevcut
              WHERE mevcut.ad = 'Van Balığı' AND mevcut.kategori_id = k.id
          )
        """
    )


def downgrade() -> None:
    for index_name, table_name in (
        ("idx_denetim_tarih", "denetim_kayitlari"),
        ("idx_denetim_islem_yapan", "denetim_kayitlari"),
        ("idx_denetim_varlik", "denetim_kayitlari"),
        ("idx_bildirimler_tarih", "bildirimler"),
        ("idx_bildirimler_alici_okundu", "bildirimler"),
        ("idx_odemeler_tarih", "odemeler"),
        ("idx_odemeler_durum", "odemeler"),
        ("idx_odemeler_oturum", "odemeler"),
        ("idx_hesap_istekleri_durum", "hesap_istekleri"),
        ("idx_hesap_istekleri_oturum", "hesap_istekleri"),
        ("idx_siparis_kalemleri_tarih", "siparis_kalemleri"),
        ("idx_siparis_kalemleri_istasyon_durum", "siparis_kalemleri"),
        ("idx_siparis_kalemleri_durum", "siparis_kalemleri"),
        ("idx_siparis_kalemleri_siparis", "siparis_kalemleri"),
        ("idx_siparisler_kaynak", "siparisler"),
        ("idx_siparisler_tarih", "siparisler"),
        ("idx_siparisler_durum", "siparisler"),
        ("idx_siparisler_masa_oturumu", "siparisler"),
        ("idx_sepet_kalemleri_sepet", "sepet_kalemleri"),
        ("idx_musteri_oturumlari_son_kullanma", "musteri_oturumlari"),
        ("idx_musteri_oturumlari_masa_oturumu", "musteri_oturumlari"),
        ("idx_masa_oturumlari_durum", "masa_oturumlari"),
        ("idx_masa_oturumlari_masa", "masa_oturumlari"),
        ("idx_urunler_aktif", "urunler"),
        ("idx_urunler_istasyon", "urunler"),
        ("idx_urunler_kategori", "urunler"),
    ):
        op.drop_index(index_name, table_name=table_name)

    op.drop_constraint(
        "ck_siparis_kalemleri_birim_fiyat",
        "siparis_kalemleri",
        type_="check",
    )
    op.drop_constraint("ck_urunler_fiyat", "urunler", type_="check")
    op.drop_constraint(
        "ck_masa_oturumlari_kapanis_tarihi",
        "masa_oturumlari",
        type_="check",
    )

    for table_name in (
        "denetim_kayitlari",
        "bildirimler",
        "odemeler",
        "hesap_istekleri",
        "siparis_kalem_secenekleri",
        "kullanici_rolleri",
        "kullanicilar",
        "roller",
        "urun_secenekleri",
    ):
        op.drop_table(table_name)

    op.add_column(
        "hazirlama_istasyonlari",
        sa.Column("silinme_tarihi", sa.DateTime(timezone=True), nullable=True),
    )
    op.alter_column(
        "musteri_oturumlari",
        "son_kullanma_tarihi",
        existing_type=sa.DateTime(timezone=True),
        server_default=sa.text("now()"),
    )
    for table_name in _MEVCUT_TABLOLAR:
        op.alter_column(
            table_name,
            "id",
            existing_type=postgresql.UUID(as_uuid=True),
            server_default=None,
        )
