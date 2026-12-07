"""Admin access to student and teacher names and usernames."""

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException

from admin import database_unavailable, require_admin
from database import get_connection
from schemas import ProfileUpdate

router = APIRouter(prefix="/api/admin/accounts", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("", summary="List student and teacher accounts for editing")
def list_editable_accounts():
    try:
        with get_connection() as connection:
            return connection.execute(
                """SELECT id, role, first_name, last_name, username
                FROM users WHERE role IN ('student', 'teacher')
                ORDER BY lower(username), id""",
            ).fetchall()
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.patch("/{account_id}", summary="Correct a student or teacher's name or username")
def update_account(account_id: UUID, info: ProfileUpdate):
    try:
        with get_connection() as connection:
            account = connection.execute(
                """UPDATE users
                SET first_name = COALESCE(%s, first_name),
                    last_name = COALESCE(%s, last_name),
                    username = COALESCE(%s, username)
                WHERE id = %s AND role IN ('student', 'teacher')
                RETURNING id, role, first_name, last_name, username""",
                (info.first_name, info.last_name, info.username, account_id),
            ).fetchone()
            if account is None:
                raise HTTPException(status_code=404, detail="Account not found")
            return account
    except psycopg.errors.UniqueViolation as error:
        if error.diag.constraint_name == "users_username_unique":
            raise HTTPException(status_code=409, detail="Username already in use") from None
        raise database_unavailable() from None
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
