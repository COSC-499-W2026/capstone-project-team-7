import { useState, type FormEvent } from 'react'
import { login, startGuestSession, type LoginResult } from '../api/login'

interface Props {
  onLogin: (result: LoginResult) => void
  onCreateAccount: () => void
  notice?: string
}

export default function LoginPage({ onLogin, onCreateAccount, notice }: Props) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [signingIn, setSigningIn] = useState<'account' | 'guest' | null>(null)

  async function signIn(mode: 'account' | 'guest') {
    if (signingIn) return
    setError('')
    setSigningIn(mode)
    try {
      onLogin(await (mode === 'guest' ? startGuestSession() : login(email, password)))
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setSigningIn(null)
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    void signIn('account')
  }

  return (
    <main>
      <h1>Lost In Translation!</h1>
      {notice && <p role="status">{notice}</p>}
      <form onSubmit={handleSubmit}>
        <p>
          <label htmlFor="email">Email</label>
          <br />
          <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </p>
        <p>
          <label htmlFor="password">Password</label>
          <br />
          <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </p>
        <button type="submit" disabled={signingIn !== null}>
          {signingIn === 'account' ? 'Logging in...' : 'Log in'}
        </button>
      </form>
      <p><button type="button" onClick={onCreateAccount} disabled={signingIn !== null}>Create account</button></p>
      <p><a href="/verify-teacher-email">Resend teacher verification email</a></p>
      <p><button type="button" onClick={() => signIn('guest')} disabled={signingIn !== null}>
        {signingIn === 'guest' ? 'Starting guest session...' : 'Play as Guest'}
      </button></p>
      {error && <p role="alert">{error}</p>}
    </main>
  )
}
