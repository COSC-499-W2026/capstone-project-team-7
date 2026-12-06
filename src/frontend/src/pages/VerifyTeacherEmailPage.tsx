import { useRef, useState, type FormEvent } from 'react'
import { resendTeacherVerification, verifyTeacherEmail } from '../api/teacherVerification'

export default function VerifyTeacherEmailPage({ token }: { token: string | null }) {
  const [email, setEmail] = useState('')
  const [verified, setVerified] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const inFlight = useRef(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (inFlight.current || verified) return
    inFlight.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      if (token) {
        await verifyTeacherEmail(token)
        window.history.replaceState(null, '', window.location.pathname)
        setVerified(true)
      } else {
        await resendTeacherVerification(email)
        setNotice("If verification is pending, we'll send a link. Wait a minute before trying again.")
      }
    } catch (err) {
      setError((err as Error).message)
    } finally {
      inFlight.current = false
      setBusy(false)
    }
  }

  return (
    <main>
      <h1>Verify your teacher email</h1>
      {verified ? <p role="status">Email verified. You can now log in.</p> :
        <form onSubmit={submit}>
          {!token && <p><label>Teacher email{' '}
            <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required disabled={busy} />
          </label></p>}
          <button type="submit" disabled={busy}>{token ? 'Verify email' : 'Send verification link'}</button>
        </form>}
      {notice && <p role="status">{notice}</p>}
      {error && <p role="alert">{error}</p>}
      {token && error && <p><a href="/verify-teacher-email">Request a new link</a></p>}
      <p><a href="/">Back to login</a></p>
    </main>
  )
}
