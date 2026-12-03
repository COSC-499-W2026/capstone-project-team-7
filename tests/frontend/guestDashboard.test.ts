import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { expect, test, vi } from 'vitest'
import GuestDashboard from '../../src/frontend/src/pages/GuestDashboard'
import LoginPage from '../../src/frontend/src/pages/LoginPage'

test('offers guest play outside the login form', () => {
  const html = renderToStaticMarkup(createElement(LoginPage, { onLogin: vi.fn(), onCreateAccount: vi.fn() }))
  expect(html.split('</form>')[0]).not.toContain('Play as Guest')
  expect(html.split('</form>')[1]).toContain('Play as Guest')
})

test('guests can choose a hunt and end their session', () => {
  const html = renderToStaticMarkup(createElement(GuestDashboard, { onOpenGame: vi.fn(), onSessionEnded: vi.fn() }))
  for (const label of ['Language', 'Difficulty', 'Begin hunt', 'End guest session']) {
    expect(html).toContain(label)
  }
  for (const label of ['Join class', 'My badges', 'Leaderboard']) {
    expect(html).not.toContain(label)
  }
})
