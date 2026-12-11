"""Administrator-managed teacher signup approvals."""

import logging
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from admin import require_admin
from database import get_connection

router = APIRouter(prefix="/api/admin/approved-teachers", tags=["admin"], dependencies=[Depends(require_admin)])


class TeacherApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


def database_unavailable():
    logging.getLogger(__name__).warning("Teacher approval database operation failed")
    return HTTPException(status_code=503, detail="Database unavailable")


@router.get("", summary="List approved teacher signup emails")
def list_approved_teachers():
    try:
        with get_connection() as connection:
            return connection.execute("SELECT email FROM authorized_teacher_emails ORDER BY email").fetchall()
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.post("", status_code=201, summary="Approve an email for teacher signup")
def approve_teacher(info: TeacherApproval):
    try:
        with get_connection() as connection:
            connection.execute(
                "INSERT INTO authorized_teacher_emails (email) VALUES (%s)", (info.email,),
            )
        return {"email": info.email, "approved": True}
    except psycopg.errors.UniqueViolation:
        raise HTTPException(status_code=409, detail="Teacher email already approved") from None
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.delete("", status_code=204, summary="Remove an email from the teacher signup allowlist")
def remove_approved_teacher(info: Annotated[TeacherApproval, Query()]):
    try:
        with get_connection() as connection:
            removed = connection.execute(
                "DELETE FROM authorized_teacher_emails WHERE email = %s RETURNING email", (info.email,),
            ).fetchone()
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    if removed is None:
        raise HTTPException(status_code=404, detail="Teacher email is not on the approval list")
    return Response(status_code=204)
