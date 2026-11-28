# 5. Hafta - ER Diyagramı

ER diyagramı, PostgreSQL betiğindeki 19 tabloyu ve tablolar arasındaki yabancı anahtar ilişkilerini gösterir.

```mermaid
erDiagram
    KATEGORILER {
        UUID id PK
        VARCHAR ad
        BOOLEAN aktif_mi
        TIMESTAMPTZ silinme_tarihi
    }
    HAZIRLAMA_ISTASYONLARI {
        UUID id PK
        VARCHAR kod UK
        VARCHAR ad
        BOOLEAN aktif_mi
    }
    URUNLER {
        UUID id PK
        UUID kategori_id FK
        UUID hazirlama_istasyonu_id FK
        VARCHAR ad
        NUMERIC fiyat
        BOOLEAN aktif_mi
    }
    URUN_SECENEKLERI {
        UUID id PK
        UUID urun_id FK
        VARCHAR ad
        NUMERIC ek_fiyat
        BOOLEAN aktif_mi
    }
    MASALAR {
        UUID id PK
        INTEGER numara UK
        VARCHAR ad
        SMALLINT kapasite
        BOOLEAN aktif_mi
    }
    MASA_OTURUMLARI {
        UUID id PK
        UUID masa_id FK
        VARCHAR durum
        TIMESTAMPTZ acilis_tarihi
        TIMESTAMPTZ kapanis_tarihi
    }
    MUSTERI_OTURUMLARI {
        UUID id PK
        UUID masa_oturum_id FK
        VARCHAR oturum_anahtari_hash UK
        VARCHAR durum
        TIMESTAMPTZ son_kullanma_tarihi
    }
    SEPETLER {
        UUID id PK
        UUID musteri_oturum_id FK UK
        VARCHAR durum
    }
    SEPET_KALEMLERI {
        UUID id PK
        UUID sepet_id FK
        UUID urun_id FK
        INTEGER adet
        TEXT musteri_notu
    }
    ROLLER {
        UUID id PK
        VARCHAR kod UK
        VARCHAR ad
        BOOLEAN aktif_mi
    }
    KULLANICILAR {
        UUID id PK
        VARCHAR kullanici_adi UK
        VARCHAR parola_hash
        VARCHAR ad_soyad
        BOOLEAN aktif_mi
    }
    KULLANICI_ROLLERI {
        UUID kullanici_id PK_FK
        UUID rol_id PK_FK
    }
    SIPARISLER {
        UUID id PK
        UUID masa_oturum_id FK
        VARCHAR kaynak
        VARCHAR durum
        TIMESTAMPTZ olusturma_tarihi
    }
    SIPARIS_KALEMLERI {
        UUID id PK
        UUID siparis_id FK
        UUID urun_id FK
        UUID hazirlama_istasyonu_id FK
        VARCHAR urun_adi
        NUMERIC birim_fiyat
        INTEGER adet
        VARCHAR durum
    }
    SIPARIS_KALEM_SECENEKLERI {
        UUID id PK
        UUID siparis_kalem_id FK
        UUID urun_secenegi_id FK
        VARCHAR secenek_adi
        NUMERIC ek_fiyat
    }
    HESAP_ISTEKLERI {
        UUID id PK
        UUID masa_oturum_id FK
        UUID talep_eden_musteri_oturum_id FK
        VARCHAR durum
        TIMESTAMPTZ talep_tarihi
        UUID isleyen_kullanici_id FK
    }
    ODEMELER {
        UUID id PK
        UUID masa_oturum_id FK
        UUID tahsil_eden_kullanici_id FK
        VARCHAR yontem
        NUMERIC tutar
        VARCHAR durum
    }
    BILDIRIMLER {
        UUID id PK
        UUID alici_kullanici_id FK
        VARCHAR olay_turu
        JSONB icerik
        BOOLEAN okundu_mu
    }
    DENETIM_KAYITLARI {
        UUID id PK
        UUID islem_yapan_kullanici_id FK
        VARCHAR varlik_turu
        UUID varlik_id
        VARCHAR islem
        JSONB eski_deger
        JSONB yeni_deger
    }

    KATEGORILER ||--o{ URUNLER : kategori_icerir
    HAZIRLAMA_ISTASYONLARI ||--o{ URUNLER : urunu_hazirlar
    URUNLER ||--o{ URUN_SECENEKLERI : secenek_sunar
    MASALAR ||--o{ MASA_OTURUMLARI : oturum_olusturur
    MASA_OTURUMLARI ||--o{ MUSTERI_OTURUMLARI : cihaza_acilir
    MUSTERI_OTURUMLARI ||--o| SEPETLER : sepeti_sahiplenir
    SEPETLER ||--o{ SEPET_KALEMLERI : kalem_icerir
    URUNLER ||--o{ SEPET_KALEMLERI : sepete_eklenir
    ROLLER ||--o{ KULLANICI_ROLLERI : role_sahiptir
    KULLANICILAR ||--o{ KULLANICI_ROLLERI : role_atanir
    MASA_OTURUMLARI ||--o{ SIPARISLER : siparis_alir
    SIPARISLER ||--o{ SIPARIS_KALEMLERI : kalem_icerir
    URUNLER ||--o{ SIPARIS_KALEMLERI : siparis_edilir
    HAZIRLAMA_ISTASYONLARI ||--o{ SIPARIS_KALEMLERI : kalemi_hazirlar
    SIPARIS_KALEMLERI ||--o{ SIPARIS_KALEM_SECENEKLERI : secenek_icerir
    URUN_SECENEKLERI o|--o{ SIPARIS_KALEM_SECENEKLERI : kayitta_secilir
    MASA_OTURUMLARI ||--o{ HESAP_ISTEKLERI : hesap_ister
    MUSTERI_OTURUMLARI o|--o{ HESAP_ISTEKLERI : talep_eder
    KULLANICILAR o|--o{ HESAP_ISTEKLERI : talebi_isler
    MASA_OTURUMLARI ||--o{ ODEMELER : odeme_alir
    KULLANICILAR o|--o{ ODEMELER : tahsil_eder
    KULLANICILAR o|--o{ BILDIRIMLER : bildirim_alir
    KULLANICILAR o|--o{ DENETIM_KAYITLARI : islem_yapar
```
