# 6. Hafta - Fiziksel Veritabanı Notları

Ana fiziksel tasarım dosyası: `08_veritabani_olusturma.sql`

Dosya PostgreSQL üzerinde sıralı olarak çalıştırılır.

Kapsam:
- Tüm temel tablolar için birincil anahtar tanımları
- `kategoriler`, `masalar`, masa oturumları, sepetler, siparişler ve ödemeler tabloları için yabancı anahtar ilişkileri
- Durum ve tutar alanları için `CHECK` sınırları
- Açık masa oturumu için kısmi benzersiz indeks
- Aktif ürün, masa oturumu, sipariş, ödeme, bildirim ve denetim sorgularına yönelik indeksler
- İstasyon, kategori ve örnek masa verileri

Örnek verilerin çalışması için `pgcrypto` eklentisi ve PostgreSQL 13 veya üzeri sürüm önerilir.
