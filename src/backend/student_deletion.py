"""Admin: archive and un-archive a student account. Their games, badges and enrollments are kept."""

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response

from admin import database_unavailable, require_admin
from database import get_connection
from utils.archiving import archive_user, unarchive_user

router = APIRouter(prefix="/api/admin/students", tags=["admin"])


def locked_student(connection, student_id):
    # The role check stops these routes from changing teacher or admin accounts.
    student = connection.execute(
        "SELECT archived_at FROM users WHERE id = %s AND role = 'student' FOR UPDATE", (student_id,),
    ).fetchone()
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@router.post("/{student_id}/archive", status_code=204, summary="Archive a student and log them out")
def archive_student(student_id: UUID, admin=Depends(require_admin)):
    try:
        with get_connection() as connection:
            if locked_student(connection, student_id)["archived_at"] is not None:
                raise HTTPException(status_code=409, detail="Student is already archived")
            archive_user(connection, student_id, admin["id"])
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    return Response(status_code=204)


@router.post("/{student_id}/unarchive", status_code=204, dependencies=[Depends(require_admin)], summary="Un-archive a student")
def unarchive_student(student_id: UUID):
    try:
        with get_connection() as connection:
            if locked_student(connection, student_id)["archived_at"] is None:
                raise HTTPException(status_code=409, detail="Student is not archived")
            unarchive_user(connection, student_id)
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    return Response(status_code=204)
