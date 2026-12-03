from uuid import uuid4

import pytest

from database import get_connection
from test_student_enrollment import CODE, URL as JOIN_URL, client, enrollment_db, login

URL = "/api/admin/classes/{}/{}"


def change(client, class_id, action, role="admin"):
    login(client, role)
    return client.post(URL.format(class_id, action))


def enrollments():
    with get_connection() as db:
        return db.execute("SELECT student_id, status, unenrolled_at FROM class_enrollments").fetchall()


def test_archive_and_unarchive_change_nothing_else(enrollment_db, client):
    login(client)
    assert client.post(JOIN_URL, json={"class_code": CODE}).status_code == 201
    before = enrollments()

    response = change(client, enrollment_db, "archive")
    assert response.status_code == 200
    assert response.json()["id"] == enrollment_db and response.json()["archived_at"] is not None
    assert enrollments() == before

    response = change(client, enrollment_db, "unarchive")
    assert response.status_code == 200
    assert response.json() == {"id": enrollment_db, "archived_at": None}
    assert enrollments() == before


def test_archived_class_code_is_refused_until_unarchived(enrollment_db, client):
    assert change(client, enrollment_db, "archive").status_code == 200
    login(client)
    response = client.post(JOIN_URL, json={"class_code": CODE})
    assert (response.status_code, response.json()) == (404, {"detail": "Class not found"})
    assert change(client, enrollment_db, "unarchive").status_code == 200
    login(client)
    assert client.post(JOIN_URL, json={"class_code": CODE}).status_code == 201


def test_archiving_twice_or_unarchiving_an_active_class_conflicts(enrollment_db, client):
    response = change(client, enrollment_db, "unarchive")
    assert (response.status_code, response.json()) == (409, {"detail": "Class is not archived"})
    assert change(client, enrollment_db, "archive").status_code == 200
    response = change(client, enrollment_db, "archive")
    assert (response.status_code, response.json()) == (409, {"detail": "Class is already archived"})


def test_class_with_archived_teacher_cannot_be_unarchived(enrollment_db, client):
    assert change(client, enrollment_db, "archive").status_code == 200
    with get_connection() as db:
        db.execute("UPDATE users SET archived_at = now() WHERE username = 'teacher'")
    response = change(client, enrollment_db, "unarchive")
    assert (response.status_code, response.json()) == (409, {"detail": "Un-archive or reassign the teacher first"})


@pytest.mark.parametrize("action", ["archive", "unarchive"])
def test_unknown_class_is_not_found(enrollment_db, client, action):
    response = change(client, uuid4(), action)
    assert (response.status_code, response.json()) == (404, {"detail": "Class not found"})


@pytest.mark.parametrize("action", ["archive", "unarchive"])
@pytest.mark.parametrize("role,status", [(None, 401), ("student", 403), ("teacher", 403)])
def test_requires_admin(enrollment_db, client, action, role, status):
    if role:
        login(client, role)
    assert client.post(URL.format(enrollment_db, action)).status_code == status
