CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE kategoriler (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ad VARCHAR(100) NOT NULL,
    sira INTEGER NOT NULL DEFAULT 0 CHECK (sira >= 0),
    aktif_mi BOOLEAN NOT NULL DEFAULT TRUE,
    silinme_tarihi TIMESTAMPTZ,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_kategoriler_sira
    ON kategoriler(sira, ad);

CREATE TABLE hazirlama_istasyonlari (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kod VARCHAR(20) NOT NULL UNIQUE
        CHECK (kod IN ('DOGRUDAN', 'BAR', 'MUTFAK')),
    ad VARCHAR(100) NOT NULL,
    aktif_mi BOOLEAN NOT NULL DEFAULT TRUE,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE urunler (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kategori_id UUID NOT NULL REFERENCES kategoriler(id),
    hazirlama_istasyonu_id UUID NOT NULL REFERENCES hazirlama_istasyonlari(id),
    ad VARCHAR(150) NOT NULL,
    aciklama TEXT,
    fiyat NUMERIC(10,2) NOT NULL CHECK (fiyat >= 0),
    aktif_mi BOOLEAN NOT NULL DEFAULT TRUE,
    silinme_tarihi TIMESTAMPTZ,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE urun_secenekleri (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    urun_id UUID NOT NULL REFERENCES urunler(id),
    ad VARCHAR(150) NOT NULL,
    ek_fiyat NUMERIC(10,2) NOT NULL DEFAULT 0 CHECK (ek_fiyat >= 0),
    aktif_mi BOOLEAN NOT NULL DEFAULT TRUE,
    silinme_tarihi TIMESTAMPTZ,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE masalar (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    numara INTEGER NOT NULL UNIQUE CHECK (numara > 0),
    ad VARCHAR(50) NOT NULL,
    bolge VARCHAR(100),
    kapasite SMALLINT NOT NULL CHECK (kapasite > 0),
    aktif_mi BOOLEAN NOT NULL DEFAULT FALSE,
    silinme_tarihi TIMESTAMPTZ,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE masa_oturumlari (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    masa_id UUID NOT NULL REFERENCES masalar(id),
    durum VARCHAR(20) NOT NULL CHECK (durum IN ('ACIK', 'KAPALI')),
    acilis_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    kapanis_tarihi TIMESTAMPTZ,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (
        (durum = 'ACIK' AND kapanis_tarihi IS NULL)
        OR (durum = 'KAPALI' AND kapanis_tarihi IS NOT NULL)
    )
);

CREATE UNIQUE INDEX uq_bir_acik_masa_oturumu
    ON masa_oturumlari(masa_id)
    WHERE durum = 'ACIK';

CREATE TABLE musteri_oturumlari (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    masa_oturum_id UUID NOT NULL REFERENCES masa_oturumlari(id),
    oturum_anahtari_hash VARCHAR(128) NOT NULL UNIQUE,
    durum VARCHAR(20) NOT NULL
        CHECK (durum IN ('AKTIF', 'SURE_DOLMUS', 'SONLANDIRILDI')),
    son_kullanma_tarihi TIMESTAMPTZ NOT NULL,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE sepetler (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    musteri_oturum_id UUID NOT NULL UNIQUE REFERENCES musteri_oturumlari(id),
    durum VARCHAR(20) NOT NULL
        CHECK (durum IN ('AKTIF', 'GONDERILDI', 'TERKEDILDI')),
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE sepet_kalemleri (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sepet_id UUID NOT NULL REFERENCES sepetler(id) ON DELETE CASCADE,
    urun_id UUID NOT NULL REFERENCES urunler(id),
    adet INTEGER NOT NULL CHECK (adet > 0),
    musteri_notu TEXT,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE sepet_kalem_secenekleri (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sepet_kalemi_id UUID NOT NULL
        REFERENCES sepet_kalemleri(id) ON DELETE CASCADE,
    urun_secenegi_id UUID NOT NULL REFERENCES urun_secenekleri(id),
    secenek_adi VARCHAR(150) NOT NULL,
    ek_fiyat NUMERIC(10,2) NOT NULL CHECK (ek_fiyat >= 0),
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (sepet_kalemi_id, urun_secenegi_id)
);

CREATE TABLE roller (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kod VARCHAR(20) NOT NULL UNIQUE
        CHECK (kod IN ('GARSON', 'BAR', 'MUTFAK', 'KASA', 'YONETICI', 'MUDUR')),
    ad VARCHAR(100) NOT NULL,
    aktif_mi BOOLEAN NOT NULL DEFAULT TRUE,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE kullanicilar (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kullanici_adi VARCHAR(100) NOT NULL UNIQUE,
    parola_hash VARCHAR(255) NOT NULL,
    ad_soyad VARCHAR(150) NOT NULL,
    aktif_mi BOOLEAN NOT NULL DEFAULT TRUE,
    onay_bekliyor BOOLEAN NOT NULL DEFAULT FALSE,
    silinme_tarihi TIMESTAMPTZ,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE kullanici_rolleri (
    kullanici_id UUID NOT NULL REFERENCES kullanicilar(id),
    rol_id UUID NOT NULL REFERENCES roller(id),
    PRIMARY KEY (kullanici_id, rol_id)
);

CREATE TABLE masa_acilma_istekleri (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    masa_id UUID NOT NULL REFERENCES masalar(id),
    durum VARCHAR(20) NOT NULL DEFAULT 'BEKLIYOR'
        CHECK (durum IN ('BEKLIYOR', 'ONAYLANDI', 'REDDEDILDI')),
    karar_veren_kullanici_id UUID REFERENCES kullanicilar(id),
    karar_tarihi TIMESTAMPTZ,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_bekleyen_masa_acilma_istegi
    ON masa_acilma_istekleri(masa_id)
    WHERE durum = 'BEKLIYOR';

CREATE INDEX idx_masa_acilma_istekleri_durum_tarih
    ON masa_acilma_istekleri(durum, olusturma_tarihi);

CREATE TABLE siparisler (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    masa_oturum_id UUID NOT NULL REFERENCES masa_oturumlari(id),
    musteri_oturum_id UUID REFERENCES musteri_oturumlari(id),
    kaynak VARCHAR(20) NOT NULL CHECK (kaynak IN ('QR', 'GARSON')),
    durum VARCHAR(20) NOT NULL
        CHECK (durum IN ('YENI', 'HAZIRLANIYOR', 'HAZIR', 'TESLIM_EDILDI', 'IPTAL')),
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE siparis_kalemleri (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    siparis_id UUID NOT NULL REFERENCES siparisler(id) ON DELETE CASCADE,
    urun_id UUID NOT NULL REFERENCES urunler(id),
    urun_adi VARCHAR(150) NOT NULL,
    birim_fiyat NUMERIC(10,2) NOT NULL CHECK (birim_fiyat >= 0),
    adet INTEGER NOT NULL CHECK (adet > 0),
    musteri_notu TEXT,
    hazirlama_istasyonu_id UUID NOT NULL REFERENCES hazirlama_istasyonlari(id),
    durum VARCHAR(20) NOT NULL
        CHECK (durum IN ('YENI', 'HAZIRLANIYOR', 'HAZIR', 'TESLIM_EDILDI', 'IPTAL')),
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE siparis_kalem_secenekleri (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    siparis_kalem_id UUID NOT NULL REFERENCES siparis_kalemleri(id) ON DELETE CASCADE,
    urun_secenegi_id UUID REFERENCES urun_secenekleri(id),
    secenek_adi VARCHAR(150) NOT NULL,
    ek_fiyat NUMERIC(10,2) NOT NULL CHECK (ek_fiyat >= 0),
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE hesap_istekleri (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    masa_oturum_id UUID NOT NULL REFERENCES masa_oturumlari(id),
    talep_eden_musteri_oturum_id UUID REFERENCES musteri_oturumlari(id),
    durum VARCHAR(20) NOT NULL CHECK (durum IN ('ISTENDI', 'ISLENDI', 'IPTAL')),
    talep_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    isleme_tarihi TIMESTAMPTZ,
    isleyen_kullanici_id UUID REFERENCES kullanicilar(id),
    CHECK (
        (durum = 'ISTENDI' AND isleme_tarihi IS NULL)
        OR (durum IN ('ISLENDI', 'IPTAL') AND isleme_tarihi IS NOT NULL)
    )
);

CREATE TABLE odemeler (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    masa_oturum_id UUID NOT NULL REFERENCES masa_oturumlari(id),
    tahsil_eden_kullanici_id UUID REFERENCES kullanicilar(id),
    yontem VARCHAR(20) NOT NULL CHECK (yontem IN ('NAKIT', 'KART', 'DIGER')),
    tutar NUMERIC(10,2) NOT NULL CHECK (tutar > 0),
    durum VARCHAR(20) NOT NULL
        CHECK (durum IN ('TAMAMLANDI', 'IPTAL', 'IADE')),
    odeme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    guncelleme_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE bildirimler (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    alici_kullanici_id UUID REFERENCES kullanicilar(id),
    olay_turu VARCHAR(100) NOT NULL,
    icerik JSONB NOT NULL DEFAULT '{}'::JSONB,
    okundu_mu BOOLEAN NOT NULL DEFAULT FALSE,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE denetim_kayitlari (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    islem_yapan_kullanici_id UUID REFERENCES kullanicilar(id),
    varlik_turu VARCHAR(100) NOT NULL,
    varlik_id UUID NOT NULL,
    islem VARCHAR(100) NOT NULL,
    eski_deger JSONB,
    yeni_deger JSONB,
    olusturma_tarihi TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_urunler_kategori ON urunler(kategori_id);
CREATE INDEX idx_urunler_istasyon ON urunler(hazirlama_istasyonu_id);
CREATE INDEX idx_urunler_aktif ON urunler(aktif_mi) WHERE aktif_mi = TRUE;
CREATE INDEX idx_masa_oturumlari_masa ON masa_oturumlari(masa_id);
CREATE INDEX idx_masa_oturumlari_durum ON masa_oturumlari(durum);
CREATE INDEX idx_musteri_oturumlari_masa_oturumu ON musteri_oturumlari(masa_oturum_id);
CREATE INDEX idx_musteri_oturumlari_son_kullanma ON musteri_oturumlari(son_kullanma_tarihi);
CREATE INDEX idx_sepet_kalemleri_sepet ON sepet_kalemleri(sepet_id);
CREATE INDEX idx_siparisler_masa_oturumu ON siparisler(masa_oturum_id);
CREATE INDEX idx_siparisler_musteri_oturumu ON siparisler(musteri_oturum_id);
CREATE INDEX idx_siparisler_durum ON siparisler(durum);
CREATE INDEX idx_siparisler_tarih ON siparisler(olusturma_tarihi);
CREATE INDEX idx_siparisler_kaynak ON siparisler(kaynak);
CREATE INDEX idx_siparis_kalemleri_siparis ON siparis_kalemleri(siparis_id);
CREATE INDEX idx_siparis_kalemleri_durum ON siparis_kalemleri(durum);
CREATE INDEX idx_siparis_kalemleri_istasyon_durum
    ON siparis_kalemleri(hazirlama_istasyonu_id, durum);
CREATE INDEX idx_siparis_kalemleri_tarih ON siparis_kalemleri(olusturma_tarihi);
CREATE INDEX idx_hesap_istekleri_oturum ON hesap_istekleri(masa_oturum_id);
CREATE INDEX idx_hesap_istekleri_durum ON hesap_istekleri(durum);
CREATE INDEX idx_odemeler_oturum ON odemeler(masa_oturum_id);
CREATE INDEX idx_odemeler_durum ON odemeler(durum);
CREATE INDEX idx_odemeler_tarih ON odemeler(olusturma_tarihi);
CREATE INDEX idx_bildirimler_alici_okundu ON bildirimler(alici_kullanici_id, okundu_mu);
CREATE INDEX idx_bildirimler_tarih ON bildirimler(olusturma_tarihi);
CREATE INDEX idx_denetim_varlik ON denetim_kayitlari(varlik_turu, varlik_id);
CREATE INDEX idx_denetim_islem_yapan ON denetim_kayitlari(islem_yapan_kullanici_id);
CREATE INDEX idx_denetim_tarih ON denetim_kayitlari(olusturma_tarihi);

INSERT INTO hazirlama_istasyonlari (kod, ad) VALUES
    ('DOGRUDAN', 'Doğrudan Teslim'),
    ('BAR', 'Bar'),
    ('MUTFAK', 'Mutfak');

INSERT INTO kategoriler (ad) VALUES
    ('İçecekler'),
    ('Yiyecekler');

INSERT INTO masalar (numara, ad, kapasite) VALUES
    (1, 'Masa 1', 4),
    (2, 'Masa 2', 6),
    (3, 'Masa 3', 2);

INSERT INTO roller (kod, ad) VALUES
    ('GARSON', 'Garson'),
    ('BAR', 'Bar'),
    ('MUTFAK', 'Mutfak'),
    ('KASA', 'Kasa'),
    ('YONETICI', 'Yönetici'),
    ('MUDUR', 'Operasyon Müdürü');

INSERT INTO urunler (kategori_id, hazirlama_istasyonu_id, ad, fiyat)
SELECT k.id, hi.id, 'Türk Kahvesi', 120.00
FROM kategoriler k
JOIN hazirlama_istasyonlari hi ON hi.kod = 'BAR'
WHERE k.ad = 'İçecekler';

INSERT INTO urunler (kategori_id, hazirlama_istasyonu_id, ad, fiyat)
SELECT k.id, hi.id, 'Van Balığı', 350.00
FROM kategoriler k
JOIN hazirlama_istasyonlari hi ON hi.kod = 'MUTFAK'
WHERE k.ad = 'Yiyecekler';
