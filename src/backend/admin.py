"""Admin: create classes and reassign them to approved teachers."""

import logging
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from auth import require_admin
from class_creation import ClassCreate, insert_class
from database import get_connection

router = APIRouter(prefix="/api/admin")


def database_unavailable():
    logging.getLogger(__name__).warning("Admin request failed: database unavailable")
    return HTTPException(status_code=503, detail="Database unavailable")


class TeacherAssignment(BaseModel):
    teacher_email: str


class AdminClassCreate(ClassCreate):
    teacher_email: EmailStr = Field(description="Email of the registered, approved teacher who will own the class")


def approved_teacher_id(connection, email):
    teacher = connection.execute(
        """SELECT teachers.user_id, users.archived_at FROM teachers
        JOIN users ON users.id = teachers.user_id
        JOIN authorized_teacher_emails approved ON approved.email = lower(users.email)
        WHERE lower(users.email) = lower(%s)""",
        (email.strip(),),
    ).fetchone()
    if teacher is None:
        raise HTTPException(status_code=400, detail="Invalid teacher")
    if teacher["archived_at"] is not None:
        raise HTTPException(status_code=409, detail="That teacher is archived")
    return teacher["user_id"]


@router.post("/classes", status_code=201, dependencies=[Depends(require_admin)],
             summary="Create a class for a registered, approved teacher")
def create_class(info: AdminClassCreate):
    try:
        with get_connection() as connection:
            teacher_id = approved_teacher_id(connection, info.teacher_email)
            return insert_class(connection, teacher_id, info)
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.patch("/classes/{class_id}/teacher", dependencies=[Depends(require_admin)])
def reassign_class(class_id: UUID, assignment: TeacherAssignment):
    try:
        with get_connection() as connection:
            teacher_id = approved_teacher_id(connection, assignment.teacher_email)
            # Only the teacher changes; enrollments and progress reference the class, not the teacher.
            course = connection.execute(
                "UPDATE classes SET teacher_id = %s WHERE id = %s RETURNING id, teacher_id",
                (teacher_id, class_id),
            ).fetchone()
            if course is None:
                raise HTTPException(status_code=404, detail="Class not found")
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    return course
