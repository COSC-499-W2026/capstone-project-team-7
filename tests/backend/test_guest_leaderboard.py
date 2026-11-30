from uuid import uuid4

import psycopg
import pytest

import auth
import guest_leaderboard
from database import get_connection
from main import app
from test_game_session import client, game_db, login

URL = "/api/guest-runs"


def add_run(db, ms, *, language="fr", difficulty="basic", student_id=None, quit=False):
    db.execute(
        """INSERT INTO game_sessions (guest_id, student_id, language_code, difficulty, started_at, finished_at, quit_at)
        VALUES (%s, %s, %s, %s, now() - interval '1 hour',
                now() - interval '1 hour' + (%s * interval '1 millisecond'), CASE WHEN %s THEN now() END)""",
        (None if student_id else uuid4(), student_id, language, difficulty, ms, quit),
    )


def test_staff_see_the_fastest_ten_completed_guest_runs_per_group(game_db, client):
    with get_connection() as db:
        for ms in [*range(90_000, 100_000, 1000), 75_650, 75_230, 75_230]:
            add_run(db, ms)
        add_run(db, 1, student_id=game_db)
        add_run(db, None)
        add_run(db, 1, quit=True)
        add_run(db, 10, language="es")
        add_run(db, 20, difficulty="expert")
    for role in ("teacher", "admin"):
        login(client, role)
        results = client.get(URL).raise_for_status().json()
        assert len(results) == 10
        assert results[:3] == [{"rank": rank, "duration_ms": ms} for rank, ms in [(1, 75_230), (1, 75_230), (3, 75_650)]]
        assert [run["duration_ms"] for run in results[3:]] == list(range(90_000, 97_000, 1000))
        assert client.get(URL, params={"language_code": "es"}).json() == [{"rank": 1, "duration_ms": 10}]
        assert client.get(URL, params={"difficulty": "expert"}).json() == [{"rank": 1, "duration_ms": 20}]
        assert client.get(URL, params={"language_code": "es", "difficulty": "expert"}).json() == []
        assert client.get(URL, params={"language_code": "xx", "difficulty": "hard"}).status_code == 422


def test_guest_leaderboard_requires_staff(game_db, client):
    assert client.get(URL).status_code == 401
    assert client.post("/api/auth/guest", json={}).status_code == 201
    assert client.get(URL).status_code == 403
    login(client)
    assert client.get(URL).status_code == 403


def test_guest_leaderboard_database_failure_returns_503(client, monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("private connection details")

    monkeypatch.setitem(app.dependency_overrides, auth.current_user, lambda: {"role": "admin"})
    monkeypatch.setattr(guest_leaderboard, "get_connection", unavailable)
    response = client.get(URL)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
