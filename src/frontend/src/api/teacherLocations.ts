// Lists a class's locations, adds one for the class, and uploads clue audio for them. Clips for shared locations are shared by every class using them.

import { classResponse } from './teacher'
import type { Difficulty } from '../utils/difficulties'

export interface ClassLocation {
  id: string
  building: string
  room_number: string
  audio: Record<Difficulty, boolean>
}

async function locationResponse(classId: string, options?: RequestInit, audioPath = '') {
  const res = await classResponse(options, `/${encodeURIComponent(classId)}/locations${audioPath}`)
  if (res.status === 404) throw new Error('Class or location not found')
  if (res.status === 413) throw new Error('The audio file must be 5 MB or smaller')
  if (res.status === 422) throw new Error('Please upload an MP3 file')
  if (!res.ok) throw new Error('Could not load or save clue audio, please try again')
  return res
}

export async function getClassLocations(classId: string): Promise<ClassLocation[]> {
  return (await locationResponse(classId)).json() as Promise<ClassLocation[]>
}

export interface NewLocation {
  building: string
  room_number: string
  number_text: string
  description_text: string
  latitude: number
  longitude: number
}

// The location is only for this class's hunts; an existing room just gets the new clue.
export async function addLocation(classId: string, location: NewLocation): Promise<Pick<ClassLocation, 'id' | 'building' | 'room_number'>> {
  const res = await classResponse({
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      ...location, building: location.building.trim(), room_number: location.room_number.trim(),
      number_text: location.number_text.trim(), description_text: location.description_text.trim(),
    }),
  }, `/${encodeURIComponent(classId)}/locations`)
  if (res.status === 404) throw new Error('Class not found')
  if (res.status === 409) throw new Error('This room already has a clue in this language')
  if (res.status === 422) throw new Error('Use a campus building and room, like COM 316, and fill in the clue text and coordinates')
  if (!res.ok) throw new Error('Could not add the location, please try again')
  return res.json() as Promise<Pick<ClassLocation, 'id' | 'building' | 'room_number'>>
}

// The file is sent as the raw request body, the same way game photos are.
export async function uploadClueAudio(classId: string, locationId: string, file: Blob, difficulty: Difficulty): Promise<ClassLocation> {
  const audioPath = `/${encodeURIComponent(locationId)}/audio?difficulty=${difficulty}`
  const res = await locationResponse(classId, { method: 'PUT', headers: { 'Content-Type': 'audio/mpeg' }, body: file }, audioPath)
  return res.json() as Promise<ClassLocation>
}
