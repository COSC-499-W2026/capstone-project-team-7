import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

import game_session
from database import get_connection
from difficulties import Difficulty
from main import app
from migrate import apply_migrations
from utils.audio_storage import audio_path
from utils.passwords import hash_password

URL = "/api/game/start"
PASSWORD = "test-password"


@pytest.fixture
def game_db(monkeypatch, tmp_path):
    monkeypatch.setattr(game_session, "check_answer", lambda photo, location: True)
    # Its own folder, so tests that point AUDIO_DIR at tmp_path start with no clips.
    monkeypatch.setenv("AUDIO_DIR", str(tmp_path / "clips"))
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to run game session integration tests")
    schema = "game_test_" + uuid4().hex
    with psycopg.connect(url, autocommit=True) as connection:
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            connection.execute(sql.SQL("SET search_path TO {}").format(sql.Identifier(schema)))
            apply_migrations(connection)
            monkeypatch.setenv("DATABASE_URL", make_conninfo(url, options=f"-c search_path={schema}"))
            with get_connection() as db:
                users = {}
                for role in ("student", "teacher", "admin"):
                    users[role] = db.execute("""INSERT INTO users
                        (email, username, password, first_name, last_name, role)
                        VALUES (%s, %s, %s, 'Test', 'User', %s) RETURNING id""",
                        (role + "@example.com", role, hash_password(PASSWORD), role)).fetchone()["id"]
                db.execute("INSERT INTO students (user_id, student_number) VALUES (%s, '12345678')",
                           (users["student"],))
            yield users["student"]
        finally:
            connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture
def client():
    # HTTPS allows TestClient to send the login endpoint's Secure cookie.
    with TestClient(app, base_url="https://testserver") as client:
        yield client


def login(client, role="student"):
    response = client.post("/api/auth/login", json={"email": role + "@example.com", "password": PASSWORD})
    assert response.status_code == 200, response.text


CLIP = bytes.fromhex("fff364c4") + b"clip"


def add_clips(language_code="fr", difficulties=tuple(Difficulty)):
    """Write a clip for each difficulty for every location with a clue in the language, into AUDIO_DIR."""
    # Never write into the real audio folder.
    assert os.getenv("AUDIO_DIR"), "Set AUDIO_DIR to a temp folder first"
    with get_connection() as db:
        locations = db.execute("""SELECT building, room_number FROM locations
            JOIN location_clues ON location_clues.location_id = locations.id
            WHERE language_code = %s""", (language_code,)).fetchall()
    for location in locations:
        for difficulty in difficulties:
            path = audio_path(language_code, location, difficulty)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(CLIP)


def add_locations(count, language):
    """Create locations that only have a clue in one language, ready to play when AUDIO_DIR is set; return their ids."""
    with get_connection() as db:
        ids = []
        for _ in range(count):
            location_id = db.execute("INSERT INTO locations (building, room_number, latitude, longitude, radius_metres) VALUES ('EME', %s, 49.94, -119.4, 50) RETURNING id",
                                     (uuid4().hex,)).fetchone()["id"]
            db.execute("""INSERT INTO location_clues (location_id, language_code, number_text, description_text)
                VALUES (%s, %s, 'cent', 'une salle')""", (location_id, language))
            ids.append(location_id)
    # Tests that never start a game (badges) have no temp audio folder and need no clips.
    if os.getenv("AUDIO_DIR"):
        add_clips(language)
    return ids


def game_locations(game_id):
    with get_connection() as db:
        return db.execute("""SELECT position, location_id FROM game_session_locations
            WHERE game_session_id = %s ORDER BY position""", (game_id,)).fetchall()


def game_count():
    with get_connection() as db:
        return db.execute("SELECT count(*) AS n FROM game_sessions").fetchone()["n"]


def test_student_starts_game(game_db, client):
    french = add_locations(6, "fr")
    login(client)
    response = client.post(URL)
    assert response.status_code == 201
    body = response.json()
    assert body == {"game_id": body["game_id"], "language_code": "fr", "difficulty": "basic",
                    "current_position": 1, "total_locations": 5}
    rows = game_locations(body["game_id"])
    assert [row["position"] for row in rows] == [1, 2, 3, 4, 5]
    picked = {row["location_id"] for row in rows}
    assert len(picked) == 5 and picked <= set(french)
    with get_connection() as db:
        game = db.execute("SELECT student_id FROM game_sessions WHERE id = %s", (body["game_id"],)).fetchone()
    assert game["student_id"] == game_db


def test_locations_without_french_clue_are_never_picked(game_db, client):
    french = add_locations(5, "fr")
    add_locations(5, "es")
    login(client)
    response = client.post(URL)
    assert response.status_code == 201
    assert {row["location_id"] for row in game_locations(response.json()["game_id"])} == set(french)


@pytest.mark.parametrize("difficulty", ["basic", "advanced", "expert"])
def test_selected_language_and_difficulty_persist(game_db, client, difficulty):
    spanish = add_locations(5, "es")
    add_locations(5, "fr")
    login(client)
    response = client.post(URL, json={"language_code": "es", "difficulty": difficulty})
    assert response.status_code == 201
    game_id = response.json()["game_id"]
    assert {row["location_id"] for row in game_locations(game_id)} == set(spanish)
    with get_connection() as db:
        saved = db.execute("SELECT language_code, difficulty FROM game_sessions WHERE id = %s", (game_id,)).fetchone()
    assert saved == {"language_code": "es", "difficulty": difficulty}


def test_selected_language_without_enough_locations_creates_no_game(game_db, client):
    add_locations(5, "fr")
    add_locations(4, "es")
    login(client)
    response = client.post(URL, json={"language_code": "es", "difficulty": "expert"})
    assert response.status_code == 409
    assert game_count() == 0


def test_too_few_locations_returns_conflict(game_db, client):
    add_locations(4, "fr")
    add_locations(5, "es")
    login(client)
    response = client.post(URL)
    assert response.status_code == 409
    assert response.json() == {"detail": "Not enough locations for this language yet"}
    assert game_count() == 0


@pytest.mark.parametrize("role,status", [(None, 401), ("teacher", 403), ("admin", 403)])
def test_start_requires_student(game_db, client, role, status):
    add_locations(5, "fr")
    if role:
        login(client, role)
    assert client.post(URL).status_code == status
    assert game_count() == 0


def test_student_with_game_cannot_be_deleted(game_db, client):
    add_locations(5, "fr")
    login(client)
    game_id = client.post(URL).json()["game_id"]
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        with get_connection() as db:
            db.execute("DELETE FROM users WHERE id = %s", (game_db,))
    with get_connection() as db:
        game = db.execute("SELECT student_id FROM game_sessions WHERE id = %s", (game_id,)).fetchone()
    assert game["student_id"] == game_db
    assert len(game_locations(game_id)) == 5


def test_start_database_failure_is_safe(client, monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("private database details")
    app.dependency_overrides[game_session.require_player] = lambda: {"id": uuid4(), "role": "student"}
    monkeypatch.setattr(game_session, "get_connection", unavailable)
    try:
        response = client.post(URL)
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def clue_url(game_id):
    return f"/api/game/{game_id}/clue"


def start(client):
    add_locations(5, "fr")
    login(client)
    return client.post(URL).json()["game_id"]


ONGOING_URL = "/api/game/ongoing"


def other_students_game():
    """An unfinished game that belongs to a second student."""
    with get_connection() as db:
        other = db.execute("""INSERT INTO users (email, username, password, first_name, last_name, role)
            VALUES ('other@example.com', 'other', 'x', 'Other', 'Student', 'student') RETURNING id""").fetchone()["id"]
        db.execute("INSERT INTO students (user_id, student_number) VALUES (%s, '87654321')", (other,))
        return db.execute("""INSERT INTO game_sessions (student_id, language_code, difficulty)
            VALUES (%s, 'fr', 'basic') RETURNING id""", (other,)).fetchone()["id"]


def test_ongoing_lists_own_unfinished_games_newest_first(game_db, client):
    first = start(client)
    second = client.post(URL).json()["game_id"]
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET current_position = 3 WHERE id = %s", (first,))
    response = client.get(ONGOING_URL)
    assert response.status_code == 200
    games = response.json()
    assert [game["game_id"] for game in games] == [second, first]
    assert games[1] == {"game_id": first, "language_code": "fr", "difficulty": "basic", "current_position": 3,
                        "total_locations": 5, "started_at": games[1]["started_at"]}


def test_ongoing_hides_finished_and_other_students_games(game_db, client):
    finished = start(client)
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET finished_at = now() WHERE id = %s", (finished,))
    other_students_game()
    response = client.get(ONGOING_URL)
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("role,status", [(None, 401), ("teacher", 403), ("admin", 403)])
def test_ongoing_requires_student(game_db, client, role, status):
    if role:
        login(client, role)
    assert client.get(ONGOING_URL).status_code == status


def test_ongoing_database_failure_is_safe(client, monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("private database details")
    app.dependency_overrides[game_session.require_player] = lambda: {"id": uuid4(), "role": "student"}
    monkeypatch.setattr(game_session, "get_connection", unavailable)
    try:
        response = client.get(ONGOING_URL)
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_student_gets_first_clue_without_the_room_number(game_db, client):
    game_id = start(client)
    response = client.get(clue_url(game_id))
    assert response.status_code == 200
    assert response.json() == {"position": 1, "total_locations": 5, "building": "EME",
                               "clue_id": str(game_locations(game_id)[0]["location_id"]),
                               "audio_url": f"/api/game/{game_id}/clue/audio?position=1",
                               "revision": 0, "audio_url": f"/api/game/{game_id}/clue/audio?position=1&revision=0",
                               "elapsed_seconds": response.json()["elapsed_seconds"],
                               "clue_elapsed_seconds": response.json()["clue_elapsed_seconds"]}
    assert 0 <= response.json()["elapsed_seconds"] <= 2


@pytest.mark.parametrize("spare_has_audio", [True, False])
def test_skip_replaces_only_the_current_spot(game_db, client, monkeypatch, tmp_path, spare_has_audio):
    pool = add_locations(6, "fr")
    login(client)
    game_id = client.post(URL).json()["game_id"]
    before = game_locations(game_id)
    spare = (set(pool) - {row["location_id"] for row in before}).pop()
    monkeypatch.setattr(game_session, "audio_path", lambda *_: tmp_path / "replacement.mp3")
    if spare_has_audio:
        (tmp_path / "replacement.mp3").touch()
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET clue_started_at = now() - interval '10 minutes' WHERE id = %s", (game_id,))
    skip_url = f"/api/game/{game_id}/skip?position=1&revision=0"
    response = client.post(skip_url)
    if not spare_has_audio:
        assert response.status_code == 409
        assert game_locations(game_id) == before
        return
    assert response.status_code == 200
    assert response.json()["position"] == 1
    assert response.json()["revision"] == 1
    assert client.get(clue_url(game_id)).json()["clue_elapsed_seconds"] < 5
    assert game_locations(game_id) == [{"position": 1, "location_id": spare}, *before[1:]]
    assert client.post(skip_url).status_code == 409
    second = client.post(f"/api/game/{game_id}/skip?position=1&revision=1")
    assert second.status_code == 409  # The first skipped room cannot come back.


def started_ago(game_id, seconds):
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET started_at = now() - make_interval(secs => %s) WHERE id = %s",
                   (seconds, game_id))


def test_clue_shows_time_since_the_game_started(game_db, client):
    game_id = start(client)
    started_ago(game_id, 90)
    assert 90 <= client.get(clue_url(game_id)).json()["elapsed_seconds"] <= 92


def test_clue_audio_plays_the_current_rooms_file(game_db, client, tmp_path, monkeypatch):
    game_id = start(client)
    with get_connection() as db:
        room = db.execute("""SELECT locations.room_number FROM game_session_locations
            JOIN locations ON locations.id = game_session_locations.location_id
            WHERE game_session_id = %s AND position = 1""", (game_id,)).fetchone()["room_number"]
    (tmp_path / "fr").mkdir()
    (tmp_path / "fr" / f"EME-{room}.mp3").write_bytes(b"fake mp3")
    monkeypatch.setenv("AUDIO_DIR", str(tmp_path))
    response = client.get(clue_url(game_id) + "/audio")
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.content == b"fake mp3"


def test_missing_audio_file_is_not_found(game_db, client, tmp_path, monkeypatch):
    game_id = start(client)
    monkeypatch.setenv("AUDIO_DIR", str(tmp_path))
    response = client.get(clue_url(game_id) + "/audio")
    assert response.status_code == 404
    assert response.json() == {"detail": "Audio not found for this clue"}


def test_other_students_game_audio_is_not_found(game_db, client):
    login(client)
    assert client.get(clue_url(uuid4()) + "/audio").status_code == 404


def test_clue_follows_current_position(game_db, client):
    game_id = start(client)
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET current_position = 3 WHERE id = %s", (game_id,))
    assert client.get(clue_url(game_id)).json()["position"] == 3


def test_other_students_game_is_not_found(game_db, client):
    game_id = start(client)
    with get_connection() as db:
        other = db.execute("""INSERT INTO users (email, username, password, first_name, last_name, role)
            VALUES ('other@example.com', 'other', 'hash', 'O', 'S', 'student') RETURNING id""").fetchone()["id"]
        db.execute("INSERT INTO students (user_id, student_number) VALUES (%s, '87654321')", (other,))
        db.execute("UPDATE game_sessions SET student_id = %s WHERE id = %s", (other, game_id))
    for missing in [game_id, uuid4()]:
        response = client.get(clue_url(missing))
        assert response.status_code == 404
        assert response.json() == {"detail": "Game not found"}


def test_finished_game_has_no_clue(game_db, client):
    game_id = start(client)
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET finished_at = now() WHERE id = %s", (game_id,))
    response = client.get(clue_url(game_id))
    assert response.status_code == 409
    assert response.json() == {"detail": "This game is already finished"}


@pytest.mark.parametrize("role,status", [(None, 401), ("teacher", 403), ("admin", 403)])
def test_clue_requires_student(game_db, client, role, status):
    if role:
        login(client, role)
    assert client.get(clue_url(uuid4())).status_code == status


def test_invalid_game_id_is_rejected(client):
    app.dependency_overrides[game_session.require_player] = lambda: {"id": uuid4(), "role": "student"}
    try:
        assert client.get(clue_url("not-a-uuid")).status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_clue_database_failure_is_safe(client, monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("private database details")
    app.dependency_overrides[game_session.require_player] = lambda: {"id": uuid4(), "role": "student"}
    monkeypatch.setattr(game_session, "get_connection", unavailable)
    try:
        response = client.get(clue_url(uuid4()))
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def answer(client, game_id, photo=b"fake jpeg", **changes):
    reading = dict(latitude=49.94, longitude=-119.4, accuracy=10,
                   captured_at=datetime.now(timezone.utc).isoformat())
    reading.update(changes)
    return client.post(clue_url(game_id).replace("/clue", "/answer"), content=photo, params=reading,
                       headers={"Content-Type": "image/jpeg"})


def test_guest_can_finish_only_their_own_games_without_saving_badges(game_db, client, monkeypatch):
    add_locations(5, "fr")
    monkeypatch.setattr(game_session, "award_badges", lambda *_: pytest.fail("Guest earned badges"))
    assert client.post("/api/auth/guest", json={}).status_code == 201
    game_id = client.post(URL).json()["game_id"]
    assert client.post("/api/student/classes/join", json={"class_code": "TEST"}).status_code == 403
    assert client.get(f"/api/student/classes/{uuid4()}/leaderboard").status_code == 403
    with TestClient(app, base_url="https://testserver") as other:
        assert other.post("/api/auth/guest", json={}).status_code == 201
        assert other.get(clue_url(game_id)).status_code == 404
    for _ in range(5):
        result = answer(client, game_id).raise_for_status().json()
    assert result["finished"] and result["final_time_seconds"] >= 0
    assert client.post("/api/auth/logout").status_code == 200
    with get_connection() as db:
        game = db.execute("SELECT student_id, guest_id, finished_at FROM game_sessions WHERE id = %s",
                          (game_id,)).fetchone()
    assert game["student_id"] is None and game["guest_id"] and game["finished_at"]


def spot(game_id, position):
    with get_connection() as db:
        return db.execute("""SELECT attempts, found_at FROM game_session_locations
            WHERE game_session_id = %s AND position = %s""", (game_id, position)).fetchone()


def test_correct_answer_moves_to_next_spot(game_db, client):
    game_id = start(client)
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET clue_started_at = now() - interval '10 minutes' WHERE id = %s", (game_id,))
    response = answer(client, game_id)
    assert response.status_code == 200
    assert response.json() == {"correct": True, "attempts": 1, "finished": False, "next_position": 2,
                               "points_awarded": 10, "total_points": 10, "final_time_seconds": None,
                               "message": "Correct room!"}
    assert spot(game_id, 1)["found_at"] is not None
    next_clue = client.get(clue_url(game_id)).json()
    assert next_clue["position"] == 2
    assert next_clue["clue_elapsed_seconds"] < 5


@pytest.mark.parametrize("difficulty,points", [("basic", 10), ("advanced", 20), ("expert", 30)])
def test_completion_points_follow_saved_game_difficulty(game_db, client, difficulty, points):
    game_id = start(client)
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET difficulty = %s WHERE id = %s", (difficulty, game_id))
    response = answer(client, game_id)
    assert response.status_code == 200
    assert response.json()["points_awarded"] == points
    with get_connection() as db:
        game = db.execute("SELECT points, current_position FROM game_sessions WHERE id = %s", (game_id,)).fetchone()
    assert game == {"points": points, "current_position": 2}
    assert spot(game_id, 1)["found_at"] is not None


@pytest.mark.parametrize("difficulty,second_points,minimum_points",
                         [("basic", 6, 3), ("advanced", 12, 6), ("expert", 18, 9)])
@pytest.mark.parametrize("failed_attempts", [1, 2, 4])
def test_retries_reduce_points_only_for_current_spot(game_db, client, monkeypatch, difficulty,
                                                    second_points, minimum_points, failed_attempts):
    game_id = start(client)
    with get_connection() as db:
        db.execute("UPDATE game_sessions SET difficulty = %s WHERE id = %s", (difficulty, game_id))
    monkeypatch.setattr(game_session, "check_answer", lambda photo, location: False)
    for attempt in range(1, failed_attempts + 1):
        response = answer(client, game_id)
        assert response.status_code == 200
        assert response.json()["attempts"] == attempt
        assert response.json()["points_awarded"] == response.json()["total_points"] == 0
    monkeypatch.setattr(game_session, "check_answer", lambda photo, location: True)
    response = answer(client, game_id)
    awarded = second_points if failed_attempts == 1 else minimum_points
    assert response.status_code == 200
    assert response.json()["attempts"] == failed_attempts + 1
    assert response.json()["points_awarded"] == response.json()["total_points"] == awarded
    assert spot(game_id, 1)["attempts"] == failed_attempts + 1
    response = answer(client, game_id)
    full_points = {"basic": 10, "advanced": 20, "expert": 30}[difficulty]
    assert response.status_code == 200
    assert response.json()["attempts"] == 1
    assert response.json()["points_awarded"] == full_points
    assert response.json()["total_points"] == awarded + full_points
    with get_connection() as db:
        game = db.execute("SELECT points, current_position FROM game_sessions WHERE id = %s", (game_id,)).fetchone()
    assert game == {"points": awarded + full_points, "current_position": 3}


def test_wrong_answer_stays_on_spot_and_counts_attempts(game_db, client, monkeypatch):
    game_id = start(client)
    monkeypatch.setattr(game_session, "check_answer", lambda photo, location: False)
    answer(client, game_id)
    response = answer(client, game_id)
    assert response.json() == {"correct": False, "attempts": 2, "finished": False, "next_position": None,
                               "points_awarded": 0, "total_points": 0, "final_time_seconds": None,
                               "message": "The room number is incorrect or unreadable. Please retake the photo."}
    assert spot(game_id, 1) == {"attempts": 2, "found_at": None}
    assert client.get(clue_url(game_id)).json()["position"] == 1


def test_fifth_correct_answer_finishes_game(game_db, client):
    game_id = start(client)
    for _ in range(4):
        answer(client, game_id)
    started_ago(game_id, 300)
    response = answer(client, game_id)
    body = response.json()
    assert body == {"correct": True, "attempts": 1, "finished": True, "next_position": None,
                    "points_awarded": 10, "total_points": 50, "final_time_seconds": body["final_time_seconds"],
                    "message": "Correct room!"}
    assert 300 <= body["final_time_seconds"] <= 302
    assert client.get(clue_url(game_id)).status_code == 409
    assert answer(client, game_id).status_code == 409


def test_wrong_last_photo_does_not_stop_the_clock(game_db, client, monkeypatch):
    game_id = start(client)
    for _ in range(4):
        answer(client, game_id)
    monkeypatch.setattr(game_session, "check_answer", lambda photo, location: False)
    body = answer(client, game_id).json()
    assert body["finished"] is False and body["final_time_seconds"] is None
    with get_connection() as db:
        assert db.execute("SELECT finished_at FROM game_sessions WHERE id = %s", (game_id,)).fetchone() == {
            "finished_at": None}


def test_answer_needs_a_photo(game_db, client):
    game_id = start(client)
    response = answer(client, game_id, photo=b"")
    assert response.status_code == 422
    assert response.json() == {"detail": "Please take a photo of the room number"}
    assert spot(game_id, 1)["attempts"] == 0


def test_photo_too_large_is_rejected(game_db, client, monkeypatch):
    game_id = start(client)
    monkeypatch.setattr(game_session, "MAX_PHOTO_BYTES", 5)
    assert answer(client, game_id, photo=b"123456").status_code == 413


def test_cannot_answer_other_students_game(game_db, client):
    login(client)
    assert answer(client, uuid4()).status_code == 404


@pytest.mark.parametrize("role,status", [(None, 401), ("teacher", 403), ("admin", 403)])
def test_answer_requires_student(game_db, client, role, status):
    if role:
        login(client, role)
    assert answer(client, uuid4()).status_code == status


def test_answer_database_failure_is_safe(client, monkeypatch):
    def unavailable():
        raise psycopg.OperationalError("private database details")
    app.dependency_overrides[game_session.require_player] = lambda: {"id": uuid4(), "role": "student"}
    monkeypatch.setattr(game_session, "get_connection", unavailable)
    try:
        response = answer(client, uuid4())
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_concurrent_correct_photos_award_points_only_once(game_db, client, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    game_id = start(client)
    barrier = Barrier(2)

    def recognize(photo, location):
        barrier.wait(timeout=10)
        return True

    monkeypatch.setattr(game_session, "check_answer", recognize)

    def submit():
        with TestClient(app, base_url="https://testserver") as other:
            other.cookies.update(client.cookies)
            return answer(other, game_id)

    with ThreadPoolExecutor(max_workers=2) as workers:
        responses = list(workers.map(lambda _: submit(), range(2)))
    assert sorted(response.status_code for response in responses) == [200, 409]
    with get_connection() as db:
        game = db.execute("SELECT points, current_position FROM game_sessions WHERE id = %s", (game_id,)).fetchone()
    assert game == {"points": 10, "current_position": 2}
    assert spot(game_id, 1)["attempts"] == 1


def test_failed_spot_update_rolls_back_award_and_progress(game_db, client):
    game_id = start(client)
    with get_connection() as db:
        db.execute("UPDATE game_session_locations SET found_at = now() WHERE game_session_id = %s AND position = 1",
                   (game_id,))
    assert answer(client, game_id).status_code == 409
    with get_connection() as db:
        game = db.execute("SELECT points, current_position FROM game_sessions WHERE id = %s", (game_id,)).fetchone()
    assert game == {"points": 0, "current_position": 1}
    assert spot(game_id, 1)["attempts"] == 0


@pytest.mark.parametrize("changes,status", [
    ({"latitude": 49.95}, 422),
    ({"accuracy": 51}, 422),
    ({"age": 31}, 422),
    ({"age": -10}, 422),
    ({"latitude": 91}, 422),
    ({"accuracy": 0}, 422),
    ({"captured_at": "2026-01-01T00:00:00"}, 422),
    ({"missing_target": True}, 503),
])
def test_rejected_gps_does_not_recognize_or_change_game(game_db, client, monkeypatch, changes, status):
    game_id = start(client)
    changes = changes.copy()
    if changes.pop("missing_target", False):
        with get_connection() as db:
            db.execute("UPDATE locations SET latitude = NULL, longitude = NULL, radius_metres = NULL")
    if "age" in changes:
        changes["captured_at"] = (datetime.now(timezone.utc) - timedelta(seconds=changes.pop("age"))).isoformat()
    def unexpected_ocr(*args):
        pytest.fail("Rejected GPS must not run OCR")
    monkeypatch.setattr(game_session, "check_answer", unexpected_ocr)
    response = answer(client, game_id, **changes)
    assert response.status_code == status
    assert "-119.4" not in response.text
    assert spot(game_id, 1) == {"attempts": 0, "found_at": None}
    with get_connection() as db:
        game = db.execute("SELECT points, current_position FROM game_sessions WHERE id = %s", (game_id,)).fetchone()
    assert game == {"points": 0, "current_position": 1}


def test_missing_gps_is_rejected(client):
    app.dependency_overrides[game_session.require_player] = lambda: {"id": uuid4(), "role": "student"}
    try:
        response = client.post(f"/api/game/{uuid4()}/answer", content=b"photo")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 422


def test_skipped_clue_listens_do_not_follow_replacement_into_debrief(game_db, client):
    add_locations(6, "fr")
    login(client)
    game_id = client.post(URL).json()["game_id"]
    original_id = game_locations(game_id)[0]["location_id"]
    listen_url = f"/api/game/{game_id}/listen"
    assert client.post(listen_url).status_code == 200
    assert client.post(listen_url).json()["listens"] == 2
    assert client.post(f"/api/game/{game_id}/skip?position=1&revision=0").status_code == 200
    replacement_id = game_locations(game_id)[0]["location_id"]
    assert replacement_id != original_id
    assert client.post(listen_url).json()["listens"] == 1
    assert answer(client, game_id).status_code == 200
    assert client.post(listen_url).status_code == 200
    assert client.post(listen_url).status_code == 200
    with get_connection() as db:
        replacement = db.execute("SELECT building, room_number FROM locations WHERE id = %s", (replacement_id,)).fetchone()
        struggled = db.execute("SELECT building, room_number FROM locations WHERE id = %s",
                               (game_locations(game_id)[1]["location_id"],)).fetchone()
    for _ in range(4):
        result = answer(client, game_id)
        assert result.status_code == 200
    assert result.json()["finished"] is True
    debrief = client.get("/api/student/debrief")
    assert debrief.status_code == 200
    assert debrief.json()["completed_hunts"] == 1
    difficulties = debrief.json()["difficulties"]
    assert len(difficulties) == 1
    assert (difficulties[0]["building"], difficulties[0]["room_number"]) == (struggled["building"], struggled["room_number"])
    assert (difficulties[0]["building"], difficulties[0]["room_number"]) != (replacement["building"], replacement["room_number"])
    assert difficulties[0]["listens"] == 2
