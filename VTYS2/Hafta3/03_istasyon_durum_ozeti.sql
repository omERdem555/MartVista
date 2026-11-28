SELECT
    hi.kod AS istasyon,
    sk.durum AS urun_durumu,
    COUNT(*) AS urun_sayisi,
    SUM(sk.adet) AS toplam_adet
FROM siparis_kalemleri sk
JOIN hazirlama_istasyonlari hi
    ON hi.id = sk.hazirlama_istasyonu_id
GROUP BY hi.kod, sk.durum
ORDER BY hi.kod, sk.durum;
