import os
from hashlib import sha256
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

import auth
from database import get_connection
from main import app
from utils.passwords import hash_password

client = TestClient(app)

PASSWORD = "correct-password"
HASHED = hash_password(PASSWORD)


class FakeConnection:
    """Stands in for get_connection(); returns `user` for the lookup and records session inserts and deletes."""

    def __init__(self, user, wait=0):
        self.user = user
        self.wait = wait
        self.sessions = []
        self.deleted = []
        self.failures = []
        self.cleared = []
        self.query = ""

    def __call__(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def execute(self, query, params):
        self.query = query
        if query.startswith("INSERT INTO sessions"):
            self.sessions.append(params)
        elif query.startswith("DELETE FROM sessions"):
            self.deleted.append(params)
        elif query.startswith("INSERT INTO login_failures"):
            self.failures.append(params[0])
        elif query.startswith("DELETE FROM login_failures WHERE email_hash"):
            self.cleared.append(params[0])
        return self

    def fetchone(self):
        if self.query.startswith("SELECT CEIL"):
            return {"seconds": self.wait} if self.wait else None
        return self.user


def login(email="user@example.com", password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


@pytest.mark.parametrize("role", ["student", "teacher", "admin"])
def test_correct_password_creates_session_and_returns_dashboard(monkeypatch, role):
    connection = FakeConnection({"id": uuid4(), "password": HASHED, "role": role})
    monkeypatch.setattr(auth, "get_connection", connection)

    response = login()

    assert response.status_code == 200
    assert response.json() == {"role": role, "redirect_to": auth.DASHBOARDS[role]}
    token = response.cookies[auth.SESSION_COOKIE]
    # Only the hash of the cookie token is stored.
    assert connection.sessions[0][0] == sha256(token.encode()).hexdigest()
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "secure" in cookie


def test_wrong_password_is_rejected_without_session(monkeypatch):
    connection = FakeConnection({"id": uuid4(), "password": HASHED, "role": "student"})
    monkeypatch.setattr(auth, "get_connection", connection)

    response = login(password="wrong-password")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}
    assert connection.sessions == []
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("password,status,detail", [
    ("wrong-password", 401, "Invalid credentials"),
    (PASSWORD, 403, auth.ARCHIVED),
], ids=["wrong-password", "right-password"])
def test_archived_account_cannot_log_in(monkeypatch, password, status, detail):
    connection = FakeConnection({"id": uuid4(), "password": HASHED, "role": "student", "archived_at": "2026-01-01"})
    monkeypatch.setattr(auth, "get_connection", connection)

    response = login(password=password)

    assert (response.status_code, response.json()) == (status, {"detail": detail})
    assert connection.sessions == []
    assert "set-cookie" not in response.headers


def test_unknown_email_gets_same_error_as_wrong_password(monkeypatch):
    connection = FakeConnection(None)
    monkeypatch.setattr(auth, "get_connection", connection)

    response = login(email="nobody@example.com")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}
    assert connection.sessions == []


def test_password_over_bcrypt_limit_is_rejected(monkeypatch):
    # The stored hash matches the first 72 bytes, so bcrypt truncation alone would let this in.
    long_password = "a" * (auth.MAX_PASSWORD_BYTES + 1)
    connection = FakeConnection({"id": uuid4(), "password": hash_password(long_password[:-1]), "role": "student"})
    monkeypatch.setattr(auth, "get_connection", connection)

    response = login(password=long_password)

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid credentials"}
    assert connection.sessions == []


@pytest.mark.parametrize("body", [{}, {"email": "user@example.com"}, {"password": PASSWORD}])
def test_missing_fields_are_rejected(body):
    assert client.post("/api/auth/login", json=body).status_code == 422


@pytest.mark.parametrize("error", [RuntimeError("missing URL"), psycopg.OperationalError("connection failed")])
def test_database_unavailable_returns_503(monkeypatch, error):
    def unavailable():
        raise error

    monkeypatch.setattr(auth, "get_connection", unavailable)
    response = login()
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def logout(token="session-token"):
    # Sent as a header because the secure cookie is not resent to TestClient's http:// base URL.
    return client.post("/api/auth/logout", headers={"Cookie": f"{auth.SESSION_COOKIE}={token}"})


def test_logout_deletes_session_and_clears_cookie(monkeypatch):
    connection = FakeConnection({"user_id": uuid4()})
    monkeypatch.setattr(auth, "get_connection", connection)

    response = logout()

    assert response.status_code == 200
    assert connection.deleted == [(sha256(b"session-token").hexdigest(),)]
    assert response.headers["set-cookie"].startswith(f'{auth.SESSION_COOKIE}=""')


def test_logout_with_invalidated_token_is_unauthorized(monkeypatch):
    monkeypatch.setattr(auth, "get_connection", FakeConnection(None))

    response = logout()

    assert response.status_code == 401
    assert response.json() == {"detail": "Unauthorized"}


def test_logout_without_cookie_is_unauthorized(monkeypatch):
    # Sends a logout request with no cookie and checks for 401 and nothing deleted
    connection = FakeConnection({"user_id": uuid4()})
    monkeypatch.setattr(auth, "get_connection", connection)

    response = client.post("/api/auth/logout")

    assert response.status_code == 401
    assert response.json() == {"detail": "Unauthorized"}
    assert connection.deleted == []


def test_logout_database_unavailable_returns_503(monkeypatch):
    #makes database conn fail and checks for 503
    def unavailable():
        raise psycopg.OperationalError("connection failed")

    monkeypatch.setattr(auth, "get_connection", unavailable)
    response = logout()
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def me(token="session-token"):
    return client.get("/api/auth/me", headers={"Cookie": f"{auth.SESSION_COOKIE}={token}"})


@pytest.mark.parametrize("role", ["student", "teacher", "admin"])
def test_me_with_valid_session_returns_user(monkeypatch, role):
    # The fake row carries a hash to prove the endpoint picks fields rather than echoing the row.
    user = {"id": uuid4(), "email": "user@example.com", "first_name": "Ada", "role": role, "password": HASHED}
    monkeypatch.setattr(auth, "get_connection", FakeConnection(user))

    response = me()

    assert response.status_code == 200
    assert response.json() == {
        "email": "user@example.com",
        "first_name": "Ada",
        "role": role,
        "redirect_to": auth.DASHBOARDS[role],
    }
    assert HASHED not in response.text #also checks that password not in response


def test_login_with_unknown_role_is_refused_without_session(monkeypatch):
    connection = FakeConnection({"id": uuid4(), "password": HASHED, "role": "guest"})
    monkeypatch.setattr(auth, "get_connection", connection)

    response = login()

    assert response.status_code == 403
    assert response.json() == {"detail": "This account cannot sign in"}
    assert connection.sessions == []
    assert "set-cookie" not in response.headers


def test_me_with_unknown_role_is_refused(monkeypatch):
    user = {"id": uuid4(), "email": "user@example.com", "first_name": "Ada", "role": "unknown"}
    monkeypatch.setattr(auth, "get_connection", FakeConnection(user))

    response = me()

    assert response.status_code == 403
    assert response.json() == {"detail": "This account cannot sign in"}


def test_me_without_cookie_is_unauthorized(monkeypatch):
    def not_called():
        raise AssertionError("no cookie should not reach the database")

    monkeypatch.setattr(auth, "get_connection", not_called)

    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Unauthorized"}


def test_me_with_unknown_or_expired_session_is_unauthorized(monkeypatch):
    # The query filters out expired and deleted sessions, so the database returns no row.
    monkeypatch.setattr(auth, "get_connection", FakeConnection(None))

    response = me()

    assert response.status_code == 401
    assert response.json() == {"detail": "Unauthorized"}


def test_me_database_unavailable_returns_503(monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("connection failed")

    monkeypatch.setattr(auth, "get_connection", unavailable)
    response = me()
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


@pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL is not configured")
def test_login_against_database():
    email = uuid4().hex + "@Example.com"
    with get_connection() as connection:
        user_id = connection.execute('''
            INSERT INTO users (email, username, password, first_name, last_name, role)
            VALUES (%s, %s, %s, 'Test', 'User', 'teacher') RETURNING id
        ''', (email, uuid4().hex, HASHED)).fetchone()["id"]
    try:
        assert login(email=email.upper(), password="wrong-password").status_code == 401
        response = login(email=email.upper())
        assert response.status_code == 200
        assert response.json()["redirect_to"] == "/teacher/dashboard"
        with get_connection() as connection:
            sessions = connection.execute(
                "SELECT token_hash FROM sessions WHERE user_id = %s", (user_id,)
            ).fetchall()
        token = response.cookies[auth.SESSION_COOKIE]
        assert sessions == [{"token_hash": sha256(token.encode()).hexdigest()}]
        assert logout(token).status_code == 200
        assert logout(token).status_code == 401
    finally:
        with get_connection() as connection:
            connection.execute("DELETE FROM users WHERE id = %s", (user_id,))


@pytest.mark.skipif(not os.getenv("DATABASE_URL"), reason="DATABASE_URL is not configured")
def test_me_against_database():
    email = uuid4().hex + "@example.com"
    with get_connection() as connection:
        user_id = connection.execute('''
            INSERT INTO users (email, username, password, first_name, last_name, role)
            VALUES (%s, %s, %s, 'Test', 'User', 'student') RETURNING id
        ''', (email, uuid4().hex, HASHED)).fetchone()["id"]
        connection.execute(
            "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (%s, %s, now() - interval '1 second')",
            (sha256(b"expired-token").hexdigest(), user_id),
        )
    try:
        assert me("expired-token").status_code == 401

        token = login(email=email).cookies[auth.SESSION_COOKIE]
        response = me(token)
        assert response.status_code == 200
        assert response.json() == {
            "email": email,
            "first_name": "Test",
            "role": "student",
            "redirect_to": "/student/dashboard",
        }
        assert HASHED not in response.text

        assert logout(token).status_code == 200
        assert me(token).status_code == 401
    finally:
        with get_connection() as connection:
            connection.execute("DELETE FROM users WHERE id = %s", (user_id,))
