import os
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

import auth
import teacher_access
from database import get_connection
from main import app
from migrate import apply_migrations
from utils.passwords import hash_password

URL = "/api/teacher/classes"
PASSWORD = "test-password"


@pytest.fixture
def access_db(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run class access integration tests")
    schema = "access_test_" + uuid4().hex
    with psycopg.connect(url, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            connection.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
            apply_migrations(connection)
            monkeypatch.setenv("DATABASE_URL", make_conninfo(url, options=f"-c search_path={schema}"))
            with get_connection() as db:
                for role in ("teacher", "teacher2", "student", "admin"):
                    user = db.execute("""INSERT INTO users
                        (email, username, password, first_name, last_name, role)
                        VALUES (%s, %s, %s, 'Test', 'User', %s) RETURNING id""",
                        (role + "@example.com", role, hash_password(PASSWORD),
                         "teacher" if role == "teacher2" else role)).fetchone()["id"]
                    if role.startswith("teacher"):
                        db.execute("INSERT INTO teachers (user_id) VALUES (%s)", (user,))
                        classroom = db.execute("""INSERT INTO classes (teacher_id, name, language_code)
                            VALUES (%s, %s, 'fr') RETURNING id""", (user, role)).fetchone()["id"]
                        if role == "teacher":
                            own_class = str(classroom)
            yield own_class
        finally:
            connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture
def client():
    # HTTPS allows TestClient to send the login endpoint's Secure cookie.
    with TestClient(app, base_url="https://testserver") as client:
        yield client


def login(client, role="teacher"):
    response = client.post("/api/auth/login", json={"email": role + "@example.com", "password": PASSWORD})
    assert response.status_code == 200, response.text


def test_teacher_lists_only_assigned_classes(access_db, client):
    login(client)
    response = client.get(URL)
    assert response.status_code == 200
    assert len(response.json()) == 1
    classroom = response.json()[0]
    assert classroom == {"id": access_db, "name": "teacher", "language_code": "fr",
                         "class_code": classroom["class_code"], "archived_at": None}
    assert len(classroom["class_code"]) == 12


def test_teacher_reads_assigned_class(access_db, client):
    login(client)
    response = client.get(URL + "/" + access_db)
    assert response.status_code == 200
    listed = client.get(URL).json()[0]
    listed.pop("archived_at")
    assert response.json() == listed


def test_teacher_still_lists_an_archived_class(access_db, client):
    with get_connection() as db:
        db.execute("UPDATE classes SET archived_at = now() WHERE id = %s", (access_db,))
    login(client)
    [classroom] = client.get(URL).json()
    assert classroom["id"] == access_db and classroom["archived_at"] is not None


def test_teacher_without_classes_gets_empty_list(access_db, client):
    login(client)
    with get_connection() as db:
        db.execute("DELETE FROM classes WHERE id = %s", (access_db,))
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("suffix", ["", "/00000000-0000-0000-0000-000000000000"])
@pytest.mark.parametrize("role,status", [(None, 401), ("student", 403), ("admin", 403)])
def test_requires_teacher_session(access_db, client, suffix, role, status):
    if role:
        login(client, role)
    assert client.get(URL + suffix).status_code == status


def test_other_teacher_and_missing_class_are_hidden(access_db, client):
    login(client, "teacher2")
    for class_id in (access_db, str(uuid4())):
        response = client.get(URL + "/" + class_id)
        assert response.status_code == 404
        assert response.json() == {"detail": "Class not found"}


@pytest.mark.parametrize("expired", [False, True])
def test_invalid_or_expired_session(access_db, client, expired):
    login(client)
    with get_connection() as db:
        db.execute("UPDATE sessions SET expires_at = now() - interval '1 second'" if expired else "DELETE FROM sessions")
    assert client.get(URL).status_code == 401


def test_database_failure_is_safe(client, monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("private database details")
    monkeypatch.setattr(auth, "get_connection", unavailable)
    client.cookies.set("session", "test-token")
    response = client.get(URL)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_teacher_creates_class(access_db, client):
    login(client, "teacher2")
    response = client.post(URL, json={"name": "  French 101  ", "language_code": "fr"})
    assert response.status_code == 201
    classroom = response.json()
    assert classroom == {"id": classroom["id"], "name": "French 101", "language_code": "fr",
                         "class_code": classroom["class_code"]}
    assert len(classroom["class_code"]) == 12
    assert {**classroom, "archived_at": None} in client.get(URL).json()


@pytest.mark.parametrize("body", [
    {"name": "   ", "language_code": "fr"},
    {"language_code": "fr"},
    {"name": "French 101"},
    {"name": "French 101", "language_code": "xx"},
    {"name": "French 101", "language_code": "toolong"},
])
def test_create_class_rejects_bad_input(access_db, client, body):
    login(client)
    assert client.post(URL, json=body).status_code == 422
    assert len(client.get(URL).json()) == 1


@pytest.mark.parametrize("role,status", [(None, 401), ("student", 403), ("admin", 403)])
def test_create_class_requires_teacher(access_db, client, role, status):
    if role:
        login(client, role)
    assert client.post(URL, json={"name": "French 101", "language_code": "fr"}).status_code == status
    with get_connection() as db:
        assert db.execute("SELECT count(*) AS n FROM classes").fetchone()["n"] == 2


def test_create_class_database_failure_is_safe(client, monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("private database details")
    # The session check runs through auth.current_user.
    monkeypatch.setattr(auth, "get_connection", unavailable)
    client.cookies.set("session", "test-token")
    response = client.post(URL, json={"name": "French 101", "language_code": "fr"})
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_create_class_insert_failure_is_safe(access_db, client, monkeypatch):
    login(client)
    def unavailable():
        raise psycopg.OperationalError("private database details")
    monkeypatch.setattr(teacher_access, "get_connection", unavailable)
    response = client.post(URL, json={"name": "French 101", "language_code": "fr"})
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


@pytest.mark.parametrize("suffix", ["", "/00000000-0000-0000-0000-000000000000"])
def test_class_read_failure_is_safe(access_db, client, monkeypatch, suffix):
    login(client)
    def unavailable():
        raise psycopg.OperationalError("private connection details")
    monkeypatch.setattr(teacher_access, "get_connection", unavailable)
    response = client.get(URL + suffix)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
