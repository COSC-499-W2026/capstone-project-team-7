import { useEffect, useState } from 'react'
import { SessionEndedError } from '../api/sessionEnded'
import { getClassReport, getClassReportCsv, type ClassReport, type ReportRole } from '../api/teacherReport'
import ClassReportView from '../components/ClassReportView'

interface Props {
  classroom: { id: string; name: string }
  role?: ReportRole
  onBack: () => void
  onSessionEnded: () => void
}

function saveFile(file: Blob, filename: string) {
  const url = URL.createObjectURL(file)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

export default function ClassReportPage({ classroom, role = 'teacher', onBack, onSessionEnded }: Props) {
  const [report, setReport] = useState<ClassReport | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let active = true
    getClassReport(classroom.id, role).then((data) => { if (active) setReport(data) }).catch((err) => {
      if (!active) return
      if (err instanceof SessionEndedError) onSessionEnded()
      else setError((err as Error).message)
    })
    return () => { active = false }
  }, [classroom.id, role, onSessionEnded])

  async function handleDownload() {
    setError('')
    setBusy(true)
    try {
      const { file, filename } = await getClassReportCsv(classroom.id, role)
      saveFile(file, filename)
    } catch (err) {
      if (err instanceof SessionEndedError) onSessionEnded()
      else setError((err as Error).message)
    } finally { setBusy(false) }
  }

  return <ClassReportView classTitle={classroom.name} report={report} error={error} busy={busy}
    onDownload={handleDownload} onBack={onBack} />
}
