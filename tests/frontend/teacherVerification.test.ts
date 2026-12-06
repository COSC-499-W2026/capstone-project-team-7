import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, expect, test, vi } from 'vitest'
import { resendTeacherVerification, verifyTeacherEmail } from '../../src/frontend/src/api/teacherVerification'
import VerifyTeacherEmailPage from '../../src/frontend/src/pages/VerifyTeacherEmailPage'

afterEach(() => vi.unstubAllGlobals())

test('posts the verification token or requests another email', async () => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true })
  vi.stubGlobal('fetch', fetchMock)
  await verifyTeacherEmail('verification-token')
  await resendTeacherVerification(' teacher@example.com ')
  const headers = { 'Content-Type': 'application/json' }
  expect(fetchMock).toHaveBeenNthCalledWith(1, '/api/auth/teacher/verify-email', {
    method: 'POST', headers, body: JSON.stringify({ token: 'verification-token' }),
  })
  expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/auth/teacher/resend-verification', {
    method: 'POST', headers, body: JSON.stringify({ email: 'teacher@example.com' }),
  })
})

test('explains how to recover from an invalid or expired link', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 422 }))
  await expect(verifyTeacherEmail('expired')).rejects.toThrow('Request a new link')
})

test('the email link prompts for confirmation and the resend page asks for an address', () => {
  const verification = renderToStaticMarkup(createElement(VerifyTeacherEmailPage, { token: 'verification-token' }))
  const resend = renderToStaticMarkup(createElement(VerifyTeacherEmailPage, { token: null }))
  expect(verification).toContain('Verify email')
  expect(verification).not.toContain('verification-token')
  expect(resend).toContain('type="email"')
  expect(resend).toContain('Send verification link')
})
