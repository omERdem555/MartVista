import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ApiError, api, connectMusteriGercekZamanli, connectMusteriOturumuBekleyen, type RealtimeEvent } from './api'
import './MusteriArayuzu.css'

type ParaDegeri = number | string

interface Kategori {
  id: string
  ad: string
  sira: number
}

interface UrunSecenegi {
  id: string
  ad: string
  ek_fiyat: ParaDegeri
}

interface Urun {
  id: string
  kategori_id: string
  ad: string
  aciklama: string | null
  gorsel_yolu: string | null
  fiyat: ParaDegeri
  secenekler: UrunSecenegi[]
}

interface SepetKalemi {
  id: string
  urun_id: string
  urun_adi: string
  birim_fiyat: ParaDegeri
  adet: number
  musteri_notu: string | null
  secenekler: { urun_secenegi_id: string; ad: string; ek_fiyat: ParaDegeri }[]
  satir_toplami: ParaDegeri
}

interface Sepet {
  sepet_id: string
  kalemler: SepetKalemi[]
  toplam: ParaDegeri
  durum: 'AKTIF' | 'GONDERILDI' | 'TERKEDILDI'
}

interface OturumBilgisi {
  masa_id: string
  masa_numarasi: number
  masa_adi: string
  sepet: Sepet
  hesap_istendi: boolean
  masa_toplami: ParaDegeri
  tahsil_edilen: ParaDegeri
  kalan_tutar: ParaDegeri
}

interface AcikMasaOturumu {
  durum: 'ERISIME_ACIK'
  musteri_oturumu_anahtari: string
  masa_id: string
  masa_numarasi: number
  masa_adi: string
  sepet_id: string
}

interface BekleyenMasaOturumu {
  durum: 'ONAY_BEKLIYOR'
  istek_id: string
  mesaj: string
}

interface MasaAcmaDurumu {
  id: string
  masa_id: string
  durum: 'BEKLIYOR' | 'ONAYLANDI' | 'REDDEDILDI' | 'OTURUM_ACILDI'
}

interface Siparis {
  id: string
  kaynak: 'QR' | 'GARSON'
  durum: string
  musteri_degistirebilir_mi: boolean
  olusturma_tarihi: string
  toplam: ParaDegeri
  degisiklik_istegi_durumu: string | null
  kalemler: {
    id: string
    urun_adi: string
    birim_fiyat: ParaDegeri
    satir_toplami: ParaDegeri
    adet: number
    musteri_notu: string | null
    durum: string
    degisiklikler: { id: string; aciklama: string; durum: string }[]
    secenekler: { ad: string; ek_fiyat: ParaDegeri }[]
  }[]
}

interface Props {
  qrKodu: string | null
}

type Gorunum = 'menu' | 'sepet' | 'siparisler'
type OturumDurumu = 'yukleniyor' | 'bekliyor' | 'hazir' | 'reddedildi' | 'hata' | 'gecersiz'

const qrKoduDepolamaAnahtari = 'martivista-musteri-qr-kodu'
const musteriOturumuDepolamaAnahtari = 'martivista-musteri-oturumu'
const masaAcmaIstegiDepolamaAnahtari = 'martivista-masa-acilma-istegi'

const durumAdlari: Record<string, string> = {
  YENI: 'Sipariş alındı',
  HAZIRLANIYOR: 'Hazırlanıyor',
  HAZIR: 'Hazır',
  TESLIM_EDILDI: 'Teslim edildi',
  IPTAL: 'İptal edildi',
}

function para(deger: ParaDegeri): string {
  return `${Number(deger).toLocaleString('tr-TR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} ₺`
}

function musteriBasliklari(anahtar: string): HeadersInit {
  return { 'X-Musteri-Oturum': anahtar }
}

export default function MusteriArayuzu({ qrKodu }: Props) {
  const [oturumDurumu, setOturumDurumu] = useState<OturumDurumu>(() =>
    qrKodu
    || sessionStorage.getItem(qrKoduDepolamaAnahtari)
    || sessionStorage.getItem(musteriOturumuDepolamaAnahtari)
      ? 'yukleniyor'
      : 'gecersiz',
  )
  const [yenidenDene, setYenidenDene] = useState(0)
  const [musteriAnahtari, setMusteriAnahtari] = useState('')
  const [oturum, setOturum] = useState<OturumBilgisi | null>(null)
  const [kategoriler, setKategoriler] = useState<Kategori[]>([])
  const [seciliKategori, setSeciliKategori] = useState('')
  const [urunler, setUrunler] = useState<Urun[]>([])
  const [sepet, setSepet] = useState<Sepet | null>(null)
  const [siparisler, setSiparisler] = useState<Siparis[]>([])
  const [gorunum, setGorunum] = useState<Gorunum>('menu')
  const [seciliUrun, setSeciliUrun] = useState<Urun | null>(null)
  const [seciliSecenekler, setSeciliSecenekler] = useState<string[]>([])
  const [adet, setAdet] = useState(1)
  const [urunNotu, setUrunNotu] = useState('')
  const [hata, setHata] = useState('')
  const [bilgi, setBilgi] = useState('')
  const [urunlerYukleniyor, setUrunlerYukleniyor] = useState(false)
  const [islemdekiUrun, setIslemdekiUrun] = useState(false)
  const [islemdekiKalem, setIslemdekiKalem] = useState<string | null>(null)
  const [siparisGonderiliyor, setSiparisGonderiliyor] = useState(false)
  const [hesapIstegiGonderiliyor, setHesapIstegiGonderiliyor] = useState(false)
  const [hesapIstendi, setHesapIstendi] = useState(false)
  const [degisiklikNotlari, setDegisiklikNotlari] = useState<Record<string, string>>({})
  const [degisiklikUrunleri, setDegisiklikUrunleri] = useState<Record<string, string>>({})
  const [degisiklikIstegiGonderilen, setDegisiklikIstegiGonderilen] = useState<string | null>(null)

  const sepetAdedi = sepet?.durum === 'AKTIF'
    ? sepet.kalemler.reduce((toplam, kalem) => toplam + kalem.adet, 0)
    : 0

  const oturumuYukle = useCallback(async (anahtar: string) => {
    const [yeniOturum, yeniKategoriler] = await Promise.all([
      api<OturumBilgisi>('/musteri/oturum', {
        headers: musteriBasliklari(anahtar),
      }),
      api<Kategori[]>('/musteri/kategoriler'),
    ])
    setMusteriAnahtari(anahtar)
    setOturum(yeniOturum)
    setSepet(yeniOturum.sepet)
    setHesapIstendi(yeniOturum.hesap_istendi)
    setKategoriler(yeniKategoriler)
    setUrunler([])
    setUrunlerYukleniyor(yeniKategoriler.length > 0)
    setSeciliKategori((onceki) =>
      yeniKategoriler.some((kategori) => kategori.id === onceki)
        ? onceki
        : yeniKategoriler[0]?.id ?? '',
    )
    setOturumDurumu('hazir')
    setHata('')
  }, [])

  useEffect(() => {
    let iptal = false
    let masaIstekleriSocket: (() => void) | null = null
    async function masaOturumunuBaslat() {
      setOturumDurumu('yukleniyor')
      setHata('')
      if (qrKodu) {
        const oncekiQrKodu = sessionStorage.getItem(qrKoduDepolamaAnahtari)
        if (oncekiQrKodu !== qrKodu) {
          sessionStorage.removeItem(musteriOturumuDepolamaAnahtari)
          sessionStorage.removeItem(masaAcmaIstegiDepolamaAnahtari)
        }
        sessionStorage.setItem(qrKoduDepolamaAnahtari, qrKodu)
        window.history.replaceState(null, '', '/musteri')
      }

      const saklananAnahtar = sessionStorage.getItem(
        musteriOturumuDepolamaAnahtari,
      )
      if (saklananAnahtar) {
        try {
          await oturumuYukle(saklananAnahtar)
          return
        } catch (error) {
          if (error instanceof ApiError && error.status === 401) {
            sessionStorage.removeItem(musteriOturumuDepolamaAnahtari)
          } else {
            throw error
          }
        }
      }

      const kullanilacakQrKodu =
        qrKodu ?? sessionStorage.getItem(qrKoduDepolamaAnahtari)
      if (!kullanilacakQrKodu) {
        setOturumDurumu('gecersiz')
        return
      }
      const oturumYolu =
        `/musteri/qr/${encodeURIComponent(kullanilacakQrKodu)}/oturum`
      const yeniIstekOlustur = async () => {
        const baslangic = await api<BekleyenMasaOturumu>(
          oturumYolu,
          { method: 'POST' },
        )
        sessionStorage.setItem(
          masaAcmaIstegiDepolamaAnahtari,
          baslangic.istek_id,
        )
        return baslangic.istek_id
      }

      let istekId =
        sessionStorage.getItem(masaAcmaIstegiDepolamaAnahtari)
        ?? await yeniIstekOlustur()
      setOturumDurumu('bekliyor')
      setHata('')
      masaIstekleriSocket = connectMusteriOturumuBekleyen(kullanilacakQrKodu,
        (event) => {
        const payload = event.payload as Record<string, unknown>
        if (
          (event.event === 'table.open_request.resolved' && payload.request_id === istekId)
        ) {
          void masaIstekDurumunuKontrolEt()
        }
        },
      )

      async function masaIstekDurumunuKontrolEt() {
        const durum = await api<MasaAcmaDurumu>(`/musteri/masa-acilma-istekleri/${istekId}`)
        if (iptal) return
        if (durum.durum === 'REDDEDILDI') {
          sessionStorage.removeItem(masaAcmaIstegiDepolamaAnahtari)
          setOturumDurumu('reddedildi')
          return
        }
        if (durum.durum === 'OTURUM_ACILDI') {
          istekId = await yeniIstekOlustur()
        } else if (durum.durum === 'ONAYLANDI') {
          const baslangic = await api<AcikMasaOturumu>(
            `${oturumYolu}?istek_id=${encodeURIComponent(istekId)}`,
            { method: 'POST' },
          )
          if (iptal) return
          sessionStorage.removeItem(masaAcmaIstegiDepolamaAnahtari)
          sessionStorage.setItem(musteriOturumuDepolamaAnahtari, baslangic.musteri_oturumu_anahtari)
          await oturumuYukle(baslangic.musteri_oturumu_anahtari)
          masaIstekleriSocket?.()
        }
      }

      try {
        await masaIstekDurumunuKontrolEt()
      } catch (error) {
        setHata(error instanceof Error ? error.message : 'Masa isteğinin durumu kontrol edilemedi.')
      }
    }

    void masaOturumunuBaslat().catch((error: unknown) => {
      if (iptal) return
      setHata(error instanceof Error ? error.message : 'Masa oturumu başlatılamadı.')
      setOturumDurumu('hata')
    })

    return () => {
      iptal = true
      masaIstekleriSocket?.()
    }
  }, [qrKodu, oturumuYukle, yenidenDene])

  useEffect(() => {
    if (oturumDurumu !== 'hazir' || !musteriAnahtari || !seciliKategori) {
      return
    }
    let iptal = false
    void api<Urun[]>(`/musteri/kategoriler/${seciliKategori}/urunler`)
      .then((sonuc) => {
        if (!iptal) setUrunler(sonuc)
      })
      .catch((error: unknown) => {
        if (!iptal) {
          setHata(error instanceof Error ? error.message : 'Menü ürünleri yüklenemedi.')
        }
      })
      .finally(() => {
        if (!iptal) setUrunlerYukleniyor(false)
      })
    return () => {
      iptal = true
    }
  }, [musteriAnahtari, oturumDurumu, seciliKategori])

  const siparisleriYukle = useCallback(async () => {
    if (!musteriAnahtari) return
    const sonuc = await api<Siparis[]>('/musteri/siparisler', {
      headers: musteriBasliklari(musteriAnahtari),
    })
    setSiparisler(sonuc)
  }, [musteriAnahtari])

  const masaHesabiniYukle = useCallback(async () => {
    if (!musteriAnahtari) return
    const sonuc = await api<OturumBilgisi>('/musteri/oturum', {
      headers: musteriBasliklari(musteriAnahtari),
    })
    setOturum((current) => current ? {
      ...current,
      hesap_istendi: sonuc.hesap_istendi,
      masa_toplami: sonuc.masa_toplami,
      tahsil_edilen: sonuc.tahsil_edilen,
      kalan_tutar: sonuc.kalan_tutar,
    } : current)
    setHesapIstendi(sonuc.hesap_istendi)
  }, [musteriAnahtari])

  useEffect(() => {
    if (oturumDurumu !== 'hazir' || !musteriAnahtari) return
    let iptal = false
    const yukle = () => {
      void Promise.all([siparisleriYukle(), masaHesabiniYukle()]).catch((error: unknown) => {
        if (!iptal) {
          setHata(error instanceof Error ? error.message : 'Siparişler yüklenemedi.')
        }
      })
    }
    yukle()
    const disconnect = connectMusteriGercekZamanli(musteriAnahtari, (event: RealtimeEvent) => {
      if (iptal) return
      const payload = event.payload
      let siparisleriYenile = true
      if (event.event === 'order.item.status_changed') {
        const orderId = payload.order_id
        const itemId = payload.order_item_id
        const itemStatus = payload.status
        const orderStatus = payload.order_status
        if (
          typeof orderId === 'string'
          && typeof itemId === 'string'
          && typeof itemStatus === 'string'
        ) {
          setSiparisler((current) => current.map((siparis) => siparis.id !== orderId
            ? siparis
            : {
                ...siparis,
                durum: typeof orderStatus === 'string' ? orderStatus : siparis.durum,
                kalemler: siparis.kalemler.map((kalem) => kalem.id === itemId
                  ? { ...kalem, durum: itemStatus }
                  : kalem),
              }))
        }
      } else if (event.event === 'order.status_changed') {
        const orderId = payload.order_id
        const orderStatus = payload.status
        if (typeof orderId === 'string' && typeof orderStatus === 'string') {
          setSiparisler((current) => current.map((siparis) => siparis.id !== orderId
            ? siparis
            : {
                ...siparis,
                durum: orderStatus,
                kalemler: siparis.kalemler.map((kalem) => kalem.durum === 'IPTAL'
                  ? kalem
                  : { ...kalem, durum: orderStatus }),
              }))
        }
      } else if (event.event === 'payment.recorded') {
        siparisleriYenile = false
        const masaToplami = payload.total_amount
        const tahsilEdilen = payload.paid_amount
        const kalanTutar = payload.remaining_amount
        if (
          typeof masaToplami === 'string'
          && typeof tahsilEdilen === 'string'
          && typeof kalanTutar === 'string'
        ) {
          setOturum((current) => current ? {
            ...current,
            masa_toplami: masaToplami,
            tahsil_edilen: tahsilEdilen,
            kalan_tutar: kalanTutar,
          } : current)
        }
      } else if (event.event === 'table.closed') {
        siparisleriYenile = false
        setHesapIstendi(true)
      }
      if (siparisleriYenile) yukle()
    })
    return () => {
      iptal = true
      disconnect()
    }
  }, [musteriAnahtari, oturumDurumu, siparisleriYukle, masaHesabiniYukle])

  async function sepetiYukle() {
    if (!musteriAnahtari) return
    const sonuc = await api<Sepet>('/musteri/sepet', {
      headers: musteriBasliklari(musteriAnahtari),
    })
    setSepet(sonuc)
  }

  function urunuAc(urun: Urun) {
    setSeciliUrun(urun)
    setSeciliSecenekler([])
    setAdet(1)
    setUrunNotu('')
    setHata('')
  }

  async function sepeteEkle() {
    if (!seciliUrun || !musteriAnahtari) return
    setIslemdekiUrun(true)
    setHata('')
    try {
      const guncelSepet = await api<Sepet>('/musteri/sepet/kalemleri', {
        method: 'POST',
        headers: musteriBasliklari(musteriAnahtari),
        body: JSON.stringify({
          urun_id: seciliUrun.id,
          adet,
          musteri_notu: urunNotu.trim() || null,
          urun_secenegi_idleri: seciliSecenekler,
        }),
      })
      setSepet(guncelSepet)
      setSeciliUrun(null)
      setBilgi(`${seciliUrun.ad} sepetinize eklendi.`)
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Ürün sepete eklenemedi.')
    } finally {
      setIslemdekiUrun(false)
    }
  }

  async function sepetKaleminiGuncelle(kalem: SepetKalemi, yeniAdet: number) {
    if (!musteriAnahtari) return
    setIslemdekiKalem(kalem.id)
    setHata('')
    try {
      const sonuc = yeniAdet < 1
        ? await api<Sepet>(`/musteri/sepet/kalemleri/${kalem.id}`, {
            method: 'DELETE',
            headers: musteriBasliklari(musteriAnahtari),
          })
        : await api<Sepet>(`/musteri/sepet/kalemleri/${kalem.id}`, {
            method: 'PATCH',
            headers: musteriBasliklari(musteriAnahtari),
            body: JSON.stringify({ adet: yeniAdet }),
          })
      setSepet(sonuc)
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sepet güncellenemedi.')
    } finally {
      setIslemdekiKalem(null)
    }
  }

  async function siparisiGonder() {
    if (!musteriAnahtari || !sepet?.kalemler.length) return
    setSiparisGonderiliyor(true)
    setHata('')
    try {
      await api('/musteri/sepet/odeme', {
        method: 'POST',
        headers: musteriBasliklari(musteriAnahtari),
      })
      setSepet((onceki) => onceki ? { ...onceki, durum: 'GONDERILDI' } : onceki)
      setGorunum('siparisler')
      void masaHesabiniYukle().catch(() => undefined)
      setBilgi('Siparişiniz mutfağa iletildi.')
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Siparişiniz oluşturulamadı.')
    } finally {
      setSiparisGonderiliyor(false)
    }
  }

  async function hesapIste() {
    if (!musteriAnahtari || hesapIstegiGonderiliyor || hesapIstendi) return
    setHata('')
    setBilgi('')
    setHesapIstegiGonderiliyor(true)
    try {
      const hesap = await api<{
        masa_toplami: ParaDegeri
        tahsil_edilen: ParaDegeri
        kalan_tutar: ParaDegeri
      }>('/musteri/hesap-istegi', {
        method: 'POST',
        headers: musteriBasliklari(musteriAnahtari),
      })
      setHesapIstendi(true)
      setOturum((current) => current ? {
        ...current,
        hesap_istendi: true,
        masa_toplami: hesap.masa_toplami,
        tahsil_edilen: hesap.tahsil_edilen,
        kalan_tutar: hesap.kalan_tutar,
      } : current)
      setBilgi('Hesap isteğiniz kasaya iletildi. Kasiyer ödeme için yardımcı olacak.')
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Hesap isteği iletilemedi.')
    } finally {
      setHesapIstegiGonderiliyor(false)
    }
  }

  async function sepeteGit() {
    setGorunum('sepet')
    setBilgi('')
    try {
      await sepetiYukle()
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Sepet yüklenemedi.')
    }
  }

  async function degisiklikIstegiGonder(event: FormEvent<HTMLFormElement>, siparisId: string, siparisKalemiId: string) {
    event.preventDefault()
    if (!musteriAnahtari || degisiklikIstegiGonderilen) return
    const aciklama = degisiklikNotlari[siparisId]?.trim()
    if (!aciklama) return
    setHata('')
    setBilgi('')
    setDegisiklikIstegiGonderilen(siparisId)
    try {
      await api(`/musteri/siparisler/${siparisId}/degisiklik-istekleri`, {
        method: 'POST',
        headers: musteriBasliklari(musteriAnahtari),
        body: JSON.stringify({ siparis_kalemi_id: siparisKalemiId, aciklama }),
      })
      setDegisiklikNotlari((notlar) => ({ ...notlar, [siparisId]: '' }))
      await siparisleriYukle()
      setBilgi('Değişiklik talebiniz garsona iletildi.')
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Değişiklik talebi iletilemedi.')
    } finally {
      setDegisiklikIstegiGonderilen(null)
    }
  }

  const seciliUrunToplami = seciliUrun
    ? (Number(seciliUrun.fiyat)
      + seciliUrun.secenekler
        .filter((secenek) => seciliSecenekler.includes(secenek.id))
        .reduce((toplam, secenek) => toplam + Number(secenek.ek_fiyat), 0)) * adet
    : 0

  if (oturumDurumu !== 'hazir' || !oturum) {
    return (
      <main className="customer-shell customer-entry-shell">
        <CustomerBrand />
        <section className="customer-entry-card" aria-live="polite">
          {oturumDurumu === 'yukleniyor' && (
            <>
              <span className="customer-loader" aria-hidden="true" />
              <p className="customer-eyebrow">MARTIVISTA · QR MENÜ</p>
              <h1>Masanız hazırlanıyor</h1>
              <p>Bu masaya güvenli bağlantı kuruluyor.</p>
            </>
          )}
          {oturumDurumu === 'bekliyor' && (
            <>
              <span className="customer-entry-icon">⌂</span>
              <p className="customer-eyebrow">MASA ONAYI</p>
              <h1>Personel onayı bekleniyor</h1>
              <p>Masa açılış isteğiniz iletildi. Onaylandığında menü otomatik olarak açılacak.</p>
              {hata && <p className="customer-error" role="alert">{hata}</p>}
            </>
          )}
          {oturumDurumu === 'reddedildi' && (
            <>
              <span className="customer-entry-icon customer-entry-icon-muted">×</span>
              <p className="customer-eyebrow">MASA ONAYI</p>
              <h1>Masa isteği onaylanmadı</h1>
              <p>Yardım için lütfen işletme personeliyle görüşün ve QR kodunu tekrar okutun.</p>
            </>
          )}
          {oturumDurumu === 'hata' && (
            <>
              <span className="customer-entry-icon customer-entry-icon-muted">!</span>
              <p className="customer-eyebrow">BAĞLANTI KURULAMADI</p>
              <h1>Menü şu an açılamıyor</h1>
              <p>{hata || 'Lütfen QR kodunu yeniden okutun veya personelden yardım isteyin.'}</p>
              <button className="customer-primary-button" onClick={() => setYenidenDene((deger) => deger + 1)}>
                Yeniden dene <span aria-hidden="true">↗</span>
              </button>
            </>
          )}
          {oturumDurumu === 'gecersiz' && (
            <>
              <span className="customer-entry-icon customer-entry-icon-muted">!</span>
              <p className="customer-eyebrow">QR BAĞLANTISI</p>
              <h1>Geçerli bir masa bağlantısı bulunamadı</h1>
              <p>Bu sayfa yalnızca masadaki QR kod okutularak açılır. Lütfen QR kodunu yeniden okutun.</p>
            </>
          )}
        </section>
        <p className="customer-entry-footer">MartıVista · Masa servisi</p>
      </main>
    )
  }

  return (
    <main className="customer-shell">
      <header className="customer-header">
        <CustomerBrand />
        <div className="customer-header-actions">
          {(siparisler.length > 0 || Number(oturum.masa_toplami) > 0) && (
            <div className="customer-bill-header-total" aria-live="polite">
              <small>Hesap toplamı</small>
              <strong>{para(oturum.masa_toplami)}</strong>
              <small>Kalan {para(oturum.kalan_tutar)}</small>
            </div>
          )}
          <button
            className={`customer-account-request${hesapIstendi ? ' requested' : ''}`}
            type="button"
            onClick={() => void hesapIste()}
            disabled={hesapIstegiGonderiliyor || hesapIstendi}
            aria-busy={hesapIstegiGonderiliyor}
            aria-label="Kasiyerden hesap iste"
          >
            {hesapIstegiGonderiliyor
              ? 'İletiliyor…'
              : hesapIstendi
                ? 'İstek iletildi'
                : 'Hesap iste'}
          </button>
          <div className="customer-table-chip">
            <span>⌂</span>
            <div><small>Masadasınız</small><strong>{oturum.masa_numarasi} · {oturum.masa_adi}</strong></div>
            <i className="customer-online-dot" />
          </div>
        </div>
      </header>

      <section className="customer-welcome">
        <div>
          <p className="customer-eyebrow">MARTIVISTA · MASA {oturum.masa_numarasi}</p>
          <h1>Güzel bir mola<br /><em>burada başlar.</em></h1>
          <p>Menüyü keşfedin, sepetinizi oluşturun. Siparişiniz doğrudan ekibimize ulaşsın.</p>
        </div>
        <div className="customer-welcome-art" aria-hidden="true">
          <span>MV</span><i>✳</i><b>MENÜ · SERVİS · KEYİF</b>
        </div>
      </section>

      <nav className="customer-tabs" aria-label="Müşteri menüsü">
        <button className={gorunum === 'menu' ? 'active' : ''} onClick={() => { setGorunum('menu'); setBilgi('') }}>
          Menü <span>01</span>
        </button>
        <button className={gorunum === 'sepet' ? 'active' : ''} onClick={() => void sepeteGit()}>
          Sepet <b>{sepetAdedi}</b>
        </button>
        <button className={gorunum === 'siparisler' ? 'active' : ''} onClick={() => { setGorunum('siparisler'); setBilgi('') }}>
          Siparişler <span>03</span>
        </button>
      </nav>

      {(hata || bilgi) && (
        <div className={hata ? 'customer-message customer-message-error' : 'customer-message'} role={hata ? 'alert' : 'status'}>
          {hata || bilgi}
          <button aria-label="Mesajı kapat" onClick={() => { setHata(''); setBilgi('') }}>×</button>
        </div>
      )}

      {gorunum === 'menu' && (
        <div className="customer-menu-layout">
          <section className="customer-menu-main">
            <div className="customer-section-heading">
              <div><p className="customer-eyebrow">TADINI ÇIKARIN</p><h2>Menümüz</h2></div>
              <span>{urunler.length} seçenek</span>
            </div>

            {kategoriler.length > 0 && (
              <div className="customer-category-list" aria-label="Ürün kategorileri">
                {kategoriler.map((kategori) => (
                  <button
                    className={seciliKategori === kategori.id ? 'active' : ''}
                    key={kategori.id}
                    onClick={() => {
                      setHata('')
                      if (seciliKategori !== kategori.id) {
                        setUrunler([])
                        setUrunlerYukleniyor(true)
                        setSeciliKategori(kategori.id)
                      }
                    }}
                  >
                    {kategori.ad}<span>↗</span>
                  </button>
                ))}
              </div>
            )}

            {urunlerYukleniyor ? (
              <div className="customer-empty"><span className="customer-loader" /><p>Menü ürünleri yükleniyor…</p></div>
            ) : urunler.length ? (
              <div className="customer-product-grid">
                {urunler.map((urun) => (
                  <button className="customer-product-card" key={urun.id} onClick={() => urunuAc(urun)}>
                    <span className="customer-product-image">
                      {urun.gorsel_yolu
                        ? <img src={urun.gorsel_yolu} alt="" loading="lazy" />
                        : <span aria-hidden="true">{urun.ad.slice(0, 1).toLocaleUpperCase('tr-TR')}</span>}
                    </span>
                    <span className="customer-product-copy">
                      <strong>{urun.ad}</strong>
                      <small>{urun.aciklama || 'Özenle hazırlanır, keyifle sunulur.'}</small>
                      <b>{para(urun.fiyat)} <i aria-hidden="true">+</i></b>
                    </span>
                  </button>
                ))}
              </div>
            ) : (
              <div className="customer-empty"><span>✳</span><strong>Bu kategoride ürün bulunmuyor</strong><p>Başka bir kategori seçebilirsiniz.</p></div>
            )}
          </section>

          <aside className="customer-cart-preview">
            <div className="customer-cart-preview-heading">
              <div><p className="customer-eyebrow">MASA {oturum.masa_numarasi}</p><h2>Sepetiniz</h2></div>
              <span>{sepetAdedi}</span>
            </div>
            {sepet?.kalemler.length && sepet.durum === 'AKTIF' ? (
              <>
                <ul>
                  {sepet.kalemler.slice(0, 3).map((kalem) => (
                    <li key={kalem.id}>
                      <span>{kalem.adet} × {kalem.urun_adi}</span>
                      <b>{para(kalem.satir_toplami)}</b>
                    </li>
                  ))}
                </ul>
                {sepet.kalemler.length > 3 && <small className="customer-more-items">+ {sepet.kalemler.length - 3} ürün daha</small>}
                <div className="customer-cart-total"><span>Ara toplam</span><strong>{para(sepet.toplam)}</strong></div>
                <button className="customer-primary-button" onClick={() => void sepeteGit()}>
                  Sepete git <span aria-hidden="true">→</span>
                </button>
              </>
            ) : (
              <div className="customer-cart-empty"><span>♧</span><p>Henüz sepetiniz boş.</p><small>Menüden bir lezzet seçerek başlayın.</small></div>
            )}
            <p className="customer-cart-note"><span>✳</span> Siparişiniz masanıza servis edilir.</p>
          </aside>
        </div>
      )}

      {gorunum === 'sepet' && (
        <section className="customer-content-page">
          <div className="customer-section-heading">
            <div><p className="customer-eyebrow">SEÇİMLERİNİZ</p><h2>Sepetiniz</h2></div>
            <button className="customer-back-link" onClick={() => setGorunum('menu')}>← Menüye dön</button>
          </div>
          {sepet?.durum !== 'AKTIF' ? (
            <div className="customer-empty customer-order-sent">
              <span>✓</span><strong>Siparişiniz iletildi</strong><p>Yeni bir sipariş vermek için menüye dönebilirsiniz.</p>
              <button className="customer-primary-button" onClick={() => setGorunum('menu')}>Menüyü görüntüle <span>→</span></button>
            </div>
          ) : sepet?.kalemler.length ? (
            <div className="customer-checkout-layout">
              <div className="customer-cart-lines">
                {sepet.kalemler.map((kalem) => (
                  <article className="customer-cart-line" key={kalem.id}>
                    <div className="customer-cart-line-copy">
                      <strong>{kalem.urun_adi}</strong>
                      {kalem.secenekler.length > 0 && <small>{kalem.secenekler.map((secenek) => secenek.ad).join(' · ')}</small>}
                      {kalem.musteri_notu && <small>Not: {kalem.musteri_notu}</small>}
                      <b>{para(kalem.satir_toplami)}</b>
                    </div>
                    <div className="customer-quantity-control">
                      <button
                        aria-label={`${kalem.urun_adi} miktarını azalt`}
                        disabled={islemdekiKalem === kalem.id}
                        onClick={() => void sepetKaleminiGuncelle(kalem, kalem.adet - 1)}
                      >−</button>
                      <span>{kalem.adet}</span>
                      <button
                        aria-label={`${kalem.urun_adi} miktarını artır`}
                        disabled={islemdekiKalem === kalem.id}
                        onClick={() => void sepetKaleminiGuncelle(kalem, kalem.adet + 1)}
                      >+</button>
                    </div>
                  </article>
                ))}
              </div>
              <aside className="customer-order-summary">
                <p className="customer-eyebrow">SİPARİŞ ÖZETİ</p>
                <h3>Masaya servis</h3>
                <div><span>Masa {oturum.masa_numarasi}</span><b>{oturum.masa_adi}</b></div>
                <div className="customer-summary-total"><span>Toplam</span><strong>{para(sepet.toplam)}</strong></div>
                <p className="customer-summary-note">Siparişiniz işletme ekibine iletilecek. Ödeme masada alınır.</p>
                <button
                  className="customer-primary-button"
                  disabled={siparisGonderiliyor || !sepet.kalemler.length}
                  onClick={() => void siparisiGonder()}
                >
                  {siparisGonderiliyor ? 'Gönderiliyor…' : 'Siparişi gönder'}
                  {!siparisGonderiliyor && <span aria-hidden="true">→</span>}
                </button>
              </aside>
            </div>
          ) : (
            <div className="customer-empty">
              <span>♧</span><strong>Sepetiniz henüz boş</strong><p>Menüden dilediğiniz ürünleri seçebilirsiniz.</p>
              <button className="customer-primary-button" onClick={() => setGorunum('menu')}>Menüyü görüntüle <span>→</span></button>
            </div>
          )}
        </section>
      )}

      {gorunum === 'siparisler' && (
        <section className="customer-content-page">
          <div className="customer-section-heading">
            <div><p className="customer-eyebrow">MASA {oturum.masa_numarasi}</p><h2>Sipariş takibi</h2></div>
          </div>
          {(hesapIstendi || siparisler.length > 0 || Number(oturum.masa_toplami) > 0) && (
            <aside className="customer-bill-summary" aria-live="polite">
              <div><small>Masadaki toplam hesap</small><strong>{para(oturum.masa_toplami)}</strong></div>
              <div><small>Kalan tutar</small><strong>{para(oturum.kalan_tutar)}</strong></div>
              <p>Ödeme kasada nakit veya kart olarak alınır.</p>
            </aside>
          )}
          {siparisler.length ? (
            <div className="customer-order-list">
              {siparisler.map((siparis) => (
                <article className="customer-order-card" key={siparis.id}>
                  <div className="customer-order-card-heading">
                    <div>
                      <small>{new Date(siparis.olusturma_tarihi).toLocaleString('tr-TR')}</small>
                      <strong>{'Sipari\u015f #' + siparis.id.slice(0, 8).toLocaleUpperCase('tr-TR')}</strong>
                      <span className={`customer-order-source ${siparis.kaynak === 'QR' ? 'customer-order-source-qr' : 'customer-order-source-waiter'}`}>{siparis.kaynak === 'QR' ? 'QR m\u00fc\u015fteri' : 'Garson manuel'}</span>
                    </div>
                    <span className={siparis.durum === 'IPTAL' ? 'customer-order-status cancelled' : 'customer-order-status'}>
                      {durumAdlari[siparis.durum] ?? siparis.durum}
                    </span>
                  </div>
                  <ul>
                    {siparis.kalemler.map((kalem) => (
                      <li key={kalem.id}>
                        <span><b className="customer-order-item-quantity">{kalem.adet} ×</b><span className="customer-order-item-name">{kalem.urun_adi}</span>
                          {kalem.secenekler.length > 0 && <small>{kalem.secenekler.map((secenek) => secenek.ad).join(' · ')}</small>}
                          {kalem.musteri_notu && <small>Not: {kalem.musteri_notu}</small>}
                          {kalem.degisiklikler.map((degisiklik) => (
                            <small key={degisiklik.id}>{degisiklik.durum === 'BEKLIYOR' ? 'Değişiklik (onay bekliyor): ' : 'Değişiklik: '}{degisiklik.aciklama}</small>
                          ))}
                        </span>
                        <span className="customer-order-item-value">
                          <small>{durumAdlari[kalem.durum] ?? kalem.durum}</small>
                          <strong>{para(kalem.satir_toplami)}</strong>
                        </span>
                      </li>
                    ))}
                  </ul>
                  <div className="customer-order-total">
                    <span>Sipariş toplamı</span><strong>{para(siparis.toplam)}</strong>
                  </div>
                  {siparis.durum === 'YENI' && siparis.musteri_degistirebilir_mi && (
                    <details className="customer-change-request">
                      <summary>Siparişinizde değişiklik isteyin</summary>
                      {siparis.degisiklik_istegi_durumu === 'BEKLIYOR' ? (
                        <p className="customer-change-request-status">
                          Değişiklik talebiniz garson yanıtını bekliyor.
                        </p>
                      ) : (
                        <form
                          className="customer-change-request-form"
                          onSubmit={(event) => void degisiklikIstegiGonder(
                            event,
                            siparis.id,
                            degisiklikUrunleri[siparis.id] ?? siparis.kalemler.find((kalem) => kalem.durum !== 'IPTAL')?.id ?? '',
                          )}
                        >
                          {siparis.degisiklik_istegi_durumu && (
                            <p className="customer-change-request-status">
                              {siparis.degisiklik_istegi_durumu === 'KABUL_EDILDI'
                                ? 'Önceki talebiniz kabul edildi.'
                                : 'Önceki talebiniz reddedildi.'}
                            </p>
                          )}
                          <label htmlFor={`degisiklik-urunu-${siparis.id}`}>Değişiklik yapılacak ürün</label>
                          <select
                            id={`degisiklik-urunu-${siparis.id}`}
                            aria-label="Değişiklik yapılacak ürün"
                            required
                            value={degisiklikUrunleri[siparis.id] ?? siparis.kalemler.find((kalem) => kalem.durum !== 'IPTAL')?.id ?? ''}
                            onChange={(event) => setDegisiklikUrunleri((urunler) => ({
                              ...urunler,
                              [siparis.id]: event.target.value,
                            }))}
                          >
                            {siparis.kalemler.filter((kalem) => kalem.durum !== 'IPTAL').map((kalem) => (
                              <option key={kalem.id} value={kalem.id}>{kalem.adet} × {kalem.urun_adi}</option>
                            ))}
                          </select>
                          <textarea
                            id={`degisiklik-${siparis.id}`}
                            maxLength={1000}
                            required
                            rows={2}
                            value={degisiklikNotlari[siparis.id] ?? ''}
                            onChange={(event) => setDegisiklikNotlari((notlar) => ({
                              ...notlar,
                              [siparis.id]: event.target.value,
                            }))}
                            placeholder="Örn. içeceği şekersiz alabilir miyim?"
                          />
                          <button
                            className="customer-change-request-button"
                            type="submit"
                            disabled={degisiklikIstegiGonderilen === siparis.id}
                          >
                            {degisiklikIstegiGonderilen === siparis.id ? 'İletiliyor…' : 'Garsona ilet'}
                          </button>
                        </form>
                      )}
                    </details>
                  )}
                </article>
              ))}
            </div>
          ) : (
            <div className="customer-empty">
              <span>◷</span><strong>Henüz siparişiniz yok</strong><p>Menüden seçim yapıp sipariş verdiğinizde takibini burada görebilirsiniz.</p>
              <button className="customer-primary-button" onClick={() => setGorunum('menu')}>Menüye göz at <span>→</span></button>
            </div>
          )}
        </section>
      )}

      <footer className="customer-footer">
        <span>MartıVista</span><span>Afiyet olsun <i>✳</i></span><span>Masa {oturum.masa_numarasi}</span>
      </footer>

      {seciliUrun && (
        <div className="customer-modal-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget && !islemdekiUrun) setSeciliUrun(null)
        }}>
          <section className="customer-product-modal" role="dialog" aria-modal="true" aria-labelledby="customer-product-title">
            <button className="customer-modal-close" aria-label="Ürün ayrıntısını kapat" onClick={() => setSeciliUrun(null)}>×</button>
            <div className="customer-modal-image">
              {seciliUrun.gorsel_yolu
                ? <img src={seciliUrun.gorsel_yolu} alt={seciliUrun.ad} />
                : <span>{seciliUrun.ad.slice(0, 1).toLocaleUpperCase('tr-TR')}</span>}
            </div>
            <p className="customer-eyebrow">MENÜDEN SEÇTİK</p>
            <h2 id="customer-product-title">{seciliUrun.ad}</h2>
            <p className="customer-modal-description">{seciliUrun.aciklama || 'Özenle hazırlanır, keyifle sunulur.'}</p>
            {seciliUrun.secenekler.length > 0 && (
              <fieldset className="customer-options">
                <legend>Ürün seçenekleri <small>İsteğe bağlı</small></legend>
                {seciliUrun.secenekler.map((secenek) => (
                  <label key={secenek.id}>
                    <span><input
                      type="checkbox"
                      checked={seciliSecenekler.includes(secenek.id)}
                      onChange={(event) => setSeciliSecenekler((oncekiler) =>
                        event.target.checked
                          ? [...oncekiler, secenek.id]
                          : oncekiler.filter((id) => id !== secenek.id),
                      )}
                    />{secenek.ad}</span>
                    <b>{Number(secenek.ek_fiyat) > 0 ? `+ ${para(secenek.ek_fiyat)}` : 'Dahil'}</b>
                  </label>
                ))}
              </fieldset>
            )}
            <label className="customer-note-label">
              Sipariş notu <small>İsteğe bağlı</small>
              <textarea value={urunNotu} maxLength={1000} placeholder="Özel bir isteğiniz varsa yazın…" onChange={(event) => setUrunNotu(event.target.value)} />
            </label>
            <div className="customer-modal-actions">
              <div className="customer-quantity-control">
                <button aria-label="Adedi azalt" disabled={adet <= 1} onClick={() => setAdet((onceki) => Math.max(1, onceki - 1))}>−</button>
                <span>{adet}</span>
                <button aria-label="Adedi artır" disabled={adet >= 99} onClick={() => setAdet((onceki) => Math.min(99, onceki + 1))}>+</button>
              </div>
              <button className="customer-primary-button" disabled={islemdekiUrun} onClick={() => void sepeteEkle()}>
                {islemdekiUrun ? 'Ekleniyor…' : 'Sepete ekle'}
                {!islemdekiUrun && <span>{para(seciliUrunToplami)}</span>}
              </button>
            </div>
          </section>
        </div>
      )}

      <nav className="customer-mobile-nav" aria-label="Hızlı menü">
        <button className={gorunum === 'menu' ? 'active' : ''} onClick={() => setGorunum('menu')}><span>⌂</span>Menü</button>
        <button className={gorunum === 'sepet' ? 'active' : ''} onClick={() => void sepeteGit()}><span>♧</span>Sepet{sepetAdedi > 0 && <b>{sepetAdedi}</b>}</button>
        <button className={gorunum === 'siparisler' ? 'active' : ''} onClick={() => setGorunum('siparisler')}><span>◷</span>Siparişler</button>
      </nav>
    </main>
  )
}

function CustomerBrand() {
  return (
    <div className="customer-brand" aria-label="MartıVista">
      <span className="customer-brand-symbol">M</span>
      <span>MartıVista<small>MASA SERVİSİ</small></span>
    </div>
  )
}
