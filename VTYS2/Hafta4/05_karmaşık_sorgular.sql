-- Aynı masa oturumunda QR ve garson siparişlerini birlikte listeleme
SELECT
    s.id,
    s.kaynak,
    s.durum,
    s.olusturma_tarihi
FROM siparisler s
WHERE s.masa_oturum_id = :masa_oturum_id
ORDER BY s.olusturma_tarihi;

-- Masa hesap toplamı ve ödenen tutar arasındaki açık bakiye
SELECT
    mo.id AS masa_oturum_id,
    COALESCE(SUM(sk.adet * sk.birim_fiyat), 0) AS hesap_toplam,
    COALESCE(SUM(od.tutar) FILTER (
        WHERE od.durum = 'TAMAMLANDI'
    ), 0) AS odenen,
    COALESCE(SUM(sk.adet * sk.birim_fiyat), 0)
        - COALESCE(SUM(od.tutar) FILTER (
            WHERE od.durum = 'TAMAMLANDI'
        ), 0) AS acik_bakiye
FROM masa_oturumlari mo
LEFT JOIN siparisler s
    ON s.masa_oturum_id = mo.id
    AND s.durum <> 'IPTAL'
LEFT JOIN siparis_kalemleri sk
    ON sk.siparis_id = s.id
    AND sk.durum <> 'IPTAL'
LEFT JOIN odemeler od
    ON od.masa_oturum_id = mo.id
GROUP BY mo.id;

-- Alt sorgu ile en çok satan ilk 10 ürün
SELECT
    u.id,
    u.ad,
    urun_toplam.satilan_adet
FROM urunler u
JOIN (
    SELECT
        sk.urun_id,
        SUM(sk.adet) AS satilan_adet
    FROM siparis_kalemleri sk
    WHERE sk.durum <> 'IPTAL'
    GROUP BY sk.urun_id
) urun_toplam ON urun_toplam.urun_id = u.id
ORDER BY urun_toplam.satilan_adet DESC
LIMIT 10;
