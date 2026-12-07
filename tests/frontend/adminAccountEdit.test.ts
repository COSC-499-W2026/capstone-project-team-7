import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { afterEach, expect, test, vi } from 'vitest'
import { getEditableAccounts, updateAccount, type EditableAccount } from '../../src/frontend/src/api/admin'
import { SessionEndedError } from '../../src/frontend/src/api/sessionEnded'
import AdminAccountEdit from '../../src/frontend/src/components/AdminAccountEdit'

const ACCOUNTS: EditableAccount[] = [
  { id: 's1', role: 'student', first_name: 'Alex', last_name: 'Lee', username: 'alexlee' },
  { id: 't1', role: 'teacher', first_name: 'Iris', last_name: 'Chen', username: 'irischen' },
]

afterEach(() => vi.unstubAllGlobals())

test('the editor shows loading without offering an account to edit yet', () => {
  const html = renderToStaticMarkup(createElement(AdminAccountEdit, {
    disabled: false, onSaved: vi.fn(), onSessionEnded: vi.fn(),
  }))
  expect(html).toContain('Edit student or teacher accounts')
  expect(html).toContain('role="status">Loading accounts...')
  expect(html).not.toContain('Save account')
})

test('loads student and teacher accounts from the admin accounts endpoint', async () => {
  const fetchMock = vi.fn().mockResolvedValue(Response.json(ACCOUNTS))
  vi.stubGlobal('fetch', fetchMock)
  await expect(getEditableAccounts()).resolves.toEqual(ACCOUNTS)
  expect(fetchMock).toHaveBeenCalledExactlyOnceWith('/api/admin/accounts', undefined)
})

test.each(ACCOUNTS)('edits the selected $role and sends only changed fields', async (account) => {
  const updated = { ...account, username: 'corrected' }
  const fetchMock = vi.fn().mockResolvedValue(Response.json(updated))
  vi.stubGlobal('fetch', fetchMock)
  await expect(updateAccount(account.id, { username: updated.username })).resolves.toEqual(updated)
  expect(fetchMock).toHaveBeenCalledExactlyOnceWith(`/api/admin/accounts/${account.id}`, {
    method: 'PATCH', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'corrected' }),
  })
})

test.each([
  [403, 'Admin access required'],
  [404, 'Account not found'],
  [409, 'Username already in use'],
  [422, 'Enter a first name, last name, and username of up to 50 characters'],
  [503, 'Could not update the account, please try again'],
] as const)('explains why an edit failed with %s', async (status, message) => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ detail: message }, { status })))
  await expect(updateAccount('s1', { username: 'corrected' })).rejects.toThrow(message)
})

test('explains why the account list could not load', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 503 })))
  await expect(getEditableAccounts()).rejects.toThrow('Could not load accounts, please try again')
})

test('treats a 401 during loading or saving as an ended session', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 401 })))
  await expect(getEditableAccounts()).rejects.toThrow(SessionEndedError)
  await expect(updateAccount('t1', { first_name: 'Corrected' })).rejects.toThrow(SessionEndedError)
})
