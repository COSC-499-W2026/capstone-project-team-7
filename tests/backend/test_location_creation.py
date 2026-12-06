import uuid
from uuid import uuid4

import pytest

import location_creation
from database import get_connection
from test_teacher_access import access_db, client, login
from test_teacher_locations import add_location, audio_dir, locations_url, upload
from utils.ready_locations import ready_location_ids

GPS = {"latitude": 49.9401, "longitude": -119.3956}
LIB_305 = {"building": "LIB", "room_number": "305", "number_text": "trois cent cinq",
           "description_text": "La salle d'étude au troisième étage", **GPS}


def rows(query, params=()):
    with get_connection() as db:
        return db.execute(query, params).fetchall()


def spanish_class():
    with get_connection() as db:
        return str(db.execute("""INSERT INTO classes (teacher_id, name, language_code)
            SELECT id, 'Spanish', 'es' FROM users WHERE username = 'teacher' RETURNING id""").fetchone()["id"])


def test_added_location_is_saved_with_its_gps_and_listed(access_db, audio_dir, client):
    login(client)
    response = client.post(locations_url(access_db), json=LIB_305)
    assert response.status_code == 201
    location = response.json()
    assert location == {"id": location["id"], "building": "LIB", "room_number": "305", **GPS, "radius_metres": 50}
    assert [item["id"] for item in client.get(locations_url(access_db)).json()] == [location["id"]]
    assert rows("""SELECT language_code, number_text, description_text, base_game FROM location_clues""") == [
        {"language_code": "fr", "number_text": "trois cent cinq",
         "description_text": "La salle d'étude au troisième étage", "base_game": False}]
    assert rows("""SELECT users.username FROM locations JOIN users ON users.id = locations.created_by""") == [
        {"username": "teacher"}]


@pytest.mark.parametrize("missing", [["latitude"], ["longitude"], ["latitude", "longitude"]])
def test_location_without_gps_is_rejected(access_db, client, missing):
    login(client)
    body = {key: value for key, value in LIB_305.items() if key not in missing}
    assert client.post(locations_url(access_db), json=body).status_code == 422
    assert rows("SELECT id FROM locations") == []


def test_building_is_saved_in_uppercase(access_db, client):
    login(client)
    response = client.post(locations_url(access_db), json={**LIB_305, "building": " lib ", "room_number": " 305 "})
    assert response.status_code == 201
    assert (response.json()["building"], response.json()["room_number"]) == ("LIB", "305")


def test_existing_room_gets_the_clue_in_another_language(access_db, client):
    existing = add_location("COM", "316")
    login(client)
    response = client.post(locations_url(spanish_class()), json={
        "building": "COM", "room_number": "316", "number_text": "trescientos dieciséis",
        "description_text": "Un aula grande", **GPS})
    assert response.status_code == 201
    assert response.json()["id"] == existing
    assert rows("SELECT latitude, created_by FROM locations") == [{"latitude": None, "created_by": None}]
    assert rows("SELECT language_code, base_game FROM location_clues ORDER BY language_code") == [
        {"language_code": "es", "base_game": False}, {"language_code": "fr", "base_game": True}]


def test_room_with_a_clue_in_the_language_is_a_conflict(access_db, client):
    login(client)
    assert client.post(locations_url(access_db), json=LIB_305).status_code == 201
    response = client.post(locations_url(access_db), json={**LIB_305, "number_text": "autre"})
    assert response.status_code == 409
    assert response.json() == {"detail": "This room already has a clue in this language. It may belong to another class, so you might not see it here."}
    assert rows("SELECT number_text FROM location_clues") == [{"number_text": "trois cent cinq"}]


def other_french_class(username):
    with get_connection() as db:
        return str(db.execute("""INSERT INTO classes (teacher_id, name, language_code)
            SELECT id, 'Other French', 'fr' FROM users WHERE username = %s RETURNING id""",
                              (username,)).fetchone()["id"])


def teacher2_class():
    return str(rows("""SELECT classes.id FROM classes JOIN users ON users.id = classes.teacher_id
        WHERE users.username = 'teacher2'""")[0]["id"])


def test_added_clue_belongs_to_the_class_it_was_added_for(access_db, client):
    login(client)
    assert client.post(locations_url(access_db), json=LIB_305).status_code == 201
    assert [str(row["class_id"]) for row in rows("SELECT class_id FROM location_clues")] == [access_db]


def test_clue_added_to_a_shared_room_is_for_the_class_only(access_db, client):
    shared = add_location("COM", "316")
    login(client)
    classroom = spanish_class()
    body = {"building": "COM", "room_number": "316", "number_text": "trescientos dieciséis",
            "description_text": "Un aula grande", **GPS}
    assert client.post(locations_url(classroom), json=body).status_code == 201
    assert [(row["language_code"], str(row["class_id"]) if row["class_id"] else None)
            for row in rows("SELECT language_code, class_id FROM location_clues ORDER BY language_code")] == [
        ("es", classroom), ("fr", None)]
    assert [item["id"] for item in client.get(locations_url(access_db)).json()] == [shared]


def test_other_classes_never_see_a_class_only_location(access_db, audio_dir, client):
    shared = add_location("COM", "316")
    login(client)
    created = client.post(locations_url(access_db), json=LIB_305).json()["id"]
    sibling = other_french_class("teacher")
    assert [item["id"] for item in client.get(locations_url(access_db)).json()] == [shared, created]
    assert [item["id"] for item in client.get(locations_url(sibling)).json()] == [shared]
    assert upload(client, sibling, created).status_code == 404
    client.cookies.clear()
    login(client, "teacher2")
    assert [item["id"] for item in client.get(locations_url(teacher2_class())).json()] == [shared]
    assert upload(client, teacher2_class(), created).status_code == 404


def test_class_only_location_is_playable_for_its_class_and_not_the_shared_pool(access_db, audio_dir, client):
    login(client)
    created = client.post(locations_url(access_db), json=LIB_305).json()["id"]
    assert upload(client, access_db, created).status_code == 200
    with get_connection() as db:
        assert ready_location_ids(db, "fr", "basic") == []
        assert ready_location_ids(db, "fr", "basic", class_id=access_db) == [uuid.UUID(created)]


@pytest.mark.parametrize("change", [
    {"room_number": " "}, {"building": "C OM"}, {"building": "XYZ"}, {"room_number": "31A"},
    {"building": "EME", "room_number": "305"}, {"number_text": ""}, {"description_text": "  "},
    {"latitude": None}, {"latitude": 91}, {"longitude": 181}, {"radius_metres": 10},
])
def test_invalid_location_is_rejected_and_nothing_is_saved(access_db, client, change):
    login(client)
    assert client.post(locations_url(access_db), json={**LIB_305, **change}).status_code == 422
    assert rows("SELECT id FROM locations") == []


def test_other_teachers_class_is_not_found(access_db, client):
    login(client, "teacher2")
    response = client.post(locations_url(access_db), json=LIB_305)
    assert response.status_code == 404
    assert response.json() == {"detail": "Class not found"}
    assert rows("SELECT id FROM locations") == []


def test_unknown_class_is_not_found(access_db, client):
    login(client)
    assert client.post(locations_url(uuid4()), json=LIB_305).status_code == 404


def test_missing_session_and_students_are_rejected(access_db, client):
    assert client.post(locations_url(access_db), json=LIB_305).status_code == 401
    login(client, "student")
    assert client.post(locations_url(access_db), json=LIB_305).status_code == 403


def test_database_failure_returns_503(access_db, client, monkeypatch):
    login(client)

    def unavailable():
        raise RuntimeError("database down")

    monkeypatch.setattr(location_creation, "get_connection", unavailable)
    response = client.post(locations_url(access_db), json=LIB_305)
    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
