import { apiRequest } from './request'

export interface LoginResult {
  role: string
  redirect_to: string
}

export async function startGuestSession(): Promise<LoginResult> {
  const res = await apiRequest('/api/auth/guest', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
  }, { fallback: 'Could not start a guest session, please try again' })
  return res.json() as Promise<LoginResult>
}

export async function login(email: string, password: string): Promise<LoginResult> {
  const res = await fetch('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })

  if (res.status === 401) throw new Error('Wrong email or password')
  // 403 is an archived account and 429 is too many attempts; the backend explains both.
  if (res.status === 403 || res.status === 429) {
    const body = await res.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : 'Something went wrong, please try again')
  }
  if (!res.ok) throw new Error('Something went wrong, please try again')

  return res.json() as Promise<LoginResult>
}
