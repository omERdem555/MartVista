# MartıVista Backend

MartıVista Kafe Dijital Sipariş ve Operasyon Yönetim Sistemi backend uygulaması.

## Personel kimlik doğrulaması

Personel JWT oturumları kullanıcı etkinliği sürdükçe yenilenir ve 30 dakika boyunca
kullanıcı işlemi olmazsa sona erer. Arka plan veri yenilemeleri bu süreyi
uzatmaz. Parolalar Argon2id ile hash'lenir. Her istekte kullanıcı ve etkin rolleri
veritabanından yeniden kontrol edilir; hesap devre dışı bırakılırsa veya rolleri
değiştirilirse değişiklik sonraki istekte uygulanır. Oturum sunucuda tutulmaz;
çıkış yapıldıktan sonra kopyalanmış bir belirteç en fazla 30 dakika içinde sona erer.

1. Var olan `backend\.env` dosyasında `AUTH_SECRET_KEY` bulunmalıdır.
   Anahtar en az 32 karakter olmalıdır. Benzersiz bir anahtar üretmek için:

   ```powershell
   ..\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   `.env.example` içindeki tüm değerler yer tutucudur; onu mevcut `.env`
   dosyanızın üzerine kopyalamayın.
2. Bağımlılıkları kurun:

   ```powershell
   ..\.venv\Scripts\python.exe -m pip install -e ".[dev]"
   ```
3. İlk yönetici hesabını bir kez oluşturun:

   ```powershell
   ..\.venv\Scripts\python.exe -m app.kimlik.ilk_yonetici
   ```

   Parola terminalde gizli istenir. İşlem, veritabanındaki `YONETICI` rolünü
   kullanır ve yalnızca etkin bir yönetici hesabı yoksa çalışır.
4. `uvicorn app.main:app --reload` ile API'yi başlatın. Swagger arayüzü:
   `http://127.0.0.1:8000/docs`

### Uç noktalar

- `POST /api/kimlik/giris`: `kullanici_adi` ve `parola` ile bearer token alır.
- `POST /api/kimlik/kayit`: personel kayıt başvurusu alır. Seçilen roller
  GARSON, BAR, MUTFAK, KASA veya MUDUR ile sınırlıdır; başvuru hesabı pasif
  oluşturulur ve yönetici onayı olmadan giriş yapamaz. Yönetici başvuruyu
  reddederse hesap pasif kalır ve bekleyen başvurular listesinden çıkar.
- `GET /api/kimlik/ben`: token sahibinin hesabını ve rollerini döndürür.
- `GET /api/kullanicilar`: `YONETICI` veya `MUDUR` rolü.
- `GET /api/kullanicilar/onay-bekleyenler`: yalnızca `YONETICI` bekleyen
  personel başvurularını görüntüler.
- `POST /api/kullanicilar/{id}/onayla`: yalnızca `YONETICI` başvuruyu
  etkinleştirir.
- `POST /api/kullanicilar/{id}/reddet`: yalnızca `YONETICI` başvuruyu
  reddeder; kullanıcı etkinleştirilmez.
- `POST /api/kullanicilar`: yönetici yeni kullanıcı ve rol atar; parola en az
  12 karakter olmalıdır.
- `PUT /api/kullanicilar/{id}/roller`: yalnızca `YONETICI` kullanıcının etkin
  rollerini değiştirir. En az bir etkin rol atanmalıdır; son etkin yönetici
  rolü kaldırılamaz.
- `PATCH /api/kullanicilar/{id}/parola`: yalnızca `YONETICI` kullanıcıya en az
  12 karakterli yeni parola belirler.
- `DELETE /api/kullanicilar/{id}`: yalnızca `YONETICI` hesabı arşivler,
  girişini kapatır ve kullanıcı listesinden kaldırır. Yönetici kendi hesabını
  silemez. Kullanıcı adı tekrar kullanılamaz.
- `PATCH /api/yonetim/kullanicilar/{id}/durum`: yönetici hesabı etkinleştirir
  veya devre dışı bırakır; son etkin yönetici devre dışı bırakılamaz.

### Faz 7 yönetim uç noktaları

`/api/yonetim` altındaki kategori, ürün/fiyat, ürün seçeneği, hazırlama
istasyonu, masa ve rol uç noktaları `/docs` içinde listelenir. Kategoriler
`sira` alanına göre listelenir; masalarda isteğe bağlı `bolge` tutulur.
Listeleme işlemleri `YONETICI` ve `MUDUR`; kayıt oluşturma, güncelleme ve arşivleme
işlemleri yalnızca `YONETICI` rolüyle kullanılabilir. Liste uç noktaları varsayılan
olarak etkin kayıtları döndürür; `pasifleri_goster=true` ile devre dışı
kayıtlar da görüntülenebilir. Silme uçları veriyi fiziksel olarak silmez,
arşivler.

Roller veritabanındaki sabit rol kodlarıyla sınırlıdır; yeni rol veya dinamik
izin tanımı oluşturulamaz. `YONETICI` rolü devre dışı bırakılamaz. Ürün görseli
yönetimi bu aşamada ertelenmiştir; mevcut veritabanı şemasına görsel alanı
eklenmemiştir.

### Faz 8 QR müşteri uç noktaları

- `GET /api/musteri/kategoriler` ve
  `GET /api/musteri/kategoriler/{kategori_id}/urunler`: etkin menüyü döndürür.
- `POST /api/musteri/qr/{qr_token}/oturum`: her QR taramasında personel onay
  isteği açar. Onaydan sonra aynı uç nokta `istek_id` ile çağrılarak müşteri
  oturumu başlatılır; masa numarası veya masa UUID'siyle doğrudan oturum
  açılamaz.
- `GET /api/yonetim/masa-acilma-istekleri` ve
  `POST /api/yonetim/masa-acilma-istekleri/{istek_id}/karar`: garson, kasa,
  müdür veya yönetici bekleyen masa isteklerini yönetir.
- Yönetim panelindeki masa QR bağlantıları tahmin edilemeyen belirteçler
  kullanır. `masa{numara}` biçimindeki URL'ler geçerli QR bağlantısı değildir.
  Belirteç listesi yalnızca `YONETICI` rolüne açık olan
  `GET /api/yonetim/masalar/qr-linkleri` üzerinden alınır.
- Müşteri oturumu anahtarı `X-Musteri-Oturum` başlığıyla gönderilir. Bu başlık
  sepet, sipariş oluşturma ve sipariş takibi uç noktalarında zorunludur.
- `POST /api/musteri/sepet/odeme` sepeti siparişe dönüştürür;
  `GET /api/musteri/siparisler` aynı müşteri oturumunun siparişlerini döndürür.

Müşteri oturumu anahtarı 12 saat geçerlidir ve veritabanında yalnızca SHA-256
özeti tutulur. Eski, personel onayından geçmemiş müşteri oturumları
`b46f7d2c19a8` migration'ıyla geçersiz olur. Müşteri ve personel arayüzleri
`frontend/` altında birbirinden ayrıdır. Garson müşteri değişiklik isteklerini
yanıtlayabilir; talepler sipariş kalemine bağlanır ve kabul edildiğinde ürünün
hazırlama istasyonunun kuyruğunda görünür. Bar ve mutfak kuyrukları aktif masa
oturumlarındaki kendi ürünlerini 10 saniyede bir yeniler.

Kayıt başvuruları `a187c9e64d20` migration'ıyla eklenen
`kullanicilar.onay_bekliyor` alanıyla takip edilir. Yönetici portalındaki hesap
başvuruları bölümü bu başvuruları gösterir; onay kullanıcıyı etkinleştirir,
reddetme ise pasif tutup bekleyenler listesinden çıkarır.
Yönetici panelindeki kullanıcı yönetimi alanından hesap rolleri düzenlenebilir,
parola sıfırlanabilir veya hesap arşivlenebilir. Arşivlenen kayıtlar veritabanında
korunur ancak kullanıcı listesinde gösterilmez ve giriş yapamaz. Parola
sıfırlaması mevcut JWT oturumlarını sonlandırmaz. Etkin kullanıcı işlemleri
belirteci yeniler; kullanıcı işlemi olmadan 30 dakika geçerse yeniden giriş gerekir.

Giriş uç noktası IP başına dakikada en fazla 5 başarısız isteğe, kayıt uç
noktası IP başına saatte en fazla 5 isteğe izin verir. Sınır aşıldığında API
`429` ve `Retry-After` yanıtı verir. Sayaçlar bellekte ve uygulama süreci
başına tutulur; birden fazla backend worker'ı/örneği çalıştırılan dağıtımlarda
ortak sayaç için Redis veya benzeri paylaşımlı bir rate-limit deposu
kullanılmalıdır. Frontend giriş ve kayıt formları 350 ms debounce uygular ve
istek sürerken yinelenen gönderimi engeller; frontend koruması backend rate
limitinin yerine geçmez.

`YONETICI` sistem yöneticisidir; `MUDUR` operasyon yöneticisidir. MUDUR çalışan
listesini görebilir ancak kullanıcı oluşturamaz veya rol atayamaz. İlk yönetici
hesabını oluşturduktan sonra `/docs` içindeki `Authorize` düğmesine giriş
yanıtındaki `erisim_tokeni` değerini girin. Sonraki isteklerde Swagger bu token'ı
gönderir.

WebSocket uç noktaları ilk JSON mesajında `{"erisim_tokeni": "<JWT>"}` alarak
`websocket_kullanicisini_dogrula` ile doğrulayabilir; rol denetimi için
`websocket_rollerini_gerektir` kullanılır. İstemci bağlantı kurduktan sonra bu
kimlik mesajını göndermelidir.

## Teknoloji

- Python
- FastAPI

## Proje Yapısı

```text
backend/
├── app/
│   ├── api/
│   ├── core/
│   ├── db/
│   ├── models/
│   ├── repositories/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── tests/
├── .env
├── .env.example
├── pyproject.toml
└── README.md
