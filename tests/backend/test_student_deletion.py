from uuid import uuid4

import pytest

import auth
import student_deletion
from database import get_connection
from test_student_enrollment import PASSWORD, client, enrollment_db, login

URL = "/api/admin/students/{}/{}"


def account(username):
    with get_connection() as db:
        return db.execute("SELECT id, archived_at, archived_by FROM users WHERE username = %s", (username,)).fetchone()


def change(client, user_id, action):
    login(client, "admin")
    return client.post(URL.format(user_id, action))


def student_login(client):
    return client.post("/api/auth/login", json={"email": "student@example.com", "password": PASSWORD})


def test_archived_student_keeps_their_game_and_can_return(enrollment_db, client):
    student = account("student")["id"]
    with get_connection() as db:
        db.execute("INSERT INTO class_enrollments (class_id, student_id) VALUES (%s, %s)", (enrollment_db, student))
        game = db.execute("""INSERT INTO game_sessions (student_id, language_code, difficulty, points, finished_at)
            VALUES (%s, 'fr', 'basic', 100, now()) RETURNING id""", (student,)).fetchone()["id"]
    login(client)

    assert change(client, student, "archive").status_code == 204
    assert account("student")["archived_by"] == account("admin")["id"]
    with get_connection() as db:
        assert db.execute("SELECT count(*) AS n FROM sessions WHERE user_id = %s", (student,)).fetchone()["n"] == 0
        assert db.execute("SELECT points FROM game_sessions WHERE id = %s", (game,)).fetchone()["points"] == 100
        assert db.execute("SELECT status FROM class_enrollments WHERE student_id = %s",
                          (student,)).fetchone()["status"] == "enrolled"
    response = student_login(client)
    assert (response.status_code, response.json()) == (403, {"detail": auth.ARCHIVED})

    assert change(client, student, "unarchive").status_code == 204
    assert {key: account("student")[key] for key in ("archived_at", "archived_by")} == {
        "archived_at": None, "archived_by": None}
    assert student_login(client).status_code == 200


def test_archiving_twice_or_unarchiving_an_active_student_conflicts(enrollment_db, client):
    student = account("student")["id"]
    response = change(client, student, "unarchive")
    assert (response.status_code, response.json()) == (409, {"detail": "Student is not archived"})
    assert change(client, student, "archive").status_code == 204
    response = change(client, student, "archive")
    assert (response.status_code, response.json()) == (409, {"detail": "Student is already archived"})


@pytest.mark.parametrize("action", ["archive", "unarchive"])
@pytest.mark.parametrize("username", ["teacher", "admin", None])
def test_only_student_accounts_are_found(enrollment_db, client, action, username):
    user_id = account(username)["id"] if username else uuid4()
    response = change(client, user_id, action)
    assert (response.status_code, response.json()) == (404, {"detail": "Student not found"})
    assert username is None or account(username)["archived_at"] is None


@pytest.mark.parametrize("action", ["archive", "unarchive"])
@pytest.mark.parametrize("role,status", [(None, 401), ("student", 403), ("teacher", 403)])
def test_requires_admin(enrollment_db, client, action, role, status):
    if role:
        login(client, role)
    assert client.post(URL.format(account("student")["id"], action)).status_code == status
    assert account("student")["archived_at"] is None


def test_database_failure_returns_503(enrollment_db, client, monkeypatch):
    def unavailable():
        raise RuntimeError("DATABASE_URL is missing")

    login(client, "admin")
    monkeypatch.setattr(student_deletion, "get_connection", unavailable)
    assert client.post(URL.format(uuid4(), "archive")).status_code == 503
