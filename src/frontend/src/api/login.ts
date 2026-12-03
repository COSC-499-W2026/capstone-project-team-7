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
  if (!res.ok) throw new Error('Something went wrong, please try again')

  return res.json() as Promise<LoginResult>
}
