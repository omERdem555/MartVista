import { useCallback, useEffect, useState, type FormEvent } from 'react'
import {
  ApiError,
  api,
  type GirisCevabi,
  type Kullanici,
  type MasaAcmaIstegi,
  type Rol,
  type YonetimOzetleri,
} from './api'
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

function roluYoldanBul(yol: string): string | null {
  return Object.entries(rolBilgileri).find(([, bilgi]) => bilgi.yol === yol)?.[0] ?? null
}

function App() {
  const [yol, setYol] = useState(window.location.pathname)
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
    ) => {
      const etkinRoller = yeniKullanici.roller.filter(
        (rol) => rol.aktif_mi && rolBilgileri[rol.kod],
      )
      if (etkinRoller.length === 0) {
        throw new Error('Hesabınızda giriş yapabileceğiniz etkin bir rol yok.')
      }

      setKullanici(yeniKullanici)
      setRoller(etkinRoller)
      setToken(yeniToken)
      sessionStorage.setItem('personelErisimTokeni', yeniToken)

      const rol =
        etkinRoller.length === 1
          ? etkinRoller[0]
          : !rolSeciminiZorla
            ? etkinRoller.find((aday) => aday.kod === tercihEdilenRol)
            : undefined

      if (rol) {
        setAktifRol(rol)
        sessionStorage.setItem('personelAktifRol', rol.kod)
        gezin(rolBilgileri[rol.kod].yol, true)
      } else {
        setAktifRol(null)
        sessionStorage.removeItem('personelAktifRol')
        gezin('/rol-sec', true)
      }
    },
    [gezin],
  )

  useEffect(() => {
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
          kullaniciyiYukle(mevcutKullanici, tokenKaydi, tercih)
        })
        .catch((error: unknown) => {
          if (iptal) return
          sessionStorage.removeItem('personelErisimTokeni')
          sessionStorage.removeItem('personelAktifRol')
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
      const yetkiliYol = aktifRol && rolBilgileri[aktifRol.kod]?.yol
      if (yetkiliYol && mevcutYol !== yetkiliYol) {
        window.history.replaceState(null, '', yetkiliYol)
        setYol(yetkiliYol)
        return
      }
      setYol(mevcutYol)
    }
    window.addEventListener('popstate', konumDegisti)
    return () => window.removeEventListener('popstate', konumDegisti)
  }, [aktifRol])

  async function girisYap(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setGirisYukleniyor(true)
    setHata('')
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
      setToken('')
      setKullanici(null)
      setRoller([])
      setAktifRol(null)
      setHata(error instanceof Error ? error.message : 'Giriş yapılamadı.')
    } finally {
      setGirisYukleniyor(false)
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

  function cikisYap() {
    sessionStorage.removeItem('personelErisimTokeni')
    sessionStorage.removeItem('personelAktifRol')
    setToken('')
    setKullanici(null)
    setRoller([])
    setAktifRol(null)
    setHata('')
    gezin('/giris', true)
  }

  function rolSecimineDon() {
    setAktifRol(null)
    sessionStorage.removeItem('personelAktifRol')
    gezin('/rol-sec')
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

  const buRolIcinYol = rolBilgileri[aktifRol.kod]?.yol
  if (yol !== buRolIcinYol) {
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
      hata={hata}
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
  onSubmit,
}: LoginEkraniProps) {
  return (
    <main className="auth-layout">
      <section className="auth-aside">
        <a className="brand brand-light" href="/" aria-label="MartıVista">
          <span className="brand-symbol">M</span>
          <span>MartıVista</span>
        </a>
        <div className="aside-copy">
          <p className="eyebrow">KAFE OPERASYON PLATFORMU</p>
          <h1>Her istasyon,<br />aynı <em>ritimde.</em></h1>
          <p>Servis, bar, mutfak ve yönetim. Günün akışı tek bir yerde.</p>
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
              {yukleniyor ? 'Giriş doğrulanıyor…' : 'Giriş yap'}
              {!yukleniyor && <span aria-hidden="true">→</span>}
            </button>
          </form>

          <div className="account-note">
            <span className="lock-icon" aria-hidden="true">◈</span>
            <p>Yeni hesaplar yetkili yönetici tarafından oluşturulur. Erişim için yöneticinizle iletişime geçin.</p>
          </div>
          <p className="secure-note"><span /> Güvenli bağlantı · Yetkileriniz hesabınıza göre doğrulanır</p>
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
  hata: string
  onLogout: () => void
  onChangeRole?: () => void
}

function PersonelPaneli({
  kullanici,
  rol,
  token,
  hata,
  onLogout,
  onChangeRole,
}: PersonelPaneliProps) {
  const bilgi = rolBilgileri[rol.kod]
  const yonetimRolumu = rol.kod === 'YONETICI' || rol.kod === 'MUDUR'
  const istekleriGorebilir = onayYetkiliRoller.has(rol.kod)
  const [ozet, setOzet] = useState<YonetimOzetleri | null>(null)
  const [ozetHatasi, setOzetHatasi] = useState('')
  const [istekler, setIstekler] = useState<MasaAcmaIstegi[]>([])
  const [istekHatasi, setIstekHatasi] = useState('')
  const [kararVerilenIstek, setKararVerilenIstek] = useState('')

  const istekleriYukle = useCallback(async () => {
    if (!istekleriGorebilir) return
    const sonuc = await api<MasaAcmaIstegi[]>(
      '/yonetim/masa-acilma-istekleri',
      {},
      token,
    )
    setIstekler(sonuc)
  }, [istekleriGorebilir, token])

  useEffect(() => {
    if (!yonetimRolumu) return
    let iptal = false
    const zamanlayici = window.setTimeout(() => {
      void Promise.all([
        api<unknown[]>('/kullanicilar', {}, token),
        api<unknown[]>('/yonetim/kategoriler', {}, token),
        api<unknown[]>('/yonetim/urunler', {}, token),
        api<unknown[]>('/yonetim/masalar', {}, token),
      ])
        .then(([kullanicilar, kategoriler, urunler, masalar]) => {
          if (iptal) return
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
            setOzetHatasi(
              error instanceof Error ? error.message : 'Yönetim verileri alınamadı.',
            )
          }
        })
    }, 0)
    return () => {
      iptal = true
      window.clearTimeout(zamanlayici)
    }
  }, [token, yonetimRolumu])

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
    const aralik = window.setInterval(yukle, 8000)
    return () => {
      iptal = true
      window.clearTimeout(zamanlayici)
      window.clearInterval(aralik)
    }
  }, [istekleriGorebilir, istekleriYukle])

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
          <a className="nav-item active" href="#genel-bakis"><span>▦</span>Genel bakış</a>
          {istekleriGorebilir && (
            <a className="nav-item" href="#masa-istekleri"><span>⌂</span>Masa açılışları</a>
          )}
          {yonetimRolumu && (
            <a className="nav-item" href="#yonetim-ozeti"><span>◫</span>Yönetim verileri</a>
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
              <h1>{yonetimRolumu ? (rol.kod === 'YONETICI' ? 'Yönetici paneli' : 'Yönetim merkezi') : `${bilgi.baslik} istasyonu`}</h1>
              <p>Merhaba {kullanici.ad_soyad}, çalışma alanınıza hoş geldiniz.</p>
            </div>
            <div className="date-chip"><span>◷</span>Aktif çalışma alanı</div>
          </div>

          {hata && <div className="inline-alert" role="alert">{hata}</div>}

          {yonetimRolumu ? (
            <>
              <section className="welcome-banner">
                <div>
                  <span className="banner-label">MARTIVISTA · {rol.kod === 'YONETICI' ? 'SİSTEM YÖNETİMİ' : 'İŞLETME YÖNETİMİ'}</span>
                  <h2>{rol.kod === 'YONETICI' ? 'İşletmenizin kontrolü sizde.' : 'Günün akışına genel bakış.'}</h2>
                  <p>{rol.kod === 'YONETICI' ? 'Hesabınız sistem yönetimi yetkilerine sahip.' : 'Yönetim verilerini görüntüleme yetkiniz bulunuyor.'}</p>
                </div>
                <div className="banner-mark" aria-hidden="true"><span>MV</span><i>✳</i></div>
              </section>

              <section className="summary-section" id="yonetim-ozeti">
                <div className="section-title-row">
                  <div><p className="eyebrow">SİSTEM DURUMU</p><h2>Yönetim özeti</h2></div>
                  <span className="read-only-badge">{rol.kod === 'YONETICI' ? 'Tam yetki' : 'Salt okunur'}</span>
                </div>
                {ozetHatasi && <div className="inline-alert" role="alert">{ozetHatasi}</div>}
                <div className="summary-grid">
                  <OzetKarti isaret="◉" baslik="Kullanıcılar" deger={ozet?.kullanici} aciklama="Sistemde kayıtlı hesap" />
                  <OzetKarti isaret="▤" baslik="Kategoriler" deger={ozet?.kategori} aciklama="Menü kategorisi" />
                  <OzetKarti isaret="◇" baslik="Ürünler" deger={ozet?.urun} aciklama="Kayıtlı ürün" />
                  <OzetKarti isaret="⌂" baslik="Masalar" deger={ozet?.masa} aciklama="Tanımlı masa" />
                </div>
                <div className="permission-note">
                  <span>i</span>
                  <p>{rol.kod === 'YONETICI'
                    ? 'Kullanıcı ve rol atamalarını yönetebilir, sistem verilerini düzenleyebilirsiniz.'
                    : 'Yönetim verilerini görüntüleyebilirsiniz. Kullanıcı ve sistem değişiklikleri yönetici yetkisi gerektirir.'}</p>
                </div>
              </section>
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

          {!yonetimRolumu && (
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
