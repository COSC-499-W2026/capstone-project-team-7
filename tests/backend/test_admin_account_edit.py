from uuid import uuid4

import psycopg
import pytest

import admin_account_edit
from database import get_connection
from test_student_enrollment import CODE, URL as JOIN_URL, client, enrollment_db, login

URL = "/api/admin/accounts"


def account_id(role):
    with get_connection() as db:
        return db.execute("SELECT id FROM users WHERE role = %s", (role,)).fetchone()["id"]


def test_list_includes_archived_and_classless_accounts_without_private_fields(enrollment_db, client):
    student_id = account_id("student")
    teacher_id = account_id("teacher")
    with get_connection() as db:
        db.execute("UPDATE users SET archived_at = now() WHERE id = %s", (student_id,))

    login(client, "admin")
    response = client.get(URL)

    assert response.status_code == 200
    assert response.json() == [
        {"id": str(student_id), "role": "student", "first_name": "Test", "last_name": "User", "username": "student"},
        {"id": str(teacher_id), "role": "teacher", "first_name": "Test", "last_name": "User", "username": "teacher"},
    ]


def test_edit_keeps_student_enrollment_teacher_assignment_and_sign_in(enrollment_db, client):
    login(client)
    assert client.post(JOIN_URL, json={"class_code": CODE}).status_code == 201
    student_id, teacher_id = account_id("student"), account_id("teacher")
    login(client, "admin")

    student = client.patch(f"{URL}/{student_id}", json={
        "first_name": " Alex ", "last_name": " Lee ", "username": " alexlee ",
    })
    teacher = client.patch(f"{URL}/{teacher_id}", json={"last_name": " Chen ", "username": " chen "})

    assert student.status_code == teacher.status_code == 200
    assert student.json() == {
        "id": str(student_id), "role": "student", "first_name": "Alex", "last_name": "Lee", "username": "alexlee",
    }
    assert teacher.json() == {
        "id": str(teacher_id), "role": "teacher", "first_name": "Test", "last_name": "Chen", "username": "chen",
    }
    assert client.get(URL).json() == [student.json(), teacher.json()]
    [classroom] = client.get("/api/admin/classes").json()
    assert classroom["id"] == enrollment_db
    assert classroom["teacher"]["id"] == str(teacher_id)
    assert classroom["teacher"]["last_name"] == "Chen"
    [member] = classroom["students"]
    assert member["id"] == str(student_id)
    assert (member["status"], member["username"]) == ("enrolled", "alexlee")
    login(client, "student")
    login(client, "teacher")


def test_edit_preserves_archive_state(enrollment_db, client):
    target = account_id("student")
    login(client, "admin")
    archived = client.post(f"/api/admin/students/{target}/archive")
    assert archived.status_code == 204
    edited = client.patch(f"{URL}/{target}", json={"first_name": "Alex"})
    assert edited.status_code == 200
    assert edited.json()["first_name"] == "Alex"
    with get_connection() as db:
        row = db.execute("SELECT archived_at, archived_by FROM users WHERE id = %s", (target,)).fetchone()
    assert row["archived_at"] is not None
    assert row["archived_by"] == account_id("admin")


@pytest.mark.parametrize("occupied", ["TEACHER", "ADMIN"])
def test_case_insensitive_duplicate_rejects_the_whole_edit(enrollment_db, client, occupied):
    target = account_id("student")
    login(client, "admin")
    response = client.patch(f"{URL}/{target}", json={"first_name": "Alex", "username": occupied})

    assert (response.status_code, response.json()) == (409, {"detail": "Username already in use"})
    with get_connection() as db:
        row = db.execute("SELECT first_name, username FROM users WHERE id = %s", (target,)).fetchone()
    assert row == {"first_name": "Test", "username": "student"}


def test_can_change_capitalization_of_own_existing_username(enrollment_db, client):
    login(client, "admin")
    response = client.patch(f"{URL}/{account_id('teacher')}", json={"username": "Teacher"})
    assert response.status_code == 200
    assert response.json()["username"] == "Teacher"


@pytest.mark.parametrize("body", [
    {}, {"first_name": "   "}, {"last_name": None}, {"username": "x" * 51},
    {"first_name": "Alex", "email": "new@example.com"},
    {"first_name": "Alex", "password": "new-password"},
    {"first_name": "Alex", "role": "admin"},
])
def test_cannot_edit_invalid_or_other_account_fields(enrollment_db, client, monkeypatch, body):
    target = account_id("student")
    login(client, "admin")

    def unexpected():
        pytest.fail("Invalid edits must not open an account-editing connection")

    monkeypatch.setattr(admin_account_edit, "get_connection", unexpected)
    assert client.patch(f"{URL}/{target}", json=body).status_code == 422


def test_edit_hides_admin_and_unknown_accounts(enrollment_db, client):
    login(client, "admin")
    for target in (account_id("admin"), uuid4()):
        response = client.patch(f"{URL}/{target}", json={"username": "corrected"})
        assert (response.status_code, response.json()) == (404, {"detail": "Account not found"})
    assert client.patch(f"{URL}/invalid-id", json={"username": "corrected"}).status_code == 422


@pytest.mark.parametrize("role,status,detail", [
    (None, 401, "Unauthorized"),
    ("student", 403, "Admin access required"),
    ("teacher", 403, "Admin access required"),
])
def test_only_admins_can_list_or_edit(enrollment_db, client, role, status, detail):
    if role:
        login(client, role)
    listed = client.get(URL)
    edited = client.patch(f"{URL}/{account_id('student')}", json={"username": "corrected"})
    for response in (listed, edited):
        assert (response.status_code, response.json()) == (status, {"detail": detail})


def test_database_errors_hide_private_details(enrollment_db, client, monkeypatch):
    login(client, "admin")

    def unavailable():
        raise psycopg.OperationalError("private database details")

    monkeypatch.setattr(admin_account_edit, "get_connection", unavailable)
    listed = client.get(URL)
    edited = client.patch(f"{URL}/{uuid4()}", json={"username": "corrected"})
    for response in (listed, edited):
        assert (response.status_code, response.json()) == (503, {"detail": "Database unavailable"})
