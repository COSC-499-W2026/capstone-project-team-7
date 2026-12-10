"""The optional demo data script (src/docker/demo_seed.py) runs in a temporary schema so it never touches real data."""

import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.rows import dict_row

import auth
from main import app
from migrate import apply_migrations
from startup import seed_demo_data
from utils.seed_admin import seed_admin

SCRIPT = Path(__file__).resolve().parents[2] / "src/docker/demo_seed.py"
spec = importlib.util.spec_from_file_location("demo_seed", SCRIPT)
demo_seed = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo_seed)

client = TestClient(app)


@pytest.fixture
def connect():
    """Yield a function that opens connections to a migrated temporary schema with locations and an admin."""
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run demo data integration tests")
    schema = "test_" + uuid4().hex

    def connect():
        return psycopg.connect(url, row_factory=dict_row, connect_timeout=5, options=f"-c search_path={schema}")

    with psycopg.connect(url, autocommit=True, connect_timeout=5) as setup:
        setup.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            setup.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
            apply_migrations(setup)
            with connect() as connection:
                seed_demo_data(connection)
                seed_admin(connection, "admin@example.com", "admin-password")
            yield connect
        finally:
            setup.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def log_in(connect, monkeypatch, email):
    monkeypatch.setattr(auth, "get_connection", connect)
    return client.post("/api/auth/login", json={"email": email, "password": demo_seed.PASSWORD})


def counts(connect):
    with connect() as connection:
        return connection.execute("""SELECT (SELECT count(*) FROM users) AS users,
            (SELECT count(*) FROM classes) AS classes, (SELECT count(*) FROM game_sessions) AS games""").fetchone()


def test_demo_teacher_and_student_can_log_in_and_have_data(connect, monkeypatch):
    with connect() as connection:
        assert demo_seed.seed_demo(connection) is True

    assert log_in(connect, monkeypatch, "claire.dubois@demo.lit").json()["role"] == "teacher"
    assert log_in(connect, monkeypatch, "emma.chen@demo.lit").json()["role"] == "student"
    assert counts(connect) == {"users": 13, "classes": 4, "games": 32}


def test_archived_demo_accounts_cannot_log_in(connect, monkeypatch):
    with connect() as connection:
        demo_seed.seed_demo(connection)

    assert log_in(connect, monkeypatch, "mia.garcia@demo.lit").status_code == 403
    assert log_in(connect, monkeypatch, "sofia.rossi@demo.lit").status_code == 403


def test_second_run_adds_nothing(connect):
    with connect() as connection:
        demo_seed.seed_demo(connection)
    before = counts(connect)
    with connect() as connection:
        assert demo_seed.seed_demo(connection) is False

    assert counts(connect) == before
