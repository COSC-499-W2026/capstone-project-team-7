"""Login, logout and the current user: start, end and read cookie sessions."""

import logging
import secrets
from datetime import timedelta
from hashlib import sha256

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict

from database import get_connection
from utils import login_limit
from utils.passwords import MAX_PASSWORD_BYTES, verify_password

router = APIRouter(prefix="/api/auth")

SESSION_COOKIE = "session"
SESSION_LIFETIME = timedelta(days=7)
GUEST_LIFETIME = timedelta(days=1)
ARCHIVED = "This account has been archived. Contact your teacher or an admin to reactivate it."

# The frontend sends each role to its own dashboard after login.
DASHBOARDS = {
    "student": "/student/dashboard",
    "teacher": "/teacher/dashboard",
    "admin": "/admin/dashboard",
}


def hash_token(token):
    return sha256(token.encode()).hexdigest()


def dashboard_for(role):
    """The role's dashboard path, or 403 instead of a crash if the role has no dashboard."""
    if role not in DASHBOARDS:
        logging.getLogger(__name__).warning("Account has unknown role %r", role)
        raise HTTPException(status_code=403, detail="This account cannot sign in")
    return DASHBOARDS[role]


class LoginRequest(BaseModel):
    email: str
    password: str


class GuestSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


@router.post("/login", summary="Log in; after 5 failed logins for an email, 429 for 15 minutes")
def login(credentials: LoginRequest, response: Response):
    key = login_limit.email_key(credentials.email)
    failed = False
    try:
        with get_connection() as connection:
            wait = login_limit.seconds_until_allowed(connection, key)
            if wait:
                raise HTTPException(
                    status_code=429,
                    detail="Too many failed logins. Please try again in 15 minutes.",
                    headers={"Retry-After": str(wait)},
                )
            user = connection.execute(
                """SELECT id, password, role, archived_at, teacher_email_verification_required
                FROM users WHERE lower(email) = lower(%s) FOR SHARE""",
                (credentials.email.strip(),),
            ).fetchone()
            # Unknown email and wrong password get the same error so emails cannot be probed.
            if (
                user is None
                or len(credentials.password.encode("utf-8")) > MAX_PASSWORD_BYTES
                or not verify_password(credentials.password, user["password"])
            ):
                # Raised after the block: raising inside it would roll the count back.
                login_limit.record_failure(connection, key)
                failed = True
            else:
                # Only reached with the right password, so it doesn't reveal which emails have accounts.
                if user.get("archived_at") is not None:
                    raise HTTPException(status_code=403, detail=ARCHIVED)
                if user.get("teacher_email_verification_required"):
                    raise HTTPException(status_code=403, detail="Verify your teacher email before logging in.")
                login_limit.clear_failures(connection, key)
                # Checked before the session is created so an unusable account gets no cookie.
                redirect_to = dashboard_for(user["role"])
                token = secrets.token_urlsafe(32)
                connection.execute(
                    "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, now() + %s)",
                    (hash_token(token), user["id"], SESSION_LIFETIME),
                )
    except (psycopg.Error, RuntimeError):
        logging.getLogger(__name__).warning("Login failed: database unavailable")
        raise HTTPException(status_code=503, detail="Database unavailable") from None

    if failed:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    set_session_cookie(response, token, SESSION_LIFETIME)
    return {"role": user["role"], "redirect_to": redirect_to}


def set_session_cookie(response, token, lifetime):
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=int(lifetime.total_seconds()),
        httponly=True,
        secure=True,
        samesite="lax",
    )


@router.post("/guest", status_code=201, summary="Start a temporary guest session")
def start_guest_session(info: GuestSessionRequest, response: Response):
    token = secrets.token_urlsafe(32)
    try:
        with get_connection() as connection:
            connection.execute(
                """INSERT INTO sessions (token_hash, guest_id, expires_at)
                VALUES (%s, gen_random_uuid(), now() + %s)""",
                (hash_token(token), GUEST_LIFETIME),
            )
    except (psycopg.Error, RuntimeError):
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    set_session_cookie(response, token, GUEST_LIFETIME)
    return {"role": "guest", "redirect_to": "/guest"}


@router.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get(SESSION_COOKIE)
    try:
        with get_connection() as connection:
            # Deleting the row invalidates the token; a missing or expired session is unauthorized.
            session = token and connection.execute(
                "DELETE FROM sessions WHERE token_hash = %s AND expires_at > now() RETURNING user_id",
                (hash_token(token),),
            ).fetchone()
    except (psycopg.Error, RuntimeError):
        logging.getLogger(__name__).warning("Logout failed: database unavailable")
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if not session:
        raise HTTPException(status_code=401, detail="Unauthorized")

    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=True, samesite="lax")
    return {"status": "logged out"}


def current_user(request: Request):
    """Dependency for protected routes: the logged-in user, or 401 "Unauthorized"."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        with get_connection() as connection:
            user = connection.execute(
                """
                SELECT COALESCE(users.id, sessions.guest_id) AS id, users.email,
                       COALESCE(users.first_name, 'Guest') AS first_name,
                       COALESCE(users.role, 'guest') AS role
                FROM sessions LEFT JOIN users ON users.id = sessions.user_id
                WHERE sessions.token_hash = %s AND sessions.expires_at > now()
                """,
                (hash_token(token),),
            ).fetchone()
    except (psycopg.Error, RuntimeError):
        logging.getLogger(__name__).warning("Session check failed: database unavailable")
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user


def require_role(role, *additional_roles):
    """Dependency for routes limited to one role: the logged-in user, or 403 "<Role> access required"."""
    def check(user=Depends(current_user)):
        if user["role"] not in (role, *additional_roles):
            raise HTTPException(status_code=403, detail=f"{role.capitalize()} access required")
        return user
    return check


# Made once so every route shares the same dependency, which tests can override.
require_student = require_role("student")
require_teacher = require_role("teacher")
require_admin = require_role("admin")
require_player = require_role("student", "guest")


@router.get("/me", summary="The logged-in user and their dashboard")
def me(user=Depends(current_user)):
    return {
        "email": user["email"],
        "first_name": user["first_name"],
        "role": user["role"],
        "redirect_to": "/guest" if user["role"] == "guest" else dashboard_for(user["role"]),
    }
