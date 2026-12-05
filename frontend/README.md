# MartıVista Personel Portalı

Faz 3 kararlarına uygun React + TypeScript tek sayfa uygulamasıdır. Personel
girişi ve kayıt başvurusu backend kimlik doğrulama uç noktalarını kullanır.
Kayıt başvurusu bir veya daha fazla personel rolü ister; yönetici
onaylayıncaya kadar hesap devre dışı kalır. Kullanıcı tek role
sahipse doğrudan o çalışma alanına alınır; birden fazla etkin rolü varsa rol
seçmesi istenir. Yeni hesaplar herkese açık kayıt formundan değil, yönetici
yetkisiyle oluşturulur.

Yönetici panelindeki **Kullanıcı yönetimi** alanı etkin rolleri değiştirme,
en az 12 karakterli yeni parola belirleme ve hesabı arşivleyerek silme
işlemlerini sağlar. Silme onayla ilerler; arşivlenen hesap giriş yapamaz ve
kullanıcı listesinde görünmez. Kendi yönetici hesabı panelden silinemez.

## Geliştirme

1. Backend'i `backend` klasöründe çalıştırın:

   ```powershell
   ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```

2. Bu klasörde Vite'ı başlatın:

   ```powershell
   npm install
   npm run dev
   ```

Yerel Vite sunucusu `/api` isteklerini `http://127.0.0.1:8000` backend'ine
iletir.

## Doğrulama

```powershell
npm run lint
npm run build
```

Garson, Bar, mutfak, kasa, admin ve müdür/yönetim çalışma alanları hesaba
atanmış etkin rollere göre gösterilir. Backend'i henüz bulunmayan operasyon
ekranları arayüzde açıkça hazırlık aşamasında belirtilir.
