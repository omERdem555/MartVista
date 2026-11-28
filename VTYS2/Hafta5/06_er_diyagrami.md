# 5. Hafta - ER Diyagramı ve İlişkisel Tasarım

```mermaid
erDiagram
    KATEGORILER ||--o{ URUNLER : icerir
    HAZIRLAMA_ISTASYONLARI ||--o{ URUNLER : hazirlar
    URUNLER ||--o{ URUN_SECENEKLERI : sunar
    MASALAR ||--o{ MASA_OTURUMLARI : acar
    MASA_OTURUMLARI ||--o{ MUSTERI_OTURUMLARI : kabul eder
    MUSTERI_OTURUMLARI ||--o| SEPETLER : sahip olur
    SEPETLER ||--o{ SEPET_KALEMLERI : icerir
    URUNLER ||--o{ SEPET_KALEMLERI : secilir
    URUN_SECENEKLERI ||--o{ SIPARIS_KALEM_SECENEKLERI : secilir
    MASA_OTURUMLARI ||--o{ SIPARISLER : alir
    SIPARISLER ||--o{ SIPARIS_KALEMLERI : icerir
    URUNLER ||--o{ SIPARIS_KALEMLERI : referans verir
    HAZIRLAMA_ISTASYONLARI ||--o{ SIPARIS_KALEMLERI : hazirlar
    SIPARIS_KALEMLERI ||--o{ SIPARIS_KALEM_SECENEKLERI : icerir
    MASA_OTURUMLARI ||--o{ HESAP_ISTEKLERI : ister
    MUSTERI_OTURUMLARI o|--o{ HESAP_ISTEKLERI : talep eder
    KULLANICILAR o|--o{ HESAP_ISTEKLERI : isler
    MASA_OTURUMLARI ||--o{ ODEMELER : olusturur
    KULLANICILAR o|--o{ ODEMELER : alir
    ROLLER ||--o{ KULLANICI_ROLLERI : atanir
    KULLANICILAR ||--o{ KULLANICI_ROLLERI : sahip olur
    KULLANICILAR o|--o{ BILDIRIMLER : alir
    KULLANICILAR o|--o{ DENETIM_KAYITLARI : islem yapar
```
