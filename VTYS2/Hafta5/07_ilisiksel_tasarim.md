# İlişkisel Veritabanı Tasarımı

Aşağıdaki tasarım, [08_veritabani_olusturma.sql](/C:/Users/omere/Desktop/MartıVista/MartıVista/VTYS2/Hafta6/08_veritabani_olusturma.sql) dosyasındaki PostgreSQL tablolarına birebir karşılık gelir.

## 1. kategoriler

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| ad | VARCHAR(100) | - | `NOT NULL` |
| aktif_mi | BOOLEAN | - | `NOT NULL`, varsayılan `TRUE` |
| silinme_tarihi | TIMESTAMPTZ | - | Soft delete |
| olusturma_tarihi | TIMESTAMPTZ | - | `NOT NULL`, varsayılan `NOW()` |
| guncelleme_tarihi | TIMESTAMPTZ | - | `NOT NULL`, varsayılan `NOW()` |

## 2. hazirlama_istasyonlari

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| kod | VARCHAR(20) | Benzersiz | `DOGRUDAN`, `BAR`, `MUTFAK` |
| ad | VARCHAR(100) | - | `NOT NULL` |
| aktif_mi | BOOLEAN | - | Varsayılan `TRUE` |
| olusturma_tarihi | TIMESTAMPTZ | - | Varsayılan `NOW()` |
| guncelleme_tarihi | TIMESTAMPTZ | - | Varsayılan `NOW()` |

## 3. urunler

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| kategori_id | UUID | kategoriler(id) | `NOT NULL`, yabancı anahtar |
| hazirlama_istasyonu_id | UUID | hazirlama_istasyonlari(id) | `NOT NULL`, yabancı anahtar |
| ad | VARCHAR(150) | - | `NOT NULL` |
| aciklama | TEXT | - | İsteğe bağlı |
| fiyat | NUMERIC(10,2) | - | `NOT NULL`, `fiyat >= 0` |
| aktif_mi | BOOLEAN | - | Varsayılan `TRUE` |
| silinme_tarihi | TIMESTAMPTZ | - | Soft delete |

İndeksler: kategori_id, hazirlama_istasyonu_id ve aktif_mi.

## 4. urun_secenekleri

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| urun_id | UUID | urunler(id) | `NOT NULL`, yabancı anahtar |
| ad | VARCHAR(150) | - | `NOT NULL` |
| ek_fiyat | NUMERIC(10,2) | - | `NOT NULL`, varsayılan `0`, `ek_fiyat >= 0` |
| aktif_mi | BOOLEAN | - | Varsayılan `TRUE` |
| silinme_tarihi | TIMESTAMPTZ | - | Soft delete |

## 5. masalar

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| numara | INTEGER | Benzersiz | `NOT NULL`, `numara > 0` |
| ad | VARCHAR(50) | - | `NOT NULL` |
| kapasite | SMALLINT | - | `NOT NULL`, `kapasite > 0` |
| aktif_mi | BOOLEAN | - | Varsayılan `TRUE` |
| silinme_tarihi | TIMESTAMPTZ | - | Soft delete |

## 6. masa_oturumlari

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| masa_id | UUID | masalar(id) | `NOT NULL`, yabancı anahtar |
| durum | VARCHAR(20) | - | `ACIK` veya `KAPALI` |
| acilis_tarihi | TIMESTAMPTZ | - | Varsayılan `NOW()` |
| kapanis_tarihi | TIMESTAMPTZ | - | Açık oturumda boş, kapalı oturumda dolu |

Bir masa için aynı anda tek açık oturum kısmi benzersiz indeks ile sağlanır.

## 7. musteri_oturumlari

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| masa_oturum_id | UUID | masa_oturumlari(id) | `NOT NULL`, yabancı anahtar |
| oturum_anahtari_hash | VARCHAR(128) | Benzersiz | `NOT NULL` |
| durum | VARCHAR(20) | - | `AKTIF`, `SURE_DOLMUS`, `SONLANDIRILDI` |
| son_kullanma_tarihi | TIMESTAMPTZ | - | `NOT NULL` |

## 8. sepetler

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| musteri_oturum_id | UUID | musteri_oturumlari(id) | `NOT NULL`, benzersiz yabancı anahtar |
| durum | VARCHAR(20) | - | `AKTIF`, `GONDERILDI`, `TERKEDILDI` |

## 9. sepet_kalemleri

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| sepet_id | UUID | sepetler(id) | `NOT NULL`, CASCADE silme |
| urun_id | UUID | urunler(id) | `NOT NULL`, yabancı anahtar |
| adet | INTEGER | - | `NOT NULL`, `adet > 0` |
| musteri_notu | TEXT | - | İsteğe bağlı |

`UNIQUE(sepet_id, urun_id)` aynı ürünü bir sepet içinde tek kalem olarak tutar.

## 10. roller

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| kod | VARCHAR(20) | Benzersiz | `GARSON`, `BAR`, `MUTFAK`, `KASA`, `YONETICI` |
| ad | VARCHAR(100) | - | `NOT NULL` |
| aktif_mi | BOOLEAN | - | Varsayılan `TRUE` |

## 11. kullanicilar

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| kullanici_adi | VARCHAR(100) | Benzersiz | `NOT NULL` |
| parola_hash | VARCHAR(255) | - | `NOT NULL` |
| ad_soyad | VARCHAR(150) | - | `NOT NULL` |
| aktif_mi | BOOLEAN | - | Varsayılan `TRUE` |
| silinme_tarihi | TIMESTAMPTZ | - | Soft delete |

## 12. kullanici_rolleri

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| kullanici_id | UUID | `kullanicilar.id` ile bileşik birincil anahtar | Yabancı anahtar |
| rol_id | UUID | `roller.id` ile bileşik birincil anahtar | Yabancı anahtar |

Bu çoktan çoka ilişki bir kullanıcıya birden fazla rol atanmasını sağlar.

## 13. siparisler

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| masa_oturum_id | UUID | masa_oturumlari(id) | `NOT NULL`, yabancı anahtar |
| kaynak | VARCHAR(20) | - | `QR` veya `GARSON` |
| durum | VARCHAR(20) | - | `YENI`, `HAZIRLANIYOR`, `HAZIR`, `TESLIM_EDILDI`, `IPTAL` |

İndeksler: masa_oturum_id, durum, kaynak ve olusturma_tarihi.

## 14. siparis_kalemleri

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| siparis_id | UUID | siparisler(id) | `NOT NULL`, CASCADE silme |
| urun_id | UUID | urunler(id) | `NOT NULL`, yabancı anahtar |
| urun_adi | VARCHAR(150) | - | Sipariş anındaki ürün adı |
| birim_fiyat | NUMERIC(10,2) | - | `NOT NULL`, `birim_fiyat >= 0` |
| adet | INTEGER | - | `NOT NULL`, `adet > 0` |
| musteri_notu | TEXT | - | İsteğe bağlı |
| hazirlama_istasyonu_id | UUID | hazirlama_istasyonlari(id) | `NOT NULL`, yabancı anahtar |
| durum | VARCHAR(20) | - | `YENI`, `HAZIRLANIYOR`, `HAZIR`, `TESLIM_EDILDI`, `IPTAL` |

## 15. siparis_kalem_secenekleri

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| siparis_kalem_id | UUID | siparis_kalemleri(id) | `NOT NULL`, CASCADE silme |
| urun_secenegi_id | UUID | urun_secenekleri(id) | İsteğe bağlı yabancı anahtar |
| secenek_adi | VARCHAR(150) | - | Sipariş anındaki seçim adı |
| ek_fiyat | NUMERIC(10,2) | - | `NOT NULL`, `ek_fiyat >= 0` |

## 16. hesap_istekleri

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| masa_oturum_id | UUID | masa_oturumlari(id) | `NOT NULL`, yabancı anahtar |
| talep_eden_musteri_oturum_id | UUID | musteri_oturumlari(id) | İsteğe bağlı yabancı anahtar |
| durum | VARCHAR(20) | - | `ISTENDI`, `ISLENDI`, `IPTAL` |
| talep_tarihi | TIMESTAMPTZ | - | Varsayılan `NOW()` |
| isleme_tarihi | TIMESTAMPTZ | - | İstenen durumunda boş, işlenen/iptal durumunda dolu |
| isleyen_kullanici_id | UUID | kullanicilar(id) | İsteğe bağlı yabancı anahtar |

## 17. odemeler

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| masa_oturum_id | UUID | masa_oturumlari(id) | `NOT NULL`, yabancı anahtar |
| tahsil_eden_kullanici_id | UUID | kullanicilar(id) | İsteğe bağlı yabancı anahtar |
| yontem | VARCHAR(20) | - | `NAKIT`, `KART`, `DIGER` |
| tutar | NUMERIC(10,2) | - | `NOT NULL`, `tutar > 0` |
| durum | VARCHAR(20) | - | `TAMAMLANDI`, `IPTAL`, `IADE` |
| odeme_tarihi | TIMESTAMPTZ | - | Varsayılan `NOW()` |

## 18. bildirimler

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| alici_kullanici_id | UUID | kullanicilar(id) | İsteğe bağlı yabancı anahtar |
| olay_turu | VARCHAR(100) | - | `NOT NULL` |
| icerik | JSONB | - | Varsayılan boş JSON nesnesi |
| okundu_mu | BOOLEAN | - | Varsayılan `FALSE` |

## 19. denetim_kayitlari

| Alan | Veri tipi | Anahtar | Kısıt |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| islem_yapan_kullanici_id | UUID | kullanicilar(id) | İsteğe bağlı yabancı anahtar |
| varlik_turu | VARCHAR(100) | - | `NOT NULL` |
| varlik_id | UUID | - | `NOT NULL` |
| islem | VARCHAR(100) | - | `NOT NULL` |
| eski_deger | JSONB | - | İsteğe bağlı |
| yeni_deger | JSONB | - | İsteğe bağlı |

## Kardinaliteler

- Bir kategori birden fazla ürün içerir.
- Bir hazırlama istasyonu birden fazla ürüne ve sipariş kalemine bağlanabilir.
- Bir masa birden fazla masa oturumu yaşayabilir.
- Bir masa oturumunda birden fazla müşteri oturumu ve sipariş bulunabilir.
- Bir müşteri oturumunun en fazla bir sepeti bulunur.
- Bir sepet birden fazla sepet kalemi içerir.
- Bir sipariş birden fazla sipariş kalemi içerir.
- Bir sipariş kalemi birden fazla seçeneğe sahip olabilir.
- Bir kullanıcı birden fazla role sahip olabilir.
- Bir masa oturumunda birden fazla hesap isteği ve ödeme kaydı bulunabilir.
