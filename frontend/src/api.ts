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

export interface RealtimeEvent {
  type: 'event'
  event: string
  payload: Record<string, unknown>
}

function realtimeUrl(path: string): string {
  if (import.meta.env.PROD) {
    return `wss://martvista.onrender.com/api/ws/${path}`
  }

  const scheme = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${scheme}//${window.location.host}/api/ws/${path}`
}

export function connectPersonelGercekZamanli(
  accessToken: string,
  onEvent: (event: RealtimeEvent) => void,
): () => void {
  return reconnectingSocket(
    'personel',
    () => {
      const currentToken = sessionStorage.getItem('personelErisimTokeni') || accessToken
      const activeRole = sessionStorage.getItem('personelAktifRol')
      const payload: Record<string, string> = { erisim_tokeni: currentToken }
      if (activeRole) payload.aktif_rol = activeRole
      return payload
    },
    onEvent,
    (event) => {
      if (event.event === 'staff.access_revoked' && event.payload.user_id === currentUserId()) {
        sessionStorage.removeItem('personelErisimTokeni')
        sessionStorage.removeItem('personelAktifRol')
        window.dispatchEvent(new Event('martivista:session-expired'))
      }
    },
  )
}

export function connectMusteriGercekZamanli(
  customerSessionKey: string,
  onEvent: (event: RealtimeEvent) => void,
): () => void {
  return reconnectingSocket('musteri', { musteri_oturumu_anahtari: customerSessionKey }, onEvent)
}

export function connectPersonelOlaylari(
  accessToken: string,
  onEvent: (event: RealtimeEvent) => void,
): () => void {
  return reconnectingSocket('personel', { erisim_tokeni: accessToken }, onEvent)
}

export function connectMusteriOturumuBekleyen(qrToken: string, onEvent: (event: RealtimeEvent) => void): () => void {
  return reconnectingSocket('musteri-bekleyen', { qr_token: qrToken }, onEvent)
}

function reconnectingSocket(
  path: string,
  credentials: Record<string, string> | (() => Record<string, string>),
  onEvent: (event: RealtimeEvent) => void,
  onInternalEvent?: (event: RealtimeEvent) => void,
): () => void {
  let closed = false
  let socket: WebSocket | null = null
  let reconnectTimer = 0
  let heartbeatTimer = 0
  let retryDelay = 1000

  const connect = () => {
    if (closed) return
    const currentSocket = new WebSocket(realtimeUrl(path))
    socket = currentSocket
    currentSocket.onopen = () => {
      if (closed) {
        currentSocket.close(1000, 'component-unmounted')
        return
      }
      retryDelay = 1000
      const authPayload = typeof credentials === 'function' ? credentials() : credentials
      currentSocket.send(JSON.stringify(authPayload))
      heartbeatTimer = window.setInterval(() => {
        if (!closed && currentSocket.readyState === WebSocket.OPEN) {
          currentSocket.send(JSON.stringify({ type: 'ping' }))
        }
      }, 20000)
    }
    currentSocket.onmessage = (message) => {
      try {
        const data = JSON.parse(String(message.data)) as RealtimeEvent
        if (data.type === 'event' && typeof data.event === 'string') {
          onInternalEvent?.(data)
          onEvent(data)
        }
      } catch {
        // A malformed or non-event frame does not break the connection.
      }
    }
    currentSocket.onclose = () => {
      window.clearInterval(heartbeatTimer)
      if (closed) return
      reconnectTimer = window.setTimeout(connect, retryDelay)
      retryDelay = Math.min(retryDelay * 2, 30000)
    }
    // The browser will emit close after a failed handshake. Calling close()
    // from error while CONNECTING causes a noisy console warning.
    currentSocket.onerror = () => undefined
  }

  connect()
  return () => {
    closed = true
    window.clearTimeout(reconnectTimer)
    window.clearInterval(heartbeatTimer)
    if (socket?.readyState === WebSocket.CONNECTING) {
      const connectingSocket = socket
      connectingSocket.addEventListener('open', () => {
        connectingSocket.close(1000, 'component-unmounted')
      }, { once: true })
    } else if (socket?.readyState === WebSocket.OPEN) {
      socket.close(1000, 'component-unmounted')
    }
  }
}

function currentUserId(): string | null {
  return sessionStorage.getItem('personelKullaniciId')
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
