import { useCallback, useEffect, useState } from 'react'
import { api, connectPersonelGercekZamanli } from './api'

interface Siparis {
  id: string
  masa_numarasi: number
  masa_adi: string
  durum: 'YENI' | 'HAZIRLANIYOR' | 'HAZIR' | 'TESLIM_EDILDI' | 'IPTAL'
  olusturma_tarihi: string
  toplam: string
  kalemler: {
    id: string
    urun_adi: string
    birim_fiyat: string
    adet: number
    musteri_notu: string | null
    durum: string
    secenekler: { ad: string; ek_fiyat: string }[]
  }[]
}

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
  page: 'genel-bakis' | 'siparisler' | 'tahsilat-raporu' | 'etkinlikler'
}

const para = (deger: string) =>
  `${Number(deger).toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ₺`

const durumAdi: Record<Siparis['durum'], string> = {
  YENI: 'Yeni',
  HAZIRLANIYOR: 'Hazırlanıyor',
  HAZIR: 'Hazır',
  TESLIM_EDILDI: 'Teslim edildi',
  IPTAL: 'İptal',
}

const sonrakiDurum: Partial<Record<Siparis['durum'], Siparis['durum']>> = {
  YENI: 'HAZIRLANIYOR',
  HAZIRLANIYOR: 'HAZIR',
  HAZIR: 'TESLIM_EDILDI',
}

export default function MudurOperasyonPaneli({ token, page }: Props) {
  const [siparisler, setSiparisler] = useState<Siparis[]>([])
  const [masalar, setMasalar] = useState<AcikMasa[]>([])
  const [gunlukGelir, setGunlukGelir] = useState<GelirDonemi[]>([])
  const [aylikGelir, setAylikGelir] = useState<GelirDonemi[]>([])
  const [personel, setPersonel] = useState<Personel[]>([])
  const [etkinlikler, setEtkinlikler] = useState<Etkinlik[]>([])
  const [donem, setDonem] = useState<'gunluk' | 'aylik'>('gunluk')
  const [hata, setHata] = useState('')
  const [islemdekiSiparis, setIslemdekiSiparis] = useState<string | null>(null)

  const verileriYukle = useCallback(async () => {
    if (page === 'genel-bakis') {
      const [yeniMasalar, yeniPersonel] = await Promise.all([
        api<AcikMasa[]>('/operasyon/masalar', {}, token),
        api<Personel[]>('/operasyon/personel', {}, token),
      ])
      setMasalar(yeniMasalar)
      setPersonel(yeniPersonel)
    } else if (page === 'siparisler') {
      setSiparisler(await api<Siparis[]>('/operasyon/siparisler', {}, token))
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

  async function siparisDurumunuIlerle(siparis: Siparis) {
    const yeniDurum = sonrakiDurum[siparis.durum]
    if (!yeniDurum) return
    setIslemdekiSiparis(siparis.id)
    setHata('')
    try {
      await api(`/operasyon/siparisler/${siparis.id}/durum`, {
        method: 'PATCH',
        body: JSON.stringify({ durum: yeniDurum }),
      }, token)
      await verileriYukle()
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sipariş durumu güncellenemedi.')
    } finally {
      setIslemdekiSiparis(null)
    }
  }

  const seciliGelir = donem === 'gunluk' ? gunlukGelir : aylikGelir
  const toplamGelir = seciliGelir.reduce((toplam, kayit) => toplam + Number(kayit.toplam), 0)

  return (
    <div className="manager-operations">
      {hata && <div className="inline-alert" role="alert">{hata}</div>}

      {page === 'siparisler' && <section className="requests-section" id="mudur-siparisler">
        <div className="section-title-row">
          <div><p className="eyebrow">CANLI OPERASYON</p><h2>Sipariş akışı</h2></div>
          <span className="read-only-badge">{siparisler.length} sipariş</span>
        </div>
        {siparisler.length ? (
          <div className="configuration-list">
            {siparisler.map((siparis) => (
              <article className="configuration-card" key={siparis.id}>
                <div className="manager-order-heading">
                  <div>
                    <strong>Masa {siparis.masa_numarasi} · {siparis.masa_adi}</strong>
                    <span>{new Date(siparis.olusturma_tarihi).toLocaleString('tr-TR')}</span>
                  </div>
                  <span className="account-status active">{durumAdi[siparis.durum]}</span>
                  <strong>{para(siparis.toplam)}</strong>
                </div>
                <ul className="manager-order-items">
                  {siparis.kalemler.map((kalem) => (
                    <li key={kalem.id}>
                      <span>{kalem.adet} × {kalem.urun_adi}</span>
                      {kalem.secenekler.length > 0 && (
                        <small>{kalem.secenekler.map((secenek) => secenek.ad).join(', ')}</small>
                      )}
                      {kalem.musteri_notu && <small>Not: {kalem.musteri_notu}</small>}
                    </li>
                  ))}
                </ul>
                {sonrakiDurum[siparis.durum] && (
                  <button
                    className="approve-button"
                    disabled={islemdekiSiparis === siparis.id}
                    onClick={() => void siparisDurumunuIlerle(siparis)}
                  >
                    {islemdekiSiparis === siparis.id ? 'Güncelleniyor…' : `${durumAdi[sonrakiDurum[siparis.durum]!]} aşamasına geçir`}
                  </button>
                )}
              </article>
            ))}
          </div>
        ) : (
          <div className="empty-panel"><span>✓</span><strong>Aktif sipariş bulunmuyor</strong></div>
        )}
      </section>}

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
