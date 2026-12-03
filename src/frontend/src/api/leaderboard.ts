import { SessionEndedError } from './sessionEnded'
import { apiRequest } from './request'

export interface LeaderboardEntry {
  rank: number
  username: string
  total_points: number
  profile_icon: string | null
}

async function loadLeaderboard(role: 'student' | 'teacher', classId: string): Promise<LeaderboardEntry[]> {
  let res: Response
  try { res = await fetch(`/api/${role}/classes/${encodeURIComponent(classId)}/leaderboard`) }
  catch { throw new Error('Could not connect, please try again') }
  if (res.status === 401) throw new SessionEndedError()
  if (!res.ok) throw new Error('Could not load this leaderboard, please try again')
  return res.json() as Promise<LeaderboardEntry[]>
}

export function getLeaderboard(classId: string): Promise<LeaderboardEntry[]> {
  return loadLeaderboard('student', classId)
}

export function getClassLeaderboard(classId: string): Promise<LeaderboardEntry[]> {
  return loadLeaderboard('teacher', classId)
}

export interface GuestRun {
  rank: number
  duration_ms: number
}

export async function getGuestRuns(language: string, difficulty: string): Promise<GuestRun[]> {
  const query = new URLSearchParams({ language_code: language, difficulty })
  const response = await apiRequest(`/api/guest-runs?${query}`, undefined, { fallback: 'Could not load guest runs, please try again' })
  return response.json() as Promise<GuestRun[]>
}
