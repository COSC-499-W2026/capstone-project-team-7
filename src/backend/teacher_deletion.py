"""Admin: archive and un-archive a teacher account once none of their classes are active."""

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response

from admin import database_unavailable, require_admin
from database import get_connection
from utils.archiving import TeacherHasActiveClasses, archive_user, unarchive_user

router = APIRouter(prefix="/api/admin/teachers", tags=["admin"])


def locked_teacher(connection, teacher_id):
    # Lock the teacher so no class can be assigned to them between the check and the archive.
    teacher = connection.execute(
        """SELECT users.archived_at FROM teachers JOIN users ON users.id = teachers.user_id
        WHERE teachers.user_id = %s FOR UPDATE""", (teacher_id,),
    ).fetchone()
    if teacher is None:
        raise HTTPException(status_code=404, detail="Teacher not found")
    return teacher


@router.post("/{teacher_id}/archive", status_code=204, summary="Archive a teacher and log them out")
def archive_teacher(teacher_id: UUID, admin=Depends(require_admin)):
    try:
        with get_connection() as connection:
            if locked_teacher(connection, teacher_id)["archived_at"] is not None:
                raise HTTPException(status_code=409, detail="Teacher is already archived")
            archive_user(connection, teacher_id, admin["id"])
    except TeacherHasActiveClasses:
        raise HTTPException(status_code=409, detail="Reassign or archive this teacher's classes first") from None
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    return Response(status_code=204)


@router.post("/{teacher_id}/unarchive", status_code=204, dependencies=[Depends(require_admin)], summary="Un-archive a teacher")
def unarchive_teacher(teacher_id: UUID):
    try:
        with get_connection() as connection:
            if locked_teacher(connection, teacher_id)["archived_at"] is None:
                raise HTTPException(status_code=409, detail="Teacher is not archived")
            unarchive_user(connection, teacher_id)
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    return Response(status_code=204)
