# FAZ 0 — Mevcut Sistem Analizi

## AMAÇ

Mevcut sistemin aslında oldukça basit bir dijital menü olduğunu doğrulamak ve yeni sistem açısından hangi özelliklerin mevcutta bulunduğunu belirlemek.

## Şu an anlattığın akış

```text
Müşteri
   │
   ├── QR okutuyor
   │
   ▼
Menü
   │
   ├── Kategoriler
   │      └── Balıklar
   │             └── Van Balığı
   │
   ▼
Ürün bilgisi
   │
   └── Fiyat + açıklama


Yeni sistemde bunu:

QR
 │
 ▼
Masa
 │
 ▼
Menü
 │
 ▼
Ürün
 │
 ├── Adet
 ├── Seçenekler
 ├── Tercihler
 └── Notlar
 │
 ▼
SEPET
 │
 ├── Ürün ekle
 ├── Ürün çıkar
 ├── Adet değiştir
 └── Henüz gönderilmedi
 │
 ▼
SİPARİŞİ ONAYLA
 │
 ▼
MERKEZİ SİPARİŞ
 │
 ├───────────────┬───────────────┬───────────────┐
 ▼               ▼               ▼               ▼
Garson          Kasa            Bar           Mutfak


haline getireceğiz.

Buradaki sepet / sipariş ayrımını özellikle doğru buluyorum.

Kritik Model: Sepet ≠ Sipariş
Bu ayrımı baştan veri modeline de yansıtacağız.

Sepet
Müşterinin henüz tamamlamadığı çalışma alanı:

Sepet
├── Türk Kahvesi × 2
│   ├── 1 Sade
│   └── 1 Orta
├── Kola × 1
└── Balık × 1


Müşteri burada:

Ekleyebilir.
Çıkarabilir.
Adet değiştirebilir.
Seçenek değiştirebilir.
Henüz operasyon başlamaz.

Sipariş
Müşteri "Siparişi Onayla" dediği anda oluşan kayıt:
ORDER #10452

Masa: 45
Kaynak: QR

Türk Kahvesi × 2
Kola × 1
Balık × 1

Durum: Yeni

Bundan sonra bu kayıt operasyonun parçasıdır.

Bu nedenle:

Sepet üzerinde yapılan değişiklik ile oluşturulmuş sipariş üzerinde yapılan değişiklik aynı işlem olmamalı.

Bunu ileride özellikle detaylandıracağız.

Sipariş Kaynağı
Senin verdiğin bilgiyle artık önemli bir domain kuralı da netleşti:

Order Source

QR
WAITER

Örneğin:

ORDER #10452
Masa 45
📱 QR

ve:

ORDER #10453
Masa 45
✋ WAITER

Buradaki sembol yalnızca UI göstergesi olmayacak.

Sipariş kaynağı veritabanındaki gerçek bir alan olacak.

Dolayısıyla ileride:

Raporlama
Sipariş geçmişi
Garson performansı
QR kullanım oranı
Manuel/dijital sipariş karşılaştırması
gibi şeyler de yapılabilir.

Çift Sipariş Durumu
Verdiğin örnek de sistem açısından önemli:
Masa 45

📱 Kola × 1

↓

Garson:
"Kola da alabilir miyiz?"

↓

✋ Kola × 1

Burada sistem:

⚠️ Masa 45'te Kola zaten mevcut.

şeklinde bir uyarı verebilir:
Mevcut:
1 adet

Yeni:
1 adet

[İptal] [Yine de Ekle]

Ama otomatik engellemez.

Çünkü gerçek operasyon açısından:

"Zaten kola var, ikinciyi sipariş edemezsiniz."

demek yanlış olur.

Bu konu FAZ 1'de ayrıca UX/domain kuralı olarak ele alınacak.

Bar / Mutfak Ayrımı
Burada da önemli bir nokta ortaya çıktı.

Sipariş doğrudan:
BAR
MUTFAK

diye ikiye ayrılmamalı.

Daha doğru model büyük ihtimalle ürünün hangi operasyon istasyonuna bağlı olduğunu tanımlamak olacaktır.

Örneğin:
Türk Kahvesi
→ BAR

Kola
→ BAR

Van Balığı
→ MUTFAK

Hamburger
→ MUTFAK

Dolayısıyla:
ORDER #10452
Masa 45

Türk Kahvesi × 2 ──→ BAR
Kola × 1 ──────────→ BAR
Van Balığı × 1 ────→ MUTFAK

olabilir.

Böylece tek siparişten farklı istasyonlara otomatik iş düşebilir.

Bu ayrıntıyı FAZ 1'de kesinleştireceğiz.

Gerçek Zamanlı Akış
Senin tarif ettiğin sistemde WebSocket için çok net adaylar oluşmaya başladı:
Müşteri
   │
   │ Sipariş oluştur
   ▼
Backend
   │
   ├──→ Garson
   ├──→ Kasa
   ├──→ Bar
   └──→ Mutfak

Örneğin yeni sipariş geldiğinde garson ekranının yenilenmesine gerek kalmadan:
🔔 Yeni Sipariş

Masa 45
📱 QR

3 ürün

şeklinde düşebilir.

Bar:
🔔 Yeni İş

Masa 45

Türk Kahvesi × 2
Kola × 1

Mutfak ise yalnızca kendisine ait ürünleri görebilir.

Ama WebSocket'in kesin mimarisini henüz belirlemiyoruz.

Şu Anda Ortaya Çıkan Ana Sistem
Mevcut sistemi inceledikten sonra hedef sistem kabaca şu hale geliyor:
                         ┌───────────────┐
                         │   BACKEND     │
                         │               │
                         │ Sipariş       │
                         │ Masa          │
                         │ Ürün          │
                         │ Kullanıcı     │
                         │ Kasa          │
                         │ Bildirim      │
                         └───────┬───────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                  │
              ▼                  ▼                  ▼
         CUSTOMER             STAFF              ADMIN
              │                  │                  │
           QR Menü          ┌─────┼─────┐       Yönetim
              │              │     │     │
           Sepet          Garson  Bar   Kasa
              │           Panel  Mutfak Panel
              │
          Sipariş



Burada özellikle tek merkezi sipariş sistemi yaklaşımını koruyacağız.

FAZ 0 Sonucu
Şu anda elimizde kaynak kodu olmadığı için mevcut sistemi kod seviyesinde analiz etme aşamasına geçemiyoruz.

Ancak bu problem değil.

Çünkü senin söylediğin gibi:

Daha ilk baştan beraber başlayalım.

Bu durumda mevcut QR menüyü referans sistem / mevcut operasyon olarak kabul edip yeni sistemi sıfırdan tasarlayacağız.

Mevcut sitedeki:

Kategori yapısı
Ürün yapısı
Ürün detayları
Fiyatlandırma
Menü navigasyonu
bizim başlangıç gereksinimlerimiz olacak.

Bunun üzerine sipariş ve operasyon katmanını ekleyeceğiz.

Bundan Sonra: FAZ 1 — Gereksinim Analizi
Henüz FAZ 1'e geçip mimari veya kod üretmeyeceğim.

Önce FAZ 0'ın sonucu olarak elimizde şu gerçekler var:

Alan    	                Mevcut Durum
QR Menü 	                Var
Kategoriler 	            Var
Ürünler	                    Var
Ürün detayları	            Çok basit
Dijital sipariş	            Yok / mevcut akışta yok
Sepet	                    Yok
Sipariş sistemi	            Garson cihazı üzerinden manuel
Garson paneli	            Mevcut
Bar/Mutfak  	            Yeni sistem kapsamında
Kasa	                    Yeni sistem kapsamında
Masa yönetimi	            Yeni sistem kapsamında
Sipariş kaynağı	QR /        Manuel olarak tasarlanacak
Gerçek zamanlı bildirim 	Yeni sistem kapsamında
Ürün seçenekleri	        Yeni sistem kapsamında
RBAC	                    Yeni sistem kapsamında
Raporlama	                Yeni sistem kapsamında

Bundan sonraki işimiz:

"Hangi teknolojiyi kullanalım?"

değil.

Önce:

Gerçek kafede hangi aktör, hangi durumda, hangi işlemi yapıyor?

sorusunu eksiksiz cevaplamak.

Bunu tamamladıktan sonra teknoloji ve mimari kararları çok daha sağlıklı verebiliriz.