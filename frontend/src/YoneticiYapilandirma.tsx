import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api } from './api'

interface Kategori {
  id: string
  ad: string
  sira: number
  aktif_mi: boolean
}

interface Istasyon {
  id: string
  kod: string
  ad: string
  aktif_mi: boolean
}

interface Rol {
  kod: string
  ad: string
  aktif_mi: boolean
}

interface Urun {
  id: string
  kategori_id: string
  hazirlama_istasyonu_id: string
  ad: string
  aciklama: string | null
  gorsel_yolu: string | null
  fiyat: string
  aktif_mi: boolean
}

interface UrunSecenegi {
  id: string
  urun_id: string
  ad: string
  ek_fiyat: string
  aktif_mi: boolean
}

interface Masa {
  id: string
  numara: number
  ad: string
  bolge: string | null
  kapasite: number
  aktif_mi: boolean
}

interface MasaQrBaglantisi {
  masa_id: string
  qr_token: string
}

interface Etkinlik {
  id: string
  kullanici_adi: string | null
  ad_soyad: string | null
  rol_kodu: string | null
  istasyon: string
  yontem: string
  yol: string
  sonuc_kodu: number
  sonuc: string
  olusturma_tarihi: string
}

interface Props {
  token: string
  page: 'kategoriler' | 'urunler' | 'roller' | 'masalar' | 'guvenlik-ve-izlenebilirlik'
}

export default function YoneticiYapilandirma({ token, page }: Props) {
  const [kategoriler, setKategoriler] = useState<Kategori[]>([])
  const [istasyonlar, setIstasyonlar] = useState<Istasyon[]>([])
  const [roller, setRoller] = useState<Rol[]>([])
  const [urunler, setUrunler] = useState<Urun[]>([])
  const [secenekler, setSecenekler] = useState<UrunSecenegi[]>([])
  const [masalar, setMasalar] = useState<Masa[]>([])
  const [masaQrBaglantilari, setMasaQrBaglantilari] = useState<Record<string, string>>({})
  const [etkinlikler, setEtkinlikler] = useState<Etkinlik[]>([])
  const [yukleniyor, setYukleniyor] = useState(true)
  const [hata, setHata] = useState('')
  const [mesaj, setMesaj] = useState('')
  const [urunAdi, setUrunAdi] = useState('')
  const [urunAciklamasi, setUrunAciklamasi] = useState('')
  const [urunFiyati, setUrunFiyati] = useState('')
  const [seciliKategori, setSeciliKategori] = useState('')
  const [seciliIstasyon, setSeciliIstasyon] = useState('')
  const [kategoriAdi, setKategoriAdi] = useState('')
  const [kategoriSirasi, setKategoriSirasi] = useState('0')
  const [masaNumarasi, setMasaNumarasi] = useState('')
  const [masaAdi, setMasaAdi] = useState('')
  const [masaBolgesi, setMasaBolgesi] = useState('')
  const [masaKapasitesi, setMasaKapasitesi] = useState('2')
  const [secenekAdi, setSecenekAdi] = useState<Record<string, string>>({})
  const [secenekFiyati, setSecenekFiyati] = useState<Record<string, string>>({})

  const verileriYukle = useCallback(async () => {
    try {
      const [yeniKategoriler, yeniIstasyonlar, yeniUrunler, yeniSecenekler, yeniMasalar, yeniEtkinlikler, yeniRoller, yeniQrBaglantilari] =
        await Promise.all([
          api<Kategori[]>('/yonetim/kategoriler?pasifleri_goster=true', {}, token),
          api<Istasyon[]>('/yonetim/hazirlama-istasyonlari?pasifleri_goster=true', {}, token),
          api<Urun[]>('/yonetim/urunler?pasifleri_goster=true', {}, token),
          api<UrunSecenegi[]>('/yonetim/urun-secenekleri?pasifleri_goster=true', {}, token),
          api<Masa[]>('/yonetim/masalar?pasifleri_goster=true', {}, token),
          api<Etkinlik[]>('/yonetim/etkinlikler', {}, token),
          api<Rol[]>('/yonetim/roller', {}, token),
          page === 'masalar'
            ? api<MasaQrBaglantisi[]>('/yonetim/masalar/qr-linkleri', {}, token)
            : Promise.resolve([] as MasaQrBaglantisi[]),
        ])
      setKategoriler(yeniKategoriler)
      setIstasyonlar(yeniIstasyonlar)
      setRoller(yeniRoller)
      setUrunler(yeniUrunler)
      setSecenekler(yeniSecenekler)
      setMasalar(yeniMasalar)
      const qrBaglantilari: Record<string, string> = {}
      for (const qrBaglantisi of yeniQrBaglantilari) {
        qrBaglantilari[qrBaglantisi.masa_id] = qrBaglantisi.qr_token
      }
      setMasaQrBaglantilari(qrBaglantilari)
      setEtkinlikler(yeniEtkinlikler)
      setHata('')
      return true
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Yapılandırma verileri alınamadı.')
      return false
    } finally {
      setYukleniyor(false)
    }
  }, [page, token])

  useEffect(() => {
    const timer = window.setTimeout(() => void verileriYukle(), 0)
    return () => window.clearTimeout(timer)
  }, [verileriYukle])

  async function islemiYap(
    action: () => Promise<unknown>,
    successMessage: string,
  ) {
    setHata('')
    setMesaj('')
    try {
      await action()
      if (!(await verileriYukle())) return
      setMesaj(successMessage)
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'İşlem tamamlanamadı.')
    }
  }

  async function kategoriEkle(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await islemiYap(
      () => api('/yonetim/kategoriler', {
        method: 'POST',
        body: JSON.stringify({ ad: kategoriAdi, sira: Number(kategoriSirasi) }),
      }, token),
      'Kategori oluşturuldu.',
    )
    setKategoriAdi('')
    setKategoriSirasi('0')
  }

  async function urunEkle(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await islemiYap(
      () => api('/yonetim/urunler', {
        method: 'POST',
        body: JSON.stringify({
          kategori_id: seciliKategori,
          hazirlama_istasyonu_id: seciliIstasyon,
          ad: urunAdi,
          aciklama: urunAciklamasi || null,
          fiyat: urunFiyati,
        }),
      }, token),
      'Ürün oluşturuldu.',
    )
    setUrunAdi('')
    setUrunAciklamasi('')
    setUrunFiyati('')
  }

  async function masaEkle(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await islemiYap(
      () => api('/yonetim/masalar', {
        method: 'POST',
        body: JSON.stringify({
          numara: Number(masaNumarasi),
          ad: masaAdi,
          bolge: masaBolgesi || null,
          kapasite: Number(masaKapasitesi),
        }),
      }, token),
      'Masa oluşturuldu.',
    )
    setMasaNumarasi('')
    setMasaAdi('')
    setMasaBolgesi('')
  }

  async function qrBaglantisiniKopyala(qrToken: string) {
    const qrBaglantisi = `${window.location.origin}/musteri/${qrToken}`
    try {
      await navigator.clipboard.writeText(qrBaglantisi)
      setHata('')
      setMesaj('Masa QR bağlantısı kopyalandı.')
    } catch (error) {
      setHata(
        error instanceof Error
          ? `QR bağlantısı kopyalanamadı: ${error.message}`
          : 'QR bağlantısı kopyalanamadı. Görünen bağlantıyı elle kopyalayın.',
      )
    }
  }

  async function urunGorseliYukle(urunId: string, dosya: File | undefined) {
    if (!dosya) return
    const formData = new FormData()
    formData.append('gorsel', dosya)
    await islemiYap(
      () => api(`/yonetim/urunler/${urunId}/gorsel`, {
        method: 'POST',
        body: formData,
      }, token),
      'Ürün görseli güncellendi.',
    )
  }

  if (yukleniyor) {
    return <div className="empty-panel"><p>Ürün ve işletme tanımları yükleniyor…</p></div>
  }

  return (
    <div className="admin-configuration">
      {hata && <div className="inline-alert" role="alert">{hata}</div>}
      {mesaj && <div className="management-success" role="status">{mesaj}</div>}

      {page === 'kategoriler' && <section className="requests-section">
        <div className="section-title-row">
          <div><p className="eyebrow">MENÜ TANIMLARI</p><h2>Kategoriler</h2></div>
        </div>
        <form className="configuration-form" onSubmit={(event) => void kategoriEkle(event)}>
          <label>Kategori adı<input required maxLength={100} value={kategoriAdi} onChange={(event) => setKategoriAdi(event.target.value)} /></label>
          <label>Sıralama<input type="number" min="0" value={kategoriSirasi} onChange={(event) => setKategoriSirasi(event.target.value)} /></label>
          <button className="approve-button">Kategori ekle</button>
        </form>
        <div className="configuration-list">
          {kategoriler.map((kategori) => (
            <form
              className="configuration-row"
              key={kategori.id}
              onSubmit={(event) => {
                event.preventDefault()
                const form = new FormData(event.currentTarget)
                void islemiYap(
                  () => api(`/yonetim/kategoriler/${kategori.id}`, {
                    method: 'PATCH',
                    body: JSON.stringify({
                      ad: form.get('ad'),
                      sira: Number(form.get('sira')),
                    }),
                  }, token),
                  'Kategori güncellendi.',
                )
              }}
            >
              <input aria-label="Kategori adı" name="ad" defaultValue={kategori.ad} required />
              <input aria-label="Sıralama" name="sira" type="number" min="0" defaultValue={kategori.sira} />
              <span className={kategori.aktif_mi ? 'account-status active' : 'account-status inactive'}>{kategori.aktif_mi ? 'Etkin' : 'Pasif'}</span>
              <button
                className="outline-button"
                type="button"
                onClick={() => void islemiYap(
                  () => api(`/yonetim/kategoriler/${kategori.id}`, {
                    method: 'PATCH',
                    body: JSON.stringify({ aktif_mi: !kategori.aktif_mi }),
                  }, token),
                  kategori.aktif_mi ? 'Kategori pasife alındı.' : 'Kategori etkinleştirildi.',
                )}
              >{kategori.aktif_mi ? 'Pasife al' : 'Etkinleştir'}</button>
              <button className="outline-button" type="submit">Kaydet</button>
              <button
                className="reject-button"
                type="button"
                onClick={() => void islemiYap(
                  () => api(`/yonetim/kategoriler/${kategori.id}`, { method: 'DELETE' }, token),
                  'Kategori arşivlendi.',
                )}
              >Arşivle</button>
            </form>
          ))}
        </div>
      </section>}

      {page === 'urunler' && <section className="requests-section">
        <div className="section-title-row">
          <div><p className="eyebrow">ÜRÜN KATALOĞU</p><h2>Ürünler ve görseller</h2></div>
        </div>
        <form className="configuration-form" onSubmit={(event) => void urunEkle(event)}>
          <label>Ürün adı<input required maxLength={150} value={urunAdi} onChange={(event) => setUrunAdi(event.target.value)} /></label>
          <label>Kategori<select required value={seciliKategori} onChange={(event) => setSeciliKategori(event.target.value)}>
            <option value="">Kategori seçin</option>
            {kategoriler.filter((item) => item.aktif_mi).map((item) => <option key={item.id} value={item.id}>{item.ad}</option>)}
          </select></label>
          <label>Hazırlama istasyonu<select required value={seciliIstasyon} onChange={(event) => setSeciliIstasyon(event.target.value)}>
            <option value="">İstasyon seçin</option>
            {istasyonlar.filter((item) => item.aktif_mi).map((item) => <option key={item.id} value={item.id}>{item.ad}</option>)}
          </select></label>
          <label>Fiyat<input type="number" min="0" step="0.01" required value={urunFiyati} onChange={(event) => setUrunFiyati(event.target.value)} /></label>
          <label className="configuration-wide">Açıklama<textarea maxLength={5000} value={urunAciklamasi} onChange={(event) => setUrunAciklamasi(event.target.value)} /></label>
          <button className="approve-button">Ürün ekle</button>
        </form>
        <div className="configuration-list">
          {urunler.map((urun) => (
            <details className="configuration-card" key={urun.id}>
              <summary>{urun.ad} · {urun.fiyat} ₺ <span>{urun.aktif_mi ? 'Etkin' : 'Pasif'}</span></summary>
              <form
                className="configuration-form"
                onSubmit={(event) => {
                  event.preventDefault()
                  const form = new FormData(event.currentTarget)
                  void islemiYap(
                    () => api(`/yonetim/urunler/${urun.id}`, {
                      method: 'PATCH',
                      body: JSON.stringify({
                        ad: form.get('ad'),
                        aciklama: form.get('aciklama') || null,
                        fiyat: form.get('fiyat'),
                        kategori_id: form.get('kategori_id'),
                        hazirlama_istasyonu_id: form.get('istasyon_id'),
                      }),
                    }, token),
                    'Ürün bilgileri güncellendi.',
                  )
                }}
              >
                <label>Ürün adı<input name="ad" defaultValue={urun.ad} required maxLength={150} /></label>
                <label>Fiyat<input name="fiyat" type="number" min="0" step="0.01" defaultValue={urun.fiyat} required /></label>
                <label>Kategori<select name="kategori_id" defaultValue={urun.kategori_id}>
                  {kategoriler.filter((item) => item.aktif_mi).map((item) => <option key={item.id} value={item.id}>{item.ad}</option>)}
                </select></label>
                <label>İstasyon<select name="istasyon_id" defaultValue={urun.hazirlama_istasyonu_id}>
                  {istasyonlar.filter((item) => item.aktif_mi).map((item) => <option key={item.id} value={item.id}>{item.ad}</option>)}
                </select></label>
                <label className="configuration-wide">Açıklama<textarea name="aciklama" defaultValue={urun.aciklama ?? ''} maxLength={5000} /></label>
                <label className="configuration-wide">Görsel yükle<input type="file" accept="image/png,image/jpeg,image/webp" onChange={(event) => void urunGorseliYukle(urun.id, event.target.files?.[0])} /></label>
                {urun.gorsel_yolu && (
                  <div className="product-image-preview">
                    <img src={urun.gorsel_yolu} alt={`${urun.ad} ürün görseli`} />
                    <button className="reject-button" type="button" onClick={() => void islemiYap(
                      () => api(`/yonetim/urunler/${urun.id}/gorsel`, { method: 'DELETE' }, token),
                      'Ürün görseli kaldırıldı.',
                    )}>Görseli kaldır</button>
                  </div>
                )}
                <button className="approve-button" type="submit">Ürünü kaydet</button>
                <button
                  className="outline-button"
                  type="button"
                  onClick={() => void islemiYap(
                    () => api(`/yonetim/urunler/${urun.id}`, {
                      method: 'PATCH',
                      body: JSON.stringify({ aktif_mi: !urun.aktif_mi }),
                    }, token),
                    urun.aktif_mi ? 'Ürün pasife alındı.' : 'Ürün etkinleştirildi.',
                  )}
                >{urun.aktif_mi ? 'Pasife al' : 'Etkinleştir'}</button>
                <button className="reject-button" type="button" onClick={() => {
                  if (window.confirm(`${urun.ad} ürününü arşivlemek istiyor musunuz?`)) {
                    void islemiYap(
                      () => api(`/yonetim/urunler/${urun.id}`, { method: 'DELETE' }, token),
                      'Ürün arşivlendi.',
                    )
                  }
                }}>Arşivle</button>
              </form>
              <form
                className="configuration-form"
                onSubmit={(event) => {
                  event.preventDefault()
                  void islemiYap(
                    () => api('/yonetim/urun-secenekleri', {
                      method: 'POST',
                      body: JSON.stringify({
                        urun_id: urun.id,
                        ad: secenekAdi[urun.id] ?? '',
                        ek_fiyat: secenekFiyati[urun.id] || '0',
                      }),
                    }, token),
                    'Ürün seçeneği eklendi.',
                  )
                  setSecenekAdi((values) => ({ ...values, [urun.id]: '' }))
                  setSecenekFiyati((values) => ({ ...values, [urun.id]: '' }))
                }}
              >
                <label>Seçenek adı<input required maxLength={150} value={secenekAdi[urun.id] ?? ''} onChange={(event) => setSecenekAdi((values) => ({ ...values, [urun.id]: event.target.value }))} /></label>
                <label>Ek fiyat<input type="number" min="0" step="0.01" value={secenekFiyati[urun.id] ?? ''} onChange={(event) => setSecenekFiyati((values) => ({ ...values, [urun.id]: event.target.value }))} /></label>
                <button className="outline-button">Seçenek ekle</button>
              </form>
              <div className="configuration-list">
                {secenekler.filter((secenek) => secenek.urun_id === urun.id).map((secenek) => (
                  <div className="configuration-row" key={secenek.id}>
                    <span>{secenek.ad} · {secenek.ek_fiyat} ₺</span>
                    <span>{secenek.aktif_mi ? 'Etkin' : 'Pasif'}</span>
                    <button className="outline-button" type="button" onClick={() => void islemiYap(
                      () => api(`/yonetim/urun-secenekleri/${secenek.id}`, {
                        method: 'PATCH',
                        body: JSON.stringify({ aktif_mi: !secenek.aktif_mi }),
                      }, token),
                      secenek.aktif_mi ? 'Seçenek pasife alındı.' : 'Seçenek etkinleştirildi.',
                    )}>{secenek.aktif_mi ? 'Pasife al' : 'Etkinleştir'}</button>
                    <button className="reject-button" type="button" onClick={() => void islemiYap(
                      () => api(`/yonetim/urun-secenekleri/${secenek.id}`, { method: 'DELETE' }, token),
                      'Ürün seçeneği arşivlendi.',
                    )}>Arşivle</button>
                  </div>
                ))}
              </div>
            </details>
          ))}
        </div>
      </section>}

      {page === 'roller' && <section className="requests-section">
        <div className="section-title-row">
          <div><p className="eyebrow">ERİŞİM YAPILANDIRMASI</p><h2>Sabit roller</h2></div>
          <span className="read-only-badge">Rol kodları sabittir</span>
        </div>
        <div className="configuration-list">
          {roller.map((rol) => (
            <div className="configuration-row" key={rol.kod}>
              <span><strong>{rol.ad}</strong><small>{rol.kod}</small></span>
              <span className={rol.aktif_mi ? 'account-status active' : 'account-status inactive'}>{rol.aktif_mi ? 'Etkin' : 'Pasif'}</span>
              <button className="outline-button" type="button" onClick={() => void islemiYap(
                () => api(`/yonetim/roller/${rol.kod}/durum`, {
                  method: 'PATCH',
                  body: JSON.stringify({ aktif_mi: !rol.aktif_mi }),
                }, token),
                rol.aktif_mi ? 'Rol pasife alındı.' : 'Rol etkinleştirildi.',
              )}>{rol.aktif_mi ? 'Pasife al' : 'Etkinleştir'}</button>
            </div>
          ))}
        </div>
      </section>}

      {page === 'masalar' && <section className="requests-section">
        <div className="section-title-row">
          <div><p className="eyebrow">İŞLETME YAPILANDIRMASI</p><h2>Masalar</h2></div>
        </div>
        <form className="configuration-form" onSubmit={(event) => void masaEkle(event)}>
          <label>Masa numarası<input type="number" min="1" required value={masaNumarasi} onChange={(event) => setMasaNumarasi(event.target.value)} /></label>
          <label>Masa adı<input required maxLength={50} value={masaAdi} onChange={(event) => setMasaAdi(event.target.value)} /></label>
          <label>Bölge<input maxLength={100} value={masaBolgesi} onChange={(event) => setMasaBolgesi(event.target.value)} /></label>
          <label>Kapasite<input type="number" min="1" max="32767" required value={masaKapasitesi} onChange={(event) => setMasaKapasitesi(event.target.value)} /></label>
          <button className="approve-button">Masa ekle</button>
        </form>
        <div className="configuration-list">
          {masalar.map((masa) => (
            <details className="configuration-card" key={masa.id}>
              <summary>Masa {masa.numara} · {masa.ad}<span>{masa.aktif_mi ? 'Etkin' : 'Pasif'}</span></summary>
              {masaQrBaglantilari[masa.id] && (
              <>
                <div className="configuration-row">
                  <span>
                    <strong>Masa QR bağlantısı</strong>
                    <small>{window.location.origin}/musteri/{masaQrBaglantilari[masa.id]}</small>
                  </span>
                  <button
                    className="outline-button"
                    type="button"
                    onClick={() => void qrBaglantisiniKopyala(masaQrBaglantilari[masa.id])}
                  >
                    Bağlantıyı kopyala
                  </button>
                </div>
                <p className="approval-note">
                  Bu gizli bağlantıyı QR koduna dönüştürün. Her tarama müşteri erişiminden önce personel onayı ister.
                </p>
              </>
              )}
              <form className="configuration-form" onSubmit={(event) => {
                event.preventDefault()
                const form = new FormData(event.currentTarget)
                void islemiYap(
                  () => api(`/yonetim/masalar/${masa.id}`, {
                    method: 'PATCH',
                    body: JSON.stringify({
                      numara: Number(form.get('numara')),
                      ad: form.get('ad'),
                      bolge: form.get('bolge') || null,
                      kapasite: Number(form.get('kapasite')),
                    }),
                  }, token),
                  'Masa güncellendi.',
                )
              }}>
                <label>Masa numarası<input name="numara" type="number" min="1" defaultValue={masa.numara} required /></label>
                <label>Masa adı<input name="ad" defaultValue={masa.ad} required maxLength={50} /></label>
                <label>Bölge<input name="bolge" defaultValue={masa.bolge ?? ''} maxLength={100} /></label>
                <label>Kapasite<input name="kapasite" type="number" min="1" max="32767" defaultValue={masa.kapasite} required /></label>
                <button className="approve-button">Kaydet</button>
                <button className="outline-button" type="button" onClick={() => void islemiYap(
                  () => api(`/yonetim/masalar/${masa.id}`, {
                    method: 'PATCH',
                    body: JSON.stringify({ aktif_mi: !masa.aktif_mi }),
                  }, token),
                  masa.aktif_mi ? 'Masa pasife alındı.' : 'Masa etkinleştirildi.',
                )}>{masa.aktif_mi ? 'Pasife al' : 'Etkinleştir'}</button>
                <button className="reject-button" type="button" onClick={() => void islemiYap(
                  () => api(`/yonetim/masalar/${masa.id}`, { method: 'DELETE' }, token),
                  'Masa arşivlendi.',
                )}>Arşivle</button>
              </form>
            </details>
          ))}
        </div>
      </section>}

      {page === 'guvenlik-ve-izlenebilirlik' && <section className="requests-section">
        <div className="section-title-row">
          <div><p className="eyebrow">GÜVENLİK VE İZLENEBİLİRLİK</p><h2>Sistem işlem günlükleri</h2></div>
          <span className="read-only-badge">Son 200 kayıt</span>
        </div>
        <div className="configuration-list">
          {etkinlikler.map((etkinlik) => (
            <div className="configuration-row activity-row" key={etkinlik.id}>
              <span>
                <strong>{etkinlik.ad_soyad ?? etkinlik.istasyon}</strong>
                <small>{etkinlik.yontem} {etkinlik.yol} · {etkinlik.rol_kodu ?? 'Oturum açılmadı'}</small>
              </span>
              <span className={etkinlik.sonuc === 'BASARILI' ? 'account-status active' : 'account-status inactive'}>
                {etkinlik.sonuc_kodu} · {etkinlik.sonuc}
              </span>
              <time>{new Date(etkinlik.olusturma_tarihi).toLocaleString('tr-TR')}</time>
            </div>
          ))}
          {!etkinlikler.length && <div className="empty-panel"><p>Henüz sistem işlemi kaydedilmedi.</p></div>}
        </div>
      </section>}
    </div>
  )
}
