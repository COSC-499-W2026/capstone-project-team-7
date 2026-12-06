import pytest
from fastapi import HTTPException

from database import get_connection
from game_session import StartGameRequest, create_game
from test_game_session import add_locations, client, game_db, game_locations, login, URL
from utils.audio_storage import audio_path
from utils.ready_locations import ready_location_ids


def remove_gps(location_id):
    with get_connection() as db:
        db.execute("UPDATE locations SET latitude = NULL, longitude = NULL, radius_metres = NULL WHERE id = %s",
                   (location_id,))


def remove_clip(location_id, difficulty, language_code="fr"):
    with get_connection() as db:
        location = db.execute("SELECT building, room_number FROM locations WHERE id = %s", (location_id,)).fetchone()
    audio_path(language_code, location, difficulty).unlink()


def ready(language_code, difficulty):
    with get_connection() as db:
        return set(ready_location_ids(db, language_code, difficulty))


def test_location_with_gps_and_a_clip_is_ready(game_db):
    french = add_locations(2, "fr")
    assert ready("fr", "basic") == set(french)


def test_location_without_gps_is_not_ready(game_db):
    french = add_locations(2, "fr")
    remove_gps(french[0])
    assert ready("fr", "basic") == {french[1]}


@pytest.mark.parametrize("difficulty", ["basic", "advanced", "expert"])
def test_location_without_a_clip_for_the_difficulty_is_not_ready_for_it(game_db, difficulty):
    french = add_locations(2, "fr")
    remove_clip(french[0], difficulty)
    assert ready("fr", difficulty) == {french[1]}
    others = [level for level in ("basic", "advanced", "expert") if level != difficulty]
    assert all(ready("fr", level) == set(french) for level in others)


def test_location_without_a_clue_in_the_language_is_not_ready(game_db):
    add_locations(2, "es")
    assert ready("fr", "basic") == set()


def test_game_never_picks_a_location_that_is_not_ready(game_db, client):
    french = add_locations(6, "fr")
    remove_gps(french[0])
    login(client)
    for _ in range(5):
        response = client.post(URL)
        assert response.status_code == 201
        assert {row["location_id"] for row in game_locations(response.json()["game_id"])} == set(french[1:])


def test_advanced_game_skips_a_location_with_only_a_basic_clip(game_db, client):
    french = add_locations(6, "fr")
    remove_clip(french[0], "advanced")
    login(client)
    advanced = client.post(URL, json={"difficulty": "advanced"})
    assert advanced.status_code == 201
    assert {row["location_id"] for row in game_locations(advanced.json()["game_id"])} == set(french[1:])


def test_basic_game_can_still_pick_a_location_with_only_a_basic_clip(game_db, client):
    french = add_locations(5, "fr")
    remove_clip(french[0], "advanced")
    login(client)
    basic = client.post(URL)
    assert basic.status_code == 201
    assert {row["location_id"] for row in game_locations(basic.json()["game_id"])} == set(french)


def test_fewer_than_five_ready_locations_is_a_conflict(game_db, client):
    french = add_locations(5, "fr")
    remove_clip(french[0], "expert")
    login(client)
    response = client.post(URL, json={"difficulty": "expert"})
    assert response.status_code == 409
    assert response.json() == {"detail": "Not enough locations for this language yet"}
    with get_connection() as db:
        assert db.execute("SELECT count(*) FROM game_sessions").fetchone()["count"] == 0


def add_class(language_code="fr"):
    with get_connection() as db:
        teacher = db.execute("SELECT id FROM users WHERE role = 'teacher'").fetchone()["id"]
        db.execute("INSERT INTO teachers (user_id) VALUES (%s) ON CONFLICT DO NOTHING", (teacher,))
        return db.execute("""INSERT INTO classes (teacher_id, name, language_code)
            VALUES (%s, 'French 101', %s) RETURNING id""", (teacher, language_code)).fetchone()["id"]


def make_class_only(location_ids, class_id):
    with get_connection() as db:
        db.execute("UPDATE location_clues SET class_id = %s WHERE location_id = ANY(%s)", (class_id, location_ids))


def add_hunt(class_id):
    with get_connection() as db:
        return db.execute("""INSERT INTO assigned_hunts (class_id, language_code, difficulty)
            VALUES (%s, 'fr', 'basic') RETURNING id""", (class_id,)).fetchone()["id"]


def ready_for_class(class_id):
    with get_connection() as db:
        return set(ready_location_ids(db, "fr", "basic", class_id=class_id))


def start_hunt_game(student_id, hunt_id):
    return create_game(student_id, StartGameRequest(language_code="fr"), hunt_id)["game_id"]


def test_class_only_location_is_ready_for_its_own_class_only(game_db):
    french = add_locations(3, "fr")
    mine, other = add_class(), add_class()
    make_class_only(french[:1], mine)
    assert ready_for_class(mine) == set(french)
    assert ready_for_class(other) == set(french[1:])
    assert ready("fr", "basic") == set(french[1:])


def test_normal_game_never_picks_a_class_only_location(game_db, client):
    french = add_locations(6, "fr")
    make_class_only(french[:1], add_class())
    login(client)
    for _ in range(5):
        response = client.post(URL)
        assert response.status_code == 201
        assert {row["location_id"] for row in game_locations(response.json()["game_id"])} == set(french[1:])


def test_hunt_game_uses_its_class_only_locations_and_other_classes_cannot(game_db):
    french = add_locations(5, "fr")
    mine, other = add_class(), add_class()
    make_class_only(french, mine)
    game_id = start_hunt_game(game_db, add_hunt(mine))
    assert {row["location_id"] for row in game_locations(game_id)} == set(french)
    with pytest.raises(HTTPException) as error:
        start_hunt_game(game_db, add_hunt(other))
    assert error.value.status_code == 409
    with pytest.raises(HTTPException) as error:
        create_game(game_db, StartGameRequest(language_code="fr"))
    assert error.value.status_code == 409


def test_skip_never_offers_another_class_only_location(game_db, client):
    french = add_locations(6, "fr")
    mine, other = add_class(), add_class()
    make_class_only(french[:1], mine)
    game_id = start_hunt_game(game_db, add_hunt(other))
    login(client)
    response = client.post(f"/api/game/{game_id}/skip?position=1&revision=0")
    assert response.status_code == 409
    assert {row["location_id"] for row in game_locations(game_id)} == set(french[1:])


def test_skip_offers_its_own_class_only_location_even_after_the_hunt_is_deleted(game_db, client):
    french = add_locations(6, "fr")
    mine = add_class()
    make_class_only(french, mine)
    hunt_id = add_hunt(mine)
    game_id = start_hunt_game(game_db, hunt_id)
    spare = (set(french) - {row["location_id"] for row in game_locations(game_id)}).pop()
    with get_connection() as db:
        db.execute("DELETE FROM assigned_hunts WHERE id = %s", (hunt_id,))
    login(client)
    assert client.post(f"/api/game/{game_id}/skip?position=1&revision=0").status_code == 200
    assert game_locations(game_id)[0]["location_id"] == spare


def test_deleting_a_class_removes_its_class_only_clues_but_keeps_the_location(game_db):
    french = add_locations(2, "fr")
    mine = add_class()
    make_class_only(french[:1], mine)
    with get_connection() as db:
        db.execute("DELETE FROM classes WHERE id = %s", (mine,))
        assert db.execute("SELECT count(*) FROM locations").fetchone()["count"] == 2
        assert db.execute("SELECT count(*) FROM location_clues WHERE location_id = %s",
                          (french[0],)).fetchone()["count"] == 0

