import { useEffect, useRef, useState, type FormEvent } from 'react'
import {
  approveTeacher, createAdmin, createClassForTeacher, deleteAdmin, getAllClasses, getApprovedTeachers, getOtherAdmins, reassignClass,
  removeApprovedTeacher, setArchived,
  type AdminAccount, type AdminClass, type ArchiveKind, type NewAdmin,
} from '../api/admin'
import { logout } from '../api/logout'
import { SessionEndedError } from '../api/sessionEnded'
import AdminAccountEdit from '../components/AdminAccountEdit'
import AdminClassList from '../components/AdminClassList'
import GuestRuns from '../components/GuestRuns'
import { LANGUAGES } from '../utils/languages'
import ClassReportPage from './ClassReportPage'

const NEW_ADMIN_FIELDS = [
  ['first_name', 'First name', 'text'], ['last_name', 'Last name', 'text'], ['username', 'Username', 'text'],
  ['email', 'Email', 'email'], ['password', 'Password', 'password'],
]

export default function AdminDashboard({ onLogout }: { onLogout: () => void }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [approvedTeachers, setApprovedTeachers] = useState<{ email: string }[] | null>(null)
  const [approvalsError, setApprovalsError] = useState('')
  const [approvalsRevision, setApprovalsRevision] = useState(0)
  const [admins, setAdmins] = useState<AdminAccount[]>([])
  const [adminListStatus, setAdminListStatus] = useState('Loading admin accounts…')
  const [classes, setClasses] = useState<AdminClass[] | null>(null)
  const [classesError, setClassesError] = useState('')
  const [selectedClassId, setSelectedClassId] = useState('')
  const [reportFor, setReportFor] = useState<AdminClass | null>(null)
  const inFlight = useRef(false)
  const active = useRef(true)
  const latestClassLoad = useRef(0)

  useEffect(() => {
    active.current = true
    return () => { active.current = false }
  }, [])

  useEffect(() => {
    let current = true
    getOtherAdmins().then((accounts) => {
      if (!current) return
      setAdmins(accounts)
      setAdminListStatus(accounts.length ? '' : 'There are no other admin accounts.')
    }).catch((err) => {
      if (!current) return
      if (err instanceof SessionEndedError) onLogout()
      else setAdminListStatus((err as Error).message)
    })
    return () => { current = false }
  }, [onLogout])

  useEffect(() => {
    let current = true
    getApprovedTeachers().then((teachers) => {
      if (current) setApprovedTeachers(teachers)
    }).catch((err) => {
      if (!current) return
      if (err instanceof SessionEndedError) onLogout()
      else setApprovalsError((err as Error).message)
    })
    return () => { current = false }
  }, [approvalsRevision, onLogout])

  function refreshApprovals() {
    if (!active.current) return
    setApprovedTeachers(null)
    setApprovalsError('')
    setApprovalsRevision((revision) => revision + 1)
  }

  async function loadClasses() {
    const requestId = ++latestClassLoad.current
    try {
      const items = await getAllClasses()
      if (active.current && requestId === latestClassLoad.current) {
        setClasses(items)
        setClassesError('')
      }
    } catch (err) {
      if (!active.current || requestId !== latestClassLoad.current) return
      if (err instanceof SessionEndedError) onLogout()
      else setClassesError((err as Error).message)
    }
  }

  useEffect(() => { void loadClasses() }, [])

  async function run(action: () => Promise<void>, success: string, form?: HTMLFormElement) {
    if (inFlight.current) return
    inFlight.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await action()
      if (!active.current) return
      form?.reset()
      if (success) setNotice(success)
      else onLogout()
    } catch (err) {
      if (!active.current) return
      if (err instanceof SessionEndedError) onLogout()
      else setError(err instanceof TypeError ? 'Could not connect, please try again' : (err as Error).message)
    } finally {
      inFlight.current = false
      if (active.current) setBusy(false)
    }
  }

  function submit(event: FormEvent<HTMLFormElement>, reassign = false) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    const email = String(data.get('email'))
    // Reassigning changes a class's teacher, so the class list is reloaded.
    void run(() => reassign ? reassignClass(String(data.get('classId')), email).then(() => void loadClasses()) : approveTeacher(email),
      reassign ? 'Class reassigned. Enrollments and progress are preserved.' : 'Teacher email approved for signup.', form)
  }

  function submitNewClass(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    void run(async () => {
      await createClassForTeacher(String(data.get('name')), String(data.get('languageCode')), String(data.get('email')))
      await loadClasses()
    }, 'Class created for the assigned teacher.', form)
  }

  function submitApprovalRemoval(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const email = new FormData(form).get('approvedEmail')
    if (typeof email !== 'string' || !email) return
    void run(() => removeApprovedTeacher(email).finally(refreshApprovals), 'Teacher email removed from the approval list.', form)
  }

  function submitDeletion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const id = new FormData(form).get('adminId')
    const admin = admins.find((account) => account.id === id)
    if (!admin || !window.confirm(`Permanently delete ${admin.email}?`)) return
    void run(async () => {
      await deleteAdmin(admin.id)
      if (!active.current) return
      setAdmins((accounts) => accounts.filter((account) => account.id !== admin.id))
      if (admins.length === 1) setAdminListStatus('There are no other admin accounts.')
    }, 'Admin account deleted.', form)
  }

  function submitNewAdmin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = Object.fromEntries(new FormData(form)) as unknown as NewAdmin
    void run(async () => {
      const admin = await createAdmin(data)
      if (!active.current) return
      setAdmins((accounts) => [...accounts, admin])
      setAdminListStatus('')
    }, 'Admin account created.', form)
  }

  function archive(kind: ArchiveKind, id: string, archived: boolean, label: string) {
    const question = archived ? `Archive ${label}? You can un-archive it later.` : `Un-archive ${label}?`
    if (!window.confirm(question)) return
    // Reload even when it fails, so the list matches what the backend has.
    void run(async () => { try { await setArchived(kind, id, archived) } finally { void loadClasses() } },
      `${label} ${archived ? 'archived' : 'un-archived'}.`)
  }

  if (reportFor) {
    return <ClassReportPage classroom={reportFor} role="admin" onBack={() => setReportFor(null)} onSessionEnded={onLogout} />
  }

  return (
    <main>
      <h1>Admin dashboard</h1>
      {error && <p role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      {busy && <p role="status">Saving...</p>}
      <form onSubmit={(event) => submit(event)}>
        <fieldset disabled={busy}>
          <legend>Approve teacher signup</legend>
          <p>Approve an email before the teacher creates their account.</p>
          <label>Teacher email <input name="email" type="email" required /></label>{' '}
          <button type="submit">Approve email</button>
        </fieldset>
      </form>
      <form onSubmit={submitNewClass}>
        <fieldset disabled={busy}>
          <legend>Create a class</legend>
          <p><label>Class name <input name="name" required /></label></p>
          <p><label>Language{' '}
            <select name="languageCode" defaultValue="" required>
              <option value="">Choose a language</option>
              {Object.entries(LANGUAGES).map(([code, label]) => <option key={code} value={code}>{label}</option>)}
            </select>
          </label></p>
          <label>Assigned teacher email <input name="email" type="email" required /></label>{' '}
          <button type="submit">Create class</button>
        </fieldset>
      </form>
      <form onSubmit={submitApprovalRemoval}>
        <fieldset disabled={busy}>
          <legend>Approved teacher emails</legend>
          {approvalsError ? <p role="alert">{approvalsError}{' '}
            <button type="button" onClick={refreshApprovals}>Retry</button>
          </p> : approvedTeachers === null ? <p role="status">Loading approved teacher emails…</p>
            : approvedTeachers.length === 0 ? <p>No approved teacher emails.</p>
              : <>
                <label>Approved email{' '}
                  <select name="approvedEmail" defaultValue="" required>
                    <option value="">Choose an email</option>
                    {approvedTeachers.map(({ email }) => <option key={email} value={email}>{email}</option>)}
                  </select>
                </label>{' '}
                <button type="submit">Remove approval</button>
              </>}
        </fieldset>
      </form>
      <form onSubmit={(event) => submit(event, true)}>
        <fieldset disabled={busy}>
          <legend>Reassign a class</legend>
          <p>The new teacher must have a registered, approved account. Enrollments and progress are kept.</p>
          <p><label>Class{' '}
            <select name="classId" defaultValue="" required>
              <option value="">Choose a class</option>
              {classes?.map((item) => <option key={item.id} value={item.id}>{item.name} ({item.class_code}) · {item.teacher.email}</option>)}
            </select>
          </label></p>
          <label>New teacher email <input name="email" type="email" required /></label>{' '}
          <button type="submit">Reassign class</button>
        </fieldset>
      </form>
      <AdminClassList classes={classes} error={classesError} disabled={busy}
        selectedId={selectedClassId} onSelect={setSelectedClassId} onViewReport={setReportFor} onArchive={archive} />
      <GuestRuns onSessionEnded={onLogout} />
      <AdminAccountEdit disabled={busy} onSaved={loadClasses} onSessionEnded={onLogout} />
      <form onSubmit={submitNewAdmin}>
        <fieldset disabled={busy}>
          <legend>Add an admin account</legend>
          {NEW_ADMIN_FIELDS.map(([name, label, type]) => <p key={name}>
            <label>{label} <input name={name} type={type} required minLength={type === 'password' ? 8 : undefined} /></label>
          </p>)}
          <button type="submit">Add admin</button>
        </fieldset>
      </form>
      <form onSubmit={submitDeletion}>
        <fieldset disabled={busy || !admins.length}>
          <legend>Delete an admin account</legend>
          <label>Admin account{' '}
            <select name="adminId" defaultValue="" required>
              <option value="">Choose an admin</option>
              {admins.map((admin) => <option key={admin.id} value={admin.id}>{admin.username} ({admin.email})</option>)}
            </select>
          </label>{' '}
          <button type="submit">Delete admin</button>
        </fieldset>
        {adminListStatus && <p role="status">{adminListStatus}</p>}
      </form>
      <p><button disabled={busy} onClick={() => void run(logout, '')}>Log out</button></p>
    </main>
  )
}
