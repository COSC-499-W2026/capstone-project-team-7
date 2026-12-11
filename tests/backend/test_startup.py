"""Startup runs in a temporary schema so it never touches real data."""

import os
from contextlib import nullcontext
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row

import startup
from utils.seed_locations import LOCATIONS

ADMIN_ENV = {"ADMIN_EMAIL": "admin@demo.lit", "ADMIN_PASSWORD": "adminDemo2026"}


@pytest.fixture
def empty_database(monkeypatch):
    """Point DATABASE_URL at a new schema with no tables; yield a function that opens it."""
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run startup integration tests")
    schema = "test_" + uuid4().hex
    conninfo = make_conninfo(url, options=f"-c search_path={schema}")
    monkeypatch.setenv("DATABASE_URL", conninfo)
    # Clip generation needs internet and writes real files; it has its own tests.
    monkeypatch.setattr(startup, "generate_missing_clips", lambda: None)
    with psycopg.connect(url, autocommit=True, connect_timeout=5) as setup:
        setup.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            yield lambda: psycopg.connect(conninfo, row_factory=dict_row, connect_timeout=5)
        finally:
            setup.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


def counts(connect):
    with connect() as connection:
        return {
            table: connection.execute(f"SELECT count(*) AS n FROM {table}").fetchone()["n"]
            for table in ("schema_migrations", "locations", "location_clues", "users")
        }


def test_fresh_database_gets_tables_ready_locations_and_admin(empty_database, monkeypatch):
    for name, value in ADMIN_ENV.items():
        monkeypatch.setenv(name, value)
    startup.main()
    with empty_database() as connection:
        targets = connection.execute(
            "SELECT count(*) AS n FROM locations WHERE latitude IS NOT NULL AND radius_metres IS NOT NULL"
        ).fetchone()["n"]
        admins = connection.execute("SELECT email FROM users WHERE role = 'admin'").fetchall()
    assert targets == len(LOCATIONS)
    assert counts(empty_database)["location_clues"] == len(LOCATIONS)
    assert admins == [{"email": ADMIN_ENV["ADMIN_EMAIL"]}]


def test_restart_changes_nothing(empty_database, monkeypatch):
    for name, value in ADMIN_ENV.items():
        monkeypatch.setenv(name, value)
    startup.main()
    first = counts(empty_database)
    startup.main()
    assert counts(empty_database) == first
    assert first["users"] == 1


def test_blank_admin_settings_create_no_admin(empty_database, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    startup.main()
    assert counts(empty_database)["users"] == 0


def test_admin_is_created_from_the_environment(monkeypatch):
    calls = []
    monkeypatch.setattr(startup, "seed_admin", lambda *args: calls.append(args) or True)
    assert startup.seed_admin_from_env("connection", ADMIN_ENV) is True
    assert calls == [("connection", "admin@demo.lit", "adminDemo2026")]


@pytest.mark.parametrize("environ", [
    {},
    {"ADMIN_EMAIL": "", "ADMIN_PASSWORD": ""},
    {"ADMIN_EMAIL": "admin@demo.lit", "ADMIN_PASSWORD": ""},
    {"ADMIN_EMAIL": "  ", "ADMIN_PASSWORD": "adminDemo2026"},
])
def test_admin_is_skipped_when_a_setting_is_blank(monkeypatch, environ):
    monkeypatch.setattr(startup, "seed_admin", lambda *args: pytest.fail("seed_admin must not run"))
    assert startup.seed_admin_from_env("connection", environ) is None


def test_existing_admin_is_reported_not_recreated(monkeypatch):
    monkeypatch.setattr(startup, "seed_admin", lambda *args: False)
    assert startup.seed_admin_from_env("connection", ADMIN_ENV) is False


def test_a_failing_step_stops_startup(monkeypatch):
    monkeypatch.setattr(startup, "generate_missing_clips", lambda: pytest.fail("must not run"))
    monkeypatch.setattr(startup, "run_migrations", lambda: [])
    monkeypatch.setattr(startup, "get_connection", lambda: nullcontext(object()))

    def broken(connection):
        raise RuntimeError("Demo target missing")

    monkeypatch.setattr(startup, "seed_demo_data", broken)
    with pytest.raises(RuntimeError):
        startup.main()


def test_unreachable_database_stops_startup(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://nobody:x@127.0.0.1:1/none")
    with pytest.raises(psycopg.OperationalError):
        startup.main()


def test_missing_clips_are_made_without_regenerating_existing_ones(monkeypatch, capsys):
    calls = []

    async def fake_generate(**options):
        calls.append(options)

    monkeypatch.setattr(startup, "generate_audio", fake_generate)
    startup.generate_missing_clips()
    assert calls == [{"skip_existing": True}]
    assert "Clue clips are ready." in capsys.readouterr().out


def test_no_internet_warns_and_does_not_stop_startup(monkeypatch, capsys):
    async def offline(**options):
        raise ConnectionError("No internet")

    monkeypatch.setattr(startup, "generate_audio", offline)
    startup.generate_missing_clips()
    assert "Warning: could not make the missing clue clips (No internet)" in capsys.readouterr().out


def test_startup_finishes_when_clip_generation_fails(monkeypatch):
    monkeypatch.setattr(startup, "run_migrations", lambda: [])
    monkeypatch.setattr(startup, "get_connection", lambda: nullcontext(object()))
    monkeypatch.setattr(startup, "seed_demo_data", lambda connection: None)
    monkeypatch.setattr(startup, "seed_admin_from_env", lambda connection: None)

    async def offline(**options):
        raise ConnectionError("No internet")

    monkeypatch.setattr(startup, "generate_audio", offline)
    startup.main()
