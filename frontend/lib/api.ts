export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8000'

export type TokenPair = { access_token: string; refresh_token: string }

export function getTokens(): TokenPair | null {
  if (typeof window === 'undefined') return null
  const raw = localStorage.getItem('tokens')
  try {
    return raw ? (JSON.parse(raw) as TokenPair) : null
  } catch {
    clearTokens()
    return null
  }
}

export function setTokens(t: TokenPair) {
  localStorage.setItem('tokens', JSON.stringify(t))
}

export function clearTokens() {
  localStorage.removeItem('tokens')
}

async function extractError(res: Response) {
  const text = await res.text()
  try {
    const data = JSON.parse(text)
    if (typeof data.detail === 'string') return data.detail
    if (Array.isArray(data.detail)) return data.detail.map((x: any) => x.msg || JSON.stringify(x)).join('; ')
    return JSON.stringify(data)
  } catch {
    return text || `HTTP ${res.status}`
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const tokens = getTokens()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(init?.headers as any),
  }
  if (tokens?.access_token) headers.Authorization = `Bearer ${tokens.access_token}`

  const res = await fetch(`${API_BASE}${path}`, { ...init, headers })
  if (!res.ok) {
    if (res.status === 401) clearTokens()
    throw new Error(await extractError(res))
  }
  if (res.status === 204) return undefined as T
  const contentType = res.headers.get('content-type') || ''
  if (!contentType.includes('application/json')) return undefined as T
  return (await res.json()) as T
}
