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
  const [islemdekiKalem, setIslemdekiKalem] = useState<string | null>(null)

  const durumAdlari: Record<string, string> = {
    YENI: 'Yeni',
    HAZIRLANIYOR: 'Hazırlanıyor',
    HAZIR: 'Hazır',
    TESLIM_EDILDI: 'Teslim edildi',
    IPTAL: 'İptal',
  }

  const yukle = useCallback(async () => {
    try {
      setSiparisler(await api<IstasyonSiparisi[]>('/istasyon/siparisler', {}, token))
      setHata('')
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sipariş kuyruğu yüklenemedi.')
    }
  }, [token])

  async function kalemDurumunuIlerle(kalem: IstasyonKalemi) {
    const durum = kalem.durum === 'YENI' ? 'HAZIRLANIYOR' : 'HAZIR'
    setIslemdekiKalem(kalem.id)
    setHata('')
    try {
      await api(`/istasyon/siparis-kalemleri/${kalem.id}/durum`, {
        method: 'PATCH',
        body: JSON.stringify({ durum }),
      }, token)
      await yukle()
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Ürün durumu güncellenemedi.')
    } finally {
      setIslemdekiKalem(null)
    }
  }

  useEffect(() => {
    void yukle()
    const timer = window.setInterval(() => void yukle(), 3000)
    return () => window.clearInterval(timer)
  }, [yukle])

  return (
    <section className="manager-operations station-operations">
      <div className="section-title-row">
        <div><p className="eyebrow">HAZIRLAMA KUYRUĞU</p><h2>{baslik}</h2></div>
        <span className="live-badge"><i /> 3 sn'de yenilenir</span>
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
                <span className="status-pill">{durumAdlari[siparis.durum] ?? siparis.durum}</span>
              </div>
              <ul className="waiter-order-items">
                {siparis.kalemler.filter((kalem) => kalem.durum !== 'IPTAL').map((kalem) => (
                  <li key={kalem.id}>
                    <span><b>{kalem.adet} ×</b> {kalem.urun_adi}
                      {kalem.secenekler.length > 0 && <small>{kalem.secenekler.join(' · ')}</small>}
                      {kalem.degisiklikler.map((degisiklik, index) => <small key={`${kalem.id}-change-${index}`}>Değişiklik: {degisiklik}</small>)}
                      {kalem.musteri_notu && <small>Not: {kalem.musteri_notu}</small>}
                    </span>
                    <span className="status-pill">{durumAdlari[kalem.durum] ?? kalem.durum}</span>
                    {kalem.durum === 'YENI' && (
                      <button className="secondary-button" disabled={islemdekiKalem !== null} onClick={() => void kalemDurumunuIlerle(kalem)}>
                        {islemdekiKalem === kalem.id ? 'Güncelleniyor…' : 'Hazırlanıyor'}
                      </button>
                    )}
                    {kalem.durum === 'HAZIRLANIYOR' && (
                      <button className="approve-button" disabled={islemdekiKalem !== null} onClick={() => void kalemDurumunuIlerle(kalem)}>
                        {islemdekiKalem === kalem.id ? 'Güncelleniyor…' : 'Hazır'}
                      </button>
                    )}
                  </li>
                ))}
              </ul>
              {siparis.kalemler.some((kalem) => kalem.durum === 'IPTAL') && (
                <div className="station-cancelled-items">
                  <strong>İptal edilen ürünler</strong>
                  <ul className="waiter-order-items">
                    {siparis.kalemler.filter((kalem) => kalem.durum === 'IPTAL').map((kalem) => (
                      <li key={kalem.id}>
                        <span><b>{kalem.adet} ×</b> {kalem.urun_adi}</span>
                        <span className="status-pill status-pill-cancelled">İptal</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </article>
          ))}
        </div>
      ) : (
        <div className="empty-panel"><p>Bu istasyona yönlendirilmiş aktif sipariş yok.</p></div>
      )}
    </section>
  )
}
