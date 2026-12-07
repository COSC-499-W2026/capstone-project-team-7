import { afterEach, expect, test, vi } from 'vitest'
import { createElement, isValidElement, type ReactElement, type ReactNode } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import {
  approveTeacher, createAdmin, createClassForTeacher, deleteAdmin, getAllClasses, getApprovedTeachers, getOtherAdmins, reassignClass,
  removeApprovedTeacher, setArchived, type AdminClass,
} from '../../src/frontend/src/api/admin'
import { SessionEndedError } from '../../src/frontend/src/api/sessionEnded'
import AdminClassList from '../../src/frontend/src/components/AdminClassList'
import AdminDashboard from '../../src/frontend/src/pages/AdminDashboard'

const operations = [
  () => approveTeacher(' Teacher@Example.com '),
  () => reassignClass(' c1 ', ' Teacher@Example.com '),
  () => createClassForTeacher(' French 101 ', 'fr', ' Teacher@Example.com '),
]
afterEach(() => vi.unstubAllGlobals())

test.each([
  { index: 0, path: '/approved-teachers', method: 'POST', body: { email: 'teacher@example.com' }, status: 201 },
  { index: 1, path: '/classes/c1/teacher', method: 'PATCH', body: { teacher_email: 'teacher@example.com' }, status: 200 },
  { index: 2, path: '/classes', method: 'POST', body: { name: 'French 101', language_code: 'fr', teacher_email: 'teacher@example.com' }, status: 201 },
])('admin operation $index sends normalized input', async ({ index, path, method, body, status }) => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, status })
  vi.stubGlobal('fetch', fetchMock)
  await expect(operations[index]()).resolves.toBeUndefined()
  expect(fetchMock).toHaveBeenCalledWith(`/api/admin${path}`, {
    method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  })
})

test.each([
  [400, {}, 'Choose a registered, approved teacher'], [403, {}, 'Admin access required'],
  [404, { detail: 'Class not found' }, 'Class not found'], [409, { detail: 'That teacher is archived' }, 'That teacher is archived'],
  [409, {}, 'Could not save changes'],
  [503, { detail: 'Database unavailable' }, 'Could not save changes'],
])('admin operations explain failure %s', async (status, body, message) => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status, json: async () => body }))
  for (const operation of operations) await expect(operation()).rejects.toThrow(String(message))
})

test('expired sessions return to login', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 401 }))
  for (const operation of operations) await expect(operation()).rejects.toThrow(SessionEndedError)
  await expect(getApprovedTeachers()).rejects.toThrow(SessionEndedError)
  await expect(removeApprovedTeacher('teacher@example.com')).rejects.toThrow(SessionEndedError)
})

test('admin operations explain validation errors', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 422, json: async () => ({}) }))
  await expect(operations[0]()).rejects.toThrow('Check the email and class ID')
  await expect(operations[1]()).rejects.toThrow('Check the email and class ID')
  await expect(operations[2]()).rejects.toThrow('Enter a class name, supported language, and valid teacher email')
})

test('network failures allow retry', async () => {
  const fetchMock = vi.fn().mockRejectedValueOnce(new TypeError('Failed to fetch'))
    .mockResolvedValueOnce({ ok: true, status: 201 })
  vi.stubGlobal('fetch', fetchMock)
  await expect(approveTeacher('teacher@example.com')).rejects.toThrow('Could not connect, please try again')
  await expect(approveTeacher('teacher@example.com')).resolves.toBeUndefined()
})

test('dashboard contains labelled required fields, separate forms and logout', () => {
  const html = renderToStaticMarkup(createElement(AdminDashboard, { onLogout: vi.fn() }))
  expect(html.match(/<form/g)).toHaveLength(6)
  expect(html.match(/type="email" required/g)).toHaveLength(4)
  for (const text of ['Admin dashboard', 'Approve email', 'Create a class', 'Reassign class', 'Choose a class', 'Add an admin account', 'Delete an admin account', 'Log out', 'Enrollments and progress are kept.', 'All classes', 'Loading classes...']) expect(html).toContain(text)
  expect(html).not.toContain('role="alert"')
  expect(html).toContain('Approved teacher emails')
  expect(html).toContain('Loading approved teacher emails')
})

test('loads approved teacher emails and removes the selected email', async () => {
  const approvals = [{ email: 'teacher+test@example.com' }]
  const fetchMock = vi.fn()
    .mockResolvedValueOnce({ ok: true, json: async () => approvals })
    .mockResolvedValueOnce({ ok: true, status: 204 })
  vi.stubGlobal('fetch', fetchMock)
  await expect(getApprovedTeachers()).resolves.toEqual(approvals)
  await expect(removeApprovedTeacher(' Teacher+Test@EXAMPLE.com ')).resolves.toBeUndefined()
  expect(fetchMock).toHaveBeenNthCalledWith(1, '/api/admin/approved-teachers', undefined)
  expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/admin/approved-teachers?email=teacher%2Btest%40example.com', { method: 'DELETE' })
})

test('reports list failures and stale approvals', async () => {
  const fetchMock = vi.fn()
    .mockResolvedValueOnce({ ok: false, status: 503 })
    .mockResolvedValueOnce({ ok: false, status: 404 })
  vi.stubGlobal('fetch', fetchMock)
  await expect(getApprovedTeachers()).rejects.toThrow('Could not load approved teacher emails')
  await expect(removeApprovedTeacher('teacher@example.com')).rejects.toThrow('no longer on the approval list')
})


test('loads other admin accounts and deletes the selected ID', async () => {
  const accounts = [{ id: 'admin-2', username: 'other', email: 'other@example.com' }]
  const fetchMock = vi.fn()
    .mockResolvedValueOnce({ ok: true, json: async () => accounts })
    .mockResolvedValueOnce({ ok: true, status: 204 })
  vi.stubGlobal('fetch', fetchMock)
  await expect(getOtherAdmins()).resolves.toEqual(accounts)
  await expect(deleteAdmin(accounts[0].id)).resolves.toBeUndefined()
  expect(fetchMock).toHaveBeenNthCalledWith(1, '/api/admin/admins')
  expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/admin/admins/admin-2', { method: 'DELETE' })
})

test.each(['You cannot delete your own admin account', 'The last admin account cannot be deleted'])(
  'shows the deletion conflict: %s', async (detail) => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ status: 409, json: async () => ({ detail }) }))
    await expect(deleteAdmin('admin-2')).rejects.toThrow(detail)
  },
)

const CLASSES: AdminClass[] = [{
  id: 'c1', name: 'French 101', language_code: 'fr', class_code: 'ABC123', archived_at: null,
  teacher: { id: 't1', first_name: 'Tia', last_name: 'Park', email: 'tia@example.com', archived_at: null },
  students: [
    { id: 's1', first_name: 'Ana', last_name: 'Lee', username: 'analee', status: 'enrolled', archived_at: null },
    { id: 's2', first_name: 'Ben', last_name: 'Ng', username: 'benng', status: 'unenrolled', archived_at: '2026-12-01T10:00:00Z' },
  ],
}, {
  id: 'c2', name: 'Old Spanish', language_code: 'es', class_code: 'XYZ789', archived_at: '2026-11-30T10:00:00Z',
  teacher: { id: 't2', first_name: 'Raj', last_name: 'Dev', email: 'raj@example.com', archived_at: '2026-11-30T11:00:00Z' },
  students: [],
}]

type ListProps = Parameters<typeof AdminClassList>[0]

// AdminClassList has no hooks, so calling it directly gives the element tree and its buttons.
function findButton(props: ListProps, label: string) {
  let found: ReactElement<{ onClick: () => void }> | undefined
  const walk = (node: ReactNode) => {
    if (Array.isArray(node)) return node.forEach(walk)
    if (!isValidElement<{ children?: ReactNode; 'aria-label'?: string }>(node)) return
    if (node.type === 'button' && (node.props['aria-label'] ?? node.props.children) === label) found = node as typeof found
    walk(node.props.children)
  }
  walk(AdminClassList(props))
  return found!
}

test('gets every class from the admin classes route', async () => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => CLASSES })
  vi.stubGlobal('fetch', fetchMock)
  await expect(getAllClasses()).resolves.toEqual(CLASSES)
  expect(fetchMock).toHaveBeenCalledWith('/api/admin/classes', undefined)
})

test.each([
  ['classes', true, '/api/admin/classes/c1/archive'], ['classes', false, '/api/admin/classes/c1/unarchive'],
  ['students', true, '/api/admin/students/c1/archive'], ['students', false, '/api/admin/students/c1/unarchive'],
  ['teachers', true, '/api/admin/teachers/c1/archive'], ['teachers', false, '/api/admin/teachers/c1/unarchive'],
] as const)('archiving %s (archive=%s) posts to the right route', async (kind, archive, url) => {
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 204 })
  vi.stubGlobal('fetch', fetchMock)
  await expect(setArchived(kind, 'c1', archive)).resolves.toBeUndefined()
  expect(fetchMock).toHaveBeenCalledWith(url, { method: 'POST' })
})

test.each([
  [409, 'Un-archive or reassign the teacher first'], [409, 'Reassign or archive this teacher\'s classes first'], [404, 'Student not found'],
])('a refused archive shows the backend message (%s)', async (status, detail) => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status, json: async () => ({ detail }) }))
  await expect(setArchived('classes', 'c1', false)).rejects.toThrow(detail)
})

const LIST: ListProps = {
  classes: CLASSES, error: '', disabled: false, selectedId: '',
  onSelect: vi.fn(), onViewReport: vi.fn(), onArchive: vi.fn(),
}
const renderList = (changes: Partial<ListProps> = {}) => renderToStaticMarkup(createElement(AdminClassList, { ...LIST, ...changes }))

test('the class dropdown lists every class and marks archived ones', () => {
  const html = renderList()
  expect(html).toContain('<option value="" selected="">Choose a class</option>')
  expect(html).toContain('<option value="c1">French 101</option>')
  expect(html).toContain('<option value="c2">Old Spanish (archived)</option>')
  expect(html).not.toContain('Teacher:')
})

test('choosing a class calls onSelect with its id', () => {
  const onSelect = vi.fn()
  let select: ReactElement<{ onChange: (event: { target: { value: string } }) => void }> | undefined
  const walk = (node: ReactNode) => {
    if (Array.isArray(node)) return node.forEach(walk)
    if (!isValidElement<{ children?: ReactNode }>(node)) return
    if (node.type === 'select') select = node as typeof select
    walk(node.props.children)
  }
  walk(AdminClassList({ ...LIST, onSelect }))
  select!.props.onChange({ target: { value: 'c2' } })
  expect(onSelect).toHaveBeenCalledWith('c2')
})

test('the chosen class shows its teacher and students with archived labels', () => {
  const html = renderList({ selectedId: 'c1' })
  for (const text of ['French', 'Class code: ABC123', 'Teacher: Tia Park (tia@example.com)',
    'Ana Lee · @analee', 'Ben Ng · @benng', 'Removed from class']) expect(html).toContain(text)
  expect(html).not.toContain('Raj Dev')
  expect(html.match(/ · Archived/g)).toHaveLength(1)
  expect(html).toContain('aria-label="Archive French 101">Archive<')
  expect(html).toContain('aria-label="Un-archive Ben Ng">Un-archive<')

  const archived = renderList({ selectedId: 'c2' })
  expect(archived.match(/ · Archived/g)).toHaveLength(2)
  expect(archived).toContain('aria-label="Un-archive Old Spanish">Un-archive<')
  expect(archived).toContain('aria-label="Un-archive Raj Dev">Un-archive<')
  expect(archived).toContain('No students in this class.')
})

test('archive and un-archive buttons pass the right kind, id and action', () => {
  const onArchive = vi.fn()
  findButton({ ...LIST, selectedId: 'c1', onArchive }, 'Archive French 101').props.onClick()
  findButton({ ...LIST, selectedId: 'c1', onArchive }, 'Archive Tia Park').props.onClick()
  findButton({ ...LIST, selectedId: 'c1', onArchive }, 'Un-archive Ben Ng').props.onClick()
  findButton({ ...LIST, selectedId: 'c2', onArchive }, 'Un-archive Old Spanish').props.onClick()
  expect(onArchive.mock.calls).toEqual([
    ['classes', 'c1', true, 'French 101'], ['teachers', 't1', true, 'Tia Park'],
    ['students', 's2', false, 'Ben Ng'], ['classes', 'c2', false, 'Old Spanish'],
  ])
})

test.each(CLASSES)('View report opens the selected class ($name)', (classroom) => {
  const onViewReport = vi.fn()
  const onArchive = vi.fn()
  const props = { ...LIST, selectedId: classroom.id, onViewReport, onArchive }

  expect(renderList(props)).toContain('<button type="button">View report</button>')
  findButton(props, 'View report').props.onClick()

  expect(onViewReport).toHaveBeenCalledExactlyOnceWith(classroom)
  expect(onArchive).not.toHaveBeenCalled()
})

test.each<Partial<ListProps>>([
  { selectedId: '' },
  { selectedId: 'missing-class' },
  { selectedId: 'c1', classes: null },
  { selectedId: 'c1', classes: [] },
  { selectedId: 'c1', error: 'Could not load classes' },
])('View report is unavailable without a visible selected class (%j)', (props) => {
  expect(renderList(props)).not.toContain('View report')
})

test('View report is disabled while an admin action is saving', () => {
  expect(renderList({ selectedId: 'c1', disabled: true })).toMatch(/<button[^>]*disabled=""[^>]*>View report<\/button>/)
})

test('the class list shows loading, empty and error states', () => {
  expect(renderList({ classes: null })).toContain('Loading classes...')
  expect(renderList({ classes: [] })).toContain('No classes yet.')
  const failed = renderList({ classes: null, error: 'Admin access required' })
  expect(failed).toContain('role="alert"')
  expect(failed).not.toContain('Loading classes...')
})

const NEW_ADMIN = { first_name: 'Jo', last_name: 'Kim', username: 'jokim', email: 'jo@example.com', password: 'secret123' }

test('adds an admin account and returns it', async () => {
  const created = { id: 'admin-3', email: 'jo@example.com', username: 'jokim' }
  const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 201, json: async () => created })
  vi.stubGlobal('fetch', fetchMock)
  await expect(createAdmin(NEW_ADMIN)).resolves.toEqual(created)
  expect(fetchMock).toHaveBeenCalledWith('/api/admin/admins', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(NEW_ADMIN),
  })
})

test.each([
  [409, { detail: 'Email or username already in use' }, 'Email or username already in use'],
  [422, {}, 'Check every field. The password needs at least 8 characters.'],
  [403, {}, 'Admin access required'],
])('a refused new admin explains why (%s)', async (status, body, message) => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status, json: async () => body }))
  await expect(createAdmin(NEW_ADMIN)).rejects.toThrow(message)
})

test('the reassign form lists classes by name instead of asking for an ID', () => {
  const html = renderToStaticMarkup(createElement(AdminDashboard, { onLogout: vi.fn() }))
  expect(html).not.toContain('Class UUID')
  expect(html).toContain('<select name="classId" required=""><option value="" selected="">Choose a class</option></select>')
})
