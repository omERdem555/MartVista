# KAFE DİJİTAL SİPARİŞ VE OPERASYON YÖNETİM SİSTEMİ

## FAZ PLANI

Bu doküman, FAZ 1 gereksinim analizinden sonra sistemin geliştirme, test, güvenlik ve yayına alma süreçlerinin temel fazlarını tanımlar.

> Not: Fazlar geliştirme sırasında gerekirse alt fazlara ayrılabilir. Bir faz tamamlanmadan sonraki fazın uygulama kodlamasına geçilmeyecektir.

---

# FAZ 0 — MEVCUT QR MENÜ ANALİZİ

Mevcut `vistamarticafe.bizeqr.com` sisteminin davranışsal olarak incelenmesi.

- Mevcut menü akışı
- Kategori yapısı
- Ürün yapısı
- Ürün detayları
- URL yapısı
- Mobil kullanım
- Mevcut sipariş sürecinin sisteme entegrasyon açısından değerlendirilmesi
- Yeni sistemde korunacak ve değiştirilecek noktaların belirlenmesi

Bu fazda mevcut sistemin kaynak kodu olmadığı için analiz dışarıdan gözlemlenebilir davranışlar üzerinden yapılacaktır.

---

# FAZ 1 — GEREKSİNİM ANALİZİ

Sistemin gerçek kafe operasyonuna göre domain kurallarının kesinleştirilmesi.

- Masa kuralları
- QR kullanım modeli
- Sepet ve Order ayrımı
- Order Item modeli
- Sipariş kaynakları
- Bar/Mutfak operasyonu
- Kasa ve ödeme kuralları
- Kullanıcı rolleri
- İptal/iade kuralları
- Ürün-istasyon ilişkisi
- Sipariş güvenliği ve abuse protection
- Temel domain modeli

Bu faz mevcut durumda devam etmektedir.

---

# FAZ 2 — BİLDİRİM VE DURUM MAKİNESİ ANALİZİ

Sistemde gerçekleşen olayların ve durum geçişlerinin kesinleştirilmesi.

Örneğin:
- QR siparişi oluşturuldu
- Sipariş iptal edildi
- Garson sipariş oluşturdu
- Bar siparişi aldı
- Bar hazırlamaya başladı
- Bar tamamladı
- Mutfak siparişi aldı
- Mutfak tamamladı
- Garson siparişi teslim aldı
- Müşteri hesap istedi
- Kasa ödeme aldı
- Kasa iptal/iade yaptı
- Masa kapandı

Her olay için:
- Kaynak aktör
- Hedef aktör
- Bildirim
- Ön koşul
- Yeni durum
- Yetki
- Gerçek zamanlı iletişim gereksinimi
belirlenecek.

---

# FAZ 3 — SİSTEM MİMARİSİ VE TEKNOLOJİ SEÇİMİ

FAZ 0–2'de ortaya çıkan gereksinimlere göre teknik mimari kesinleştirilecek.

- Frontend mimarisi
- Backend mimarisi
- REST API
- WebSocket
- Veritabanı
- ORM
- Authentication
- Authorization
- Cache
- Rate limiting
- Abuse detection
- CAPTCHA
- Logging
- Hata yönetimi
- Deployment yaklaşımı

Bu aşamada teknoloji seçimi varsayımla değil, gereksinimlere göre yapılacaktır.

---

# FAZ 4 — VERİ MODELİ VE VERİTABANI TASARIMI

Domain modelinin gerçek ilişkisel veritabanı modeline dönüştürülmesi.

Temel olarak değerlendirilecek varlıklar:
- Table
- Product
- Category
- Product Option
- User
- Role
- Cart
- Order
- Order Item
- Preparation Station
- Payment
- Notification
- Audit/History
- vb.

Bu fazda:
- İlişkiler
- Foreign key'ler
- Constraint'ler
- Index'ler
- Enum/status yapıları
- Soft delete yaklaşımı
- Audit kayıtları
- Migration yapısı
kesinleştirilecek.
---

# FAZ 5 — BACKEND TEMELİ

Merkezi backend servisinin temel altyapısı oluşturulacak.

- Proje yapısı
- Configuration
- Environment yönetimi
- Database bağlantısı
- ORM
- Migration
- Repository/service katmanları
- API katmanı
- Exception handling
- Validation
- Logging
- Health check
- Temel test altyapısı

**Durum: Tamamlandı.** ORM modelleri, Hafta 6 DDL'sindeki 19 tablo ve kolonla eşleştirildi. PostgreSQL üzerinde 30 backend testi geçti; Alembic veritabanı mevcut şemayla eşleştirildi ve yeni migration işlemi gerektirmedi.

Bu temel üzerine sıradaki çalışma Faz 6 olan Authentication ve RBAC'tır.

---

# FAZ 6 — AUTHENTICATION VE RBAC

**Durum: Tamamlandı.**

Personel kullanıcılarının güvenli şekilde sisteme giriş yapması ve yetkilendirilmesi.

Roller:
- GARSON
- BAR
- MUTFAK
- KASA
- YONETICI (sistem yöneticisi)
- MUDUR (operasyon müdürü)

Bu fazda:
- Login
- Authentication
- Token/session yaklaşımı
- Password güvenliği
- Role-based access control
- Endpoint yetkilendirmesi
- WebSocket authentication altyapısı
- Kullanıcı yönetiminin temeli
uygulandı.

Uygulama notları:
- Parolalar Argon2id ile saklanır; kısa ömürlü JWT erişim belirteçleri kullanılır.
- Kullanıcı ve roller her istekte veritabanından yeniden doğrulanır.
- YONETICI kullanıcı oluşturabilir ve rol atayabilir; MUDUR personel listesini
  görüntüleyebilir.
- İlk yönetici `python -m app.kimlik.ilk_yonetici` komutuyla oluşturulur.
- WebSocket bağlantıları için belirteç ilk JSON mesajında doğrulanır.
- JWT sunucu tarafında saklanmadığından çıkış anında iptal yoktur; belirteç en
  geç 30 dakika içinde sona erer.

CUSTOMER tarafında personel authentication modeli kullanılmayacak; QR müşteri akışı ayrı değerlendirilecek.

---

# FAZ 7 — ADMIN VE MASTER DATA YÖNETİMİ

Sistemin işletme tarafından yapılandırılabilmesi sağlanacak. Backend'de
`/api/yonetim` altında aşağıdaki yönetim işlemleri uygulanmıştır:

- Kategori, ürün, fiyat ve ürün açıklaması yönetimi
- Kategori sıralaması; ürün seçenekleri ve hazırlama istasyonları yönetimi
- Masa yönetimi (masa numarası, kapasite ve bölge)
- Sabit rol listesini görüntüleme ve etkinlik durumunu yönetme
- Kullanıcı etkinlik durumu yönetimi; kullanıcı oluşturma ve rol atama Faz 6
  uç noktaları üzerinden devam eder
- Değişiklik uçları yalnızca `YONETICI` rolüne, listeleme uçları `YONETICI`
  ve `MUDUR` rollerine açıktır
- Kategori, ürün, seçenek ve masa silme işlemleri fiziksel silme yerine
  arşivleme yapar; etkin ürünü olan kategori, etkin ürün kullanan istasyon ve
  açık oturumu olan masa devre dışı bırakılamaz

Ürün görseli yükleme, görsel kaldırma ve yerel dosya sunumu yönetim API'sine
eklenmiştir. Görsel türü ve imzası doğrulanır; dosya boyutu 5 MB, çözünürlük
20 megapiksel ile sınırlandırılır. Ürün görseli yolu müşteri menüsü cevabında
da bulunur. Bu özellik ve sistem etkinlik tablosu için
`d730a1b29c4e` migration'ı uygulama öncesi beklemektedir.

Yönetici arayüzü kategori, ürün, seçenek, görsel ve masa yönetimini içerir.
Yönetici tüm sistem etkinliklerini; Müdür ise operasyon ve istasyon etkinliklerini
görüntüler. Personel isteklerinde seçili rol `X-Aktif-Rol` başlığıyla gönderilir
ve uç noktanın yetkili rolleriyle eşleşmesi doğrulanır.

MUDUR siparişleri `YENI → HAZIRLANIYOR → HAZIR → TESLIM_EDILDI` sırasıyla
ilerletir; açık masa bakiyelerini, personeli ve günlük/aylık tahsilat raporlarını
görüntüler. KASA müşteri hesap isteklerini görür, fiziksel tahsilat sonrası
nakit/kart/diğer ödeme kaydını tam veya kısmi yapabilir. Bakiye sıfırlanınca masa
oturumu kapanır. Dış ödeme sağlayıcısı kullanılmaz.

Bu faz operasyon sisteminin kullanacağı temel verileri oluşturacak.
---

# FAZ 8 — QR MENÜ VE MÜŞTERİ ARAYÜZÜ

Mevcut basit QR menünün yeni sistemin müşteri tarafına dönüştürülmesi.

Akış:
QR
→ Masa
→ Kategoriler
→ Ürün
→ Ürün seçenekleri
→ Sepet
→ Sipariş

Bu fazda:
- Masa URL yapısı
- Kategori ekranları
- Ürün detayları
- Modifier/option seçimi
- Adet
- Sepet
- Sipariş özeti
- Sipariş oluşturma
- Sipariş geçmişi/takibi
oluşturulacak.

## Güncel uygulama durumu

QR müşteri akışının backend API'leri ve veritabanı desteği korunmaktadır; ancak
`frontend/` altında müşteri arayüzü de bulunmaktadır. Müşteri ve personel
arayüzleri birbirinden bağımsızdır:

- Personel girişi `POST /api/kimlik/giris` ile doğrulanır; kullanıcı ve etkin
  roller `GET /api/kimlik/ben` üzerinden alınır.
- `/kayit` sayfası personelin izin verilen çalışma alanları için hesap başvurusu
  oluşturmasını sağlar. Başvurular pasif hesap olarak saklanır; `YONETICI`
  onaylamadan kullanıcı giriş yapamaz. Yönetici portalındaki hesap başvuruları
  alanı başvuruları onaylar veya reddeder; reddedilen hesap pasif kalır ve giriş
  yapamaz.
- Girişte başarısız istekler IP başına dakikada 5, kayıtta IP başına saatte 5
  istekle sınırlandırılır. Frontend formları 350 ms debounce uygular ve istek
  sürerken tekrar gönderimi engeller. Backend rate-limit sayaçları uygulama
  süreci belleğinde tutulur.
- Yönetici panelindeki kullanıcı yönetimi etkin hesap rollerini değiştirir,
  en az 12 karakterli yeni parola belirler ve hesapları arşivleyerek siler.
  Arşivlenen hesaplar giriş yapamaz, kullanıcı listesinden kaldırılır ve
  kullanıcı adları yeniden kullanılamaz. Parola sıfırlaması var olan JWT
  oturumlarını süreleri dolana kadar geçersiz kılmaz.
- Kayıt başvurusuyla `YONETICI` rolü istenemez; GARSON, BAR, MUTFAK, KASA ve
  MUDUR rol başvuruları yönetici onayına tabidir.
- Tek etkin rol doğrudan açılır. Birden fazla etkin rolü olan kullanıcıdan
  çalışma alanı seçmesi istenir; yalnızca kendisine atanmış roller seçilebilir.
- `YONETICI` admin, `MUDUR` yönetim; `GARSON`, `BAR`, `MUTFAK` ve `KASA`
  personel çalışma alanlarına yönlenir.
- Yönetici yönetim/master-data ekranlarına, Müdür operasyon paneline, Kasa ise
  hesap isteği ve tahsilat ekranına yönlendirilir. Garson ve Bar/Mutfak iş
  istasyonu operasyon ekranları henüz tamamlanmamıştır.
- Her masanın QR bağlantısı tahmin edilemeyen bir belirteç taşır ve Yönetici
  panelinde görüntülenir. `/musteri/masa1` veya masa UUID'siyle doğrudan müşteri
  oturumu açılamaz.
- QR taraması tek başına masaya erişim vermez; her tarama için personel onayı
  gerekir. Onay isteği tek kullanımlıdır; QR bağlantısı yeni bir tarama için
  yeniden kullanılabilir. Onaylandığında müşteri oturumu açılır.
  Bekleyen istek Yönetici, Garson, Kasa veya Müdür panelinden onaylanabilir ya
  da reddedilebilir.
- Onaylı müşteri oturum anahtarı tarayıcı oturumunda saklanır, sunucuda yalnızca
  özeti tutulur ve oturum 12 saat sonra sona erer. Önceki onaysız oturumlar
  güncellemeyle geçersiz olur.
- Müşteri arayüzü kategori/ürün görüntüleme, seçenek seçme, sepet yönetimi,
  sipariş gönderme ve sipariş durumunu takip etme akışlarını mevcut müşteri
  API'si üzerinden yürütür. Ödeme masada personel tarafından alınır.
- API yazma işlemleri ve HTTP hata yanıtı dönen istekler kişi, seçili
  rol/istasyon, zaman, yöntem, yol ve sonuç koduyla kaydedilir. İstek gövdeleri,
  parola ve belirteçler günlüğe yazılmaz.
- QR, kayıt onayı ve güvenli QR belirteci veritabanı değişiklikleri sırasıyla
  `f84d19a3b762`, `a187c9e64d20` ve `b46f7d2c19a8` Alembic migration'larıyla
  uygulanır. Eski, onaysız müşteri oturumları bu güncellemeyle geçersiz olur.

Yeni hesaplar başvuruyla oluşturulabilir; etkinleştirme ve yönetici rolü ataması
yalnızca yönetici denetimindedir. Fiziksel masa QR görseli üretme/yazdırma
arayüzü daha sonraki kapsamda ele alınacaktır.
---

# FAZ 9 — SEPET VE SİPARİŞ ÇEKİRDEĞİ

Müşterinin ve garsonun sipariş oluşturmasını sağlayan merkezi sipariş motoru geliştirilecek.

- Cart
- Cart Item
- Modifier
- Checkout
- Order oluşturma
- Order Item
- Order source
- Quantity validation
- Fiyat doğrulaması
- Sipariş durumları
- İptal kuralları
- Duplicate protection
- Audit/history

Bu faz sistemin ana iş mantığının merkezidir.

---

# FAZ 10 — GARSON PANELİ

Garson cihazında kullanılacak operasyon ekranı geliştirilecek.

- Masa listesi
- Masa detayları
- Aktif siparişler
- QR/WAITER ayrımı
- Manuel sipariş oluşturma
- Sipariş değiştirme
- Müşteri değişiklik talepleri
- Hazır sipariş bildirimleri
- İptal bildirimleri
- Masa operasyonu

Bu faz sonunda mevcut manuel sipariş süreci dijital sisteme taşınmış olacak.

---

# FAZ 11 — BAR VE MUTFAK PANELLERİ

Hazırlama operasyonunun dijitalleştirilmesi.

BAR:
- İçecek siparişleri
- Yeni
- Hazırlanıyor
- Tamamlandı
- İptal edilen ürünler

KITCHEN:
- Yiyecek siparişleri
- Yeni
- Hazırlanıyor
- Tamamlandı
- İptal edilen ürünler
Her Order Item kendi hazırlık durumuna sahip olacak.

---

# FAZ 12 — GERÇEK ZAMANLI İLETİŞİM

Sistemin WebSocket tabanlı gerçek zamanlı olay altyapısı oluşturulacak.

Örneğin:
Müşteri
→ Order oluşturdu
→ Garson + Bar/Mutfak + Kasa

Bar
→ Ürün tamamlandı
→ Garson

Müşteri
→ Hesap istedi
→ Garson + Kasa

Bu fazda:
- WebSocket bağlantıları
- Authentication
- Connection management
- Event yayınlama
- Role-based event routing
- Reconnect
- Connection failure handling
- Real-time notification

uygulanacak.

---

# FAZ 13 — KASA VE TABLE ACCOUNT

Masa hesabı ve ödeme operasyonu geliştirilecek.

- Açık masalar
- Masa hesabı
- Aktif Order'lar
- Aktif Order Item'lar
- Toplam tutar
- Ödeme durumu
- Ödeme yöntemi
- Bölünmüş ödeme
- Hesap kapatma
- İptal
- İade
- Audit kayıtları

POS cihazının fiziksel ödeme sorumluluğu sistem dışında bırakılacak.

---

# FAZ 14 — BİLDİRİM MERKEZİ

FAZ 2'de tanımlanan olayların gerçek sistem bildirimlerine dönüştürülmesi.

Bildirim örnekleri:
- Yeni sipariş
- Sipariş iptali
- Sipariş değişikliği
- Ürün hazırlanıyor
- Ürün tamamlandı
- Hesap talebi
- Ödeme
- İade
- Masa kapatma

Bildirimlerin:
- Kim tarafından üretildiği
- Kime gönderildiği
- Ne zaman oluştuğu
- Okunup okunmadığı
- Gerekirse hangi olaydan kaynaklandığı
yönetilecek.

---

# FAZ 15 — GÜVENLİK VE ABUSE PROTECTION

QR sisteminin kötüye kullanımına karşı kararlaştırılan korumalar uygulanacak.

- Rate limiting
- Quantity limit
- Abuse detection
- Risk-based CAPTCHA
- Temporary blocking
- Duplicate order protection
- Input validation
- API authorization
- WebSocket authorization
- Sipariş manipülasyonlarına karşı kontroller
- Audit logging
- Güvenlik logları

Bu faz yalnızca frontend güvenliğine dayanmayacak; kritik kontroller backend tarafında uygulanacak.

---

# FAZ 16 — RAPORLAMA VE OPERASYONEL VERİLER

Yönetici ve işletme tarafında kullanılacak raporlama altyapısı oluşturulacak.

Örneğin:
- Günlük sipariş sayısı
- Günlük ciro
- Ürün satışları
- Kategori satışları
- Masa bazlı satış
- QR/garson sipariş oranı
- İptal edilen ürünler
- İade işlemleri
- Ödeme yöntemleri
- En çok satan ürünler
- Hazırlama süreleri
- Operasyonel performans

Raporların gereksinimleri gerçek kullanım senaryolarına göre kesinleştirilecek.

---

# FAZ 17 — TEST VE DOĞRULAMA

Sistemin gerçek operasyon senaryolarına göre test edilmesi.

### Unit Test
- Domain kuralları
- Order hesaplama
- Quantity validation
- Status transition
- Payment hesaplama

### Integration Test
- API
- Database
- Authentication
- Order flow
- Payment flow

### Real-Time Test
- WebSocket
- Notification
- Reconnect
- Concurrent clients

### E2E Test
Örnek:
QR
→ Masa 45
→ Sepet
→ Order
→ Bar
→ Hazırlanıyor
→ Tamamlandı
→ Garson
→ Servis
→ Kasa
→ Ödeme
→ Masa kapanışı

### Abuse Test
- Çok sayıda sipariş
- Aşırı quantity
- Duplicate request
- Rate limit
- CAPTCHA
- Temporary block

---

# FAZ 18 — GERÇEK KAFE OPERASYON TESTİ

Sistemin gerçek kullanım ortamına mümkün olduğunca yakın test edilmesi.

Senaryolar:
- Aynı masadan birden fazla telefon
- Aynı anda QR + garson siparişi
- Aynı ürüne art arda sipariş
- Ürün iptali
- Sipariş değişikliği
- Bar ve mutfak eş zamanlı çalışması
- Kasa ödeme süreci
- Bölünmüş ödeme
- Garson cihazının devralınması
- İnternet bağlantısı kesilmesi
- WebSocket bağlantısının kopması
- Çok sayıda aktif masa

Bu faz teknik testten çok gerçek operasyon davranışının doğrulanmasına odaklanacak.

---

# FAZ 19 — PERFORMANS VE DAYANIKLILIK

Sistem gerçek kullanım yüküne hazırlanacak.

- API performansı
- Database query optimizasyonu
- Index optimizasyonu
- WebSocket bağlantı kapasitesi
- Concurrent order testleri
- Rate limiter performansı
- Cache gereksinimleri
- Connection pool
- Hata sonrası toparlanma
- Servis yeniden başlatma davranışı

Amaç yalnızca hızlı çalışan değil, yoğun kullanım altında da tutarlı çalışan bir sistem elde etmek.

---

# FAZ 20 — DEPLOYMENT VE OPERASYON

Sistemin gerçek ortamda çalıştırılması için deployment altyapısı oluşturulacak.

- Production configuration
- Environment variables
- Database production kurulumu
- Backend deployment
- Frontend deployment
- HTTPS
- Domain
- WebSocket üzerinden güvenli bağlantı
- Database backup
- Log yönetimi
- Monitoring
- Health checks
- Recovery planı

---

# FAZ 21 — GÜVENLİK DENETİMİ VE PRODUCTION HARDENING

Production öncesi son güvenlik kontrolü.

- Authentication kontrolü
- Authorization kontrolü
- API endpoint kontrolleri
- IDOR kontrolleri
- Input validation
- Rate limiting
- Abuse protection
- WebSocket güvenliği
- QR abuse senaryoları
- Sensitive data kontrolü
- Loglarda hassas veri kontrolü
- CORS/HTTPS/security header kontrolleri

---

# FAZ 22 — FINALİZASYON VE SÜRÜM 1.0

Sistemin ilk gerçek kullanılabilir sürümünün hazırlanması.

- Kritik bugların kapatılması
- UI/UX son düzenlemeleri
- Mobil uyumluluk
- Operasyon ekranlarının sadeleştirilmesi
- Kullanıcı rolleri son kontrolü
- Database migration kontrolü
- Backup kontrolü
- Production deployment kontrolü
- Dokümantasyon
- Kullanım kılavuzu
- Sürümleme
- V1.0 release

---

# GENEL GELİŞTİRME AKIŞI

```text
FAZ 0
Mevcut Sistem Analizi
        ↓
FAZ 1
Gereksinim Analizi
        ↓
FAZ 2
Bildirim + Durum Geçişleri
        ↓
FAZ 3
Sistem Mimarisi + Teknoloji Seçimi
        ↓
FAZ 4
Veri Modeli + Veritabanı
        ↓
FAZ 5
Backend Temeli
        ↓
FAZ 6
Authentication + RBAC
        ↓
FAZ 7
Admin + Master Data
        ↓
FAZ 8
QR Menü
        ↓
FAZ 9
Sepet + Order
        ↓
FAZ 10
Garson
        ↓
FAZ 11
Bar + Mutfak
        ↓
FAZ 12
WebSocket + Real-Time
        ↓
FAZ 13
Kasa + Table Account
        ↓
FAZ 14
Bildirim Merkezi
        ↓
FAZ 15
Security + Abuse Protection
        ↓
FAZ 16
Raporlama
        ↓
FAZ 17
Test
        ↓
FAZ 18
Gerçek Operasyon Testi
        ↓
FAZ 19
Performans + Dayanıklılık
        ↓
FAZ 20
Deployment + Operasyon
        ↓
FAZ 21
Security Hardening
        ↓
FAZ 22
Finalizasyon + V1.0
FAZLARIN GRUPLANDIRILMASI
A — ANALİZ
FAZ 0 — Mevcut Sistem Analizi
FAZ 1 — Gereksinim Analizi
FAZ 2 — Bildirim ve Durum Makinesi
B — MİMARİ
FAZ 3 — Sistem Mimarisi ve Teknoloji Seçimi
FAZ 4 — Veri Modeli ve Veritabanı
C — TEMEL SİSTEM
FAZ 5 — Backend Temeli
FAZ 6 — Authentication ve RBAC
FAZ 7 — Admin ve Master Data
D — OPERASYON
FAZ 8 — QR Menü
FAZ 9 — Sepet ve Sipariş
FAZ 10 — Garson
FAZ 11 — Bar ve Mutfak
FAZ 12 — Real-Time
FAZ 13 — Kasa
FAZ 14 — Bildirim Merkezi
E — GÜVENLİK VE VERİ
FAZ 15 — Security ve Abuse Protection
FAZ 16 — Raporlama
F — DOĞRULAMA
FAZ 17 — Test
FAZ 18 — Gerçek Operasyon Testi
FAZ 19 — Performans ve Dayanıklılık
G — PRODUCTION
FAZ 20 — Deployment ve Operasyon
FAZ 21 — Security Hardening
FAZ 22 — Finalizasyon ve V1.0
SONUÇ