import type { AdminClass, ArchiveKind } from '../api/admin'
import { languageName } from '../utils/languageName'

interface Props {
  classes: AdminClass[] | null
  error: string
  disabled: boolean
  selectedId: string
  onSelect: (classId: string) => void
  onViewReport: (classroom: AdminClass) => void
  onArchive: (kind: ArchiveKind, id: string, archive: boolean, label: string) => void
}

export default function AdminClassList({ classes, error, disabled, selectedId, onSelect, onViewReport, onArchive }: Props) {
  const classroom = classes?.find((item) => item.id === selectedId)

  // The "Archived" label and the Archive or Un-archive button shown after each class, teacher and student.
  function archiveControls(kind: ArchiveKind, id: string, archivedAt: string | null, label: string) {
    const archived = archivedAt !== null
    const action = archived ? 'Un-archive' : 'Archive'
    return <>
      {archived && ' · Archived'}{' '}
      <button disabled={disabled} aria-label={`${action} ${label}`} onClick={() => onArchive(kind, id, !archived, label)}>{action}</button>
    </>
  }

  function details({ id, name, language_code, class_code, archived_at, teacher, students }: AdminClass) {
    const teacherName = `${teacher.first_name} ${teacher.last_name}`
    return <>
      <p>{languageName(language_code)} · Class code: {class_code}{archiveControls('classes', id, archived_at, name)}</p>
      <p>Teacher: {teacherName} ({teacher.email}){archiveControls('teachers', teacher.id, teacher.archived_at, teacherName)}</p>
      {students.length === 0 ? <p>No students in this class.</p> : <ul>
        {students.map((student) => <li key={student.id}>
          {student.first_name} {student.last_name} · @{student.username}
          {student.status === 'unenrolled' && ' · Removed from class'}
          {archiveControls('students', student.id, student.archived_at, `${student.first_name} ${student.last_name}`)}
        </li>)}
      </ul>}
    </>
  }

  return (
    <section aria-label="All classes">
      <h2>All classes</h2>
      {error ? <p role="alert">{error}</p> : classes === null ? <p role="status">Loading classes...</p>
        : classes.length === 0 ? <p>No classes yet.</p> : <>
          <p><label htmlFor="admin-class">Class </label>
            <select id="admin-class" value={selectedId} onChange={(event) => onSelect(event.target.value)}>
              <option value="">Choose a class</option>
              {classes.map((item) => <option key={item.id} value={item.id}>{item.name}{item.archived_at && ' (archived)'}</option>)}
            </select>
          </p>
          {classroom && <>
            <p><button type="button" disabled={disabled} onClick={() => onViewReport(classroom)}>View report</button></p>
            {details(classroom)}
          </>}
        </>}
    </section>
  )
}
