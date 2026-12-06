export interface Rol {
  kod: string
  ad: string
  aktif_mi: boolean
}

export interface Kullanici {
  id: string
  kullanici_adi: string
  ad_soyad: string
  aktif_mi: boolean
  onay_bekliyor: boolean
  roller: Rol[]
}

export interface GirisCevabi {
  erisim_tokeni: string
  token_turu: 'bearer'
  gecerlilik_suresi_saniye: number
}

export interface KayitBasvuruCevabi {
  mesaj: string
}

export interface MasaAcmaIstegi {
  id: string
  masa_id: string
  masa_numarasi: number
  masa_adi: string
  bolge: string | null
  durum: 'BEKLIYOR' | 'ONAYLANDI' | 'REDDEDILDI'
  olusturma_tarihi: string
}

export interface YonetimOzetleri {
  kullanici: number
  kategori: number
  urun: number
  masa: number
}

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.status = status
    this.name = 'ApiError'
  }
}

const PERSONEL_BOS_OTOZURUM_SURESI_MS = 30 * 60 * 1000
let sonPersonelEtkilesimi = Date.now()

if (typeof document !== 'undefined') {
  const etkilesimiKaydet = () => {
    sonPersonelEtkilesimi = Date.now()
  }
  for (const olay of ['pointerdown', 'keydown', 'input', 'touchstart', 'wheel']) {
    document.addEventListener(olay, etkilesimiKaydet, { passive: true })
  }
}

export async function api<T>(
  path: string,
  options: RequestInit = {},
  accessToken?: string,
): Promise<T> {
  const headers = new Headers(options.headers)
  if (
    options.body
    && !(options.body instanceof FormData)
    && !headers.has('Content-Type')
  ) {
    headers.set('Content-Type', 'application/json')
  }
  if (accessToken) {
    const currentToken = sessionStorage.getItem('personelErisimTokeni')
    headers.set('Authorization', `Bearer ${currentToken || accessToken}`)
    const activeRole = sessionStorage.getItem('personelAktifRol')
    if (activeRole) headers.set('X-Aktif-Rol', activeRole)
    headers.set(
      'X-Session-Activity',
      Date.now() - sonPersonelEtkilesimi < PERSONEL_BOS_OTOZURUM_SURESI_MS
        ? 'true'
        : 'false',
    )
  }

  const response = await fetch(`/api${path}`, { ...options, headers })
  const refreshedToken = response.headers.get('X-Session-Token')
  if (refreshedToken) {
    sessionStorage.setItem('personelErisimTokeni', refreshedToken)
  }
  if (!response.ok) {
    if (accessToken && response.status === 401) {
      sessionStorage.removeItem('personelErisimTokeni')
      sessionStorage.removeItem('personelAktifRol')
      window.dispatchEvent(new Event('martivista:session-expired'))
    }
    let message = `İstek başarısız oldu (${response.status}).`
    try {
      const body = (await response.json()) as { detail?: string }
      if (body.detail) message = body.detail
    } catch {
      message = `Sunucudan geçerli bir yanıt alınamadı (${response.status}).`
    }
    throw new ApiError(message, response.status)
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}
