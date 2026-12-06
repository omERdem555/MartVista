import { useCallback, useEffect, useState } from 'react'
import { api } from './api'

interface IstasyonKalemi {
  id: string
  urun_adi: string
  adet: number
  durum: string
  musteri_notu: string | null
  secenekler: string[]
  degisiklikler: string[]
}

interface IstasyonSiparisi {
  id: string
  masa_numarasi: number
  kaynak: string
  durum: string
  olusturma_tarihi: string
  kalemler: IstasyonKalemi[]
}

export default function IstasyonPaneli({ token, baslik }: { token: string; baslik: string }) {
  const [siparisler, setSiparisler] = useState<IstasyonSiparisi[]>([])
  const [hata, setHata] = useState('')

  const yukle = useCallback(async () => {
    try {
      setSiparisler(await api<IstasyonSiparisi[]>('/istasyon/siparisler', {}, token))
      setHata('')
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sipariş kuyruğu yüklenemedi.')
    }
  }, [token])

  useEffect(() => {
    void yukle()
    const timer = window.setInterval(() => void yukle(), 10000)
    return () => window.clearInterval(timer)
  }, [yukle])

  return (
    <section className="manager-operations station-operations">
      <div className="section-title-row">
        <div><p className="eyebrow">HAZIRLAMA KUYRUĞU</p><h2>{baslik}</h2></div>
        <span className="live-badge"><i /> 10 sn'de yenilenir</span>
      </div>
      {hata && <div className="inline-alert" role="alert">{hata}</div>}
      {siparisler.length ? (
        <div className="configuration-list">
          {siparisler.map((siparis) => (
            <article className="configuration-card" key={siparis.id}>
              <div className="manager-order-heading">
                <div>
                  <strong>Masa {siparis.masa_numarasi} · Sipariş #{siparis.id.slice(0, 8).toLocaleUpperCase('tr-TR')}</strong>
                  <span>{siparis.kaynak === 'QR' ? 'QR müşteri' : 'Garson manuel'} · {new Date(siparis.olusturma_tarihi).toLocaleTimeString('tr-TR')}</span>
                </div>
                <span className="status-pill">{siparis.durum}</span>
              </div>
              <ul className="waiter-order-items">
                {siparis.kalemler.map((kalem) => (
                  <li key={kalem.id}>
                    <span><b>{kalem.adet} ×</b> {kalem.urun_adi}
                      {kalem.secenekler.length > 0 && <small>{kalem.secenekler.join(' · ')}</small>}
                      {kalem.degisiklikler.map((degisiklik, index) => <small key={`${kalem.id}-change-${index}`}>Değişiklik: {degisiklik}</small>)}
                      {kalem.musteri_notu && <small>Not: {kalem.musteri_notu}</small>}
                    </span>
                    <span className="status-pill">{kalem.durum}</span>
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      ) : (
        <div className="empty-panel"><p>Bu istasyona yönlendirilmiş aktif sipariş yok.</p></div>
      )}
    </section>
  )
}
