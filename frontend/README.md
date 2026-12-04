# MartıVista Personel Portalı

Faz 3 kararlarına uygun React + TypeScript tek sayfa uygulamasıdır. Personel
girişi backend kimlik doğrulama uç noktalarını kullanır. Kullanıcı tek role
sahipse doğrudan o çalışma alanına alınır; birden fazla etkin rolü varsa rol
seçmesi istenir. Yeni hesaplar herkese açık kayıt formundan değil, yönetici
yetkisiyle oluşturulur.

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

Garson, bar, mutfak, kasa, admin ve müdür/yönetim çalışma alanları hesaba
atanmış etkin rollere göre gösterilir. Backend'i henüz bulunmayan operasyon
ekranları arayüzde açıkça hazırlık aşamasında belirtilir.
