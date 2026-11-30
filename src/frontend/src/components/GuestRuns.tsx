import { useEffect, useState } from 'react'
import { getGuestRuns, type GuestRun } from '../api/leaderboard'
import { SessionEndedError } from '../api/sessionEnded'
import { DIFFICULTIES } from '../utils/difficulties'
import { formatTime } from '../utils/formatTime'
import { LANGUAGES } from '../utils/languages'

export default function GuestRuns({ onSessionEnded }: { onSessionEnded: () => void }) {
  const [open, setOpen] = useState(false)
  const [language, setLanguage] = useState('fr')
  const [difficulty, setDifficulty] = useState('basic')
  const [runs, setRuns] = useState<GuestRun[] | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    if (!open) return
    let active = true
    setRuns(null)
    setError('')
    getGuestRuns(language, difficulty)
      .then((result) => { if (active) setRuns(result) })
      .catch((err: Error) => {
        if (!active) return
        if (err instanceof SessionEndedError) onSessionEnded()
        else setError(err.message)
      })
    return () => { active = false }
  }, [open, language, difficulty, attempt, onSessionEnded])

  return (
    <section>
      <p><button onClick={() => setOpen(!open)} aria-expanded={open}>Fastest guest runs</button></p>
      {open && <div>
        <p>
          <label>Language <select value={language} onChange={(e) => setLanguage(e.target.value)}>
            {Object.entries(LANGUAGES).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select></label>{' '}
          <label>Difficulty <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            {DIFFICULTIES.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select></label>
        </p>
        {error && <p role="alert">{error} <button onClick={() => setAttempt(attempt + 1)}>Retry</button></p>}
        {runs === null && !error && <p role="status">Loading guest runs...</p>}
        {runs?.length === 0 && <p>No completed guest runs for this language and difficulty.</p>}
        {!!runs?.length && <table>
          <caption>Fastest guest completion times</caption>
          <thead><tr><th scope="col">Rank</th><th scope="col">Time</th></tr></thead>
          <tbody>{runs.map(({ rank, duration_ms }, index) => <tr key={index}>
            <td>{rank}</td><td>{formatTime(duration_ms / 1000)}.{String(duration_ms % 1000).padStart(3, '0')}</td>
          </tr>)}</tbody>
        </table>}
      </div>}
    </section>
  )
}
