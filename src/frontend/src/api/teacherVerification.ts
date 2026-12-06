import { apiRequest } from './request'

export async function verifyTeacherEmail(token: string): Promise<void> {
  await apiRequest('/api/auth/teacher/verify-email', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ token }),
  }, {
    fallback: 'Could not verify your email, please try again',
    statuses: { 422: 'Verification link is invalid or expired. Request a new link.' },
  })
}

export async function resendTeacherVerification(email: string): Promise<void> {
  await apiRequest('/api/auth/teacher/resend-verification', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: email.trim() }),
  }, {
    fallback: 'Could not request a verification email, please try again',
    statuses: { 422: 'Enter a valid email address' },
  })
}
