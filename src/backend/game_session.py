"""Students start a game: five random locations in a fixed order."""

from typing import Annotated, Literal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from auth import require_player
from badges import award_badges
from database import get_connection
from difficulties import Difficulty
from proximity import LocationReading, ProximityTarget, check_proximity
from pydantic import ValidationError
from teacher_access import database_unavailable
from utils.answer_check import check_answer
from utils.answer_location import validate_answer_location
from utils.ocr import InvalidPhoto, MAX_PHOTO_BYTES, OCRUnavailable
from utils.audio_storage import audio_path
from utils.clip_audio import resolve_clip_path
from utils.location_picker import LOCATIONS_PER_HUNT, NotEnoughLocations, pick_locations
from utils.ready_locations import IN_CLASS_POOL, ready_location_ids
from utils.request_body import read_limited_body
from utils.scoring import points_for_attempt, points_for_difficulty

router = APIRouter(prefix="/api/game", tags=["game"])
GameLanguage = Literal["zh", "fr", "de", "ja", "ko", "es"]

class StartGameRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    language_code: GameLanguage = "fr"
    difficulty: Difficulty = Difficulty.BASIC


@router.post("/start", status_code=201, summary="Start a game with five random locations")
def start_game(info: StartGameRequest = StartGameRequest(), user=Depends(require_player)):
    student_id, guest_id = player_ids(user)
    return create_game(student_id, info, guest_id=guest_id)


def player_ids(user):
    return (None, user["id"]) if user["role"] == "guest" else (user["id"], None)


def hunt_clip_ids(connection, hunt_id, location_ids):
    """The hunt's live clip choices for these rooms, by location id; dashboard games have none."""
    if hunt_id is None:
        return {}
    rows = connection.execute(
        """SELECT choice.location_id, choice.clip_id FROM hunt_clips AS choice
        JOIN location_clips AS clip ON clip.id = choice.clip_id
        WHERE choice.hunt_id = %s AND choice.location_id = ANY(%s) AND clip.retired_at IS NULL""",
        (hunt_id, list(location_ids)),
    ).fetchall()
    return {row["location_id"]: row["clip_id"] for row in rows}


def create_game(student_id, info: StartGameRequest, hunt_id=None, *, guest_id=None):
    try:
        with get_connection() as connection:
            hunt = assigned_hunt(connection, hunt_id)
            building, class_id = hunt["building"], hunt["class_id"]
            ready = ready_location_ids(connection, info.language_code, info.difficulty, building, class_id)
            location_ids = pick_locations(ready)
            game = connection.execute(
                """INSERT INTO game_sessions (student_id, language_code, difficulty, guest_id)
                VALUES (%s, %s, %s, %s) RETURNING id, language_code, difficulty, current_position""",
                (student_id, info.language_code, info.difficulty.value, guest_id),
            ).fetchone()
            # Same transaction as the insert, so a hunt game is never saved without its hunt.
            if hunt_id is not None:
                connection.execute(
                    "UPDATE game_sessions SET hunt_id = %s, hunt_building = %s, hunt_class_id = %s WHERE id = %s",
                    (hunt_id, building, class_id, game["id"]),
                )
            clip_ids = hunt_clip_ids(connection, hunt_id, location_ids)
            for position, location_id in enumerate(location_ids, start=1):
                connection.execute(
                    """INSERT INTO game_session_locations (game_session_id, position, location_id, clip_id)
                    VALUES (%s, %s, %s, %s)""",
                    (game["id"], position, location_id, clip_ids.get(location_id)),
                )
    except NotEnoughLocations:
        detail = ("Not enough ready locations in this building for this hunt"
                  if building is not None else "Not enough locations for this language yet")
        raise HTTPException(status_code=409, detail=detail) from None
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    # Locations stay hidden so the response does not give away the answers.
    return {
        "game_id": game["id"],
        "language_code": game["language_code"],
        "difficulty": game["difficulty"],
        "current_position": game["current_position"],
        "total_locations": LOCATIONS_PER_HUNT,
    }


def assigned_hunt(connection, hunt_id):
    """The hunt's building and class; both are None for a normal game."""
    if hunt_id is None:
        return {"building": None, "class_id": None}
    hunt = connection.execute(
        "SELECT building, class_id FROM assigned_hunts WHERE id = %s FOR KEY SHARE", (hunt_id,),
    ).fetchone()
    if hunt is None:
        raise HTTPException(status_code=404, detail="Hunt not found")
    return hunt


@router.get("/ongoing", summary="Your unfinished games, newest first")
def ongoing_games(user=Depends(require_player)):
    try:
        with get_connection() as connection:
            games = connection.execute(
                """SELECT id AS game_id, language_code, difficulty, current_position, started_at
                FROM game_sessions WHERE (student_id = %s OR guest_id = %s) AND finished_at IS NULL AND quit_at IS NULL
                ORDER BY started_at DESC, id""",
                player_ids(user),
            ).fetchall()
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    return [{**game, "total_locations": LOCATIONS_PER_HUNT} for game in games]


def current_location(game_id, user):
    """The location at the game's current position, or a 404/409/503 error."""
    try:
        with get_connection() as connection:
            location = connection.execute(
                """SELECT game_sessions.language_code, game_sessions.current_position, game_sessions.finished_at,
                game_session_locations.location_id, cardinality(game_session_locations.skipped_location_ids) AS revision,
                game_sessions.quit_at, game_sessions.difficulty, locations.building, locations.room_number, locations.latitude, locations.longitude, locations.radius_metres,
                FLOOR(EXTRACT(EPOCH FROM now() - game_sessions.started_at))::int AS elapsed_seconds,
                GREATEST(0, FLOOR(EXTRACT(EPOCH FROM now() - game_sessions.clue_started_at)))::int AS clue_elapsed_seconds,
                game_sessions.hunt_id, game_session_locations.clip_id, clip.retired_at AS clip_retired_at,
                clip.language_code AS clip_language_code
                FROM game_sessions
                JOIN game_session_locations ON game_session_locations.game_session_id = game_sessions.id
                    AND game_session_locations.position = game_sessions.current_position
                JOIN locations ON locations.id = game_session_locations.location_id
                LEFT JOIN location_clips AS clip ON clip.id = game_session_locations.clip_id
                WHERE game_sessions.id = %s AND (game_sessions.student_id = %s OR game_sessions.guest_id = %s)""",
                (game_id, *player_ids(user)),
            ).fetchone()
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    # Another student's game looks the same as a missing one, so games can't be peeked at.
    if location is None:
        raise HTTPException(status_code=404, detail="Game not found")
    if location["finished_at"]:
        raise HTTPException(status_code=409, detail="This game is already finished")
    if location["quit_at"]:
        raise HTTPException(status_code=409, detail="This game was quit")
    return location


@router.post("/{game_id}/quit", summary="Quit one of your unfinished games; its points go back to 0")
def quit_game(game_id: UUID, user=Depends(require_player)):
    try:
        with get_connection() as connection:
            # One UPDATE, so a game can't be quit after it was finished or quit already.
            game = connection.execute(
                """UPDATE game_sessions SET quit_at = now(), points = 0
                WHERE id = %s AND (student_id = %s OR guest_id = %s) AND finished_at IS NULL AND quit_at IS NULL
                RETURNING id AS game_id, quit_at""",
                (game_id, *player_ids(user)),
            ).fetchone()
            if game is None:
                exists = connection.execute(
                    "SELECT 1 FROM game_sessions WHERE id = %s AND (student_id = %s OR guest_id = %s)", (game_id, *player_ids(user)),
                ).fetchone()
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    # Another student's game looks the same as a missing one, like the other endpoints.
    if game is None and not exists:
        raise HTTPException(status_code=404, detail="Game not found")
    if game is None:
        raise HTTPException(status_code=409, detail="This game is already finished or quit")
    return game


@router.get("/{game_id}/clue", summary="The current clue: the building and where to get its audio")
def current_clue(game_id: UUID, user=Depends(require_player)):
    location = current_location(game_id, user)
    return clue_response(game_id, location)


def clue_response(game_id, location):
    # The room number is never sent as text, and the audio link doesn't contain it either.
    return {
        "position": location["current_position"],
        "clue_id": location["location_id"],
        "revision": location["revision"],
        "total_locations": LOCATIONS_PER_HUNT,
        # Basic only tests numbers, so it gets the building; Advanced and Expert must work it out from the clue.
        "building": location["building"] if location["difficulty"] == Difficulty.BASIC else None,
        "audio_url": f"/api/game/{game_id}/clue/audio?position={location['current_position']}&revision={location['revision']}",
        "elapsed_seconds": location["elapsed_seconds"],
        "clue_elapsed_seconds": location["clue_elapsed_seconds"],
    }


@router.post("/{game_id}/skip", summary="Replace the current hunt location")
def skip_location(game_id: UUID, position: Annotated[int, Query(ge=1, le=LOCATIONS_PER_HUNT)],
                  revision: Annotated[int, Query(ge=0)], user=Depends(require_player)):
    location = current_location(game_id, user)
    if (position, revision) != (location["current_position"], location["revision"]):
        raise HTTPException(status_code=409, detail="The clue has changed. Reload the hunt to continue.")
    try:
        with get_connection() as connection:
            # Answers also lock the location row before updating the game.
            spot = connection.execute(
                """SELECT location_id FROM game_session_locations
                WHERE game_session_id = %s AND position = %s AND location_id = %s AND found_at IS NULL FOR UPDATE""",
                (game_id, position, location["location_id"]),
            ).fetchone()
            game = connection.execute(
                """SELECT hunt_building, hunt_class_id FROM game_sessions WHERE id = %s AND current_position = %s
                AND finished_at IS NULL AND quit_at IS NULL FOR UPDATE""", (game_id, position),
            ).fetchone()
            if spot is None or game is None:
                raise HTTPException(status_code=409, detail="The clue has changed. Reload the hunt to continue.")
            candidates = connection.execute(
                """SELECT locations.* FROM locations JOIN location_clues ON location_clues.location_id = locations.id
                WHERE location_clues.language_code = %s AND locations.latitude IS NOT NULL
                  AND """ + IN_CLASS_POOL + """
                  AND (%s::text IS NULL OR locations.building = %s)
                  AND NOT EXISTS (SELECT 1 FROM game_session_locations AS used
                    WHERE used.game_session_id = %s
                    AND (used.location_id = locations.id OR locations.id = ANY(used.skipped_location_ids)))
                ORDER BY random()""", (location["language_code"], game["hunt_class_id"],
                                       game["hunt_building"], game["hunt_building"], game_id),
            ).fetchall()
            replacement = next((candidate for candidate in candidates
                                if audio_path(location["language_code"], candidate, location["difficulty"]).is_file()), None)
            if replacement is None:
                raise HTTPException(status_code=409, detail="No other playable location is available for this hunt.")
            clip_id = hunt_clip_ids(connection, location["hunt_id"], [replacement["id"]]).get(replacement["id"])
            connection.execute(
                """UPDATE game_session_locations SET skipped_location_ids = array_append(skipped_location_ids, location_id),
                skipped_location_listens = array_append(skipped_location_listens, listens),
                skipped_location_attempts = array_append(skipped_location_attempts, attempts),
                location_id = %s, clip_id = %s, attempts = 0, listens = 0 WHERE game_session_id = %s AND position = %s""",
                (replacement["id"], clip_id, game_id, position),
            )
            connection.execute("UPDATE game_sessions SET clue_started_at = now() WHERE id = %s", (game_id,))
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    return clue_response(game_id, {**location, "building": replacement["building"], "revision": revision + 1,
                                   "clue_elapsed_seconds": 0})


class HintReading(LocationReading):
    position: int = Field(ge=1, le=LOCATIONS_PER_HUNT)
    revision: int = Field(ge=0)


@router.get("/{game_id}/clue/hint", summary="Get a distance hint after five minutes on the current clue")
def clue_hint(game_id: UUID, reading: Annotated[HintReading, Query()], user=Depends(require_player)):
    location = current_location(game_id, user)
    if (reading.position, reading.revision) != (location["current_position"], location["revision"]):
        raise HTTPException(status_code=409, detail="The clue has changed. Reload the hunt to continue.")
    if location["clue_elapsed_seconds"] < 300:
        raise HTTPException(status_code=409, detail="Hints are available after five minutes on this clue.")
    try:
        target = ProximityTarget(latitude=location["latitude"], longitude=location["longitude"], radius_metres=10)
    except ValidationError:
        raise HTTPException(status_code=503, detail="Location hints are unavailable for this spot.") from None
    result = check_proximity(reading, target)
    if result in ("stale_location", "inaccurate_location"):
        raise HTTPException(status_code=422, detail="Your location is not recent or accurate enough. Please try again.")
    return {"message": "You are getting close" if result == "within_radius" else "You are too far"}


@router.get("/{game_id}/clue/audio", summary="Play the audio for the current clue")
def current_clue_audio(game_id: UUID, user=Depends(require_player)):
    location = current_location(game_id, user)
    try:
        path = resolve_clip_path(location)
    except ValueError:
        raise HTTPException(status_code=500, detail="Could not select clue audio. Please try again later.") from None
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Audio not found for this clue")
    return FileResponse(path, media_type="audio/mpeg")


async def read_photo(request: Request):
    """The photo sent as the request body (e.g. image/jpeg)."""
    return await read_limited_body(request, MAX_PHOTO_BYTES, "Photo is too large",
                                   "Please take a photo of the room number")


@router.post("/{game_id}/answer", summary="Submit a photo and GPS reading for the current spot")
def submit_answer(game_id: UUID, reading: Annotated[LocationReading, Query()],
                  user=Depends(require_player), photo=Depends(read_photo)):
    location = current_location(game_id, user)
    position = location["current_position"]
    validate_answer_location(reading, location)
    try:
        completion_points = points_for_difficulty(location["difficulty"])
    except ValueError:
        raise HTTPException(status_code=500, detail="Could not calculate points. Please try again later.") from None
    try:
        correct = check_answer(photo, location)
    except InvalidPhoto as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except OCRUnavailable:
        raise HTTPException(status_code=503, detail="Photo recognition is unavailable. Please try again later.") from None
    try:
        with get_connection() as connection:
            # Increment atomically so concurrent photos use the latest attempt count.
            spot = connection.execute(
                """UPDATE game_session_locations
                SET attempts = attempts + 1, found_at = CASE WHEN %s THEN now() ELSE found_at END
                WHERE game_session_id = %s AND position = %s AND location_id = %s
                AND found_at IS NULL RETURNING attempts""",
                (correct, game_id, position, location["location_id"]),
            ).fetchone()
            if spot is None:
                raise HTTPException(status_code=409, detail="This spot was already answered")
            awarded = points_for_attempt(completion_points, spot["attempts"]) if correct else 0
            # Gate both correct and incorrect submissions on the target that OCR checked.
            game = connection.execute(
                """UPDATE game_sessions
                SET current_position = LEAST(current_position + %s, %s), points = points + %s,
                    clue_started_at = CASE WHEN %s THEN now() ELSE clue_started_at END,
                    finished_at = CASE WHEN %s AND current_position = %s THEN now() ELSE finished_at END
                WHERE id = %s AND (student_id = %s OR guest_id = %s) AND current_position = %s AND finished_at IS NULL AND quit_at IS NULL
                RETURNING current_position, finished_at, points,
                    FLOOR(EXTRACT(EPOCH FROM finished_at - started_at))::int AS final_time_seconds""",
                (int(correct), LOCATIONS_PER_HUNT, awarded, correct, correct, LOCATIONS_PER_HUNT,
                 game_id, *player_ids(user), position),
            ).fetchone()
            if game is None:
                raise HTTPException(status_code=409, detail="This spot was already answered")
            # Same transaction as the answer, so progress and badges are never out of step.
            if correct and user["role"] == "student":
                award_badges(connection, user["id"])
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    finished = bool(game["finished_at"])
    return {
        "correct": correct,
        "attempts": spot["attempts"],
        "finished": finished,
        "next_position": game["current_position"] if correct and not finished else None,
        "points_awarded": awarded,
        "total_points": game["points"],
        "final_time_seconds": game["final_time_seconds"],
        "message": "Correct room!" if correct else "The room number is incorrect or unreadable. Please retake the photo.",
    }
