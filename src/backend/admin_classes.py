"""Admin: archive and un-archive a class. Nothing else changes, so un-archiving restores it exactly."""

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from admin import database_unavailable, require_admin
from database import get_connection

router = APIRouter(prefix="/api/admin/classes", tags=["admin"], dependencies=[Depends(require_admin)])


def locked_class(connection, class_id):
    # FOR UPDATE stops two admins changing the same class at once.
    classroom = connection.execute(
        """SELECT classes.archived_at, users.archived_at AS teacher_archived_at
        FROM classes JOIN users ON users.id = classes.teacher_id
        WHERE classes.id = %s FOR UPDATE OF classes""",
        (class_id,),
    ).fetchone()
    if classroom is None:
        raise HTTPException(status_code=404, detail="Class not found")
    return classroom


def set_archived(connection, class_id, archived):
    return connection.execute(
        "UPDATE classes SET archived_at = CASE WHEN %s THEN now() END WHERE id = %s RETURNING id, archived_at",
        (archived, class_id),
    ).fetchone()


@router.post("/{class_id}/archive", summary="Archive a class; its students, games and reports are kept")
def archive_class(class_id: UUID):
    try:
        with get_connection() as connection:
            if locked_class(connection, class_id)["archived_at"] is not None:
                raise HTTPException(status_code=409, detail="Class is already archived")
            return set_archived(connection, class_id, True)
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.post("/{class_id}/unarchive", summary="Un-archive a class")
def unarchive_class(class_id: UUID):
    try:
        with get_connection() as connection:
            classroom = locked_class(connection, class_id)
            if classroom["archived_at"] is None:
                raise HTTPException(status_code=409, detail="Class is not archived")
            if classroom["teacher_archived_at"] is not None:
                raise HTTPException(status_code=409, detail="Un-archive or reassign the teacher first")
            return set_archived(connection, class_id, False)
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
