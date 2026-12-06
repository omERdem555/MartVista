import { useCallback, useEffect, useState } from 'react'
import { api, connectPersonelGercekZamanli } from './api'
import './BildirimMerkezi.css'

interface Bildirim {
  id: string
  olay_turu: string
  baslik: string
  mesaj: string
  uretici: string
  okundu_mu: boolean
  olusturma_tarihi: string
}

interface BildirimListesi {
  bildirimler: Bildirim[]
  okunmamis_sayisi: number
}

export default function BildirimMerkezi({ token }: { token: string }) {
  const [acik, setAcik] = useState(false)
  const [bildirimler, setBildirimler] = useState<Bildirim[]>([])
  const [okunmamis, setOkunmamis] = useState(0)
  const [yukleniyor, setYukleniyor] = useState(false)
  const [hata, setHata] = useState('')
  const [bildirimToasti, setBildirimToasti] = useState<Bildirim | null>(null)

  const yukle = useCallback(async (): Promise<BildirimListesi | null> => {
    if (!token) return null
    setYukleniyor(true)
    try {
      const sonuc = await api<BildirimListesi>('/bildirimler', {}, token)
      setBildirimler(sonuc.bildirimler)
      setOkunmamis(sonuc.okunmamis_sayisi)
      setHata('')
      return sonuc
    } catch {
      setHata('Bildirimler yüklenemedi.')
      return null
    } finally {
      setYukleniyor(false)
    }
  }, [token])

  useEffect(() => {
    void yukle()
    return connectPersonelGercekZamanli(token, (event) => {
      if (event.event === 'notification.created') {
        const notificationId = event.payload.notification_id
        void yukle().then((sonuc) => {
          const bildirim = sonuc?.bildirimler.find((item) => item.id === notificationId)
          if (bildirim) setBildirimToasti(bildirim)
        })
      }
    })
  }, [token, yukle])

  useEffect(() => {
    if (!bildirimToasti) return
    const timer = window.setTimeout(() => setBildirimToasti(null), 6500)
    return () => window.clearTimeout(timer)
  }, [bildirimToasti])

  const tekiniOku = async (id: string) => {
    try {
      await api(`/bildirimler/${id}/okundu`, { method: 'POST' }, token)
      setBildirimler((oncekiler) => oncekiler.filter((item) => item.id !== id))
      setOkunmamis((sayi) => Math.max(0, sayi - 1))
    } catch {
      setHata('Bildirim okundu olarak işaretlenemedi.')
    }
  }

  const tumunuOku = async () => {
    try {
      await api('/bildirimler/okunmamis/okundu', { method: 'POST' }, token)
      setBildirimler([])
      setOkunmamis(0)
    } catch {
      setHata('Bildirimler okundu olarak işaretlenemedi.')
    }
  }

  return (
    <div className="notification-center">
      <button
        className="notification-trigger"
        type="button"
        aria-label={`Bildirimler${okunmamis ? `, ${okunmamis} okunmamış` : ''}`}
        aria-expanded={acik}
        onClick={() => { setAcik((value) => !value); if (!acik) void yukle() }}
      >
        <svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
          <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
          <path d="M10 21h4" />
        </svg>
        {okunmamis > 0 && <b>{okunmamis > 99 ? '99+' : okunmamis}</b>}
      </button>
      {acik && (
        <section className="notification-popover" aria-label="Bildirim merkezi">
          <header>
            <div><strong>Bildirimler</strong><small>{okunmamis} okunmamış</small></div>
            {okunmamis > 0 && <button type="button" onClick={() => void tumunuOku()}>Tümünü okundu işaretle</button>}
          </header>
          {hata && <p className="notification-error" role="alert">{hata}</p>}
          {yukleniyor && bildirimler.length === 0 ? <p className="notification-empty">Yükleniyor…</p> : null}
          {!yukleniyor && bildirimler.length === 0 ? <p className="notification-empty">Okunmamış bildiriminiz yok.</p> : null}
          <div className="notification-list">
            {bildirimler.map((bildirim) => (
              <article className="notification-item is-unread" key={bildirim.id}>
                <span className="notification-dot" aria-hidden="true" />
                <span className="notification-copy">
                  <strong>{bildirim.baslik}</strong>
                  <span>{bildirim.mesaj}</span>
                  <small>{bildirim.uretici} · {new Intl.DateTimeFormat('tr-TR', { dateStyle: 'short', timeStyle: 'short' }).format(new Date(bildirim.olusturma_tarihi))}</small>
                </span>
                <button
                  className="notification-read-button"
                  type="button"
                  aria-label="Bildirimi okundu işaretle ve listeden kaldır"
                  title="Okundu işaretle"
                  onClick={() => void tekiniOku(bildirim.id)}
                >✓</button>
              </article>
            ))}
          </div>
        </section>
      )}
      {bildirimToasti && (
        <aside className="notification-toast" role="status" aria-live="polite">
          <span className="notification-toast-mark" aria-hidden="true">✓</span>
          <span><strong>{bildirimToasti.baslik}</strong><small>{bildirimToasti.mesaj}</small></span>
          <button type="button" aria-label="Bildirimi kapat" onClick={() => setBildirimToasti(null)}>×</button>
        </aside>
      )}
    </div>
  )
}
