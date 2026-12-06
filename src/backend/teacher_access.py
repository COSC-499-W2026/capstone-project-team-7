"""Classes owned by the signed-in teacher: create, list, and read."""

import logging
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from auth import require_teacher
from class_creation import ClassCreate, insert_class
from database import get_connection

router = APIRouter(prefix="/api/teacher/classes", tags=["teacher"])


def database_unavailable():
    logging.getLogger(__name__).warning("Teacher class access database operation failed")
    return HTTPException(status_code=503, detail="Database unavailable")


def teacher_connection(user=Depends(require_teacher)):
    try:
        with get_connection() as connection:
            yield connection, user["id"]
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.post("", status_code=201, summary="Create a class owned by the signed-in teacher")
def create_class(info: ClassCreate, user=Depends(require_teacher)):
    try:
        with get_connection() as connection:
            return insert_class(connection, user["id"], info)
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.get("")
def list_classes(access=Depends(teacher_connection)):
    connection, teacher_id = access
    return connection.execute(
        # archived_at is included so teachers can still find archived classes and open their reports.
        """SELECT id, name, language_code, class_code, archived_at FROM classes
        WHERE teacher_id = %s ORDER BY name, id""", (teacher_id,),
    ).fetchall()


def owned_class(connection, class_id, teacher_id):
    """The class if this teacher owns it, otherwise None."""
    return connection.execute(
        """SELECT id, name, language_code, class_code FROM classes
        WHERE id = %s AND teacher_id = %s""", (class_id, teacher_id),
    ).fetchone()


@router.get("/{class_id}")
def get_class(class_id: UUID, access=Depends(teacher_connection)):
    connection, teacher_id = access
    classroom = owned_class(connection, class_id, teacher_id)
    if not classroom:
        raise HTTPException(status_code=404, detail="Class not found")
    return classroom
