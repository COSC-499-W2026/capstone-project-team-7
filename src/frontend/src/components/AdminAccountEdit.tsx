import { useEffect, useRef, useState, type FormEvent } from 'react'
import { getEditableAccounts, updateAccount, type AccountNames, type EditableAccount } from '../api/admin'
import { SessionEndedError } from '../api/sessionEnded'

const FIELDS = [
  ['first_name', 'First name'],
  ['last_name', 'Last name'],
  ['username', 'Username'],
] as const

interface Props {
  disabled: boolean
  onSaved: () => void
  onSessionEnded: () => void
}

export default function AdminAccountEdit({ disabled, onSaved, onSessionEnded }: Props) {
  const [accounts, setAccounts] = useState<EditableAccount[] | null>(null)
  const [draft, setDraft] = useState<EditableAccount | null>(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [saving, setSaving] = useState(false)
  const active = useRef(false)
  const inFlight = useRef(false)
  const selected = accounts?.find((account) => account.id === draft?.id)

  useEffect(() => {
    let current = true
    active.current = true
    getEditableAccounts().then((items) => {
      if (current) setAccounts(items)
    }).catch((err: Error) => {
      if (!current) return
      if (err instanceof SessionEndedError) onSessionEnded()
      else setError(err.message)
    })
    return () => {
      current = false
      active.current = false
    }
  }, [onSessionEnded])

  function selectAccount(id: string) {
    setDraft(accounts?.find((account) => account.id === id) ?? null)
    setError('')
    setNotice('')
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!draft || !selected || disabled || inFlight.current) return
    setError('')
    setNotice('')
    const changes: Partial<AccountNames> = {}
    for (const [field, label] of FIELDS) {
      const value = draft[field].trim()
      if (!value) {
        setError(`Enter a ${label.toLowerCase()}`)
        return
      }
      if (value !== selected[field]) changes[field] = value
    }
    if (Object.keys(changes).length === 0) {
      setError('Change at least one field')
      return
    }

    inFlight.current = true
    setSaving(true)
    try {
      const updated = await updateAccount(selected.id, changes)
      if (!active.current) return
      setAccounts((items) => items?.map((account) => account.id === updated.id ? updated : account) ?? null)
      setDraft(updated)
      setNotice('Account updated')
      onSaved()
    } catch (err) {
      if (!active.current) return
      if (err instanceof SessionEndedError) onSessionEnded()
      else setError((err as Error).message)
    } finally {
      inFlight.current = false
      if (active.current) setSaving(false)
    }
  }

  return (
    <section aria-label="Edit student or teacher accounts">
      <h2>Edit student or teacher accounts</h2>
      {error && <p role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      {accounts === null && !error && <p role="status">Loading accounts...</p>}
      {accounts?.length === 0 && <p>No student or teacher accounts yet.</p>}
      {!!accounts?.length && <form onSubmit={save}>
        <fieldset disabled={disabled || saving}>
          <label>Account{' '}
            <select value={draft?.id ?? ''} onChange={(event) => selectAccount(event.target.value)}>
              <option value="">Choose an account</option>
              {accounts.map((account) => <option key={account.id} value={account.id}>
                {account.first_name} {account.last_name} (@{account.username}) · {account.role}
              </option>)}
            </select>
          </label>
          {draft && <>
            {FIELDS.map(([field, label]) => <p key={field}>
              <label>{label}{' '}
                <input required value={draft[field]} maxLength={field === 'username' ? 50 : undefined}
                  onChange={(event) => setDraft({ ...draft, [field]: event.target.value })} />
              </label>
            </p>)}
            <button type="submit">{saving ? 'Saving...' : 'Save account'}</button>
          </>}
        </fieldset>
      </form>}
    </section>
  )
}
