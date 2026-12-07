import { Children, isValidElement, type FormEvent, type ReactNode } from 'react'
import { afterEach, expect, test, vi } from 'vitest'
import AdminDashboard from '../../src/frontend/src/pages/AdminDashboard'

const { setState } = vi.hoisted(() => ({ setState: vi.fn() }))

vi.mock('react', async (importOriginal) => ({
  ...await importOriginal<typeof import('react')>(),
  useEffect: () => undefined,
  useRef: (current: unknown) => ({ current }),
  useState: (initial: unknown) => [initial, setState],
}))

afterEach(() => {
  vi.unstubAllGlobals()
  setState.mockClear()
})

test.each([true, false])('updates the shared class list only after successful creation (%s)', async (created) => {
  const classes = [{
    id: 'c1', name: 'French 101', class_code: 'ABC123', teacher: { email: 'teacher@example.com' },
  }]
  const fetchMock = vi.fn()
    .mockResolvedValueOnce({
      ok: created, status: created ? 201 : 409, json: async () => ({ detail: 'Could not create class' }),
    })
    .mockResolvedValueOnce({ ok: true, json: async () => classes })
  vi.stubGlobal('fetch', fetchMock)

  const fields = new FormData()
  fields.set('name', 'French 101')
  fields.set('languageCode', 'fr')
  fields.set('email', 'teacher@example.com')
  vi.stubGlobal('FormData', vi.fn(function () { return fields }))
  const form = { reset: vi.fn() }

  const dashboard = AdminDashboard({ onLogout: vi.fn() })
  const forms = Children.toArray(dashboard.props.children as ReactNode).filter(
    (child) => isValidElement(child) && child.type === 'form',
  )
  const createClassForm = forms[1]
  if (!isValidElement<{ onSubmit: (event: FormEvent<HTMLFormElement>) => void }>(createClassForm)) {
    throw new Error('Create class form is missing')
  }
  createClassForm.props.onSubmit({
    currentTarget: form, preventDefault: vi.fn(),
  } as unknown as FormEvent<HTMLFormElement>)

  await vi.waitFor(() => expect(setState).toHaveBeenLastCalledWith(false))
  expect(fetchMock).toHaveBeenNthCalledWith(1, '/api/admin/classes', expect.objectContaining({ method: 'POST' }))
  expect(fetchMock).toHaveBeenCalledTimes(created ? 2 : 1)
  if (created) {
    expect(fetchMock).toHaveBeenNthCalledWith(2, '/api/admin/classes', undefined)
    expect(setState).toHaveBeenCalledWith(classes)
    expect(form.reset).toHaveBeenCalledOnce()
  } else {
    expect(setState).toHaveBeenCalledWith('Could not create class')
    expect(form.reset).not.toHaveBeenCalled()
  }
})
