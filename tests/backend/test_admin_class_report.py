import csv
import io
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import psycopg
import pytest

import admin_classes
from database import get_connection
from test_teacher_access import access_db, client, login
from test_teacher_report import add_game, report_db

URL = "/api/admin/classes/{}/report"
CSV_URL = URL + ".csv"
TEACHER_URL = "/api/teacher/classes/{}/report"


def test_json_matches_teacher_report_and_survives_archiving(report_db, client):
    class_id, _ = report_db
    login(client)
    teacher_report = client.get(TEACHER_URL.format(class_id))
    assert teacher_report.status_code == 200

    login(client, "admin")
    active_report = client.get(URL.format(class_id))
    assert active_report.status_code == 200
    assert active_report.json() == teacher_report.json()
    assert [(row["username"], row["total_points"]) for row in active_report.json()["students"]] == [
        ("zoe", 0), ("amir", 300),
    ]
    assert active_report.json()["hardest_levels"]["most_skipped"][0] == {
        "building": "EME", "room_number": "103", "difficulty": "basic", "count": 1,
    }

    archived = client.post(f"/api/admin/classes/{class_id}/archive")
    assert archived.status_code == 200
    assert archived.json()["archived_at"] is not None
    archived_report = client.get(URL.format(class_id))
    assert archived_report.status_code == 200
    assert archived_report.json() == active_report.json()


def test_csv_matches_teacher_export_and_survives_archiving(report_db, client):
    class_id, _ = report_db
    with get_connection() as connection:
        connection.execute("UPDATE classes SET name = %s WHERE id = %s", ("French / Section A", class_id))

    login(client)
    teacher_csv = client.get(TEACHER_URL.format(class_id) + ".csv")
    assert teacher_csv.status_code == 200

    login(client, "admin")
    active_csv = client.get(CSV_URL.format(class_id))
    assert active_csv.status_code == 200
    assert active_csv.content == teacher_csv.content
    assert active_csv.headers["content-type"].startswith("text/csv")
    today = datetime.now(ZoneInfo("America/Vancouver")).date()
    assert active_csv.headers["content-disposition"] == f'attachment; filename="French-Section-A-report-{today}.csv"'
    rows = list(csv.reader(io.StringIO(active_csv.text)))
    assert rows[1][:3] == ["Zoe Adams", "zoe", "0"]
    assert rows[2][:3] == ["Amir Young", "amir", "300"]
    assert ["Most skipped levels"] in rows
    assert ["Most replayed levels"] in rows
    assert ["Most attempts levels"] in rows

    archived = client.post(f"/api/admin/classes/{class_id}/archive")
    assert archived.status_code == 200
    assert archived.json()["archived_at"] is not None
    archived_csv = client.get(CSV_URL.format(class_id))
    assert archived_csv.status_code == 200
    assert archived_csv.content == active_csv.content
    assert archived_csv.headers["content-disposition"] == active_csv.headers["content-disposition"]


def test_reports_use_the_requested_class_roster_and_language(report_db, client):
    with get_connection() as connection:
        other_class = connection.execute(
            "UPDATE classes SET language_code = 'es' WHERE name = 'teacher2' RETURNING id",
        ).fetchone()["id"]
        student = connection.execute("SELECT id FROM users WHERE username = 'other'").fetchone()["id"]
        add_game(connection, student, "basic", 5, 125, [], language="es")
        add_game(connection, student, "expert", 2, 500, [], language="fr")

    login(client, "admin")
    report = client.get(URL.format(other_class))
    assert report.status_code == 200
    [row] = report.json()["students"]
    assert (row["username"], row["total_points"], row["difficulties_completed"]) == ("other", 125, ["basic"])

    export = client.get(CSV_URL.format(other_class))
    assert export.status_code == 200
    rows = list(csv.reader(io.StringIO(export.text)))
    assert rows[1][1:4] == ["other", "125", "Basic"]
    assert all("amir" not in row and "zoe" not in row for row in rows)


def test_admin_can_report_on_a_class_without_students(access_db, client):
    login(client, "admin")
    response = client.get(URL.format(access_db))
    assert response.status_code == 200
    assert response.json() == {
        "students": [],
        "hardest_levels": {"most_skipped": [], "most_replayed": [], "most_attempts": []},
    }


@pytest.mark.parametrize("url", [URL, CSV_URL])
@pytest.mark.parametrize("role,status,detail", [
    (None, 401, "Unauthorized"),
    ("student", 403, "Admin access required"),
    ("teacher", 403, "Admin access required"),
])
def test_reports_require_an_admin_session(access_db, client, url, role, status, detail):
    if role:
        login(client, role)
    response = client.get(url.format(access_db))
    assert (response.status_code, response.json()) == (status, {"detail": detail})


@pytest.mark.parametrize("url", [URL, CSV_URL])
def test_reports_reject_an_invalid_session(access_db, client, url):
    client.cookies.set("session", "invalid-session")
    response = client.get(url.format(access_db))
    assert (response.status_code, response.json()) == (401, {"detail": "Unauthorized"})


@pytest.mark.parametrize("url", [URL, CSV_URL])
def test_reports_return_404_for_unknown_class(access_db, client, url):
    login(client, "admin")
    response = client.get(url.format(uuid4()))
    assert (response.status_code, response.json()) == (404, {"detail": "Class not found"})


@pytest.mark.parametrize("url", [URL, CSV_URL])
def test_reports_reject_malformed_class_id(access_db, client, url):
    login(client, "admin")
    assert client.get(url.format("not-a-uuid")).status_code == 422


@pytest.mark.parametrize("url", [URL, CSV_URL])
def test_report_database_errors_are_generic(access_db, client, monkeypatch, url):
    login(client, "admin")

    def unavailable():
        raise psycopg.OperationalError("private database details")

    monkeypatch.setattr(admin_classes, "get_connection", unavailable)
    response = client.get(url.format(access_db))
    assert (response.status_code, response.json()) == (503, {"detail": "Database unavailable"})
