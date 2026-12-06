import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api } from './api'

interface Masa {
  masa_oturumu_id: string
  masa_id: string
  masa_numarasi: number
  masa_adi: string
  bolge: string | null
  acilis_tarihi: string
  siparis_sayisi: number
  hazir_siparis_sayisi: number
}

interface Kategori {
  id: string
  ad: string
  sira: number
}

interface UrunSecenegi {
  id: string
  ad: string
  ek_fiyat: number | string
}

interface Urun {
  id: string
  ad: string
  aciklama: string | null
  fiyat: number | string
  secenekler: UrunSecenegi[]
}

interface SiparisKalemi {
  id: string
  urun_id: string
  urun_adi: string
  birim_fiyat: number | string
  adet: number
  musteri_notu: string | null
  degisiklikler: { id: string; aciklama: string; durum: string }[]
  durum: string
  secenekler: (UrunSecenegi & { urun_secenegi_id?: string })[]
}

interface Siparis {
  id: string
  masa_oturumu_id: string
  masa_numarasi: number
  masa_adi: string
  kaynak: string
  durum: string
  olusturma_tarihi: string
  toplam: number | string
  kalemler: SiparisKalemi[]
}

interface MasaDetayi extends Masa {
  siparisler: Siparis[]
}

interface DegisiklikIstegi {
  id: string
  siparis_id: string
  masa_oturumu_id: string
  masa_numarasi: number
  masa_adi: string
  aciklama: string
  urun_adi: string
  durum: string
  olusturma_tarihi: string
}

interface TaslakKalem {
  anahtar: string
  urun_id: string
  urun_adi: string
  adet: number
  musteri_notu: string
  urun_secenegi_idleri: string[]
}

interface Props {
  token: string
  page: 'masalar' | 'degisiklik-istekleri'
  onNavigate: (yol: string) => void
}

const durumAdlari: Record<string, string> = {
  YENI: 'Yeni',
  HAZIRLANIYOR: 'Hazırlanıyor',
  HAZIR: 'Hazır',
  TESLIM_EDILDI: 'Teslim edildi',
  IPTAL: 'İptal',
}

function para(deger: number | string) {
  return `${Number(deger).toLocaleString('tr-TR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} ₺`
}


export default function GarsonPaneli({ token, page, onNavigate }: Props) {
  const [masalar, setMasalar] = useState<Masa[]>([])
  const [masaDetayi, setMasaDetayi] = useState<MasaDetayi | null>(null)
  const [seciliMasaId, setSeciliMasaId] = useState('')
  const [kategoriler, setKategoriler] = useState<Kategori[]>([])
  const [kategoriId, setKategoriId] = useState('')
  const [urunler, setUrunler] = useState<Urun[]>([])
  const [urunId, setUrunId] = useState('')
  const [adet, setAdet] = useState(1)
  const [urunNotu, setUrunNotu] = useState('')
  const [urunSecenekleri, setUrunSecenekleri] = useState<string[]>([])
  const [taslakKalemler, setTaslakKalemler] = useState<TaslakKalem[]>([])
  const [duzenlenenSiparisId, setDuzenlenenSiparisId] = useState<string | null>(null)
  const [degisiklikIstekleri, setDegisiklikIstekleri] = useState<DegisiklikIstegi[]>([])
  const [yukleniyor, setYukleniyor] = useState(true)
  const [islemde, setIslemde] = useState(false)
  const [hata, setHata] = useState('')
  const [bilgi, setBilgi] = useState('')

  const masalariYukle = useCallback(async () => {
    const sonuc = await api<Masa[]>('/garson/masalar', {}, token)
    setMasalar(sonuc)
    setSeciliMasaId((onceki) =>
      sonuc.some((masa) => masa.masa_oturumu_id === onceki)
        ? onceki
        : sonuc[0]?.masa_oturumu_id ?? '',
    )
  }, [token])

  const degisiklikIstekleriniYukle = useCallback(async () => {
    setDegisiklikIstekleri(
      await api<DegisiklikIstegi[]>('/garson/degisiklik-istekleri', {}, token),
    )
  }, [token])

  const masaDetayiniYukle = useCallback(async (oturumId: string) => {
    if (!oturumId) {
      setMasaDetayi(null)
      return
    }
    const sonuc = await api<MasaDetayi>(`/garson/oturumlar/${oturumId}`, {}, token)
    setMasaDetayi(sonuc)
  }, [token])

  useEffect(() => {
    let active = true
    async function yukle() {
      try {
        await Promise.all([masalariYukle(), degisiklikIstekleriniYukle()])
        if (active) setHata('')
      } catch (error) {
        if (active) setHata(error instanceof Error ? error.message : 'Garson verileri yüklenemedi.')
      } finally {
        if (active) setYukleniyor(false)
      }
    }
    void yukle()
    const timer = window.setInterval(() => {
      void Promise.all([masalariYukle(), degisiklikIstekleriniYukle()])
        .then(() => { if (active) setHata('') })
        .catch((error: unknown) => {
          if (active) setHata(error instanceof Error ? error.message : 'Garson verileri yenilenemedi.')
        })
    }, 10000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [degisiklikIstekleriniYukle, masalariYukle])

  useEffect(() => {
    if (!seciliMasaId) {
      return
    }
    let active = true
    const yukle = () => {
      void masaDetayiniYukle(seciliMasaId).catch((error: unknown) => {
        if (active) setHata(error instanceof Error ? error.message : 'Masa ayrıntısı yüklenemedi.')
      })
    }
    yukle()
    const timer = window.setInterval(yukle, 10000)
    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [masaDetayiniYukle, seciliMasaId])

  useEffect(() => {
    let active = true
    void api<Kategori[]>('/musteri/kategoriler')
      .then((sonuc) => {
        if (!active) return
        setKategoriler(sonuc)
        setKategoriId((onceki) =>
          sonuc.some((kategori) => kategori.id === onceki)
            ? onceki
            : sonuc[0]?.id ?? '',
        )
      })
      .catch((error: unknown) => {
        if (active) setHata(error instanceof Error ? error.message : 'Menü kategorileri yüklenemedi.')
      })
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!kategoriId) {
      return
    }
    let active = true
    void api<Urun[]>(`/musteri/kategoriler/${kategoriId}/urunler`)
      .then((sonuc) => { if (active) setUrunler(sonuc) })
      .catch((error: unknown) => {
        if (active) setHata(error instanceof Error ? error.message : 'Menü ürünleri yüklenemedi.')
      })
    return () => { active = false }
  }, [kategoriId])

  const seciliUrun = urunler.find((urun) => urun.id === urunId)

  function taslagaEkle() {
    if (!seciliUrun) return
    const anahtar = `${seciliUrun.id}:${urunSecenekleri.slice().sort().join(',')}:${urunNotu.trim()}`
    setTaslakKalemler((mevcut) => {
      const eslesen = mevcut.find((kalem) => kalem.anahtar === anahtar)
      if (eslesen) {
        return mevcut.map((kalem) =>
          kalem.anahtar === anahtar
            ? { ...kalem, adet: Math.min(kalem.adet + adet, 99) }
            : kalem,
        )
      }
      return [...mevcut, {
        anahtar,
        urun_id: seciliUrun.id,
        urun_adi: seciliUrun.ad,
        adet,
        musteri_notu: urunNotu.trim(),
        urun_secenegi_idleri: urunSecenekleri,
      }]
    })
    setAdet(1)
    setUrunNotu('')
    setUrunSecenekleri([])
    setBilgi('')
  }

  function siparisiDuzenlemeyeAl(siparis: Siparis) {
    setDuzenlenenSiparisId(siparis.id)
    setTaslakKalemler(siparis.kalemler
      .filter((kalem) => kalem.durum !== 'IPTAL')
      .map((kalem, index) => ({
        anahtar: `${siparis.id}:${index}`,
        urun_id: kalem.urun_id,
        urun_adi: kalem.urun_adi,
        adet: kalem.adet,
        musteri_notu: kalem.musteri_notu ?? '',
        urun_secenegi_idleri: kalem.secenekler.map(
          (secenek) => secenek.urun_secenegi_id ?? secenek.id,
        ),
      })))
    setBilgi('Değişiklikleri tamamlayıp siparişi kaydedin.')
    setHata('')
  }

  function taslakAdediniDegistir(anahtar: string, yeniAdet: number) {
    setTaslakKalemler((mevcut) => yeniAdet > 0
      ? mevcut.map((kalem) => kalem.anahtar === anahtar ? { ...kalem, adet: yeniAdet } : kalem)
      : mevcut.filter((kalem) => kalem.anahtar !== anahtar))
  }

  async function siparisKaydet(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!seciliMasaId || taslakKalemler.length === 0 || islemde) return
    setIslemde(true)
    setHata('')
    setBilgi('')
    try {
      const body = JSON.stringify({
        kalemler: taslakKalemler.map((kalem) => ({
          urun_id: kalem.urun_id,
          adet: kalem.adet,
          musteri_notu: kalem.musteri_notu || null,
          urun_secenegi_idleri: kalem.urun_secenegi_idleri,
        })),
      })
      if (duzenlenenSiparisId) {
        await api(`/garson/siparisler/${duzenlenenSiparisId}`, { method: 'PUT', body }, token)
      } else {
        await api(`/garson/oturumlar/${seciliMasaId}/siparisler`, { method: 'POST', body }, token)
      }
      setTaslakKalemler([])
      setDuzenlenenSiparisId(null)
      await Promise.all([masaDetayiniYukle(seciliMasaId), masalariYukle()])
      setBilgi('Sipariş kaydedildi.')
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sipariş kaydedilemedi.')
    } finally {
      setIslemde(false)
    }
  }

  async function siparisiIptalEt(siparis: Siparis) {
    if (!window.confirm(`Masa ${siparis.masa_numarasi} siparişi iptal edilsin mi?`)) return
    setIslemde(true)
    setHata('')
    try {
      await api(`/garson/siparisler/${siparis.id}`, { method: 'DELETE' }, token)
      await Promise.all([masaDetayiniYukle(siparis.masa_oturumu_id), masalariYukle()])
      setBilgi('Sipariş iptal edildi.')
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sipariş iptal edilemedi.')
    } finally {
      setIslemde(false)
    }
  }

  async function hazirSiparisiTeslimEt(siparis: Siparis) {
    setIslemde(true)
    setHata('')
    try {
      await api(`/garson/siparisler/${siparis.id}/teslim-et`, { method: 'POST' }, token)
      await Promise.all([masaDetayiniYukle(siparis.masa_oturumu_id), masalariYukle()])
      setBilgi(`Masa ${siparis.masa_numarasi} siparişi teslim edildi olarak işaretlendi.`)
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sipariş teslim edilemedi.')
    } finally {
      setIslemde(false)
    }
  }

  async function siparisDurumunuIlerle(siparis: Siparis, durum: 'HAZIRLANIYOR' | 'HAZIR') {
    setIslemde(true)
    setHata('')
    try {
      await api(`/garson/siparisler/${siparis.id}/durum`, {
        method: 'PATCH',
        body: JSON.stringify({ durum }),
      }, token)
      await Promise.all([masaDetayiniYukle(siparis.masa_oturumu_id), masalariYukle()])
      setBilgi(`Masa ${siparis.masa_numarasi} siparişi ${durumAdlari[durum]} aşamasına geçirildi.`)
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sipariş durumu güncellenemedi.')
    } finally {
      setIslemde(false)
    }
  }

  async function degisiklikIsteginiYanitla(istek: DegisiklikIstegi, karar: 'KABUL_ET' | 'REDDET') {
    setIslemde(true)
    setHata('')
    try {
      await api(`/garson/degisiklik-istekleri/${istek.id}/karar`, {
        method: 'POST',
        body: JSON.stringify({ karar }),
      }, token)
      await degisiklikIstekleriniYukle()
      if (karar === 'KABUL_ET') {
        setSeciliMasaId(istek.masa_oturumu_id)
        onNavigate('/personel/garson/masalar')
        setBilgi('Talep kabul edildi. Sipariş henüz hazırlanmaya başlamadıysa siparişi düzenleyebilirsiniz.')
      } else {
        setBilgi('Değişiklik talebi reddedildi.')
      }
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Değişiklik talebi yanıtlanamadı.')
    } finally {
      setIslemde(false)
    }
  }

  return (
    <div className="manager-operations waiter-operations">
      {hata && <div className="inline-alert" role="alert">{hata}</div>}
      {bilgi && <div className="management-success" role="status">{bilgi}</div>}
      {yukleniyor && <div className="empty-panel"><p>Garson çalışma alanı yükleniyor...</p></div>}

      {page === 'degisiklik-istekleri' ? (
        <section className="requests-section">
          <div className="section-title-row">
            <div><p className="eyebrow">MÜŞTERİ TALEPLERİ</p><h2>Sipariş değişiklik istekleri</h2></div>
            <span className="live-badge"><i /> 10 sn'de yenilenir</span>
          </div>
          {degisiklikIstekleri.length ? (
            <div className="configuration-list">
              {degisiklikIstekleri.map((istek) => (
                <article className="configuration-card" key={istek.id}>
                  <div className="manager-order-heading">
                    <div>
                      <strong>Masa {istek.masa_numarasi} · Sipariş #{istek.siparis_id.slice(0, 8).toLocaleUpperCase('tr-TR')}</strong>
                      <span>{new Date(istek.olusturma_tarihi).toLocaleTimeString('tr-TR')}</span>
                    </div>
                  </div>
                  <p className="waiter-change-text">Ürün: {istek.urun_adi}</p>
                  <p className="waiter-change-text">{istek.aciklama}</p>
                  <div className="request-actions">
                    <button className="approve-button" disabled={islemde} onClick={() => void degisiklikIsteginiYanitla(istek, 'KABUL_ET')}>Kabul et</button>
                    <button className="reject-button" disabled={islemde} onClick={() => void degisiklikIsteginiYanitla(istek, 'REDDET')}>Reddet</button>
                    <button className="secondary-button" onClick={() => {
                      setSeciliMasaId(istek.masa_oturumu_id)
                      onNavigate('/personel/garson/masalar')
                    }}>Masayı aç</button>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="empty-panel"><span>✓</span><strong>Bekleyen değişiklik talebi yok</strong></div>
          )}
        </section>
      ) : (
        <div className="waiter-layout">
          <section className="waiter-table-column">
            <div className="section-title-row">
              <div><p className="eyebrow">AKTİF SERVİS</p><h2>Masalar</h2></div>
              <span className="read-only-badge">{masalar.length} açık masa</span>
            </div>
            {masalar.length ? (
              <div className="waiter-table-list">
                {masalar.map((masa) => (
                  <button
                    className={`waiter-table-card${seciliMasaId === masa.masa_oturumu_id ? ' active' : ''}`}
                    key={masa.masa_oturumu_id}
                    type="button"
                    onClick={() => {
                      setSeciliMasaId(masa.masa_oturumu_id)
                      setTaslakKalemler([])
                      setDuzenlenenSiparisId(null)
                      setHata('')
                    }}
                  >
                    <span className="waiter-table-mark">⌂</span>
                    <span className="waiter-table-copy">
                      <strong>Masa {masa.masa_numarasi} · {masa.masa_adi}</strong>
                      <small>{masa.bolge || 'Bölge belirtilmemiş'} · {masa.siparis_sayisi} sipariş</small>
                    </span>
                    {masa.hazir_siparis_sayisi > 0 && (
                      <span className="waiter-ready-count">{masa.hazir_siparis_sayisi} hazır</span>
                    )}
                  </button>
                ))}
              </div>
            ) : (
              <div className="empty-panel"><p>Açık masa oturumu yok.</p></div>
            )}
          </section>

          <section className="waiter-detail-column">
            {!masaDetayi || masaDetayi.masa_oturumu_id !== seciliMasaId ? (
              <div className="empty-panel"><p>İşlem yapmak için açık bir masa seçin.</p></div>
            ) : (
              <>
                <div className="section-title-row">
                  <div>
                    <p className="eyebrow">MASA DETAYI · {masaDetayi.bolge || 'GENEL'}</p>
                    <h2>Masa {masaDetayi.masa_numarasi} · {masaDetayi.masa_adi}</h2>
                  </div>
                  <span className="live-badge"><i /> Canlı</span>
                </div>

                <section className="waiter-order-section">
                  <div className="waiter-subheading">
                    <h3>Aktif siparişler</h3>
                    <span>{masaDetayi.siparisler.filter((siparis) => !['IPTAL', 'TESLIM_EDILDI'].includes(siparis.durum)).length}</span>
                  </div>
                  {masaDetayi.siparisler.length ? (
                    <div className="configuration-list">
                      {masaDetayi.siparisler.map((siparis) => (
                        <article className={`configuration-card${siparis.durum === 'HAZIR' ? ' waiter-ready-order' : ''}`} key={siparis.id}>
                          <div className="manager-order-heading">
                            <div>
                              <div className="waiter-order-number-row">
                              <strong>Sipariş #{siparis.id.slice(0, 8).toLocaleUpperCase('tr-TR')}</strong>
                              <span className={`order-source-badge ${siparis.kaynak === 'QR' ? 'order-source-qr' : 'order-source-waiter'}`}>{siparis.kaynak === 'QR' ? 'QR m\u00fc\u015fteri' : 'Garson manuel'}</span>
                              </div>
                            </div>
                            <span className={`status-pill${siparis.durum === 'HAZIR' ? ' status-pill-ready' : ''}`}>
                              {durumAdlari[siparis.durum] ?? siparis.durum}
                            </span>
                          </div>
                          <ul className="waiter-order-items">
                            {siparis.kalemler.filter((kalem) => kalem.durum !== 'IPTAL').map((kalem) => (
                              <li key={kalem.id}>
                                <span><b>{kalem.adet} ×</b> {kalem.urun_adi}
                                  {kalem.secenekler.length > 0 && <small>{kalem.secenekler.map((secenek) => secenek.ad).join(' · ')}</small>}
                                  {kalem.musteri_notu && <small>Not: {kalem.musteri_notu}</small>}
                                  {kalem.degisiklikler.map((degisiklik) => <small key={degisiklik.id}>{degisiklik.durum === 'BEKLIYOR' ? 'Değişiklik (onay bekliyor): ' : 'Değişiklik: '}{degisiklik.aciklama}</small>)}
                                </span>
                              </li>
                            ))}
                          </ul>
                          <div className="waiter-order-actions">
                            <strong>{para(siparis.toplam)}</strong>
                            {siparis.durum === 'YENI' && (
                              <>
                                <button className="secondary-button" disabled={islemde} onClick={() => siparisiDuzenlemeyeAl(siparis)}>Düzenle</button>
                                <button className="reject-button" disabled={islemde} onClick={() => void siparisiIptalEt(siparis)}>İptal</button>
                              </>
                            )}
                            {siparis.durum === 'HAZIR' && (
                              <button className="approve-button" disabled={islemde} onClick={() => void hazirSiparisiTeslimEt(siparis)}>Teslim edildi</button>
                            )}
                            {siparis.durum === 'YENI' && (
                              <button className="approve-button" disabled={islemde} onClick={() => void siparisDurumunuIlerle(siparis, 'HAZIRLANIYOR')}>Hazırlanıyor</button>
                            )}
                            {siparis.durum === 'HAZIRLANIYOR' && (
                              <button className="approve-button" disabled={islemde} onClick={() => void siparisDurumunuIlerle(siparis, 'HAZIR')}>Hazır</button>
                            )}
                          </div>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="empty-panel"><p>Bu masada henüz sipariş yok.</p></div>
                  )}
                </section>

                <section className="waiter-order-section">
                  <div className="waiter-subheading">
                    <h3>{duzenlenenSiparisId ? 'Siparişi düzenle' : 'Manuel sipariş oluştur'}</h3>
                    {duzenlenenSiparisId && <button className="secondary-button" type="button" onClick={() => {
                      setDuzenlenenSiparisId(null)
                      setTaslakKalemler([])
                    }}>Vazgeç</button>}
                  </div>
                  {!duzenlenenSiparisId && masaDetayi.siparisler.some(
                    (siparis) => siparis.kaynak === 'QR' && !['IPTAL', 'TESLIM_EDILDI'].includes(siparis.durum),
                  ) && (
                    <p className="waiter-qr-reminder" role="note">
                      {'Bu masada m\u00fc\u015fterinin QR ile verdi\u011fi aktif sipari\u015f var. Yeni manuel sipari\u015f ayr\u0131 kaydedilecek.'}
                    </p>
                  )}
                  <div className="waiter-menu-controls">
                    <label>Kategori
                      <select value={kategoriId} onChange={(event) => {
                        setKategoriId(event.target.value)
                        setUrunler([])
                        setUrunId('')
                      }}>
                        {kategoriler.map((kategori) => <option value={kategori.id} key={kategori.id}>{kategori.ad}</option>)}
                      </select>
                    </label>
                    <label>Ürün
                      <select value={urunId} onChange={(event) => {
                        setUrunId(event.target.value)
                        setUrunSecenekleri([])
                      }}>
                        <option value="">Ürün seçin</option>
                        {urunler.map((urun) => <option value={urun.id} key={urun.id}>{urun.ad} · {para(urun.fiyat)}</option>)}
                      </select>
                    </label>
                  </div>
                  {seciliUrun && (
                    <div className="waiter-product-config">
                      {seciliUrun.aciklama && <p>{seciliUrun.aciklama}</p>}
                      {seciliUrun.secenekler.map((secenek) => (
                        <label className="waiter-option" key={secenek.id}>
                          <input
                            type="checkbox"
                            checked={urunSecenekleri.includes(secenek.id)}
                            onChange={(event) => setUrunSecenekleri((secenekler) =>
                              event.target.checked
                                ? [...secenekler, secenek.id]
                                : secenekler.filter((id) => id !== secenek.id),
                            )}
                          />
                          {secenek.ad} (+{para(secenek.ek_fiyat)})
                        </label>
                      ))}
                      <div className="waiter-menu-controls">
                        <label>Adet<input type="number" min="1" max="99" value={adet} onChange={(event) => setAdet(Number(event.target.value))} /></label>
                        <label>Ürün notu<input maxLength={1000} value={urunNotu} onChange={(event) => setUrunNotu(event.target.value)} placeholder="İsteğe bağlı" /></label>
                        <button className="secondary-button" type="button" onClick={taslagaEkle}>Listeye ekle</button>
                      </div>
                    </div>
                  )}
                  {taslakKalemler.length > 0 && (
                    <form className="waiter-draft" onSubmit={(event) => void siparisKaydet(event)}>
                      {taslakKalemler.map((kalem) => (
                        <div className="waiter-draft-row" key={kalem.anahtar}>
                          <span><strong>{kalem.adet} × {kalem.urun_adi}</strong>
                            {kalem.musteri_notu && <small>{kalem.musteri_notu}</small>}
                          </span>
                          <input
                            type="number"
                            min="0"
                            max="99"
                            aria-label={`${kalem.urun_adi} adedi`}
                            value={kalem.adet}
                            onChange={(event) => taslakAdediniDegistir(kalem.anahtar, Number(event.target.value))}
                          />
                          <button type="button" className="reject-button" onClick={() => taslakAdediniDegistir(kalem.anahtar, 0)}>Kaldır</button>
                        </div>
                      ))}
                      <button className="approve-button" disabled={islemde || taslakKalemler.length === 0}>
                        {islemde ? 'Kaydediliyor…' : duzenlenenSiparisId ? 'Değişiklikleri kaydet' : 'Siparişi gönder'}
                      </button>
                    </form>
                  )}
                </section>
              </>
            )}
          </section>
        </div>
      )}
    </div>
  )
}
