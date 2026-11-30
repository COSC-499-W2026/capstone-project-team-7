import { useEffect, useState } from 'react'
import { startGame, type StartGameResult } from '../api/game'
import { logout } from '../api/logout'
import { getOngoingGames, type OngoingGame } from '../api/ongoingGames'
import { SessionEndedError } from '../api/sessionEnded'
import OngoingGames from '../components/OngoingGames'
import StartGameForm from '../components/StartGameForm'

interface Props {
  onOpenGame: (game: StartGameResult) => void
  onSessionEnded: () => void
}

export default function GuestDashboard({ onOpenGame, onSessionEnded }: Props) {
  const [choosingGame, setChoosingGame] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [games, setGames] = useState<OngoingGame[]>([])

  useEffect(() => {
    let active = true
    getOngoingGames()
      .then((result) => { if (active) setGames(result) })
      .catch((err: Error) => {
        if (!active) return
        if (err instanceof SessionEndedError) onSessionEnded()
        else setError(err.message)
      })
    return () => { active = false }
  }, [onSessionEnded])

  async function run(action: () => Promise<void>) {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (err) {
      if (err instanceof SessionEndedError) onSessionEnded()
      else setError((err as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <main>
      <h1>Guest dashboard</h1>
      {choosingGame ? <StartGameForm disabled={busy}
        onStart={(language, difficulty) => run(async () => onOpenGame(await startGame(language, difficulty)))}
        onCancel={() => { setChoosingGame(false); setError('') }} /> :
        <button onClick={() => setChoosingGame(true)} disabled={busy}>Start game</button>}
      {error && <p role="alert">{error}</p>}
      <OngoingGames games={games} disabled={busy} onResume={onOpenGame} />
      <p><button disabled={busy} onClick={() => run(async () => {
        await logout()
        onSessionEnded()
      })}>End guest session</button></p>
    </main>
  )
}
