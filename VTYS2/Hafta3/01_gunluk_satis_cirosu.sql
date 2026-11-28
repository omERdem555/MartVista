SELECT
    CAST(s.olusturma_tarihi AS DATE) AS islem_tarihi,
    s.durum AS siparis_durumu,
    COUNT(*) AS siparis_sayisi,
    COALESCE(SUM(sk.adet * sk.birim_fiyat), 0) AS toplam_tutar
FROM siparisler s
JOIN siparis_kalemleri sk ON sk.siparis_id = s.id
WHERE s.durum <> 'IPTAL'
GROUP BY CAST(s.olusturma_tarihi AS DATE), s.durum
ORDER BY islem_tarihi DESC, siparis_durumu;
