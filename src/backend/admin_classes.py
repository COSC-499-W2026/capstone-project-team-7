"""Admin class roster, progress reports, and archiving."""

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from admin import database_unavailable, require_admin
from database import get_connection
from teacher_report import build_class_report, class_report_csv_response

router = APIRouter(prefix="/api/admin/classes", tags=["admin"], dependencies=[Depends(require_admin)])
TEACHER_FIELDS = ("id", "first_name", "last_name", "email", "archived_at", "archived_by")


@router.get("", summary="List every class, active first, with its teacher and students")
def list_classes():
    try:
        with get_connection() as connection:
            classes = connection.execute(
                """SELECT classes.id, classes.name, classes.language_code, classes.class_code, classes.archived_at,
                    t.id AS teacher_id, t.first_name AS teacher_first_name, t.last_name AS teacher_last_name,
                    t.email AS teacher_email, t.archived_at AS teacher_archived_at, t.archived_by AS teacher_archived_by
                FROM classes JOIN users t ON t.id = classes.teacher_id
                ORDER BY classes.archived_at IS NOT NULL, lower(classes.name), classes.id""",
            ).fetchall()
            enrollments = connection.execute(
                """SELECT e.class_id, u.id, u.first_name, u.last_name, u.username, e.status, u.archived_at, u.archived_by
                FROM class_enrollments e JOIN users u ON u.id = e.student_id
                ORDER BY lower(u.last_name), lower(u.first_name), u.id""",
            ).fetchall()
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    students = {}
    for student in enrollments:
        students.setdefault(student.pop("class_id"), []).append(student)
    for classroom in classes:
        classroom["teacher"] = {field: classroom.pop("teacher_" + field) for field in TEACHER_FIELDS}
        classroom["students"] = students.get(classroom["id"], [])
    return classes


def report_classroom(connection, class_id):
    # Reports remain available after a class is archived.
    classroom = connection.execute(
        "SELECT name, language_code FROM classes WHERE id = %s",
        (class_id,),
    ).fetchone()
    if classroom is None:
        raise HTTPException(status_code=404, detail="Class not found")
    return classroom


@router.get("/{class_id}/report", summary="Read the progress report for any class")
def class_report(class_id: UUID):
    try:
        with get_connection() as connection:
            classroom = report_classroom(connection, class_id)
            return build_class_report(connection, class_id, classroom["language_code"])
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.get("/{class_id}/report.csv", summary="Download the progress report for any class as CSV")
def class_report_csv(class_id: UUID):
    try:
        with get_connection() as connection:
            classroom = report_classroom(connection, class_id)
            return class_report_csv_response(connection, class_id, classroom)
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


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
