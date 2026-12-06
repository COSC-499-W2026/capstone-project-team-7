from hashlib import sha256
from unittest.mock import MagicMock

import psycopg
import pytest
from fastapi.testclient import TestClient

import teacher_signup
import teacher_verification
from database import get_connection
from main import app
from test_teacher_signup import INFO, signup_database
from utils import mail
from utils.passwords import hash_password

VERIFY = "/api/auth/teacher/verify-email"
RESEND = "/api/auth/teacher/resend-verification"


@pytest.fixture
def pending_teacher(signup_database, monkeypatch):
    sent = []

    def send(email, token):
        sent.append((email, token))

    monkeypatch.setattr(teacher_signup, "send_teacher_verification_email", send)
    monkeypatch.setattr(teacher_verification, "send_teacher_verification_email", send)
    with get_connection() as connection:
        connection.execute("INSERT INTO authorized_teacher_emails (email) VALUES (%s)", (INFO["email"],))
    with TestClient(app, base_url="https://testserver") as client:
        response = client.post("/api/auth/teacher/signup", json=INFO)
        assert response.status_code == 201
        assert len(sent) == 1
        assert sent[0][0] == INFO["email"]
        assert sent[0][1] not in response.text
        yield client, sent


def test_only_verified_teacher_can_log_in(pending_teacher):
    client, sent = pending_teacher
    token = sent[0][1]
    credentials = {"email": INFO["email"], "password": INFO["password"]}
    with get_connection() as connection:
        stored = connection.execute("SELECT token_hash FROM teacher_email_verification_tokens").fetchone()
    assert stored["token_hash"] == sha256(token.encode()).hexdigest()

    assert client.post("/api/auth/login", json={**credentials, "password": "incorrect"}).status_code == 401
    blocked = client.post("/api/auth/login", json=credentials)
    assert blocked.status_code == 403
    assert "set-cookie" not in blocked.headers
    assert client.post(VERIFY, json={"token": "unknown"}).status_code == 422
    response = client.post(VERIFY, json={"token": token})
    assert response.status_code == 200
    assert "set-cookie" not in response.headers
    assert client.post(VERIFY, json={"token": token}).status_code == 422
    assert client.post("/api/auth/login", json=credentials).status_code == 200


def test_resend_replaces_expired_token_and_limits_repeats(pending_teacher):
    client, sent = pending_teacher
    email = {"email": f" {INFO['email'].upper()} "}
    response = client.post(RESEND, json=email)
    assert response.status_code == 200
    assert len(sent) == 1
    assert client.post(RESEND, json={"email": "unknown@example.com"}).json() == response.json()
    with get_connection() as connection:
        connection.execute(
            """UPDATE teacher_email_verification_tokens
            SET created_at = now() - interval '25 hours', expires_at = now() - interval '1 hour'"""
        )
    assert client.post(VERIFY, json={"token": sent[0][1]}).status_code == 422
    assert client.post(RESEND, json=email).json() == response.json()
    assert len(sent) == 2
    assert client.post(VERIFY, json={"token": sent[0][1]}).status_code == 422
    assert client.post(VERIFY, json={"token": sent[1][1]}).status_code == 200
    assert client.post(RESEND, json=email).json() == response.json()
    assert len(sent) == 2


def test_existing_teacher_can_still_log_in(signup_database):
    with get_connection() as connection:
        user = connection.execute(
            """INSERT INTO users (email, username, password, first_name, last_name, role)
            VALUES (%s, %s, %s, %s, %s, 'teacher') RETURNING id""",
            (INFO["email"], INFO["username"], hash_password(INFO["password"]), INFO["first_name"], INFO["last_name"]),
        ).fetchone()
        connection.execute("INSERT INTO teachers (user_id) VALUES (%s)", (user["id"],))
    with TestClient(app) as client:
        response = client.post("/api/auth/login", json={"email": INFO["email"], "password": INFO["password"]})
    assert response.status_code == 200


@pytest.mark.parametrize("path,body", [(VERIFY, {"token": ""}), (RESEND, {"email": "invalid"})])
def test_invalid_verification_input_does_not_open_database(monkeypatch, path, body):
    def unexpected():
        pytest.fail("Invalid requests should not open a connection")

    monkeypatch.setattr(teacher_verification, "get_connection", unexpected)
    with TestClient(app) as client:
        assert client.post(path, json=body).status_code == 422


@pytest.mark.parametrize("path,body", [(VERIFY, {"token": "token"}), (RESEND, {"email": "teacher@example.com"})])
def test_verification_database_failure_is_safe(monkeypatch, path, body):
    def unavailable():
        raise psycopg.OperationalError("private database details")

    monkeypatch.setattr(teacher_verification, "get_connection", unavailable)
    with TestClient(app) as client:
        response = client.post(path, json=body)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_verification_email_contains_a_link_with_a_fragment(monkeypatch):
    smtp = MagicMock()
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", smtp)
    monkeypatch.setenv("SMTP_USERNAME", "project@example.com")
    monkeypatch.setenv("SMTP_APP_PASSWORD", "test-password")
    monkeypatch.setenv("FRONTEND_URL", "https://game.example/")
    mail.send_teacher_verification_email(INFO["email"], "test-token")
    message = smtp.return_value.__enter__.return_value.send_message.call_args.args[0]
    assert message["To"] == INFO["email"]
    assert "https://game.example/verify-teacher-email#token=test-token" in message.get_content()
