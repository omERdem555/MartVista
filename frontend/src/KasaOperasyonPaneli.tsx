import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api, connectPersonelGercekZamanli } from './api'

interface Masa {
  masa_oturumu_id: string
  masa_numarasi: number
  masa_adi: string
  siparis_toplami: string
  tahsil_edilen: string
  kalan_tutar: string
}

interface HesapIstegi {
  id: string
  masa_oturumu_id: string
  masa_numarasi: number
  masa_adi: string
  talep_tarihi: string
  durum: string
}

interface Props {
  token: string
  page: 'genel-bakis' | 'hesap-istekleri' | 'kasa-masalar'
}

const para = (deger: string) =>
  `${Number(deger).toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ₺`

export default function KasaOperasyonPaneli({ token, page }: Props) {
  const [masalar, setMasalar] = useState<Masa[]>([])
  const [hesapIstekleri, setHesapIstekleri] = useState<HesapIstegi[]>([])
  const [tutarlar, setTutarlar] = useState<Record<string, string>>({})
  const [yontemler, setYontemler] = useState<Record<string, string>>({})
  const [hata, setHata] = useState('')
  const [mesaj, setMesaj] = useState('')
  const [islemdekiOturum, setIslemdekiOturum] = useState<string | null>(null)

  const verileriYukle = useCallback(async () => {
    const [yeniMasalar, yeniIstekler] = await Promise.all([
      api<Masa[]>('/kasa/masalar', {}, token),
      api<HesapIstegi[]>('/kasa/hesap-istekleri', {}, token),
    ])
    setMasalar(yeniMasalar)
    setHesapIstekleri(yeniIstekler)
    setHata('')
  }, [token])

  useEffect(() => {
    let active = true
    const yukle = () => {
      void verileriYukle().catch((error: unknown) => {
        if (active) setHata(error instanceof Error ? error.message : 'Kasa verileri alınamadı.')
      })
    }
    yukle()
    const disconnect = connectPersonelGercekZamanli(token, () => void verileriYukle())
    return () => {
      active = false
      disconnect()
    }
  }, [verileriYukle])

  async function tahsilatKaydet(
    event: FormEvent<HTMLFormElement>,
    masa: Masa,
    hesapIstegiId?: string,
  ) {
    event.preventDefault()
    setIslemdekiOturum(masa.masa_oturumu_id)
    setHata('')
    setMesaj('')
    try {
      await api(`/kasa/oturumlar/${masa.masa_oturumu_id}/tahsilatlar`, {
        method: 'POST',
        body: JSON.stringify({
          tutar: tutarlar[masa.masa_oturumu_id] || masa.kalan_tutar,
          yontem: yontemler[masa.masa_oturumu_id] || 'KART',
          hesap_istegi_id: hesapIstegiId,
        }),
      }, token)
      setTutarlar((values) => {
        const sonrakiTutarlar = { ...values }
        delete sonrakiTutarlar[masa.masa_oturumu_id]
        return sonrakiTutarlar
      })
      setMesaj(`Masa ${masa.masa_numarasi} için tahsilat kaydedildi.`)
      await verileriYukle()
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Tahsilat kaydedilemedi.')
    } finally {
      setIslemdekiOturum(null)
    }
  }

  function masaBul(oturumId: string) {
    return masalar.find((masa) => masa.masa_oturumu_id === oturumId)
  }

  return (
    <div className="manager-operations">
      {hata && <div className="inline-alert" role="alert">{hata}</div>}
      {mesaj && <div className="management-success" role="status">{mesaj}</div>}

      {page === 'genel-bakis' && (
        <section className="requests-section">
          <div className="section-title-row">
            <div><p className="eyebrow">KASA</p><h2>Kasa özeti</h2></div>
            <span className="live-badge"><i /> Canlı</span>
          </div>
          <div className="summary-grid summary-grid-two">
            <article className="summary-card">
              <span className="summary-icon">◷</span>
              <span className="summary-label">Bekleyen hesap istekleri</span>
              <strong className="summary-value">{hesapIstekleri.length}</strong>
            </article>
            <article className="summary-card">
              <span className="summary-icon">⌂</span>
              <span className="summary-label">Açık masalar</span>
              <strong className="summary-value">{masalar.length}</strong>
            </article>
          </div>
        </section>
      )}

      {page === 'hesap-istekleri' && (
      <section className="requests-section">
        <div className="section-title-row">
          <div><p className="eyebrow">MÜŞTERİ TALEPLERİ</p><h2>Hesap istekleri</h2></div>
          <span className="live-badge"><i /> Canlı</span>
        </div>
        {hesapIstekleri.length ? (
          <div className="configuration-list">
            {hesapIstekleri.map((istek) => {
              const masa = masaBul(istek.masa_oturumu_id)
              if (!masa) return null
              return (
                <article className="configuration-card" key={istek.id}>
                  <div className="manager-order-heading">
                    <div><strong>Masa {istek.masa_numarasi} · {istek.masa_adi}</strong>
                      <span>{new Date(istek.talep_tarihi).toLocaleTimeString('tr-TR')}</span>
                    </div>
                    <strong>Kalan {para(masa.kalan_tutar)}</strong>
                  </div>
                  <form className="configuration-form" onSubmit={(event) => void tahsilatKaydet(event, masa, istek.id)}>
                    <label>Tahsilat tutarı<input
                      type="number"
                      min="0.01"
                      max={masa.kalan_tutar}
                      step="0.01"
                      required
                      value={tutarlar[masa.masa_oturumu_id] ?? masa.kalan_tutar}
                      onChange={(event) => setTutarlar((values) => ({ ...values, [masa.masa_oturumu_id]: event.target.value }))}
                    /></label>
                    <label>Ödeme yöntemi<select
                      value={yontemler[masa.masa_oturumu_id] ?? 'KART'}
                      onChange={(event) => setYontemler((values) => ({ ...values, [masa.masa_oturumu_id]: event.target.value }))}
                    >
                      <option value="NAKIT">Nakit</option>
                      <option value="KART">Kart</option>
                      <option value="DIGER">Diğer</option>
                    </select></label>
                    <button className="approve-button" disabled={islemdekiOturum === masa.masa_oturumu_id}>
                      {islemdekiOturum === masa.masa_oturumu_id ? 'Kaydediliyor…' : 'Tahsilatı kaydet'}
                    </button>
                  </form>
                </article>
              )
            })}
          </div>
        ) : (
          <div className="empty-panel"><span>✓</span><strong>Bekleyen hesap isteği yok</strong></div>
        )}
      </section>
      )}

      {page === 'kasa-masalar' && (
      <section className="requests-section">
        <div className="section-title-row">
          <div><p className="eyebrow">FİZİKSEL TAHSİLAT</p><h2>Açık masadan doğrudan tahsilat</h2></div>
        </div>
        {masalar.length ? (
          <div className="configuration-list">
            {masalar.map((masa) => (
              <article className="configuration-card" key={masa.masa_oturumu_id}>
                <div className="manager-order-heading">
                  <div><strong>Masa {masa.masa_numarasi} · {masa.masa_adi}</strong>
                    <span>Toplam {para(masa.siparis_toplami)} · tahsil edilen {para(masa.tahsil_edilen)}</span>
                  </div>
                  <strong>Kalan {para(masa.kalan_tutar)}</strong>
                </div>
                {Number(masa.kalan_tutar) > 0 && (
                  <form className="configuration-form" onSubmit={(event) => void tahsilatKaydet(event, masa)}>
                    <label>Tahsilat tutarı<input
                      type="number"
                      min="0.01"
                      max={masa.kalan_tutar}
                      step="0.01"
                      required
                      value={tutarlar[masa.masa_oturumu_id] ?? masa.kalan_tutar}
                      onChange={(event) => setTutarlar((values) => ({ ...values, [masa.masa_oturumu_id]: event.target.value }))}
                    /></label>
                    <label>Ödeme yöntemi<select
                      value={yontemler[masa.masa_oturumu_id] ?? 'KART'}
                      onChange={(event) => setYontemler((values) => ({ ...values, [masa.masa_oturumu_id]: event.target.value }))}
                    >
                      <option value="NAKIT">Nakit</option>
                      <option value="KART">Kart</option>
                      <option value="DIGER">Diğer</option>
                    </select></label>
                    <button className="approve-button" disabled={islemdekiOturum === masa.masa_oturumu_id}>
                      {islemdekiOturum === masa.masa_oturumu_id ? 'Kaydediliyor…' : 'Tahsilatı kaydet'}
                    </button>
                  </form>
                )}
              </article>
            ))}
          </div>
        ) : (
          <div className="empty-panel"><p>Açık masa oturumu yok.</p></div>
        )}
        <p className="approval-note">Tahsilat kaydı, fiziksel ödeme alındıktan sonra oluşturulmalıdır. Sistem harici ödeme sağlayıcısına bağlanmaz.</p>
      </section>
      )}
    </div>
  )
}
