import { useEffect, useRef, useState, type FormEvent } from 'react'
import { SessionEndedError } from '../api/sessionEnded'
import { addLocation } from '../api/teacherLocations'

interface Props {
  classId: string
  disabled: boolean
  onAdded: (locationId: string) => void
  onSessionEnded: () => void
}

const EMPTY = { building: '', room_number: '', number_text: '', description_text: '', latitude: '', longitude: '' }

export default function AddLocationForm({ classId, disabled, onAdded, onSessionEnded }: Props) {
  const [fields, setFields] = useState(EMPTY)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const active = useRef(true)
  const inFlight = useRef(false)

  // Strict Mode runs the cleanup once right after mount, so set the flag again on every setup.
  useEffect(() => {
    active.current = true
    return () => { active.current = false }
  }, [])

  const complete = Object.values(fields).every((value) => value.trim() !== '')

  function change(name: keyof typeof EMPTY, value: string) {
    setFields((current) => ({ ...current, [name]: value }))
    setMessage('')
    setError('')
  }

  async function handleAdd(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (disabled || inFlight.current || !complete) return
    inFlight.current = true
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const saved = await addLocation(classId, { ...fields, latitude: Number(fields.latitude), longitude: Number(fields.longitude) })
      if (!active.current) return
      setFields(EMPTY)
      setMessage(`${saved.building} ${saved.room_number} added for this class.`)
      onAdded(saved.id)
    } catch (err) {
      if (!active.current) return
      if (err instanceof SessionEndedError) onSessionEnded()
      else setError((err as Error).message)
    } finally { inFlight.current = false; if (active.current) setBusy(false) }
  }

  const locked = disabled || busy
  return (
    <form onSubmit={handleAdd} aria-label="Add a location">
      <h3>Add a location</h3>
      <p>Only this class's hunts can use a location you add. Other classes and dashboard games never get it.</p>
      <p><label htmlFor="new-location-building">Building </label>
        <input id="new-location-building" value={fields.building} maxLength={10} placeholder="COM" required disabled={locked}
          onChange={(e) => change('building', e.target.value)} /></p>
      <p><label htmlFor="new-location-room">Room number </label>
        <input id="new-location-room" value={fields.room_number} maxLength={10} placeholder="316" required disabled={locked}
          onChange={(e) => change('room_number', e.target.value)} /></p>
      <p><label htmlFor="new-location-number-text">Room number as spoken in the class's language </label>
        <input id="new-location-number-text" value={fields.number_text} required disabled={locked}
          onChange={(e) => change('number_text', e.target.value)} /></p>
      <p><label htmlFor="new-location-description">Description of the room in the class's language </label>
        <textarea id="new-location-description" value={fields.description_text} required disabled={locked}
          onChange={(e) => change('description_text', e.target.value)} /></p>
      <p><label htmlFor="new-location-latitude">Latitude </label>
        <input id="new-location-latitude" type="number" step="any" min={-90} max={90} value={fields.latitude} required disabled={locked}
          onChange={(e) => change('latitude', e.target.value)} /></p>
      <p><label htmlFor="new-location-longitude">Longitude </label>
        <input id="new-location-longitude" type="number" step="any" min={-180} max={180} value={fields.longitude} required disabled={locked}
          onChange={(e) => change('longitude', e.target.value)} /></p>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      <button type="submit" disabled={locked || !complete}>{busy ? 'Adding location...' : 'Add location'}</button>
    </form>
  )
}
