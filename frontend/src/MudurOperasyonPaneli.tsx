import { useCallback, useEffect, useState } from 'react'
import { api, connectPersonelGercekZamanli } from './api'

interface AcikMasa {
  masa_oturumu_id: string
  masa_id: string
  masa_numarasi: number
  masa_adi: string
  acilis_tarihi: string
  siparis_toplami: string
  tahsil_edilen: string
  kalan_tutar: string
}

interface GelirDonemi {
  donem: string
  toplam: string
}

interface Personel {
  id: string
  kullanici_adi: string
  ad_soyad: string
  roller: { kod: string; ad: string; aktif_mi: boolean }[]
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
  page: 'genel-bakis' | 'tahsilat-raporu' | 'etkinlikler'
}

const para = (deger: string) =>
  `${Number(deger).toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ₺`

export default function MudurOperasyonPaneli({ token, page }: Props) {
  const [masalar, setMasalar] = useState<AcikMasa[]>([])
  const [gunlukGelir, setGunlukGelir] = useState<GelirDonemi[]>([])
  const [aylikGelir, setAylikGelir] = useState<GelirDonemi[]>([])
  const [personel, setPersonel] = useState<Personel[]>([])
  const [etkinlikler, setEtkinlikler] = useState<Etkinlik[]>([])
  const [donem, setDonem] = useState<'gunluk' | 'aylik'>('gunluk')
  const [hata, setHata] = useState('')

  const verileriYukle = useCallback(async () => {
    if (page === 'genel-bakis') {
      const [yeniMasalar, yeniPersonel] = await Promise.all([
        api<AcikMasa[]>('/operasyon/masalar', {}, token),
        api<Personel[]>('/operasyon/personel', {}, token),
      ])
      setMasalar(yeniMasalar)
      setPersonel(yeniPersonel)
    } else if (page === 'tahsilat-raporu') {
      const [yeniGunlukGelir, yeniAylikGelir] = await Promise.all([
        api<GelirDonemi[]>('/operasyon/gelir?donem=gunluk', {}, token),
        api<GelirDonemi[]>('/operasyon/gelir?donem=aylik', {}, token),
      ])
      setGunlukGelir(yeniGunlukGelir)
      setAylikGelir(yeniAylikGelir)
    } else {
      setEtkinlikler(await api<Etkinlik[]>('/yonetim/etkinlikler', {}, token))
    }
    setHata('')
  }, [page, token])

  useEffect(() => {
    let active = true
    const yukle = () => {
      void verileriYukle().catch((error: unknown) => {
        if (active) setHata(error instanceof Error ? error.message : 'Operasyon verileri alınamadı.')
      })
    }
    yukle()
    const disconnect = connectPersonelGercekZamanli(token, () => void verileriYukle())
    return () => {
      active = false
      disconnect()
    }
  }, [verileriYukle])

  const seciliGelir = donem === 'gunluk' ? gunlukGelir : aylikGelir
  const toplamGelir = seciliGelir.reduce((toplam, kayit) => toplam + Number(kayit.toplam), 0)

  return (
    <div className="manager-operations">
      {hata && <div className="inline-alert" role="alert">{hata}</div>}

      {page === 'genel-bakis' && <section className="requests-section" id="mudur-masalar">
        <div className="section-title-row">
          <div><p className="eyebrow">MASA DURUMU</p><h2>Açık masalar ve bakiyeler</h2></div>
        </div>
        {masalar.length ? (
          <div className="summary-grid">
            {masalar.map((masa) => (
              <article className="summary-card" key={masa.masa_oturumu_id}>
                <span className="summary-icon">⌂</span>
                <div className="summary-label">Masa {masa.masa_numarasi}</div>
                <strong>{para(masa.kalan_tutar)}</strong>
                <small>{masa.masa_adi} · tahsil edilen {para(masa.tahsil_edilen)}</small>
              </article>
            ))}
          </div>
        ) : (
          <div className="empty-panel"><p>Açık masa oturumu yok.</p></div>
        )}
      </section>}

      {page === 'tahsilat-raporu' && <section className="requests-section" id="mudur-raporlar">
        <div className="section-title-row">
          <div><p className="eyebrow">TAHSİLAT RAPORU</p><h2>{donem === 'gunluk' ? 'Günlük gelir' : 'Aylık gelir'}</h2></div>
          <div className="report-period-switch">
            <button className={donem === 'gunluk' ? 'active' : ''} onClick={() => setDonem('gunluk')}>Günlük</button>
            <button className={donem === 'aylik' ? 'active' : ''} onClick={() => setDonem('aylik')}>Aylık</button>
          </div>
        </div>
        <article className="summary-card report-total">
          <div className="summary-label">Gösterilen dönemin tahsilatı</div>
          <strong>{para(String(toplamGelir))}</strong>
        </article>
        <div className="configuration-list">
          {seciliGelir.map((kayit) => (
            <div className="configuration-row" key={kayit.donem}>
              <span>{new Date(kayit.donem).toLocaleDateString('tr-TR')}</span>
              <strong>{para(kayit.toplam)}</strong>
            </div>
          ))}
          {!seciliGelir.length && <div className="empty-panel"><p>Seçilen dönem için tahsilat kaydı yok.</p></div>}
        </div>
      </section>}

      {page === 'genel-bakis' && <section className="requests-section" id="mudur-personel">
        <div className="section-title-row">
          <div><p className="eyebrow">EKİP</p><h2>Personel durumu</h2></div>
        </div>
        <div className="configuration-list">
          {personel.map((uye) => (
            <div className="configuration-row" key={uye.id}>
              <span><strong>{uye.ad_soyad}</strong><small>@{uye.kullanici_adi}</small></span>
              <div className="requested-role-tags">
                {uye.roller.filter((rol) => rol.aktif_mi).map((rol) => <span key={rol.kod}>{rol.ad}</span>)}
              </div>
            </div>
          ))}
          {!personel.length && <div className="empty-panel"><p>Etkin personel bulunamadı.</p></div>}
        </div>
      </section>}

      {page === 'etkinlikler' && <section className="requests-section" id="mudur-etkinlikler">
        <div className="section-title-row">
          <div><p className="eyebrow">İŞLEM GEÇMİŞİ</p><h2>Operasyon günlükleri</h2></div>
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
          {!etkinlikler.length && <div className="empty-panel"><p>Henüz operasyon kaydı yok.</p></div>}
        </div>
      </section>}
    </div>
  )
}
