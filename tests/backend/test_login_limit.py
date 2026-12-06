import os
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

import auth
from database import get_connection
from main import app
from migrate import apply_migrations
from test_auth import HASHED, PASSWORD, FakeConnection
from utils import login_limit
from utils.passwords import hash_password

client = TestClient(app, base_url="https://testserver")
TOO_MANY = "Too many failed logins. Please try again in 15 minutes."


def login(email="user@example.com", password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def student(**overrides):
    return {"id": uuid4(), "password": HASHED, "role": "student", **overrides}


def test_email_key_ignores_case_and_spacing():
    assert login_limit.email_key(" Ada@Example.com ") == login_limit.email_key("ada@example.com")
    assert login_limit.email_key("ada@example.com") != login_limit.email_key("ben@example.com")
    assert "ada" not in login_limit.email_key("ada@example.com")


def test_wrong_password_is_counted_against_the_email(monkeypatch):
    connection = FakeConnection(student())
    monkeypatch.setattr(auth, "get_connection", connection)

    assert login(email=" User@Example.com ", password="wrong-password").status_code == 401

    assert connection.failures == [login_limit.email_key("user@example.com")]
    assert connection.cleared == []


def test_unknown_email_is_counted_too(monkeypatch):
    connection = FakeConnection(None)
    monkeypatch.setattr(auth, "get_connection", connection)

    assert login(email="nobody@example.com").status_code == 401

    assert connection.failures == [login_limit.email_key("nobody@example.com")]


def test_successful_login_clears_the_count(monkeypatch):
    connection = FakeConnection(student())
    monkeypatch.setattr(auth, "get_connection", connection)

    assert login().status_code == 200

    assert connection.cleared == [login_limit.email_key("user@example.com")]
    assert connection.failures == []


@pytest.mark.parametrize("user", [student(), None])
def test_limited_email_gets_429_even_with_the_right_password(monkeypatch, user):
    connection = FakeConnection(user, wait=600)
    monkeypatch.setattr(auth, "get_connection", connection)

    response = login()

    assert response.status_code == 429
    assert response.json() == {"detail": TOO_MANY}
    assert response.headers["retry-after"] == "600"
    assert connection.sessions == [] and "set-cookie" not in response.headers
    # A refused attempt is not counted again.
    assert connection.failures == []


@pytest.mark.parametrize("error", [RuntimeError("missing URL"), psycopg.OperationalError("connection failed")])
def test_database_failure_while_checking_the_limit_returns_503(monkeypatch, error):
    def unavailable():
        raise error

    monkeypatch.setattr(auth, "get_connection", unavailable)
    response = login()
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


@pytest.fixture
def login_db(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run login limit integration tests")
    schema = "login_limit_test_" + uuid4().hex
    with psycopg.connect(url, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            connection.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
            apply_migrations(connection)
            monkeypatch.setenv("DATABASE_URL", make_conninfo(url, options=f"-c search_path={schema}"))
            with get_connection() as db:
                for name in ("ada", "ben"):
                    db.execute("""INSERT INTO users (email, username, password, first_name, last_name, role)
                        VALUES (%s, %s, %s, 'Test', 'User', 'student')""",
                        (name + "@example.com", name, hash_password(PASSWORD)))
            yield
        finally:
            connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def fail(email, times):
    for _ in range(times):
        assert login(email=email, password="wrong-password").status_code == 401


def session_count():
    with get_connection() as db:
        return db.execute("SELECT count(*) AS n FROM sessions").fetchone()["n"]


def test_fifth_failure_is_still_401_and_the_sixth_try_is_limited(login_db):
    fail("ada@example.com", login_limit.MAX_FAILURES)

    response = login(email="ada@example.com")

    assert response.status_code == 429
    assert response.json() == {"detail": TOO_MANY}
    assert 0 < int(response.headers["retry-after"]) <= 15 * 60
    assert session_count() == 0


def test_four_failures_then_the_right_password_logs_in_and_resets(login_db):
    fail("ada@example.com", login_limit.MAX_FAILURES - 1)

    assert login(email="ada@example.com").status_code == 200

    fail("ada@example.com", login_limit.MAX_FAILURES)
    assert login(email="ada@example.com").status_code == 429


def test_limit_is_per_email_and_ignores_case_and_spacing(login_db):
    fail(" ADA@example.com ", login_limit.MAX_FAILURES)

    assert login(email="ada@example.com").status_code == 429
    assert login(email="ben@example.com").status_code == 200


def test_unknown_email_is_limited_the_same_way(login_db):
    fail("nobody@example.com", login_limit.MAX_FAILURES)

    response = login(email="nobody@example.com")

    assert response.status_code == 429
    assert response.json() == {"detail": TOO_MANY}


def test_login_works_again_once_the_failures_are_old(login_db):
    fail("ada@example.com", login_limit.MAX_FAILURES)
    with get_connection() as db:
        db.execute("UPDATE login_failures SET failed_at = ARRAY(SELECT t - interval '16 minutes' FROM unnest(failed_at) AS t)")

    assert login(email="ada@example.com").status_code == 200


def test_expired_rows_of_other_emails_are_removed(login_db):
    fail("ada@example.com", login_limit.MAX_FAILURES)
    with get_connection() as db:
        db.execute("UPDATE login_failures SET failed_at = ARRAY(SELECT t - interval '16 minutes' FROM unnest(failed_at) AS t)")

    fail("ben@example.com", 1)

    with get_connection() as db:
        rows = db.execute("SELECT cardinality(failed_at) AS n FROM login_failures").fetchall()
    # Ada's expired row is removed by the next failure; Ben has one.
    assert rows == [{"n": 1}]
