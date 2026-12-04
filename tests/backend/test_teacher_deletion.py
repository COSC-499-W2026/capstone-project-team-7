from uuid import uuid4

import pytest

import auth
import teacher_deletion
from database import get_connection
from test_student_deletion import account
from test_student_enrollment import PASSWORD, client, enrollment_db, login

URL = "/api/admin/teachers/{}/{}"


def change_teacher(client, user_id, action):
    login(client, "admin")
    return client.post(URL.format(user_id, action))


def archive_class(class_id):
    with get_connection() as db:
        db.execute("UPDATE classes SET archived_at = now() WHERE id = %s", (class_id,))


def test_teacher_with_an_active_class_is_not_archived(enrollment_db, client):
    response = change_teacher(client, account("teacher")["id"], "archive")
    assert (response.status_code, response.json()) == (409, {"detail": "Reassign or archive this teacher's classes first"})
    assert account("teacher")["archived_at"] is None


def test_archived_teacher_keeps_their_class_and_can_return(enrollment_db, client):
    teacher = account("teacher")["id"]
    archive_class(enrollment_db)
    login(client, "teacher")

    assert change_teacher(client, teacher, "archive").status_code == 204
    assert account("teacher")["archived_by"] == account("admin")["id"]
    with get_connection() as db:
        assert db.execute("SELECT count(*) AS n FROM sessions WHERE user_id = %s", (teacher,)).fetchone()["n"] == 0
        assert db.execute("SELECT teacher_id FROM classes WHERE id = %s", (enrollment_db,)).fetchone()["teacher_id"] == teacher
    response = client.post("/api/auth/login", json={"email": "teacher@example.com", "password": PASSWORD})
    assert (response.status_code, response.json()) == (403, {"detail": auth.ARCHIVED})

    assert change_teacher(client, teacher, "unarchive").status_code == 204
    assert (account("teacher")["archived_at"], account("teacher")["archived_by"]) == (None, None)
    login(client, "teacher")


def test_archiving_twice_or_unarchiving_an_active_teacher_conflicts(enrollment_db, client):
    teacher = account("teacher")["id"]
    response = change_teacher(client, teacher, "unarchive")
    assert (response.status_code, response.json()) == (409, {"detail": "Teacher is not archived"})
    archive_class(enrollment_db)
    assert change_teacher(client, teacher, "archive").status_code == 204
    response = change_teacher(client, teacher, "archive")
    assert (response.status_code, response.json()) == (409, {"detail": "Teacher is already archived"})


@pytest.mark.parametrize("action", ["archive", "unarchive"])
@pytest.mark.parametrize("username", ["student", "admin", None])
def test_only_teacher_accounts_are_found(enrollment_db, client, action, username):
    user_id = account(username)["id"] if username else uuid4()
    response = change_teacher(client, user_id, action)
    assert (response.status_code, response.json()) == (404, {"detail": "Teacher not found"})


@pytest.mark.parametrize("action", ["archive", "unarchive"])
@pytest.mark.parametrize("role,status", [(None, 401), ("student", 403), ("teacher", 403)])
def test_requires_admin(enrollment_db, client, action, role, status):
    if role:
        login(client, role)
    assert client.post(URL.format(account("teacher")["id"], action)).status_code == status


def test_database_failure_returns_503(enrollment_db, client, monkeypatch):
    def unavailable():
        raise RuntimeError("DATABASE_URL is missing")

    login(client, "admin")
    monkeypatch.setattr(teacher_deletion, "get_connection", unavailable)
    assert client.post(URL.format(uuid4(), "archive")).status_code == 503
