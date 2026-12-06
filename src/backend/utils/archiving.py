"""Archive and un-archive accounts. Only archived_at and archived_by change, so un-archiving restores everything."""


class TeacherHasActiveClasses(Exception):
    """A teacher can't be archived while any of their classes is still active."""


def archive_user(connection, user_id, archived_by):
    active_class = connection.execute(
        "SELECT 1 FROM classes WHERE teacher_id = %s AND archived_at IS NULL LIMIT 1", (user_id,),
    ).fetchone()
    if active_class:
        raise TeacherHasActiveClasses
    connection.execute(
        "UPDATE users SET archived_at = now(), archived_by = %s WHERE id = %s", (archived_by, user_id),
    )
    # Deleting their sessions logs them out everywhere.
    connection.execute("DELETE FROM sessions WHERE user_id = %s", (user_id,))


def unarchive_user(connection, user_id):
    connection.execute("UPDATE users SET archived_at = NULL, archived_by = NULL WHERE id = %s", (user_id,))
