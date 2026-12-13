# MartıVista

<p align="center">
  <img src="./Logo.webp" alt="MartıVista logo" width="180" />
</p>

<h3 align="center">Kafe Dijital Sipariş ve Operasyon Yönetim Sistemi</h3>

<p align="center">
  QR tabanlı müşteri deneyimini; personel, hazırlama istasyonları, kasa ve yönetim süreçleriyle tek bir operasyon platformunda birleştirir.
</p>

<p align="center">
  <a href="https://martvista.vercel.app/"><strong>Canlı Uygulama</strong></a>
  ·
  <a href="https://martvista.onrender.com/docs"><strong>API Dokümantasyonu</strong></a>
</p>

<p align="center">
  <img src="./preview.jpeg" alt="MartıVista uygulama önizlemesi" width="100%" />
</p>

---

## Proje Hakkında

MartıVista, bir kafenin günlük sipariş ve operasyon akışını dijital ortamda yönetmek için geliştirilen full-stack bir web uygulamasıdır.

Sistem; müşterinin QR kod üzerinden masaya erişmesinden sipariş oluşturmasına, sipariş kalemlerinin ilgili hazırlama istasyonlarına iletilmesinden tahsilatın kaydedilmesine kadar uzanan süreci merkezi bir backend ve ilişkisel veritabanı üzerinden yönetmeyi hedefler.

Projenin temel yaklaşımı, farklı personel rollerinin birbirinden bağımsız araçlar kullanması yerine aynı operasyon verisi üzerinde, kendi yetkileri dahilinde çalışmasıdır.

**Canlı adres:** https://martvista.vercel.app/

> **Geliştirme durumu:** MartıVista aktif geliştirme aşamasındadır. Canlı ortamda çalışan özellikler bulunmakla birlikte, proje henüz tamamlanmış bir V1.0 ürünü olarak değerlendirilmemelidir. Gerçek işletme kullanımından önce güvenlik, yük, uçtan uca iş akışı ve operasyon testlerinin tamamlanması gerekir.

## Temel Özellikler

### Müşteri ve QR menü
- QR bağlantısı üzerinden masaya erişim.
- QR taramasının personel onayına sunulması.
- Kategori ve ürün listeleme.
- Ürün seçenekleri, adet ve müşteri notlarıyla sepet oluşturma.
- Sepetin siparişe dönüştürülmesi ve müşteri siparişlerinin görüntülenmesi.
- Sipariş durumunun takip edilmesi.
- Hesap isteme akışı.

### Personel ve operasyon
- Personel kayıt başvurusu ve yönetici onayı.
- Kullanıcıya bir veya birden fazla rol atanması.
- Birden fazla rolü bulunan personelin çalışma alanı seçebilmesi.
- Garson ekranından masa ve sipariş takibi, manuel sipariş oluşturma ve müşteri değişiklik taleplerini yönetme.
- Bar ve mutfak ekranlarında istasyona yönlendirilmiş sipariş kalemlerini görüntüleme.
- Sipariş kalemlerinin hazırlık durumlarını güncelleme.
- WebSocket üzerinden gerçek zamanlı olay ve bildirim akışı.

### Kasa ve yönetim
- Bekleyen hesap taleplerini görüntüleme.
- Açık masa bakiyelerini takip etme.
- Nakit, kart veya diğer yöntemlerle tam/kısmi tahsilat kaydı.
- Günlük ve aylık tahsilat raporları.
- Kategori, ürün, ürün seçeneği, hazırlama istasyonu ve masa yönetimi.
- Ürün görseli yükleme ve kaldırma.
- Kullanıcı, rol ve hesap başvurusu yönetimi.
- Sistem işlem günlüklerini görüntüleme.

### Güvenlik ve izlenebilirlik
- Argon2id parola hashleme.
- JWT tabanlı personel kimlik doğrulaması.
- Backend tarafında rol bazlı yetkilendirme (RBAC).
- Personel ve müşteri oturumlarının ayrı yönetilmesi.
- Tahmin edilmesi zor QR belirteçleri ve personel onaylı masa oturumu.
- Giriş ve kayıt uç noktalarında rate limiting.
- Kritik API işlemlerinin sistem etkinlik kayıtlarına yazılması.
- Silme işlemlerinde uygun alanlarda arşivleme (soft delete).

## Kullanıcı Rolleri

| Rol | Sorumluluk |
|---|---|
| **YONETICI** | Sistem yapılandırması, kullanıcı ve rol yönetimi, ürün/kategori/masa yönetimi |
| **MUDUR** | Operasyon görünümü, personel ve açık masa takibi, tahsilat raporları |
| **GARSON** | Masa ve sipariş takibi, manuel sipariş, müşteri değişiklik talepleri |
| **BAR** | Bar hazırlama kuyruğu ve ürün durumları |
| **MUTFAK** | Mutfak hazırlama kuyruğu ve ürün durumları |
| **KASA** | Hesap talepleri, açık masa bakiyeleri ve tahsilat işlemleri |

Kullanıcıların yetkileri yalnızca arayüzdeki görünürlüğe bağlı değildir; ilgili API uç noktalarında da backend tarafından doğrulanır.

## Teknoloji Yığını

| Katman | Teknolojiler |
|---|---|
| Frontend | React 19, TypeScript, Vite 8 |
| Backend | Python 3.9, FastAPI, Uvicorn |
| ORM ve veri erişimi | SQLAlchemy 2, async/await |
| Veritabanı | PostgreSQL |
| Migration | Alembic |
| Veritabanı sürücüsü | asyncpg |
| Kimlik doğrulama | JWT, Argon2id |
| Gerçek zamanlı iletişim | WebSocket |
| Test | pytest, pytest-asyncio, HTTPX |
| Frontend kalite kontrolü | TypeScript, oxlint |
| Frontend hosting | Vercel |
| Backend hosting | Render |
| Veritabanı hosting | Neon |

## Sistem Mimarisi

MartıVista, frontend ve backend'in ayrı dağıtıldığı bir monorepo yapısındadır.

```text
                         ┌──────────────────────┐
                         │      Kullanıcılar    │
                         │ Müşteri / Personel   │
                         └──────────┬───────────┘
                                    │
                                    ▼
                         ┌──────────────────────┐
                         │   React + Vite       │
                         │   Vercel             │
                         └──────────┬───────────┘
                                    │
                      HTTP /api    │    WebSocket
                         ┌──────────┴───────────┐
                         ▼                      ▼
              ┌──────────────────┐   ┌──────────────────┐
              │ Vercel Rewrite   │   │ Render WebSocket │
              │ /api/*           │   │ bağlantısı       │
              └────────┬─────────┘   └────────┬─────────┘
                       └──────────┬───────────┘
                                  ▼
                       ┌──────────────────────┐
                       │ FastAPI              │
                       │ Render               │
                       └──────────┬───────────┘
                                  │
                                  ▼
                       ┌──────────────────────┐
                       │ PostgreSQL           │
                       │ Neon                 │
                       └──────────────────────┘
```

- Tarayıcıdan yapılan HTTP API istekleri Vercel rewrite kuralıyla Render backend'ine aktarılır.
- Üretim ortamındaki WebSocket bağlantıları doğrudan Render backend'ine kurulur.
- Kalıcı uygulama verileri PostgreSQL üzerinde tutulur.
- Veritabanı şeması Alembic migration'larıyla yönetilir.

## Depo Yapısı

```text
MartVista/
├── backend/
│   ├── app/
│   │   ├── api/             # API uç noktaları
│   │   ├── core/            # Yapılandırma, güvenlik, logging, realtime
│   │   ├── db/              # Veritabanı bağlantısı ve oturum
│   │   ├── kimlik/          # İlk yönetici oluşturma
│   │   ├── models/          # SQLAlchemy modelleri
│   │   ├── repositories/    # Veri erişim katmanı
│   │   ├── schemas/         # İstek/yanıt şemaları
│   │   ├── services/        # İş kuralları
│   │   └── main.py          # FastAPI uygulaması
│   ├── alembic/             # Veritabanı migration'ları
│   ├── tests/               # Backend testleri
│   ├── pyproject.toml
│   └── README.md
├── frontend/
│   ├── src/
│   │   ├── assets/
│   │   ├── App.tsx
│   │   ├── api.ts
│   │   ├── MusteriArayuzu.tsx
│   │   ├── GarsonPaneli.tsx
│   │   ├── IstasyonPaneli.tsx
│   │   ├── KasaOperasyonPaneli.tsx
│   │   ├── MudurOperasyonPaneli.tsx
│   │   └── YoneticiYapilandirma.tsx
│   ├── package.json
│   └── vercel.json
├── Faz1/                    # Gereksinim ve operasyon senaryoları
├── Faz2/                    # Bildirim ve durum makinesi analizleri
├── Faz3/                    # Sistem mimarisi kararları
├── Faz4/                    # Veri modeli ve veritabanı tasarımı
├── FAZLAR.md                # Geliştirme fazları ve ilerleme
├── GENEL YAPI.md            # Genel sistem dokümantasyonu
├── Logo.webp
└── preview.jpeg
```

## Yerel Geliştirme Ortamı

### Gereksinimler

- Python 3.9
- Node.js ve npm (Vite 8 ile uyumlu bir Node.js sürümü)
- PostgreSQL
- Git

### 1. Depoyu klonlayın

```bash
git clone https://github.com/omERdem555/MartVista.git
cd MartVista
```

### 2. Backend kurulumu

```bash
cd backend
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

Linux/macOS:

```bash
source .venv/bin/activate
cp .env.example .env
```

Backend bağımlılıklarını yükleyin:

```bash
python -m pip install -e ".[dev]"
```

### 3. Ortam değişkenlerini yapılandırın

`backend/.env` dosyasını açın ve kendi yerel PostgreSQL bilgilerinizle düzenleyin:

```env
APP_NAME=MartıVista API
APP_VERSION=0.1.0
ENVIRONMENT=development
DEBUG=true

DATABASE_URL=postgresql+asyncpg://KULLANICI:PAROLA@localhost:5432/martivista
AUTH_SECRET_KEY=EN_AZ_32_KARAKTERLIK_GIZLI_ANAHTAR
PRODUCT_IMAGE_DIRECTORY=uploads/urun-gorselleri
```

Güçlü bir kimlik doğrulama anahtarı üretmek için:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

> Gerçek veritabanı parolanızı ve gizli anahtarınızı Git'e göndermeyin. `.env` dosyası paylaşılmamalıdır.

### 4. Veritabanını hazırlayın

Önce PostgreSQL üzerinde `martivista` isimli veritabanını oluşturun. Ardından backend klasöründeyken:

```bash
alembic upgrade head
```

İlk yönetici hesabını oluşturun:

```bash
python -m app.kimlik.ilk_yonetici
```

Komut yönetici parolasını terminal üzerinden ister. İlk yönetici hesabı oluşturulduktan sonra personel giriş ekranını kullanabilirsiniz.

### 5. Backend'i çalıştırın

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend:

- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- Sağlık kontrolü: http://127.0.0.1:8000/health
- Veritabanı sağlık kontrolü: http://127.0.0.1:8000/health/database

### 6. Frontend'i çalıştırın

Yeni bir terminal açın:

```bash
cd frontend
npm install
npm run dev
```

Vite geliştirme sunucusunu terminalde gösterilen yerel adreste açın. Geliştirme ortamında `/api` istekleri Vite proxy üzerinden `http://127.0.0.1:8000` adresine aktarılır.

### 7. Testleri çalıştırın

Backend testleri (`backend/` klasöründe):

```bash
pytest
```

Frontend üretim derlemesi (`frontend/` klasöründe):

```bash
npm run build
```

Frontend lint kontrolü:

```bash
npm run lint
```

## API ve Gerçek Zamanlı Bağlantılar

API uç noktaları `/api` öneki altında gruplanır. Ayrıntılı şema ve istek/yanıt örnekleri için canlı Swagger dokümantasyonunu kullanabilirsiniz:

**https://martvista.onrender.com/docs**

Önemli API alanları:

| Alan | Önek |
|---|---|
| Kimlik doğrulama | `/api/kimlik` |
| Kullanıcı yönetimi | `/api/kullanicilar` |
| Yönetim | `/api/yonetim` |
| Müşteri | `/api/musteri` |
| Garson | `/api/garson` |
| Hazırlama istasyonları | `/api/istasyon` |
| Operasyon | `/api/operasyon` |
| Kasa | `/api/kasa` |
| Bildirimler | `/api/bildirimler` |

WebSocket bağlantıları:

- Personel: `/api/ws/personel`
- Müşteri: `/api/ws/musteri`
- Onay bekleyen müşteri oturumu: `/api/ws/musteri-bekleyen`

WebSocket bağlantısı kurulduktan sonra istemci, ilgili oturum türüne ait kimlik doğrulama JSON mesajını göndermelidir. Personel ve müşteri bağlantıları farklı kimlik doğrulama bilgileri kullanır.

## Güvenlik Notları ve Bilinen Dağıtım Sınırları

- Personel parolaları Argon2id ile hash'lenir. Personel erişim belirteçleri JWT tabanlıdır ve kullanıcı etkinliği sürdükçe yenilenir; 30 dakika etkinlik olmadığında oturum sona erer.
- Personel rolü ve kullanıcı etkinliği backend tarafında doğrulanır.
- Müşteri oturum anahtarı 12 saat geçerlidir; veritabanında anahtarın kendisi yerine özeti saklanır.
- QR taraması tek başına masa oturumu açmaz; personel onayı gerekir.
- Giriş ve kayıt rate limit sayaçları mevcut uygulamada süreç belleğinde tutulur. Bu nedenle dağıtım tek backend örneğiyle sınırlandırılmalıdır. Birden fazla örneğe geçilecekse paylaşımlı rate-limit ve gerçek zamanlı mesajlaşma altyapısı gerekir.
- Gerçek zamanlı bağlantı yönetimi mevcut dağıtımda uygulama belleğinde tutulur; çoklu instance ölçeklemesi için ortak bir pub/sub veya mesaj aracısı gerekir.
- Render Free dosya sistemi kalıcı depolama garantisi vermez. Ürün görsellerinin servis yeniden başlatma veya yeniden dağıtım sonrasında korunması için kalıcı disk ya da harici nesne depolama çözümü gereklidir.
- Ödeme entegrasyonu bulunmaz. Kasa ekranı fiziksel olarak alınan nakit/kart/diğer ödemelerin sisteme kaydedilmesini sağlar; POS veya çevrimiçi ödeme sağlayıcısı üzerinden tahsilat yapmaz.

Bu sınırlar mevcut dağıtım mimarisinin bilinçli olarak belgelenmiş kısıtlarıdır; gerçek işletme ölçeğine geçmeden önce ele alınmalıdır.

## Geliştirme Yol Haritası

Proje, analizden production hazırlığına uzanan fazlar halinde yürütülmektedir. Ayrıntılı kararlar ve senaryolar ilgili klasörlerde tutulur.

| Aşama | Kapsam |
|---|---|
| Analiz | Gereksinimler, aktörler, sipariş senaryoları, bildirim ve durum makineleri |
| Mimari | Sistem mimarisi, teknoloji kararları ve veri modeli |
| Temel sistem | Backend, kimlik doğrulama, RBAC ve yönetim |
| Operasyon | QR müşteri akışı, sipariş, garson, bar, mutfak, kasa ve bildirimler |
| Güvenlik | Abuse protection, yetkilendirme ve güvenlik sertleştirmesi |
| Doğrulama | Birim, entegrasyon, uçtan uca, gerçek operasyon ve performans testleri |
| Yayına hazırlık | İzleme, yedekleme, kurtarma ve V1.0 hazırlığı |

Güncel faz durumu için [FAZLAR.md](./FAZLAR.md) ve [GENEL YAPI.md](./GENEL%20YAPI.md) dosyalarına bakın.

## Katkı ve Geliştirme

Hata bildirimi, güvenlik bulgusu veya geliştirme önerisi için GitHub Issues kullanılabilir:

https://github.com/omERdem555/MartVista/issues

Güvenlik açığı bildirimlerinde gerçek kullanıcı verilerini değiştirmeyin, hizmet kesintisine yol açmayın ve hassas verileri herkese açık issue içerisine eklemeyin.

## Lisans

Bu depoda şu anda bir açık kaynak lisans dosyası tanımlı değildir. Açık kaynak kullanım, değiştirme ve dağıtım izinleri lisans eklenene kadar ayrıca varsayılmamalıdır.
