import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import {
  ApiError,
  api,
  connectPersonelGercekZamanli,
  type GirisCevabi,
  type Kullanici,
  type KayitBasvuruCevabi,
  type MasaAcmaIstegi,
  type Rol,
  type YonetimOzetleri,
} from './api'
import KasaOperasyonPaneli from './KasaOperasyonPaneli'
import GarsonPaneli from './GarsonPaneli'
import IstasyonPaneli from './IstasyonPaneli'
import MudurOperasyonPaneli from './MudurOperasyonPaneli'
import MusteriArayuzu from './MusteriArayuzu'
import YoneticiYapilandirma from './YoneticiYapilandirma'
import BildirimMerkezi from './BildirimMerkezi'
import './App.css'

const rolBilgileri: Record<
  string,
  { baslik: string; alan: string; yol: string; aciklama: string; isaret: string }
> = {
  GARSON: {
    baslik: 'Garson',
    alan: 'Servis',
    yol: '/personel/garson',
    aciklama: 'Masa ve servis operasyonları',
    isaret: '01',
  },
  BAR: {
    baslik: 'Bar',
    alan: 'İstasyon',
    yol: '/personel/bar',
    aciklama: 'Bar hazırlık istasyonu',
    isaret: '02',
  },
  MUTFAK: {
    baslik: 'Mutfak',
    alan: 'İstasyon',
    yol: '/personel/mutfak',
    aciklama: 'Mutfak hazırlık istasyonu',
    isaret: '03',
  },
  KASA: {
    baslik: 'Kasa',
    alan: 'İstasyon',
    yol: '/personel/kasa',
    aciklama: 'Ödeme ve kasa operasyonları',
    isaret: '04',
  },
  YONETICI: {
    baslik: 'Admin',
    alan: 'Yönetim',
    yol: '/yonetim/admin',
    aciklama: 'Sistem yönetimi ve yetkiler',
    isaret: '05',
  },
  MUDUR: {
    baslik: 'Müdür',
    alan: 'Yönetim',
    yol: '/yonetim/mudur',
    aciklama: 'İşletme ve ekip görünümü',
    isaret: '06',
  },
}

const onayYetkiliRoller = new Set(['GARSON', 'KASA', 'MUDUR', 'YONETICI'])

const yoneticiSayfalari = [
  { yol: '/yonetim/admin', baslik: 'Yönetim özeti', isaret: '▦', sayfa: 'ana-sayfa' },
  { yol: '/yonetim/admin/roller', baslik: 'Sabit roller', isaret: '◈', sayfa: 'roller' },
  { yol: '/yonetim/admin/kullanici-yonetimi', baslik: 'Kullanıcı yönetimi', isaret: '◉', sayfa: 'kullanici-yonetimi' },
  { yol: '/yonetim/admin/kategoriler', baslik: 'Kategoriler', isaret: '▤', sayfa: 'kategoriler' },
  { yol: '/yonetim/admin/urunler', baslik: 'Ürünler ve görseller', isaret: '◇', sayfa: 'urunler' },
  { yol: '/yonetim/admin/masalar', baslik: 'Masalar', isaret: '⌂', sayfa: 'masalar' },
  { yol: '/yonetim/admin/guvenlik-ve-izlenebilirlik', baslik: 'Sistem işlem günlükleri', isaret: '◷', sayfa: 'guvenlik-ve-izlenebilirlik' },
  { yol: '/yonetim/admin/hesap-basvurulari', baslik: 'Onay bekleyen hesap başvuruları', isaret: '✓', sayfa: 'hesap-basvurulari' },
  { yol: '/yonetim/admin/masa-istekleri', baslik: 'Onay bekleyen masa istekleri', isaret: '⌂', sayfa: 'masa-istekleri' },
] as const

const mudurSayfalari = [
  { yol: '/yonetim/mudur', baslik: 'Genel bakış', isaret: '▦', sayfa: 'genel-bakis' },
  { yol: '/yonetim/mudur/tahsilat-raporu', baslik: 'Tahsilat raporu', isaret: '▥', sayfa: 'tahsilat-raporu' },
  { yol: '/yonetim/mudur/etkinlikler/masa-istekleri', baslik: 'Masa açılışları', isaret: '⌂', sayfa: 'masa-istekleri' },
] as const

const kasaSayfalari = [
  { yol: '/personel/kasa', baslik: 'Genel bakış', isaret: '▦', sayfa: 'genel-bakis' },
  { yol: '/personel/kasa/hesap-istekleri', baslik: 'Hesap istekleri', isaret: '◷', sayfa: 'hesap-istekleri' },
  { yol: '/personel/kasa/kasa-masalar', baslik: 'Açık masalar', isaret: '⌂', sayfa: 'kasa-masalar' },
] as const

const garsonSayfalari = [
  { yol: '/personel/garson/masalar', baslik: 'Masalar ve siparişler', isaret: '⌂', sayfa: 'masalar' },
  { yol: '/personel/garson/degisiklik-istekleri', baslik: 'Değişiklik istekleri', isaret: '◷', sayfa: 'degisiklik-istekleri' },
] as const

function SidebarSayaci({ sayi }: { sayi: number }) {
  return sayi > 0 ? <span className="sidebar-count">{sayi > 99 ? '99+' : sayi}</span> : null
}

type YoneticiYapilandirmaSayfasi =
  | 'kategoriler'
  | 'urunler'
  | 'roller'
  | 'masalar'
  | 'guvenlik-ve-izlenebilirlik'

function isYoneticiYapilandirmaSayfasi(
  sayfa: string,
): sayfa is YoneticiYapilandirmaSayfasi {
  return [
    'kategoriler',
    'urunler',
    'roller',
    'masalar',
    'guvenlik-ve-izlenebilirlik',
  ].includes(sayfa)
}

function roluYoldanBul(yol: string): string | null {
  return Object.entries(rolBilgileri).find(([, bilgi]) => bilgi.yol === yol)?.[0] ?? null
}

function rolYoluIleUyumlu(rolKodu: string, yol: string): boolean {
  const kok = rolBilgileri[rolKodu]?.yol
  return Boolean(kok && (yol === kok || yol.startsWith(`${kok}/`)))
}

function musteriRotasiniCoz(yol: string): { bulundu: boolean; qrKodu: string | null } {
  let cozulmusYol: string
  try {
    cozulmusYol = decodeURIComponent(yol)
  } catch {
    return { bulundu: false, qrKodu: null }
  }
  const eslesme = /^\/(?:musteri|müşteri)\/([^/]+)\/?$/.exec(cozulmusYol)
  if (eslesme) return { bulundu: true, qrKodu: eslesme[1] }
  if (/^\/(?:musteri|müşteri)\/?$/.test(cozulmusYol)) {
    return { bulundu: true, qrKodu: null }
  }
  return { bulundu: false, qrKodu: null }
}

function useDebouncedSubmit() {
  const zamanlayici = useRef<number | null>(null)
  const istekSuruyor = useRef(false)

  useEffect(
    () => () => {
      if (zamanlayici.current !== null) {
        window.clearTimeout(zamanlayici.current)
      }
    },
    [],
  )

  const sirala = useCallback((gonder: () => void) => {
    if (istekSuruyor.current) return
    if (zamanlayici.current !== null) {
      window.clearTimeout(zamanlayici.current)
    }
    zamanlayici.current = window.setTimeout(() => {
      zamanlayici.current = null
      if (istekSuruyor.current) return
      istekSuruyor.current = true
      gonder()
    }, 350)
  }, [])

  const tamamla = useCallback(() => {
    istekSuruyor.current = false
  }, [])

  return { sirala, tamamla }
}

function App() {
  const [yol, setYol] = useState(window.location.pathname)
  const musteriRotasi = musteriRotasiniCoz(yol)
  const [kullanici, setKullanici] = useState<Kullanici | null>(null)
  const [roller, setRoller] = useState<Rol[]>([])
  const [aktifRol, setAktifRol] = useState<Rol | null>(null)
  const [token, setToken] = useState(
    () => sessionStorage.getItem('personelErisimTokeni') ?? '',
  )
  const [kullaniciAdi, setKullaniciAdi] = useState('')
  const [parola, setParola] = useState('')
  const [girisYukleniyor, setGirisYukleniyor] = useState(false)
  const [oturumKontrolEdiliyor, setOturumKontrolEdiliyor] = useState(
    () => Boolean(sessionStorage.getItem('personelErisimTokeni')),
  )
  const [hata, setHata] = useState('')
  const [parolaGorunur, setParolaGorunur] = useState(false)
  const girisGonderimi = useDebouncedSubmit()

  useEffect(() => {
    document.title = musteriRotasi.bulundu
      ? 'MartıVista | QR Menü'
      : 'MartıVista | Personel Portalı'
  }, [musteriRotasi.bulundu])

  const gezin = useCallback((yeniYol: string, degistir = false) => {
    if (window.location.pathname !== yeniYol) {
      if (degistir) window.history.replaceState(null, '', yeniYol)
      else window.history.pushState(null, '', yeniYol)
    }
    setYol(yeniYol)
  }, [])

  const kullaniciyiYukle = useCallback(
    (
      yeniKullanici: Kullanici,
      yeniToken: string,
      tercihEdilenRol?: string | null,
      rolSeciminiZorla = false,
      mevcutYoluKoru = false,
    ) => {
      const etkinRoller = yeniKullanici.roller.filter(
        (rol) => rol.aktif_mi && rolBilgileri[rol.kod],
      )
      if (etkinRoller.length === 0) {
        throw new Error('Hesabınızda giriş yapabileceğiniz etkin bir rol yok.')
      }

      const etkinToken = sessionStorage.getItem('personelErisimTokeni') || yeniToken
      setKullanici(yeniKullanici)
      sessionStorage.setItem('personelKullaniciId', yeniKullanici.id)
      setRoller(etkinRoller)
      setToken(etkinToken)
      sessionStorage.setItem('personelErisimTokeni', etkinToken)

      const rol =
        etkinRoller.length === 1
          ? etkinRoller[0]
          : !rolSeciminiZorla
            ? etkinRoller.find((aday) => aday.kod === tercihEdilenRol)
            : undefined

      if (rol) {
        setAktifRol(rol)
        sessionStorage.setItem('personelAktifRol', rol.kod)
        const rolAnaSayfasi = rolBilgileri[rol.kod].yol
        const mevcutYol = window.location.pathname
        gezin(
          mevcutYoluKoru && rolYoluIleUyumlu(rol.kod, mevcutYol)
            ? mevcutYol
            : rolAnaSayfasi,
          true,
        )
      } else {
        setAktifRol(null)
        sessionStorage.removeItem('personelAktifRol')
        gezin('/rol-sec', true)
      }
    },
    [gezin],
  )

  useEffect(() => {
    if (musteriRotasiniCoz(window.location.pathname).bulundu) return
    const tokenKaydi = sessionStorage.getItem('personelErisimTokeni')
    if (!tokenKaydi) return
    let iptal = false
    const zamanlayici = window.setTimeout(() => {
      void api<Kullanici>('/kimlik/ben', {}, tokenKaydi)
        .then((mevcutKullanici) => {
          if (iptal) return
          const tercih =
            sessionStorage.getItem('personelAktifRol') ??
            roluYoldanBul(window.location.pathname)
          kullaniciyiYukle(mevcutKullanici, tokenKaydi, tercih, false, true)
        })
        .catch((error: unknown) => {
          if (iptal) return
          sessionStorage.removeItem('personelErisimTokeni')
          sessionStorage.removeItem('personelAktifRol')
          sessionStorage.removeItem('personelKullaniciId')
          setToken('')
          setKullanici(null)
          setRoller([])
          setAktifRol(null)
          if (error instanceof ApiError && error.status === 401) {
            setHata('Oturumunuz sona erdi. Lütfen yeniden giriş yapın.')
          } else {
            setHata(error instanceof Error ? error.message : 'Oturum doğrulanamadı.')
          }
          gezin('/giris', true)
        })
        .finally(() => {
          if (!iptal) setOturumKontrolEdiliyor(false)
        })
    }, 0)
    return () => {
      iptal = true
      window.clearTimeout(zamanlayici)
    }
  }, [gezin, kullaniciyiYukle])

  useEffect(() => {
    const konumDegisti = () => {
      const mevcutYol = window.location.pathname
      if (musteriRotasiniCoz(mevcutYol).bulundu) {
        setYol(mevcutYol)
        return
      }
      const yetkiliYol = aktifRol && rolBilgileri[aktifRol.kod]?.yol
      if (yetkiliYol && !rolYoluIleUyumlu(aktifRol.kod, mevcutYol)) {
        window.history.replaceState(null, '', yetkiliYol)
        setYol(yetkiliYol)
        return
      }
      setYol(mevcutYol)
    }
    window.addEventListener('popstate', konumDegisti)
    return () => window.removeEventListener('popstate', konumDegisti)
  }, [aktifRol])

  function girisYap(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (girisYukleniyor) return
    setGirisYukleniyor(true)
    setHata('')
    girisGonderimi.sirala(() => {
      void girisIsteginiGonder()
    })
  }

  async function girisIsteginiGonder() {
    try {
      const cevap = await api<GirisCevabi>('/kimlik/giris', {
        method: 'POST',
        body: JSON.stringify({
          kullanici_adi: kullaniciAdi.trim().toLowerCase(),
          parola,
        }),
      })
      const girisYapan = await api<Kullanici>(
        '/kimlik/ben',
        {},
        cevap.erisim_tokeni,
      )
      sessionStorage.removeItem('personelAktifRol')
      sessionStorage.removeItem('personelKullaniciId')
      kullaniciyiYukle(
        girisYapan,
        cevap.erisim_tokeni,
        null,
        true,
      )
      setParola('')
    } catch (error) {
      sessionStorage.removeItem('personelErisimTokeni')
      sessionStorage.removeItem('personelAktifRol')
      sessionStorage.removeItem('personelKullaniciId')
      setToken('')
      setKullanici(null)
      setRoller([])
      setAktifRol(null)
      setHata(error instanceof Error ? error.message : 'Giriş yapılamadı.')
    } finally {
      setGirisYukleniyor(false)
      girisGonderimi.tamamla()
    }
  }

  function rolSec(rol: Rol) {
    if (!roller.some((atanan) => atanan.kod === rol.kod && atanan.aktif_mi)) {
      setHata('Bu rol hesabınıza atanmış değil.')
      return
    }
    setAktifRol(rol)
    sessionStorage.setItem('personelAktifRol', rol.kod)
    setHata('')
    gezin(rolBilgileri[rol.kod].yol, true)
  }

  const cikisYap = useCallback(() => {
    sessionStorage.removeItem('personelErisimTokeni')
    sessionStorage.removeItem('personelAktifRol')
    sessionStorage.removeItem('personelKullaniciId')
    setToken('')
    setKullanici(null)
    setRoller([])
    setAktifRol(null)
    setHata('')
    gezin('/giris', true)
  }, [gezin])

  useEffect(() => {
    const oturumSuresiDoldu = () => {
      cikisYap()
      setHata('Oturum bo\u015fta kald\u0131\u011f\u0131 i\u00e7in sona erdi. Yeniden giri\u015f yap\u0131n.')
    }
    window.addEventListener('martivista:session-expired', oturumSuresiDoldu)
    return () => window.removeEventListener('martivista:session-expired', oturumSuresiDoldu)
  }, [cikisYap])

  function rolSecimineDon() {
    setAktifRol(null)
    sessionStorage.removeItem('personelAktifRol')
    gezin('/rol-sec')
  }

  if (musteriRotasi.bulundu) {
    return <MusteriArayuzu key={musteriRotasi.qrKodu ?? 'active'} qrKodu={musteriRotasi.qrKodu} />
  }

  if (oturumKontrolEdiliyor) {
    return (
      <main className="loading-screen">
        <span className="loading-mark">M</span>
        <p>Güvenli oturum kontrol ediliyor…</p>
      </main>
    )
  }

  if (!kullanici || !token) {
    if (yol === '/kayit') {
      return (
        <KayitEkrani
          onLogin={() => {
            setHata('')
            gezin('/giris')
          }}
        />
      )
    }
    return (
      <LoginEkrani
        kullaniciAdi={kullaniciAdi}
        parola={parola}
        parolaGorunur={parolaGorunur}
        yukleniyor={girisYukleniyor}
        hata={hata}
        setKullaniciAdi={setKullaniciAdi}
        setParola={setParola}
        setParolaGorunur={setParolaGorunur}
        onRegister={() => {
          setHata('')
          gezin('/kayit')
        }}
        onSubmit={girisYap}
      />
    )
  }

  if (!aktifRol || yol === '/rol-sec') {
    return (
      <RolSecimEkrani
        kullanici={kullanici}
        roller={roller}
        hata={hata}
        onSelect={rolSec}
        onLogout={cikisYap}
      />
    )
  }

  if (!rolYoluIleUyumlu(aktifRol.kod, yol)) {
    return (
      <main className="loading-screen">
        <span className="loading-mark">M</span>
        <p>Çalışma alanınız açılıyor…</p>
      </main>
    )
  }

  return (
    <PersonelPaneli
      kullanici={kullanici}
      rol={aktifRol}
      token={token}
      yol={yol}
      hata={hata}
      onNavigate={gezin}
      onLogout={cikisYap}
      onChangeRole={roller.length > 1 ? rolSecimineDon : undefined}
    />
  )
}

interface LoginEkraniProps {
  kullaniciAdi: string
  parola: string
  parolaGorunur: boolean
  yukleniyor: boolean
  hata: string
  setKullaniciAdi: (deger: string) => void
  setParola: (deger: string) => void
  setParolaGorunur: (gorunur: boolean) => void
  onRegister: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
}

function LoginEkrani({
  kullaniciAdi,
  parola,
  parolaGorunur,
  yukleniyor,
  hata,
  setKullaniciAdi,
  setParola,
  setParolaGorunur,
  onRegister,
  onSubmit,
}: LoginEkraniProps) {
  const [yavasAcilis, setYavasAcilis] = useState(false)

  useEffect(() => {
    if (!yukleniyor) {
      setYavasAcilis(false)
      return
    }
    const zamanlayici = window.setTimeout(() => {
      setYavasAcilis(true)
    }, 3000)
    return () => window.clearTimeout(zamanlayici)
  }, [yukleniyor])

  return (
    <main className="auth-layout">
      <section className="auth-aside">
        <a className="brand brand-light" href="/" aria-label="MartıVista">
          <span className="brand-symbol">M</span>
          <span>MartıVista</span>
        </a>
        <div className="aside-copy">
          <p className="eyebrow">KAFE OPERASYON PLATFORMU</p>
          <h1>Her istasyon,<br />aynı <em>ritimde</em></h1>
          <p>Servis, bar, mutfak ve yönetim. Günün akışı tek bir yerde</p>
        </div>
        <div className="aside-decoration" aria-hidden="true">
          <span>MV</span><i>✳</i><b>OPERASYON</b>
        </div>
        <div className="aside-footer">MARTIVISTA · PERSONEL ERİŞİMİ</div>
      </section>

      <section className="auth-main">
        <div className="login-card">
          <div className="mobile-brand">
            <span className="brand-symbol">M</span>
            <span>MartıVista</span>
          </div>
          <p className="eyebrow">PERSONEL PORTALI</p>
          <h2>Tekrar hoş geldiniz</h2>
          <p className="login-intro">Hesabınızla giriş yaparak çalışma alanınıza devam edin.</p>

          {hata && <div className="form-error" role="alert">{hata}</div>}

          <form onSubmit={onSubmit}>
            <label htmlFor="kullanici-adi">Kullanıcı adı</label>
            <div className="input-wrap">
              <span aria-hidden="true">＠</span>
              <input
                id="kullanici-adi"
                name="username"
                autoComplete="username"
                autoFocus
                required
                disabled={yukleniyor}
                value={kullaniciAdi}
                onChange={(event) => setKullaniciAdi(event.target.value)}
                placeholder="Kullanıcı adınızı girin"
              />
            </div>

            <label htmlFor="parola">Parola</label>
            <div className="input-wrap">
              <span aria-hidden="true">⌑</span>
              <input
                id="parola"
                name="password"
                type={parolaGorunur ? 'text' : 'password'}
                autoComplete="current-password"
                required
                disabled={yukleniyor}
                value={parola}
                onChange={(event) => setParola(event.target.value)}
                placeholder="Parolanızı girin"
              />
              <button
                className="reveal-button"
                type="button"
                onClick={() => setParolaGorunur(!parolaGorunur)}
                aria-label={parolaGorunur ? 'Parolayı gizle' : 'Parolayı göster'}
              >
                {parolaGorunur ? 'Gizle' : 'Göster'}
              </button>
            </div>

            <button className="primary-button login-submit" disabled={yukleniyor}>
              {yukleniyor
                ? yavasAcilis
                  ? 'Sistem hazırlanıyor…'
                  : 'Giriş doğrulanıyor…'
                : 'Giriş yap'}
              {!yukleniyor && <span aria-hidden="true">→</span>}
            </button>
            {yavasAcilis && (
              <p className="login-intro" role="status" style={{ marginTop: '0.75rem', marginBottom: 0 }}>
                Sistem hazırlanıyor, ilk açılış biraz zaman alabilir…
              </p>
            )}
          </form>

            <div className="auth-switch">
              Hesabınız yok mu?{' '}
              <button type="button" disabled={yukleniyor} onClick={onRegister}>Hesap oluştur</button>
            </div>

          <div className="account-note">
            <span className="lock-icon" aria-hidden="true">◈</span>
            <p>Kayıt başvuruları yetkili yönetici onayıyla etkinleşir. Onaylanmış hesabınızla giriş yapabilirsiniz.</p>
          </div>
          <p className="secure-note"><span /> Güvenli bağlantı · Yetkileriniz hesabınıza göre doğrulanır</p>
        </div>
      </section>
    </main>
  )
}

function KayitEkrani({ onLogin }: { onLogin: () => void }) {
  const [kullaniciAdi, setKullaniciAdi] = useState('')
  const [adSoyad, setAdSoyad] = useState('')
  const [parola, setParola] = useState('')
  const [parolaTekrari, setParolaTekrari] = useState('')
  const [seciliRoller, setSeciliRoller] = useState<string[]>([])
  const [hata, setHata] = useState('')
  const [basvuruMesaji, setBasvuruMesaji] = useState('')
  const [yukleniyor, setYukleniyor] = useState(false)
  const kayitGonderimi = useDebouncedSubmit()

  function kayitOl(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (yukleniyor) return
    setHata('')
    if (parola !== parolaTekrari) {
      setHata('Girdiğiniz parolalar eşleşmiyor.')
      return
    }
    if (seciliRoller.length === 0) {
      setHata('En az bir çalışma alanı seçin.')
      return
    }

    setYukleniyor(true)
    kayitGonderimi.sirala(() => {
      void kayitBasvurusunuGonder()
    })
  }

  async function kayitBasvurusunuGonder() {
    try {
      const cevap = await api<KayitBasvuruCevabi>('/kimlik/kayit', {
        method: 'POST',
        body: JSON.stringify({
          kullanici_adi: kullaniciAdi,
          ad_soyad: adSoyad,
          parola,
          rol_kodlari: seciliRoller,
        }),
      })
      setBasvuruMesaji(cevap.mesaj)
      setParola('')
      setParolaTekrari('')
    } catch (error) {
      setHata(error instanceof Error ? error.message : 'Kayıt başvurusu oluşturulamadı.')
    } finally {
      setYukleniyor(false)
      kayitGonderimi.tamamla()
    }
  }

  function rolDegistir(rolKodu: string, secildi: boolean) {
    setSeciliRoller((onceki) =>
      secildi
        ? [...onceki, rolKodu]
        : onceki.filter((kod) => kod !== rolKodu),
    )
  }

  return (
    <main className="auth-layout">
      <section className="auth-aside">
        <a className="brand brand-light" href="/giris" aria-label="MartıVista">
          <span className="brand-symbol">M</span><span>MartıVista</span>
        </a>
        <div className="aside-copy">
          <p className="eyebrow">EKİBİMİZE KATILIN</p>
          <h1>Birlikte<br /><em>iyi işler</em></h1>
          <p>Bilgilerinizi ve çalışmak istediğiniz alanı iletin Başvurunuz yönetici onayından sonra etkinleşir</p>
        </div>
        <div className="aside-decoration" aria-hidden="true"><span>MV</span><i>✳</i><b>EKİP BAŞVURUSU</b></div>
        <div className="aside-footer">MARTIVISTA · PERSONEL ERİŞİMİ</div>
      </section>

      <section className="auth-main">
        <div className="login-card register-card">
          <div className="mobile-brand"><span className="brand-symbol">M</span><span>MartıVista</span></div>
          <p className="eyebrow">PERSONEL PORTALI</p>
          <h2>Hesap oluşturun</h2>
          <p className="login-intro">Başvurunuz yönetici tarafından onaylandıktan sonra giriş yapabilirsiniz.</p>

          {basvuruMesaji ? (
            <div className="registration-success" role="status">
              <span className="success-mark">✓</span>
              <h3>Başvurunuz alındı</h3>
              <p>{basvuruMesaji}</p>
              <button className="primary-button login-submit" disabled={yukleniyor} onClick={onLogin}>
                Giriş sayfasına dön <span aria-hidden="true">→</span>
              </button>
            </div>
          ) : (
            <>
              {hata && <div className="form-error" role="alert">{hata}</div>}
              <form onSubmit={kayitOl}>
                <label htmlFor="kayit-adsoyad">Ad soyad</label>
                <div className="input-wrap">
                  <span aria-hidden="true">◉</span>
                  <input id="kayit-adsoyad" autoComplete="name" required maxLength={150} disabled={yukleniyor} value={adSoyad} onChange={(event) => setAdSoyad(event.target.value)} placeholder="Adınızı ve soyadınızı girin" />
                </div>

                <label htmlFor="kayit-kullanici">Kullanıcı adı</label>
                <div className="input-wrap">
                  <span aria-hidden="true">＠</span>
                  <input id="kayit-kullanici" autoComplete="username" required minLength={3} maxLength={100} disabled={yukleniyor} value={kullaniciAdi} onChange={(event) => setKullaniciAdi(event.target.value)} placeholder="Kullanıcı adınızı seçin" />
                </div>

                <label htmlFor="kayit-parola">Parola <small>(en az 12 karakter)</small></label>
                <div className="input-wrap">
                  <span aria-hidden="true">⌑</span>
                  <input id="kayit-parola" type="password" autoComplete="new-password" required minLength={12} maxLength={128} disabled={yukleniyor} value={parola} onChange={(event) => setParola(event.target.value)} placeholder="Güçlü bir parola oluşturun" />
                </div>

                <label htmlFor="kayit-parola-tekrar">Parola tekrarı</label>
                <div className="input-wrap">
                  <span aria-hidden="true">⌑</span>
                  <input id="kayit-parola-tekrar" type="password" autoComplete="new-password" required minLength={12} maxLength={128} disabled={yukleniyor} value={parolaTekrari} onChange={(event) => setParolaTekrari(event.target.value)} placeholder="Parolanızı tekrar girin" />
                </div>

                <fieldset className="requested-roles">
                  <legend>Talep edilen çalışma alanı</legend>
                  <p>Yalnızca seçtiğiniz roller yönetici onayından sonra hesabınıza açılır.</p>
                  <div className="requested-role-grid">
                    {['GARSON', 'BAR', 'MUTFAK', 'KASA', 'MUDUR'].map((kod) => (
                      <label key={kod} className="requested-role">
                        <input type="checkbox" disabled={yukleniyor} checked={seciliRoller.includes(kod)} onChange={(event) => rolDegistir(kod, event.target.checked)} />
                        <span>{rolBilgileri[kod].baslik}</span>
                      </label>
                    ))}
                  </div>
                </fieldset>

                <button className="primary-button login-submit" disabled={yukleniyor}>
                  {yukleniyor ? 'Başvuru gönderiliyor…' : 'Hesap oluştur'}
                  {!yukleniyor && <span aria-hidden="true">→</span>}
                </button>
              </form>
              <div className="auth-switch">
                Hesabınız var mı?{' '}
                <button type="button" disabled={yukleniyor} onClick={onLogin}>Giriş yapın</button>
              </div>
            </>
          )}
        </div>
      </section>
    </main>
  )
}

interface RolSecimEkraniProps {
  kullanici: Kullanici
  roller: Rol[]
  hata: string
  onSelect: (rol: Rol) => void
  onLogout: () => void
}

function RolSecimEkrani({
  kullanici,
  roller,
  hata,
  onSelect,
  onLogout,
}: RolSecimEkraniProps) {
  return (
    <main className="role-screen">
      <header className="role-topbar">
        <a className="brand" href="/">
          <span className="brand-symbol">M</span><span>MartıVista</span>
        </a>
        <button className="text-button" onClick={onLogout}>Çıkış yap</button>
      </header>
      <section className="role-picker">
        <div className="role-icon">✳</div>
        <p className="eyebrow">ÇALIŞMA ALANI SEÇİMİ</p>
        <h1>Hangi istasyonda<br /><em>bulunuyorsunuz?</em></h1>
        <p className="role-intro">
          Merhaba {kullanici.ad_soyad}. Birden fazla rolünüz var; bu oturumda devam edeceğiniz alanı seçin.
        </p>
        {hata && <div className="form-error" role="alert">{hata}</div>}
        <div className="role-grid">
          {roller.map((rol) => {
            const bilgi = rolBilgileri[rol.kod]
            return (
              <button
                className="role-card"
                key={rol.kod}
                onClick={() => onSelect(rol)}
              >
                <span className="role-number">{bilgi.isaret}</span>
                <span className="role-card-text">
                  <small>{bilgi.alan}</small>
                  <strong>{bilgi.baslik}</strong>
                  <span>{bilgi.aciklama}</span>
                </span>
                <span className="role-arrow" aria-hidden="true">↗</span>
              </button>
            )
          })}
        </div>
        <p className="role-footnote">Yalnızca hesabınıza atanmış ve etkin roller görüntülenir.</p>
      </section>
    </main>
  )
}

interface PersonelPaneliProps {
  kullanici: Kullanici
  rol: Rol
  token: string
  yol: string
  hata: string
  onNavigate: (yol: string, degistir?: boolean) => void
  onLogout: () => void
  onChangeRole?: () => void
}

function PersonelPaneli({
  kullanici,
  rol,
  token,
  yol,
  hata,
  onNavigate,
  onLogout,
  onChangeRole,
}: PersonelPaneliProps) {
  const bilgi = rolBilgileri[rol.kod]
  const yoneticiRolumu = rol.kod === 'YONETICI'
  const mudurRolumu = rol.kod === 'MUDUR'
  const yonetimRolumu = yoneticiRolumu || mudurRolumu
  const hesapOnaylayabilir = rol.kod === 'YONETICI'
  const istekleriGorebilir = onayYetkiliRoller.has(rol.kod)
  const personelMasaIstekleriYolu = `${bilgi.yol}/masa-istekleri`
  const personelMasaIstekleriSayfasi =
    ['GARSON', 'KASA'].includes(rol.kod)
    && yol === personelMasaIstekleriYolu
  const kasaSayfasi = rol.kod === 'KASA'
    ? kasaSayfalari.find((sayfa) => sayfa.yol === yol)
    : undefined
  const garsonSayfasi = rol.kod === 'GARSON'
    ? garsonSayfalari.find((sayfa) => sayfa.yol === yol)
    : undefined
  const yoneticiSayfasi = yoneticiRolumu
    ? yoneticiSayfalari.find((sayfa) => sayfa.yol === yol)
    : undefined
  const mudurSayfasi = mudurRolumu
    ? mudurSayfalari.find((sayfa) => sayfa.yol === yol)
    : undefined
  const yonetimAnaSayfasi = yoneticiRolumu
    ? yoneticiSayfasi?.sayfa === 'ana-sayfa'
    : mudurSayfasi?.sayfa === 'genel-bakis'
  const sayfaBasligi = yoneticiRolumu
    ? yoneticiSayfasi?.baslik ?? 'Yönetim özeti'
    : mudurRolumu
      ? mudurSayfasi?.baslik ?? 'Genel bakış'
      : personelMasaIstekleriSayfasi
        ? 'Onay bekleyen masa istekleri'
        : kasaSayfasi?.baslik ?? garsonSayfasi?.baslik ?? `${bilgi.baslik} istasyonu`
  const [ozet, setOzet] = useState<YonetimOzetleri | null>(null)
  const [ozetHatasi, setOzetHatasi] = useState('')
  const [yonetilenKullanicilar, setYonetilenKullanicilar] = useState<Kullanici[]>([])
  const [aktifRoller, setAktifRoller] = useState<Rol[]>([])
  const [kullaniciListesiYukleniyor, setKullaniciListesiYukleniyor] = useState(true)
  const [kullaniciYonetimHatasi, setKullaniciYonetimHatasi] = useState('')
  const [kullaniciYonetimMesaji, setKullaniciYonetimMesaji] = useState('')
  const [duzenlenenKullaniciId, setDuzenlenenKullaniciId] = useState<string | null>(null)
  const [duzenlenenRoller, setDuzenlenenRoller] = useState<string[]>([])
  const [parolasiDegistirilenId, setParolasiDegistirilenId] = useState<string | null>(null)
  const [yeniParola, setYeniParola] = useState('')
  const [yeniParolaTekrari, setYeniParolaTekrari] = useState('')
  const [islemGorenKullaniciId, setIslemGorenKullaniciId] = useState<string | null>(null)
  const [kayitBasvurulari, setKayitBasvurulari] = useState<Kullanici[]>([])
  const [basvuruHatasi, setBasvuruHatasi] = useState('')
  const [kararVerilenKullanici, setKararVerilenKullanici] = useState('')
  const [istekler, setIstekler] = useState<MasaAcmaIstegi[]>([])
  const [istekHatasi, setIstekHatasi] = useState('')
  const [kararVerilenIstek, setKararVerilenIstek] = useState('')
  const [degisiklikIstekSayisi, setDegisiklikIstekSayisi] = useState(0)
  const [hazirSiparisSayisi, setHazirSiparisSayisi] = useState(0)
  const [hesapIstekSayisi, setHesapIstekSayisi] = useState(0)

  useEffect(() => {
    if (yoneticiRolumu && !yoneticiSayfasi) {
      onNavigate('/yonetim/admin', true)
    } else if (mudurRolumu && !mudurSayfasi) {
      onNavigate('/yonetim/mudur', true)
    } else if (
      rol.kod === 'KASA'
      && !kasaSayfasi
      && !personelMasaIstekleriSayfasi
    ) {
      onNavigate('/personel/kasa', true)
    } else if (
      rol.kod === 'GARSON'
      && !garsonSayfasi
      && !personelMasaIstekleriSayfasi
    ) {
      onNavigate('/personel/garson/masalar', true)
    }
  }, [
    garsonSayfasi,
    kasaSayfasi,
    mudurRolumu,
    mudurSayfasi,
    onNavigate,
    personelMasaIstekleriSayfasi,
    rol.kod,
    yoneticiRolumu,
    yoneticiSayfasi,
  ])

  const istekleriYukle = useCallback(async () => {
    if (!istekleriGorebilir) return
    const sonuc = await api<MasaAcmaIstegi[]>(
      '/yonetim/masa-acilma-istekleri',
      {},
      token,
    )
    setIstekler(sonuc)
  }, [istekleriGorebilir, token])

  const kayitBasvurulariniYukle = useCallback(async () => {
    if (!hesapOnaylayabilir) return
    const sonuc = await api<Kullanici[]>(
      '/kullanicilar/onay-bekleyenler',
      {},
      token,
    )
    setKayitBasvurulari(sonuc)
    setBasvuruHatasi('')
  }, [hesapOnaylayabilir, token])

  useEffect(() => {
    if (!yoneticiRolumu) return
    let iptal = false
    const zamanlayici = window.setTimeout(() => {
      void Promise.all([
        api<Kullanici[]>('/kullanicilar', {}, token),
        api<Rol[]>('/yonetim/roller', {}, token),
        api<unknown[]>('/yonetim/kategoriler', {}, token),
        api<unknown[]>('/yonetim/urunler', {}, token),
        api<unknown[]>('/yonetim/masalar', {}, token),
      ])
        .then(([kullanicilar, roller, kategoriler, urunler, masalar]) => {
          if (iptal) return
          setYonetilenKullanicilar(kullanicilar)
          setAktifRoller(roller.filter((rol) => rol.aktif_mi))
          setOzet({
            kullanici: kullanicilar.length,
            kategori: kategoriler.length,
            urun: urunler.length,
            masa: masalar.length,
          })
          setOzetHatasi('')
        })
        .catch((error: unknown) => {
          if (!iptal) {
            const mesaj =
              error instanceof Error ? error.message : 'Yönetim verileri alınamadı.'
            setOzetHatasi(mesaj)
            setKullaniciYonetimHatasi(mesaj)
          }
        })
        .finally(() => {
          if (!iptal) setKullaniciListesiYukleniyor(false)
        })
    }, 0)
    return () => {
      iptal = true
      window.clearTimeout(zamanlayici)
    }
  }, [token, yoneticiRolumu])

  useEffect(() => {
    if (!hesapOnaylayabilir) return
    let iptal = false
    const yukle = () => {
      void kayitBasvurulariniYukle().catch((error: unknown) => {
        if (!iptal) {
          setBasvuruHatasi(
            error instanceof Error
              ? error.message
              : 'Kayıt başvuruları alınamadı.',
          )
        }
      })
    }
    const zamanlayici = window.setTimeout(yukle, 0)
    const disconnect = connectPersonelGercekZamanli(token, () => {
      if (!iptal) yukle()
    })
    return () => {
      iptal = true
      window.clearTimeout(zamanlayici)
      disconnect()
    }
  }, [hesapOnaylayabilir, kayitBasvurulariniYukle])

  useEffect(() => {
    if (!istekleriGorebilir) return
    let iptal = false
    const yukle = () => {
      void istekleriYukle().catch((error: unknown) => {
        if (!iptal) {
          setIstekHatasi(
            error instanceof Error ? error.message : 'Masa istekleri alınamadı.',
          )
        }
      })
    }
    const zamanlayici = window.setTimeout(yukle, 0)
    const disconnect = connectPersonelGercekZamanli(token, () => { if (!iptal) yukle() })
    return () => {
      iptal = true
      window.clearTimeout(zamanlayici)
      disconnect()
    }
  }, [istekleriGorebilir, istekleriYukle])

  useEffect(() => {
    let aktif = true
    const sayilariYukle = () => {
      if (rol.kod === 'GARSON') {
        void Promise.all([
          api<unknown[]>('/garson/degisiklik-istekleri', {}, token),
          api<{ hazir_siparis_sayisi: number }[]>('/garson/masalar', {}, token),
        ]).then(([degisiklikler, masalar]) => {
          if (!aktif) return
          setDegisiklikIstekSayisi(degisiklikler.length)
          setHazirSiparisSayisi(masalar.reduce((toplam, masa) => toplam + masa.hazir_siparis_sayisi, 0))
        }).catch(() => undefined)
      } else if (rol.kod === 'KASA') {
        void api<unknown[]>('/kasa/hesap-istekleri', {}, token)
          .then((sonuc) => { if (aktif) setHesapIstekSayisi(sonuc.length) })
          .catch(() => undefined)
      }
    }
    sayilariYukle()
    const disconnect = connectPersonelGercekZamanli(token, () => { if (aktif) sayilariYukle() })
    return () => {
      aktif = false
      disconnect()
    }
  }, [rol.kod, token])

  const sidebarSayaci = (sayfa: string) => {
    if (sayfa === 'masa-istekleri') return istekler.length
    if (rol.kod === 'YONETICI' && sayfa === 'hesap-basvurulari') return kayitBasvurulari.length
    if (rol.kod === 'GARSON' && sayfa === 'degisiklik-istekleri') return degisiklikIstekSayisi
    if (rol.kod === 'GARSON' && sayfa === 'masalar') return hazirSiparisSayisi
    if (rol.kod === 'KASA' && sayfa === 'hesap-istekleri') return hesapIstekSayisi
    return 0
  }

  async function masaIstekKarari(istekId: string, karar: 'ONAYLA' | 'REDDET') {
    setKararVerilenIstek(istekId)
    setIstekHatasi('')
    try {
      await api(
        `/yonetim/masa-acilma-istekleri/${istekId}/karar`,
        { method: 'POST', body: JSON.stringify({ karar }) },
        token,
      )
      await istekleriYukle()
    } catch (error) {
      setIstekHatasi(
        error instanceof Error ? error.message : 'Masa isteği sonuçlandırılamadı.',
      )
    } finally {
      setKararVerilenIstek('')
    }
  }

  async function kullaniciBasvurusunaKararVer(
    kullaniciId: string,
    karar: 'ONAYLA' | 'REDDET',
  ) {
    if (
      karar === 'REDDET'
      && !window.confirm(
        'Bu başvuruyu reddetmek istiyor musunuz? Hesap pasif kalacak ve giriş yapamayacak.',
      )
    ) {
      return
    }

    setKararVerilenKullanici(kullaniciId)
    setBasvuruHatasi('')
    try {
      await api(
        `/kullanicilar/${kullaniciId}/${karar === 'ONAYLA' ? 'onayla' : 'reddet'}`,
        { method: 'POST' },
        token,
      )
      await kayitBasvurulariniYukle()
    } catch (error) {
      setBasvuruHatasi(
        error instanceof Error
          ? error.message
          : 'Kullanıcı başvurusu sonuçlandırılamadı.',
      )
    } finally {
      setKararVerilenKullanici('')
    }
  }

  function kullaniciRolleriniDuzenle(hedef: Kullanici) {
    if (hedef.id === kullanici.id) return
    if (duzenlenenKullaniciId === hedef.id) {
      setDuzenlenenKullaniciId(null)
      return
    }
    const etkinRolKodlari = new Set(aktifRoller.map((rol) => rol.kod))
    setDuzenlenenKullaniciId(hedef.id)
    setDuzenlenenRoller(
      hedef.roller
        .filter((rol) => etkinRolKodlari.has(rol.kod))
        .map((rol) => rol.kod),
    )
    setParolasiDegistirilenId(null)
    setKullaniciYonetimHatasi('')
    setKullaniciYonetimMesaji('')
  }

  async function kullaniciRolleriniKaydet(kullaniciId: string) {
    if (duzenlenenRoller.length === 0) {
      setKullaniciYonetimHatasi('Kullanıcıya en az bir etkin rol atanmalıdır.')
      return
    }
    const hedef = yonetilenKullanicilar.find(
      (aday) => aday.id === kullaniciId,
    )
    const yoneticiYetkisiEkleniyor =
      duzenlenenRoller.includes('YONETICI')
      && !hedef?.roller.some((rol) => rol.kod === 'YONETICI')
    if (
      yoneticiYetkisiEkleniyor
      && !window.confirm(
        'Bu kullanıcıya tam yönetici yetkisi verilecek. Devam etmek istiyor musunuz?',
      )
    ) {
      return
    }

    setIslemGorenKullaniciId(kullaniciId)
    setKullaniciYonetimHatasi('')
    setKullaniciYonetimMesaji('')
    try {
      const guncelKullanici = await api<Kullanici>(
        `/kullanicilar/${kullaniciId}/roller`,
        {
          method: 'PUT',
          body: JSON.stringify({ rol_kodlari: duzenlenenRoller }),
        },
        token,
      )
      setYonetilenKullanicilar((onceki) =>
        onceki.map((aday) => aday.id === kullaniciId ? guncelKullanici : aday),
      )
      setDuzenlenenKullaniciId(null)
      setKullaniciYonetimMesaji('Kullanıcı rolleri güncellendi.')
    } catch (error) {
      setKullaniciYonetimHatasi(
        error instanceof Error ? error.message : 'Kullanıcı rolleri güncellenemedi.',
      )
    } finally {
      setIslemGorenKullaniciId(null)
    }
  }

  async function kullaniciParolasiniKaydet(kullaniciId: string) {
    if (yeniParola.length < 12) {
      setKullaniciYonetimHatasi('Yeni parola en az 12 karakter olmalıdır.')
      return
    }
    if (yeniParola !== yeniParolaTekrari) {
      setKullaniciYonetimHatasi('Girdiğiniz parolalar eşleşmiyor.')
      return
    }

    setIslemGorenKullaniciId(kullaniciId)
    setKullaniciYonetimHatasi('')
    setKullaniciYonetimMesaji('')
    try {
      const guncelKullanici = await api<Kullanici>(
        `/kullanicilar/${kullaniciId}/parola`,
        {
          method: 'PATCH',
          body: JSON.stringify({ parola: yeniParola }),
        },
        token,
      )
      setYonetilenKullanicilar((onceki) =>
        onceki.map((aday) => aday.id === kullaniciId ? guncelKullanici : aday),
      )
      setParolasiDegistirilenId(null)
      setYeniParola('')
      setYeniParolaTekrari('')
      setKullaniciYonetimMesaji('Kullanıcı parolası güncellendi.')
    } catch (error) {
      setKullaniciYonetimHatasi(
        error instanceof Error ? error.message : 'Kullanıcı parolası güncellenemedi.',
      )
    } finally {
      setIslemGorenKullaniciId(null)
    }
  }

  function parolaFormunuAc(kullaniciId: string) {
    if (parolasiDegistirilenId === kullaniciId) {
      setParolasiDegistirilenId(null)
      setYeniParola('')
      setYeniParolaTekrari('')
      return
    }
    setParolasiDegistirilenId(kullaniciId)
    setDuzenlenenKullaniciId(null)
    setYeniParola('')
    setYeniParolaTekrari('')
    setKullaniciYonetimHatasi('')
    setKullaniciYonetimMesaji('')
  }

  async function yonetilenKullaniciyiSil(hedef: Kullanici) {
    if (hedef.id === kullanici.id) return
    const onay = window.confirm(
      `${hedef.ad_soyad} hesabı silinsin mi? Hesap arşivlenir, giriş yapamaz ve kullanıcı adı yeniden kullanılamaz.`,
    )
    if (!onay) return

    setIslemGorenKullaniciId(hedef.id)
    setKullaniciYonetimHatasi('')
    setKullaniciYonetimMesaji('')
    try {
      await api(
        `/kullanicilar/${hedef.id}`,
        { method: 'DELETE' },
        token,
      )
      setYonetilenKullanicilar((onceki) =>
        onceki.filter((aday) => aday.id !== hedef.id),
      )
      setKullaniciYonetimMesaji(`${hedef.ad_soyad} hesabı arşivlendi.`)
      setDuzenlenenKullaniciId(null)
      setParolasiDegistirilenId(null)
    } catch (error) {
      setKullaniciYonetimHatasi(
        error instanceof Error ? error.message : 'Kullanıcı hesabı silinemedi.',
      )
    } finally {
      setIslemGorenKullaniciId(null)
    }
  }

  const yonetilebilenKullanicilar = yonetilenKullanicilar.filter(
    (aday) => !aday.onay_bekliyor,
  )

  return (
    <main className="staff-shell">
      <aside className="sidebar">
        <a className="brand sidebar-brand" href="/">
          <span className="brand-symbol">M</span>
          <span>MartıVista<small>OPERASYON</small></span>
        </a>
        <div className="sidebar-section-label">ÇALIŞMA ALANI</div>
        <div className="sidebar-current">
          <span className="sidebar-current-icon">{bilgi.isaret}</span>
          <span><small>{bilgi.alan}</small><strong>{bilgi.baslik}</strong></span>
          <i>⌄</i>
        </div>
        <nav className="sidebar-nav" aria-label="Çalışma alanı">
          {!yonetimRolumu && !['KASA', 'GARSON'].includes(rol.kod) && <a className="nav-item active" href="#genel-bakis"><span>▦</span>Genel bakış</a>}
          {yoneticiRolumu && yoneticiSayfalari.map((sayfa) => (
            <button
              className={`nav-item${yol === sayfa.yol ? ' active' : ''}`}
              type="button"
              key={sayfa.yol}
              aria-current={yol === sayfa.yol ? 'page' : undefined}
              onClick={() => onNavigate(sayfa.yol)}
            >
              <span>{sayfa.isaret}</span>{sayfa.baslik}<SidebarSayaci sayi={sidebarSayaci(sayfa.sayfa)} />
            </button>
          ))}
          {mudurRolumu && mudurSayfalari.map((sayfa) => (
            <button
              className={`nav-item${yol === sayfa.yol ? ' active' : ''}`}
              type="button"
              key={sayfa.yol}
              aria-current={yol === sayfa.yol ? 'page' : undefined}
              onClick={() => onNavigate(sayfa.yol)}
            >
              <span>{sayfa.isaret}</span>{sayfa.baslik}<SidebarSayaci sayi={sidebarSayaci(sayfa.sayfa)} />
            </button>
          ))}
          {rol.kod === 'KASA' && kasaSayfalari.map((sayfa) => (
            <button
              className={`nav-item${yol === sayfa.yol ? ' active' : ''}`}
              type="button"
              key={sayfa.yol}
              aria-current={yol === sayfa.yol ? 'page' : undefined}
              onClick={() => onNavigate(sayfa.yol)}
            >
              <span>{sayfa.isaret}</span>{sayfa.baslik}<SidebarSayaci sayi={sidebarSayaci(sayfa.sayfa)} />
            </button>
          ))}
          {rol.kod === 'GARSON' && garsonSayfalari.map((sayfa) => (
            <button
              className={`nav-item${yol === sayfa.yol ? ' active' : ''}`}
              type="button"
              key={sayfa.yol}
              aria-current={yol === sayfa.yol ? 'page' : undefined}
              onClick={() => onNavigate(sayfa.yol)}
            >
              <span>{sayfa.isaret}</span>{sayfa.baslik}<SidebarSayaci sayi={sidebarSayaci(sayfa.sayfa)} />
            </button>
          ))}
          {!yonetimRolumu
            && istekleriGorebilir
            && ['GARSON', 'KASA'].includes(rol.kod) && (
            <button
              className={`nav-item${personelMasaIstekleriSayfasi ? ' active' : ''}`}
              type="button"
              aria-current={personelMasaIstekleriSayfasi ? 'page' : undefined}
              onClick={() => onNavigate(personelMasaIstekleriYolu)}
            >
              <span>⌂</span>Onay bekleyen masa istekleri<SidebarSayaci sayi={istekler.length} />
            </button>
          )}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-help"><span>?</span><div><strong>Yardım mı lazım?</strong><small>Yöneticinizle iletişime geçin</small></div></div>
          <button className="profile-button" onClick={onLogout}>
            <span className="avatar">{kullanici.ad_soyad.slice(0, 1).toLocaleUpperCase('tr-TR')}</span>
            <span className="profile-text"><strong>{kullanici.ad_soyad}</strong><small>{kullanici.kullanici_adi}</small></span>
            <span className="profile-exit" aria-hidden="true">↗</span>
          </button>
        </div>
      </aside>

      <section className="workspace">
        <header className="workspace-topbar">
          <div className="breadcrumb">MartıVista <span>/</span> {bilgi.baslik}</div>
          <div className="topbar-actions">
            <BildirimMerkezi key={rol.kod} token={token} aktifRol={rol.kod} />
            <span className="connection-indicator"><i /> Güvenli oturum</span>
            {onChangeRole && (
              <button className="outline-button" onClick={onChangeRole}>Rol değiştir</button>
            )}
            <button className="logout-button" onClick={onLogout}>Çıkış</button>
          </div>
        </header>

        <div className="workspace-content" id="genel-bakis">
          <div className="page-heading">
            <div>
              <p className="eyebrow">PERSONEL ÇALIŞMA ALANI</p>
              <h1>{sayfaBasligi}</h1>
              <p>Merhaba {kullanici.ad_soyad}, çalışma alanınıza hoş geldiniz.</p>
            </div>
            <div className="date-chip"><span>◷</span>Aktif çalışma alanı</div>
          </div>

          {hata && <div className="inline-alert" role="alert">{hata}</div>}

          {yonetimRolumu ? (
            <>
              {yonetimAnaSayfasi && <section className="welcome-banner">
                <div>
                  <span className="banner-label">MARTIVISTA · {rol.kod === 'YONETICI' ? 'SİSTEM YÖNETİMİ' : 'İŞLETME YÖNETİMİ'}</span>
                  <h2>{rol.kod === 'YONETICI' ? 'İşletmenizin kontrolü sizde.' : 'Günün akışına genel bakış.'}</h2>
                  <p>{rol.kod === 'YONETICI' ? 'Hesabınız sistem yönetimi yetkilerine sahip.' : 'Yönetim verilerini görüntüleme yetkiniz bulunuyor.'}</p>
                </div>
                <div className="banner-mark" aria-hidden="true"><span>MV</span><i>✳</i></div>
              </section>}

              {yoneticiRolumu && yonetimAnaSayfasi && <section className="summary-section" id="yonetim-ozeti">
                <div className="section-title-row">
                  <div><p className="eyebrow">SİSTEM DURUMU</p><h2>Yönetim özeti</h2></div>
                  <span className="read-only-badge">Tam yetki</span>
                </div>
                {ozetHatasi && <div className="inline-alert" role="alert">{ozetHatasi}</div>}
                <div className="summary-grid">
                  <OzetKarti isaret="◉" baslik="Kullanıcılar" deger={ozet?.kullanici} aciklama="Sistemde kayıtlı hesap" />
                  <OzetKarti isaret="▤" baslik="Kategoriler" deger={ozet?.kategori} aciklama="Menü kategorisi" />
                  <OzetKarti isaret="◇" baslik="Ürünler" deger={ozet?.urun} aciklama="Kayıtlı ürün" />
                  <OzetKarti isaret="⌂" baslik="Masalar" deger={ozet?.masa} aciklama="Tanımlı masa" />
                </div>
                <div className="summary-subsection">
                  <div className="section-title-row">
                    <div><p className="eyebrow">ERİŞİM YAPILANDIRMASI</p><h2>Sabit roller</h2></div>
                    <button className="outline-button" type="button" onClick={() => onNavigate('/yonetim/admin/roller')}>Rolleri aç</button>
                  </div>
                  <div className="summary-grid summary-grid-single">
                    <OzetKarti isaret="◈" baslik="Etkin roller" deger={aktifRoller.length} aciklama="Sistemde tanımlı sabit rol" />
                  </div>
                </div>
                <div className="summary-subsection">
                  <div className="section-title-row">
                    <div><p className="eyebrow">HESAP VE YETKİLER</p><h2>Kullanıcı yönetimi</h2></div>
                    <button className="outline-button" type="button" onClick={() => onNavigate('/yonetim/admin/kullanici-yonetimi')}>Kullanıcıları aç</button>
                  </div>
                  <div className="summary-grid summary-grid-three">
                    <OzetKarti isaret="◉" baslik="Kullanıcı hesabı" deger={yonetilebilenKullanicilar.length} aciklama="Yönetilebilir hesap" />
                    <OzetKarti isaret="✓" baslik="Bekleyen başvuru" deger={kayitBasvurulari.length} aciklama="Onay bekleyen hesap" />
                    <OzetKarti isaret="⌂" baslik="Masa isteği" deger={istekler.length} aciklama="Onay bekleyen istek" />
                  </div>
                </div>
              </section>}

              {yoneticiRolumu
                && yoneticiSayfasi
                && isYoneticiYapilandirmaSayfasi(yoneticiSayfasi.sayfa) && (
                <section className="requests-section" id="yonetici-yapilandirma">
                  <YoneticiYapilandirma token={token} page={yoneticiSayfasi.sayfa} />
                </section>
              )}

              {mudurRolumu
                && mudurSayfasi
                && mudurSayfasi.sayfa !== 'masa-istekleri' && (
                <MudurOperasyonPaneli token={token} page={mudurSayfasi.sayfa} />
              )}

              {hesapOnaylayabilir && yoneticiSayfasi?.sayfa === 'kullanici-yonetimi' && (
                <section className="requests-section" id="kullanici-yonetimi">
                  <div className="section-title-row">
                    <div>
                      <p className="eyebrow">HESAP VE YETKİLER</p>
                      <h2>Kullanıcı yönetimi</h2>
                    </div>
                    <span className="read-only-badge">Yönetici işlemleri</span>
                  </div>
                  {kullaniciYonetimHatasi && (
                    <div className="inline-alert" role="alert">{kullaniciYonetimHatasi}</div>
                  )}
                  {kullaniciYonetimMesaji && (
                    <div className="management-success" role="status">{kullaniciYonetimMesaji}</div>
                  )}
                  {kullaniciListesiYukleniyor ? (
                    <div className="empty-panel"><p>Kullanıcı hesapları yükleniyor…</p></div>
                  ) : yonetilebilenKullanicilar.length ? (
                    <div className="account-admin-list">
                      {yonetilebilenKullanicilar.map((hedef) => {
                        const kendiHesabi = hedef.id === kullanici.id
                        const islemde = islemGorenKullaniciId === hedef.id
                        return (
                          <article className="account-admin-card" key={hedef.id}>
                            <div className="account-admin-heading">
                              <div className="request-info">
                                <strong>{hedef.ad_soyad}</strong>
                                <span>@{hedef.kullanici_adi}</span>
                              </div>
                              <span className={hedef.aktif_mi ? 'account-status active' : 'account-status inactive'}>
                                {hedef.aktif_mi ? 'Etkin' : 'Pasif'}
                              </span>
                            </div>
                            <div className="requested-role-tags">
                              {hedef.roller.map((atananRol) => (
                                <span key={atananRol.kod}>
                                  {rolBilgileri[atananRol.kod]?.baslik ?? atananRol.ad}
                                </span>
                              ))}
                            </div>
                            <div className="account-admin-actions">
                              <button
                                className="outline-button"
                                type="button"
                                disabled={kendiHesabi || Boolean(islemGorenKullaniciId)}
                                title={kendiHesabi ? 'Kendi hesabınızın rollerini bu panelden değiştiremezsiniz.' : undefined}
                                onClick={() => kullaniciRolleriniDuzenle(hedef)}
                              >
                                Rolleri düzenle
                              </button>
                              <button
                                className="outline-button"
                                type="button"
                                disabled={Boolean(islemGorenKullaniciId)}
                                onClick={() => parolaFormunuAc(hedef.id)}
                              >
                                Şifre belirle
                              </button>
                              <button
                                className="reject-button"
                                type="button"
                                disabled={kendiHesabi || Boolean(islemGorenKullaniciId)}
                                title={kendiHesabi ? 'Kendi hesabınızı silemezsiniz.' : undefined}
                                onClick={() => void yonetilenKullaniciyiSil(hedef)}
                              >
                                Hesabı sil
                              </button>
                            </div>
                            {duzenlenenKullaniciId === hedef.id && (
                              <form
                                className="account-admin-form"
                                onSubmit={(event) => {
                                  event.preventDefault()
                                  void kullaniciRolleriniKaydet(hedef.id)
                                }}
                              >
                                <fieldset className="requested-roles">
                                  <legend>Atanacak roller</legend>
                                  {aktifRoller.length ? (
                                    <div className="requested-role-grid">
                                      {aktifRoller.map((atanabilirRol) => (
                                        <label className="requested-role" key={atanabilirRol.kod}>
                                          <input
                                            type="checkbox"
                                            checked={duzenlenenRoller.includes(atanabilirRol.kod)}
                                            disabled={Boolean(islemGorenKullaniciId)}
                                            onChange={(event) => {
                                              setDuzenlenenRoller((onceki) =>
                                                event.target.checked
                                                  ? [...onceki, atanabilirRol.kod]
                                                  : onceki.filter((kod) => kod !== atanabilirRol.kod),
                                              )
                                            }}
                                          />
                                          <span>{rolBilgileri[atanabilirRol.kod]?.baslik ?? atanabilirRol.ad}</span>
                                        </label>
                                      ))}
                                    </div>
                                  ) : (
                                    <p>Atanabilecek etkin rol bulunamadı.</p>
                                  )}
                                </fieldset>
                                <div className="account-admin-actions">
                                  <button className="approve-button" type="submit" disabled={Boolean(islemGorenKullaniciId) || !duzenlenenRoller.length}>
                                    {islemde ? 'Kaydediliyor…' : 'Rolleri kaydet'}
                                  </button>
                                  <button className="outline-button" type="button" disabled={Boolean(islemGorenKullaniciId)} onClick={() => setDuzenlenenKullaniciId(null)}>
                                    Vazgeç
                                  </button>
                                </div>
                              </form>
                            )}
                            {parolasiDegistirilenId === hedef.id && (
                              <form
                                className="account-admin-form password-admin-form"
                                onSubmit={(event) => {
                                  event.preventDefault()
                                  void kullaniciParolasiniKaydet(hedef.id)
                                }}
                              >
                                <label>
                                  Yeni şifre
                                  <input
                                    type="password"
                                    autoComplete="new-password"
                                    minLength={12}
                                    maxLength={128}
                                    required
                                    disabled={Boolean(islemGorenKullaniciId)}
                                    value={yeniParola}
                                    onChange={(event) => setYeniParola(event.target.value)}
                                  />
                                </label>
                                <label>
                                  Yeni şifre tekrarı
                                  <input
                                    type="password"
                                    autoComplete="new-password"
                                    minLength={12}
                                    maxLength={128}
                                    required
                                    disabled={Boolean(islemGorenKullaniciId)}
                                    value={yeniParolaTekrari}
                                    onChange={(event) => setYeniParolaTekrari(event.target.value)}
                                  />
                                </label>
                                <div className="account-admin-actions">
                                  <button className="approve-button" type="submit" disabled={Boolean(islemGorenKullaniciId)}>
                                    {islemde ? 'Kaydediliyor…' : 'Şifreyi kaydet'}
                                  </button>
                                  <button className="outline-button" type="button" disabled={Boolean(islemGorenKullaniciId)} onClick={() => parolaFormunuAc(hedef.id)}>
                                    Vazgeç
                                  </button>
                                </div>
                              </form>
                            )}
                          </article>
                        )
                      })}
                    </div>
                  ) : (
                    <div className="empty-panel">
                      <span>◉</span><strong>Yönetilecek kullanıcı yok</strong>
                      <p>Onaylanan hesaplar burada listelenir.</p>
                    </div>
                  )}
                </section>
              )}

              {hesapOnaylayabilir && yoneticiSayfasi?.sayfa === 'hesap-basvurulari' && (
                <section className="requests-section" id="hesap-basvurulari">
                  <div className="section-title-row">
                    <div>
                      <p className="eyebrow">PERSONEL ERİŞİMİ</p>
                      <h2>Onay bekleyen hesap başvuruları</h2>
                    </div>
                    <span className="live-badge"><i /> Canlı</span>
                  </div>
                  {basvuruHatasi && <div className="inline-alert" role="alert">{basvuruHatasi}</div>}
                  {kayitBasvurulari.length ? (
                    <div className="request-list">
                      {kayitBasvurulari.map((basvuru) => (
                        <article className="request-row account-request-row" key={basvuru.id}>
                          <div className="table-icon">◎</div>
                          <div className="request-info">
                            <strong>{basvuru.ad_soyad}</strong>
                            <span>@{basvuru.kullanici_adi}</span>
                          </div>
                          <div className="requested-role-tags">
                            {basvuru.roller.map((atananRol) => (
                              <span key={atananRol.kod}>
                                {rolBilgileri[atananRol.kod]?.baslik ?? atananRol.ad}
                              </span>
                            ))}
                          </div>
                          <span className="pending-badge">Onay bekliyor</span>
                          <div className="request-actions">
                            <button
                              className="approve-button"
                              disabled={kararVerilenKullanici === basvuru.id}
                              onClick={() => void kullaniciBasvurusunaKararVer(basvuru.id, 'ONAYLA')}
                            >
                              {kararVerilenKullanici === basvuru.id ? 'İşleniyor…' : 'Onayla'}
                            </button>
                            <button
                              className="reject-button"
                              disabled={kararVerilenKullanici === basvuru.id}
                              onClick={() => void kullaniciBasvurusunaKararVer(basvuru.id, 'REDDET')}
                            >
                              {kararVerilenKullanici === basvuru.id ? 'İşleniyor…' : 'Reddet'}
                            </button>
                          </div>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="empty-panel">
                      <span>✓</span><strong>Bekleyen hesap başvurusu yok</strong>
                      <p>Yeni başvurular bu alanda görüntülenir.</p>
                    </div>
                  )}
                  {hesapOnaylayabilir && (
                    <p className="approval-note">
                      Onayladığınızda kullanıcı talep ettiği rollerle giriş yapabilir. Yönetici rolü kayıt başvurusuyla talep edilemez.
                      Reddedilen başvurular pasif kalır ve bekleyenler listesinden kaldırılır.
                    </p>
                  )}
                </section>
              )}
            </>
          ) : (
            <section className="station-banner">
              <div className={`station-emblem station-${rol.kod.toLowerCase()}`}>{bilgi.isaret}</div>
              <div>
                <span className="banner-label">{bilgi.alan.toLocaleUpperCase('tr-TR')} · {bilgi.baslik.toLocaleUpperCase('tr-TR')}</span>
                <h2>{bilgi.aciklama}</h2>
                <p>Bu oturum yalnızca hesabınıza atanmış <strong>{bilgi.baslik}</strong> rolüyle çalışır.</p>
              </div>
              <span className="role-verified"><i /> Rol doğrulandı</span>
            </section>
          )}

          {istekleriGorebilir && (
            (yoneticiRolumu && yoneticiSayfasi?.sayfa === 'masa-istekleri')
            || (mudurRolumu && mudurSayfasi?.sayfa === 'masa-istekleri')
            || personelMasaIstekleriSayfasi
          ) && (
            <section className="requests-section" id="masa-istekleri">
              <div className="section-title-row">
                <div><p className="eyebrow">MASA OPERASYONU</p><h2>Onay bekleyen masa istekleri</h2></div>
                <span className="live-badge"><i /> Canlı</span>
              </div>
              {istekHatasi && <div className="inline-alert" role="alert">{istekHatasi}</div>}
              {istekler.length ? (
                <div className="request-list">
                  {istekler.map((istek) => (
                    <article className="request-row" key={istek.id}>
                      <div className="table-icon">⌂</div>
                      <div className="request-info">
                        <strong>Masa {istek.masa_numarasi} · {istek.masa_adi}</strong>
                        <span>{istek.bolge || 'Bölge belirtilmemiş'} · {new Date(istek.olusturma_tarihi).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })}</span>
                      </div>
                      <span className="pending-badge">Onay bekliyor</span>
                      <div className="request-actions">
                        <button
                          className="approve-button"
                          disabled={kararVerilenIstek === istek.id}
                          onClick={() => void masaIstekKarari(istek.id, 'ONAYLA')}
                        >Onayla</button>
                        <button
                          className="reject-button"
                          disabled={kararVerilenIstek === istek.id}
                          onClick={() => void masaIstekKarari(istek.id, 'REDDET')}
                        >Reddet</button>
                      </div>
                    </article>
                  ))}
                </div>
              ) : (
                <div className="empty-panel">
                  <span>✓</span><strong>Bekleyen masa isteği yok</strong>
                  <p>Yeni istekler geldiğinde bu alan otomatik güncellenir.</p>
                </div>
              )}
            </section>
          )}

          {rol.kod === 'KASA'
            && kasaSayfasi
            && !personelMasaIstekleriSayfasi && (
            <KasaOperasyonPaneli token={token} page={kasaSayfasi.sayfa} />
          )}

          {rol.kod === 'GARSON' && garsonSayfasi && (
            <GarsonPaneli token={token} page={garsonSayfasi.sayfa} onNavigate={(hedef) => onNavigate(hedef)} />
          )}

          {['BAR', 'MUTFAK'].includes(rol.kod) && (
            <IstasyonPaneli token={token} baslik={rol.kod === 'BAR' ? 'Bar siparişleri' : 'Mutfak siparişleri'} />
          )}

          {!yonetimRolumu
            && !['KASA', 'GARSON', 'BAR', 'MUTFAK'].includes(rol.kod)
            && !personelMasaIstekleriSayfasi && (
            <section className="station-coming-soon">
              <div className="coming-soon-icon">⌁</div>
              <div>
                <p className="eyebrow">OPERASYON EKRANI</p>
                <h2>{rol.kod === 'GARSON' ? 'Servis ve sipariş akışı' : rol.kod === 'BAR' ? 'Bar hazırlık kuyruğu' : rol.kod === 'MUTFAK' ? 'Mutfak hazırlık kuyruğu' : 'Kasa ve ödeme akışı'}</h2>
                <p>Bu istasyon için sipariş ve görev API’leri henüz uygulanmadı. Arayüz, ilgili backend aşaması tamamlandığında gerçek verilerle etkinleştirilecek.</p>
              </div>
              <span className="coming-soon-badge">Hazırlanıyor</span>
            </section>
          )}

          <footer className="workspace-footer">
            <span>MartıVista Operasyon</span>
            <span>Oturum açık: {kullanici.kullanici_adi} · {bilgi.baslik}</span>
          </footer>
        </div>
      </section>
    </main>
  )
}

function OzetKarti({
  isaret,
  baslik,
  deger,
  aciklama,
}: {
  isaret: string
  baslik: string
  deger: number | undefined
  aciklama: string
}) {
  return (
    <article className="summary-card">
      <span className="summary-icon">{isaret}</span>
      <div className="summary-label">{baslik}</div>
      <strong>{deger === undefined ? '—' : deger}</strong>
      <small>{deger === undefined ? 'Yükleniyor' : aciklama}</small>
    </article>
  )
}

export default App
