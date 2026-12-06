"""Issue and consume teacher email verification links."""

import logging
import secrets
from typing import Annotated

import psycopg
from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from auth import hash_token
from database import get_connection
from utils.mail import send_teacher_verification_email

router = APIRouter(prefix="/api/auth/teacher", tags=["auth"])


class VerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")]


class VerificationSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=1, max_length=256, repr=False)


def issue_verification_token(connection, user_id, token):
    return connection.execute(
        """INSERT INTO teacher_email_verification_tokens (user_id, token_hash, expires_at)
        VALUES (%s, %s, now() + interval '24 hours')
        ON CONFLICT (user_id) DO UPDATE SET token_hash = EXCLUDED.token_hash,
            created_at = now(), expires_at = EXCLUDED.expires_at
        WHERE teacher_email_verification_tokens.created_at <= now() - interval '1 minute'
        RETURNING user_id""",
        (user_id, hash_token(token)),
    ).fetchone()


def verification_database_unavailable():
    logging.getLogger(__name__).warning("Teacher email verification database operation failed")
    return HTTPException(status_code=503, detail="Database unavailable")


@router.post("/resend-verification", summary="Request another teacher email verification link")
def resend_verification(info: VerificationRequest, background_tasks: BackgroundTasks):
    token = secrets.token_urlsafe(32)
    try:
        with get_connection() as connection:
            user = connection.execute(
                """SELECT id, email FROM users WHERE lower(email) = lower(%s)
                AND role = 'teacher' AND teacher_email_verification_required
                AND archived_at IS NULL FOR NO KEY UPDATE""",
                (info.email,),
            ).fetchone()
            issued = user and issue_verification_token(connection, user["id"], token)
    except (psycopg.Error, RuntimeError):
        raise verification_database_unavailable() from None
    if issued:
        background_tasks.add_task(send_teacher_verification_email, user["email"], token)
    return {"message": "If verification is pending, we'll send a link. Wait a minute before trying again."}


@router.post("/verify-email", summary="Verify a teacher email using a single-use token")
def verify_email(info: VerificationSubmission):
    token_hash = hash_token(info.token)
    try:
        with get_connection() as connection:
            # Resend and verification lock the user before changing the token.
            user = connection.execute(
                """SELECT users.id FROM users JOIN teacher_email_verification_tokens v ON v.user_id = users.id
                WHERE v.token_hash = %s AND v.expires_at > now()
                AND users.teacher_email_verification_required AND users.archived_at IS NULL
                FOR NO KEY UPDATE OF users""",
                (token_hash,),
            ).fetchone()
            consumed = user and connection.execute(
                """DELETE FROM teacher_email_verification_tokens
                WHERE user_id = %s AND token_hash = %s AND expires_at > now() RETURNING user_id""",
                (user["id"], token_hash),
            ).fetchone()
            if not consumed:
                raise HTTPException(status_code=422, detail="Verification link is invalid or expired. Request a new link.")
            connection.execute("UPDATE users SET teacher_email_verification_required = FALSE WHERE id = %s",
                               (user["id"],))
    except (psycopg.Error, RuntimeError):
        raise verification_database_unavailable() from None
    return {"message": "Email verified. You can now log in."}
