# İlişkisel Veritabanı Tasarımı

## kategoriler

| Alan | Veri tipi | Birincil/Yabancı Anahtar | Kural |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| ad | VARCHAR(100) |  | Zorunlu |
| aktif_mi | BOOLEAN |  | Varsayılan değeri `TRUE` |
| silinme_tarihi | TIMESTAMPTZ |  | Kullanılabilir kayıt için boş |
| olusturma_tarihi | TIMESTAMPTZ |  | Zorunlu |
| guncelleme_tarihi | TIMESTAMPTZ |  | Zorunlu |

## hazirlama_istasyonlari

| Alan | Veri tipi | Birincil/Yabancı Anahtar | Kural |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| kod | VARCHAR(20) |  | `DOGRUDAN`, `BAR` veya `MUTFAK` |
| ad | VARCHAR(100) |  | Zorunlu |
| aktif_mi | BOOLEAN |  | Varsayılan değeri `TRUE` |

## masalar

| Alan | Veri tipi | Birincil/Yabancı Anahtar | Kural |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| numara | INTEGER |  | Pozitif ve benzersiz |
| ad | VARCHAR(50) |  | Zorunlu |
| kapasite | SMALLINT |  | Pozitif |
| aktif_mi | BOOLEAN |  | Varsayılan değeri `TRUE` |
| silinme_tarihi | TIMESTAMPTZ |  | Kullanılabilir kayıt için boş |

## masa_oturumlari

| Alan | Veri tipi | Birincil/Yabancı Anahtar | Kural |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| masa_id | UUID | masalar(id) yabancı anahtar | Zorunlu |
| durum | VARCHAR(20) |  | `ACIK` veya `KAPALI` |
| acilis_tarihi | TIMESTAMPTZ |  | Zorunlu |
| kapanis_tarihi | TIMESTAMPTZ |  | Kapalı oturumda dolu |

Bir masa için aynı anda yalnızca tek açık oturum kısmi benzersiz indeks ile korunur.

## musteri_oturumlari

| Alan | Veri tipi | Birincil/Yabancı Anahtar | Kural |
|---|---|---|---|
| id | UUID | Birincil anahtar | Otomatik oluşturulur |
| masa_oturum_id | UUID | masa_oturumlari(id) yabancı anahtar | Zorunlu |
| oturum_anahtari_hash | VARCHAR(128) |  | Benzersiz |
| durum | VARCHAR(20) |  | `AKTIF`, `SURE_DOLMUŞ` veya `SONLANDIRILDI` |
| son_kullanma_tarihi | TIMESTAMPTZ |  | Zorunlu |

## sepetler ve sepet_kalemleri

Sepetler: id, musteri_oturum_id benzersiz yabancı anahtar, durum (`AKTIF`, `GONDERILDI`, `TERKEDILDI`) ve zaman alanları.

Sepet kalemleri: id, sepet_id yabancı anahtar, urun_id yabancı anahtar, adet pozitif, musteri_notu ve zaman alanları.

## urunler ve urun_secenekleri

Ürünler: id, kategori_id yabancı anahtar, hazirlama_istasyonu_id yabancı anahtar, ad, aciklama, fiyatı sıfırdan küçük olamaz, aktif_mi ve silinme_tarihi.

Ürün seçenekleri: id, urun_id yabancı anahtar, ad, ek_fiyat, aktif_mi ve silinme_tarihi.

## siparisler ve siparis_kalemleri

Siparişler: id, masa_oturum_id yabancı anahtar, kaynak (`QR`, `GARSON`), durum (`YENI`, `HAZIRLANIYOR`, `TAMAMLANDI`, `IPTAL`) ve zaman alanları.

Sipariş kalemleri: id, siparis_id yabancı anahtar, urun_id yabancı anahtar, kayıt anındaki urun_adi, birim_fiyati, adet, musteri_notu, hazirlama_istasyonu_id yabancı anahtar ve durum.

## siparis_kalem_secenekleri

Sipariş kalemine seçilen ürün seçeneğinin adı ve ek fiyatı kayıt anındaki değeriyle saklanır.

## kullanicilar, roller ve kullanici_rolleri

Kullanıcılar: id, kullanici_adi, parola_hash, ad_soyad, aktif_mi, silinme_tarihi ve zaman alanları.

Roller: id, kod (`GARSON`, `BAR`, `MUTFAK`, `KASA`, `YONETICI`) ve ad.

Kullanıcı rolleri: kullanici_id ve rol_id bileşik birincil anahtar.

## hesap_istekleri

id, masa_oturum_id yabancı anahtar, talep eden musteri_oturum_id yabancı anahtar, durum (`ISTENDI`, `ISLENDI`, `IPTAL`), talep_tarihi, isleme_tarihi ve islemi yapan kullanici_id.

## odemeler

id, masa_oturum_id yabancı anahtar, tahsil eden kullanici_id yabancı anahtar, yöntem (`NAKIT`, `KART`, `DIGER`), tutar, durum (`TAMAMLANDI`, `IPTAL`, `IADE`), odeme_tarihi ve zaman alanları.

## bildirimler ve denetim_kayitlari

Bildirimler: id, alici_kullanici_id yabancı anahtar, olay_turu, icerik JSONB, okundu_mu ve olusturma_tarihi.

Denetim kayıtları: id, islem_yapan_kullanici_id yabancı anahtar, varlik_turu, varlik_id, islem, eski_deger JSONB, yeni_deger JSONB ve olusturma_tarihi.
