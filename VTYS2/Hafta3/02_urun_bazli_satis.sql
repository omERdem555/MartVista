SELECT
    k.ad AS kategori,
    u.ad AS urun,
    hi.kod AS hazirlama_istasyonu,
    COUNT(sk.id) AS siparis_kalem_sayisi,
    SUM(sk.adet) AS satilan_adet,
    SUM(sk.adet * sk.birim_fiyat) AS toplam_satis
FROM siparis_kalemleri sk
JOIN urunler u ON u.id = sk.urun_id
JOIN kategoriler k ON k.id = u.kategori_id
JOIN hazirlama_istasyonlari hi ON hi.id = sk.hazirlama_istasyonu_id
WHERE sk.durum <> 'IPTAL'
GROUP BY k.ad, u.ad, hi.kod
ORDER BY toplam_satis DESC;
