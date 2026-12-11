import { apiRequest, type RequestErrors } from './request'
import { SessionEndedError } from './sessionEnded'

// 404 and 409 show the backend's own message, e.g. "Un-archive or reassign the teacher first".
const ADMIN_ERRORS: RequestErrors = {
  fallback: 'Could not save changes, please try again',
  statuses: {
    400: 'Choose a registered, approved teacher',
    403: 'Admin access required',
    422: 'Check the email and class ID, then try again',
    503: 'Could not save changes, please try again',
  },
  useDetail: true,
}

async function adminRequest(path: string, method: string, body?: object, validationMessage?: string): Promise<void> {
  const options = body ? { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : { method }
  const errors = validationMessage
    ? { ...ADMIN_ERRORS, statuses: { ...ADMIN_ERRORS.statuses, 422: validationMessage } }
    : ADMIN_ERRORS
  await apiRequest(`/api/admin${path}`, options, errors)
}

export function approveTeacher(email: string) {
  return adminRequest('/approved-teachers', 'POST', { email: email.trim().toLowerCase() })
}

export async function getApprovedTeachers(): Promise<{ email: string }[]> {
  const res = await apiRequest('/api/admin/approved-teachers', undefined, {
    fallback: 'Could not load approved teacher emails, please try again',
    statuses: { 403: 'Admin access required' },
  })
  return res.json()
}

export async function removeApprovedTeacher(email: string): Promise<void> {
  const query = new URLSearchParams({ email: email.trim().toLowerCase() })
  await apiRequest(`/api/admin/approved-teachers?${query}`, { method: 'DELETE' }, {
    fallback: 'Could not remove teacher approval, please try again',
    statuses: {
      403: 'Admin access required',
      404: 'Teacher email is no longer on the approval list',
      422: 'Choose a valid teacher email',
    },
  })
}

export function reassignClass(classId: string, email: string) {
  return adminRequest(`/classes/${encodeURIComponent(classId.trim())}/teacher`, 'PATCH', {
    teacher_email: email.trim().toLowerCase(),
  })
}

export function createClassForTeacher(name: string, languageCode: string, email: string) {
  return adminRequest('/classes', 'POST', {
    name: name.trim(), language_code: languageCode, teacher_email: email.trim().toLowerCase(),
  }, 'Enter a class name, supported language, and valid teacher email')
}

export interface AdminStudent {
  id: string
  first_name: string
  last_name: string
  username: string
  status: 'enrolled' | 'unenrolled'
  archived_at: string | null
}

export interface AdminClass {
  id: string
  name: string
  language_code: string
  class_code: string
  archived_at: string | null
  teacher: { id: string; first_name: string; last_name: string; email: string; archived_at: string | null }
  students: AdminStudent[]
}

// Every class, active first, with its teacher and students.
export async function getAllClasses(): Promise<AdminClass[]> {
  const res = await apiRequest('/api/admin/classes', undefined, {
    fallback: 'Could not load classes, please try again', statuses: { 403: 'Admin access required' },
  })
  return res.json() as Promise<AdminClass[]>
}

export type ArchiveKind = 'classes' | 'students' | 'teachers'

export function setArchived(kind: ArchiveKind, id: string, archived: boolean) {
  return adminRequest(`/${kind}/${encodeURIComponent(id)}/${archived ? 'archive' : 'unarchive'}`, 'POST')
}

export interface AccountNames {
  first_name: string
  last_name: string
  username: string
}

export interface EditableAccount extends AccountNames {
  id: string
  role: 'student' | 'teacher'
}

export async function getEditableAccounts(): Promise<EditableAccount[]> {
  const res = await apiRequest('/api/admin/accounts', undefined, {
    fallback: 'Could not load accounts, please try again',
    statuses: { 403: 'Admin access required' },
  })
  return res.json() as Promise<EditableAccount[]>
}

export async function updateAccount(id: string, changes: Partial<AccountNames>): Promise<EditableAccount> {
  const res = await apiRequest(`/api/admin/accounts/${encodeURIComponent(id)}`, {
    method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(changes),
  }, {
    fallback: 'Could not update the account, please try again',
    statuses: {
      403: 'Admin access required',
      422: 'Enter a first name, last name, and username of up to 50 characters',
      503: 'Could not update the account, please try again',
    },
    useDetail: true,
  })
  return res.json() as Promise<EditableAccount>
}

export interface AdminAccount {
  id: string
  email: string
  username: string
}

export async function getOtherAdmins(): Promise<AdminAccount[]> {
  const res = await fetch('/api/admin/admins')
    .catch(() => { throw new Error('Could not load admin accounts, please try again') })
  if (res.status === 401) throw new SessionEndedError()
  if (res.status === 403) throw new Error('Admin access required')
  if (!res.ok) throw new Error('Could not load admin accounts, please try again')
  return res.json()
}

export interface NewAdmin { first_name: string; last_name: string; username: string; email: string; password: string }

export async function createAdmin(info: NewAdmin): Promise<AdminAccount> {
  const res = await apiRequest('/api/admin/admins', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(info),
  }, {
    fallback: 'Could not create the admin account, please try again',
    statuses: {
      403: 'Admin access required', 422: 'Check every field. The password needs at least 8 characters.',
      503: 'Could not create the admin account, please try again',
    },
    useDetail: true,
  })
  return res.json() as Promise<AdminAccount>
}

export async function deleteAdmin(id: string): Promise<void> {
  const res = await fetch(`/api/admin/admins/${encodeURIComponent(id)}`, { method: 'DELETE' })
    .catch(() => { throw new Error('Could not connect, please try again') })
  if (res.status === 401) throw new SessionEndedError()
  if (res.status === 403) throw new Error('Admin access required')
  if (res.status === 404) throw new Error('Admin account not found')
  if (res.status === 409) {
    const { detail } = await res.json()
    throw new Error(detail)
  }
  if (!res.ok) throw new Error('Could not delete the admin account, please try again')
}
