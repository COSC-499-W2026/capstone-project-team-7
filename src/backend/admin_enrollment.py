"""Admin: enroll a registered student in any class."""

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from admin import database_unavailable, require_admin
from database import get_connection
from schemas import Username
from utils.enrollment import enroll

router = APIRouter(prefix="/api/admin/classes", tags=["admin"])


class AdminEnrollment(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{"username": "ada"}]})
    username: Username


@router.post("/{class_id}/students", status_code=201, dependencies=[Depends(require_admin)],
             summary="Enroll a registered student in a class by username")
def enroll_student(class_id: UUID, info: AdminEnrollment):
    try:
        with get_connection() as connection:
            if not connection.execute("SELECT id FROM classes WHERE id = %s", (class_id,)).fetchone():
                raise HTTPException(status_code=404, detail="Class not found")
            # Usernames are unique ignoring case (users_username_unique is on lower(username)).
            student = connection.execute(
                """SELECT students.user_id, users.username FROM students
                JOIN users ON users.id = students.user_id WHERE lower(users.username) = lower(%s)""",
                (info.username,),
            ).fetchone()
            if not student:
                raise HTTPException(status_code=404, detail="Student not found")
            if not enroll(connection, class_id, student["user_id"]):
                raise HTTPException(status_code=409, detail="Student already enrolled")
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    return {"class_id": class_id, "student_id": student["user_id"], "username": student["username"]}
