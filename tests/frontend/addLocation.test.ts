import { afterEach, expect, test, vi } from 'vitest'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { SessionEndedError } from '../../src/frontend/src/api/sessionEnded'
import { addLocation } from '../../src/frontend/src/api/teacherLocations'
import AddLocationForm from '../../src/frontend/src/components/AddLocationForm'
import ClueAudioForm from '../../src/frontend/src/components/ClueAudioForm'

afterEach(() => vi.unstubAllGlobals())
const saved = { id: 'l1', building: 'LIB', room_number: '305' }
const details = {
  building: ' lib ', room_number: ' 305 ', number_text: ' trois cent cinq ', description_text: ' La salle d\'étude ',
  latitude: 49.9401, longitude: -119.3956,
}

function fakeBackend(status: number, body: unknown) {
  const fetchMock = vi.fn().mockResolvedValue({ ok: status < 300, status, json: async () => body })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

test('adds the location for the class, trimming the text and sending the coordinates as numbers', async () => {
  const fetchMock = fakeBackend(201, saved)
  expect(await addLocation('c1', details)).toEqual(saved)
  expect(fetchMock).toHaveBeenCalledTimes(1)
  const [url, options] = fetchMock.mock.calls[0]
  expect(url).toBe('/api/teacher/classes/c1/locations')
  expect(options.method).toBe('POST')
  expect(options.headers).toEqual({ 'Content-Type': 'application/json' })
  expect(JSON.parse(options.body)).toEqual({
    building: 'lib', room_number: '305', number_text: 'trois cent cinq', description_text: 'La salle d\'étude',
    latitude: 49.9401, longitude: -119.3956,
  })
})

test('expired sessions return to login', async () => {
  fakeBackend(401, {})
  await expect(addLocation('c1', details)).rejects.toThrow(SessionEndedError)
})

test.each([
  [403, 'Teacher access required'], [404, 'Class not found'],
  [409, 'This room already has a clue in this language'],
  [422, 'Use a campus building and room, like COM 316, and fill in the clue text and coordinates'],
  [503, 'Could not add the location, please try again'],
] as const)('explains failures (%s)', async (status, message) => {
  fakeBackend(status, {})
  await expect(addLocation('c1', details)).rejects.toThrow(message)
})

test('network failures offer a friendly retry message', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
  await expect(addLocation('c1', details)).rejects.toThrow('Could not connect, please try again')
})

test('the form asks for every field, limits the coordinates and says the location is for this class only', () => {
  const html = renderToStaticMarkup(createElement(AddLocationForm, { classId: 'c1', disabled: false, onAdded: vi.fn(), onSessionEnded: vi.fn() }))
  for (const label of ['Building', 'Room number', 'Room number as spoken in the class', 'Description of the room', 'Latitude', 'Longitude']) {
    expect(html).toContain(label)
  }
  expect(html).toContain('min="-90" max="90"')
  expect(html).toContain('min="-180" max="180"')
  expect(html).toContain('Only this class&#x27;s hunts can use a location you add.')
  expect(html).toContain('<button type="submit" disabled="">Add location</button>')
})

test('the whole form is disabled when the dashboard is busy', () => {
  const html = renderToStaticMarkup(createElement(AddLocationForm, { classId: 'c1', disabled: true, onAdded: vi.fn(), onSessionEnded: vi.fn() }))
  expect(html).not.toMatch(/<input(?![^>]*disabled)/)
  expect(html).toContain('<textarea id="new-location-description" required="" disabled=""')
})

test('the Clue audio section includes the form', () => {
  const html = renderToStaticMarkup(createElement(ClueAudioForm, { classId: 'c1', disabled: false, onSessionEnded: vi.fn() }))
  expect(html).toContain('aria-label="Add a location"')
})
