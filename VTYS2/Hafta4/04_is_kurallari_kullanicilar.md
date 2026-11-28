# 4. Hafta - İş Kuralları ve Kullanıcı Senaryoları

## Kullanıcı Rolleri

- **MÜŞTERİ:** QR veya fiziksel cihaz üzerinden aktif masa oturumuna bağlanır, sepet oluşturur ve sipariş onaylar.
- **GARSON:** Masa ve aktif siparişleri izler, manuel sipariş oluşturur ve sipariş teslimini kaydeder.
- **BAR:** Kendisine atanmış bar ürünlerinin hazırlık durumunu günceller.
- **MUTFAK:** Kendisine atanmış mutfak ürünlerinin hazırlık durumunu günceller.
- **KASA:** Hesap isteğini işler, ödeme ve iade kayıtlarını oluşturur.
- **YÖNETİCİ:** Ürün, kategori, istasyon, masa, kullanıcı ve rol verilerini yönetir.

## Temel Kullanıcı Senaryoları

1. Müşteri QR kodunu okur; aktif masa oturumu bulunursa müşteri oturumu ve sepeti açılır.
2. Müşteri sepetini onaylar; sepetin kayıtlı kalemleri yeni bir siparişe ve sipariş kalemlerine dönüştürülür.
3. Birden fazla telefon aynı masaya bağlanabilir, ancak her telefon ayrı müşteri oturumu ve sepet yönetir.
4. Garson yeni manuel sipariş oluşturur; sipariş kaynağı `GARSON` olarak tutulur.
5. Ürün, bağlı olduğu hazırlama istasyonuna göre bar veya mutfak ekranına düşer.
6. Müşteri hesap ister; sistem `ISTENDI` durumunu oluşturur, kasa ve garson isteği görür.
7. Kasa birden fazla ödeme ile hesabı kapatabilir; kalan ödeme tutarı açık hesapta kalır.
8. Masa hesabı kapatılınca masa oturumu `KAPALI` olur ve yeni işlem için yeni oturum açılır.

## Temel İş Kuralları

- Aktif bir masa oturumu olmayan QR müşteri işlemleri kabul edilmez.
- Sepet aktif değilse veya boşsa sipariş oluşturulamaz.
- Sipariş oluşturulduktan sonra sepet durumu `GONDERILDI` olur.
- Müşteri oturumuna ait sepet yalnızca bir tane aktif sepet tutabilir.
- Sipariş kalemleri kurulduğu andaki ürün adını, birim fiyatını ve hazırlama istasyonunu saklar.
- Bir sipariş kalemi iptal edildiyse iptal işlemi doğrudan silme ile yapılmaz.
- Sipariş kaleminin yalnızca yetkili durumlardaki geçişleri uygulanır.
- Ürün fiyatı negatif veya sıfır olamaz.
- Sepet kalemi miktarı 1 ile tanımlı üst limit arasında olmalıdır.
- Masa oturumu yalnızca açık masada açılabilir.
- Bir masa oturumunda aynı anda yalnızca tek açık oturum olabilir.
- İade tutarı ilgili ödeme tutarını aşamaz.
- Denetim geçmişi yalnızca eklenebilir; geçmiş kayıtlar güncellenmez veya silinmez.

## Karmaşık Sorgu Gerektiren Örnek Durumlar

- Aynı masa oturumuna ait QR ve garson kaynaklı siparişleri birlikte listeleme
- Masa hesap toplamından yapılan ödemeleri çıkararak açık bakiyeyi hesaplama
- İptal edilmemiş sipariş kalemlerine göre en çok satan ürünleri sıralama
- Bir masa oturumunda birden fazla müşteri oturumu ve sepet olup olmadığını kontrol etme
- Bar veya mutfak için aktif sipariş kalemlerini istasyona göre filtreleme
- Iade miktarlarının orijinal ödeme tutarıyla karşılaştırılması
