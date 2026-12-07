// Asks the backend for a class's progress report, as data for the screen or as a CSV file.

import { apiRequest, type RequestErrors } from './request'

export interface ClueRow { building: string; room_number: string; plays: number }

export interface StudentRow {
  student_id: string
  first_name: string
  last_name: string
  username: string
  total_points: number
  difficulties_completed: string[]
  games_finished: number
  total_game_seconds: number
  // A number of seconds, or "No games completed yet".
  fastest_game_seconds: number | string
  locations_completed: number
  locations_skipped: number
  clue_plays: ClueRow[]
}

export interface Level { building: string; room_number: string; difficulty: string; count: number }

export interface ClassReport {
  students: StudentRow[]
  hardest_levels: { most_skipped: Level[]; most_replayed: Level[]; most_attempts: Level[] }
}

export type ReportRole = 'teacher' | 'admin'

function reportErrors(role: ReportRole): RequestErrors {
  return {
    fallback: 'Could not load the report, please try again',
    statuses: { 403: role === 'admin' ? 'Admin access required' : 'Teacher access required', 404: 'Class not found' },
  }
}

function reportUrl(role: ReportRole, classId: string, ending: 'report' | 'report.csv') {
  return `/api/${role}/classes/${encodeURIComponent(classId)}/${ending}`
}

export async function getClassReport(classId: string, role: ReportRole = 'teacher'): Promise<ClassReport> {
  const res = await apiRequest(reportUrl(role, classId, 'report'), undefined, reportErrors(role))
  return res.json() as Promise<ClassReport>
}

export async function getClassReportCsv(classId: string, role: ReportRole = 'teacher'): Promise<{ file: Blob; filename: string }> {
  const res = await apiRequest(reportUrl(role, classId, 'report.csv'), undefined, reportErrors(role))
  // The backend picks the name, e.g. attachment; filename="French-101-report-2026-11-25.csv".
  const match = /filename="([^"]+)"/.exec(res.headers.get('Content-Disposition') ?? '')
  return { file: await res.blob(), filename: match?.[1] ?? 'class-report.csv' }
}
