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
    headers.set('Authorization', `Bearer ${accessToken}`)
    const activeRole = sessionStorage.getItem('personelAktifRol')
    if (activeRole) headers.set('X-Aktif-Rol', activeRole)
  }

  const response = await fetch(`/api${path}`, { ...options, headers })
  if (!response.ok) {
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
