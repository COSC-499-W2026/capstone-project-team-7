"""Teachers assign a hunt to a class they own."""

from collections import Counter
from datetime import date
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from database import get_connection
from difficulties import Difficulty
from schemas import RequiredText
from teacher_access import database_unavailable, owned_class, require_teacher, teacher_connection
from utils.location_picker import LOCATIONS_PER_HUNT
from utils.ready_locations import ready_location_ids, ready_locations
from teacher_clips import own_clips

router = APIRouter(prefix="/api/teacher/classes", tags=["teacher"])


class HuntClipChoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    location_id: UUID = Field(description="The room that plays the clip")
    clip_id: UUID = Field(description="One of your own clips for that room and the hunt's difficulty")


class HuntAssignmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    difficulty: Difficulty
    due_date: date | None = None
    building: RequiredText | None = None
    clips: list[HuntClipChoice] = Field(
        default=[], max_length=20, description="Rooms that play one of your clips; other rooms play the default")

    @model_validator(mode="after")
    def building_matches_difficulty(self):
        if self.difficulty != Difficulty.BASIC and self.building is not None:
            raise ValueError("Building selection is only available for Basic hunts")
        return self

    @field_validator("clips")
    @classmethod
    def one_clip_per_room(cls, value):
        if len({choice.location_id for choice in value}) < len(value):
            raise ValueError("Choose only one clip per room")
        return value

    @field_validator("due_date")
    @classmethod
    def not_in_past(cls, value):
        if value is not None and value < date.today():
            raise ValueError("Due date cannot be in the past")
        return value


def check_clip_choices(connection, choices, teacher_id, language_code, difficulty):
    """422 unless every choice is the teacher's own live clip for that room, language and difficulty."""
    clips = own_clips(connection, teacher_id, language_code, difficulty)
    usable = {(clip["id"], clip["location_id"]) for clip in clips}
    for choice in choices:
        if (choice.clip_id, choice.location_id) not in usable:
            room = connection.execute(
                "SELECT building, room_number FROM locations WHERE id = %s", (choice.location_id,),
            ).fetchone()
            where = f" for {room['building']} {room['room_number']}" if room else ""
            raise HTTPException(status_code=422, detail=f"Your clip{where} can't be used in this hunt")


def save_clip_choices(connection, hunt_id, choices):
    for choice in choices:
        connection.execute(
            "INSERT INTO hunt_clips (hunt_id, location_id, clip_id) VALUES (%s, %s, %s)",
            (hunt_id, choice.location_id, choice.clip_id),
        )


def hunt_clips(connection, hunt_ids, teacher_id):
    """Each hunt's live clips that the teacher owns, by hunt id; after a class is reassigned,
    the previous teacher's clips still play but aren't shown."""
    rows = connection.execute(
        """SELECT choice.hunt_id, choice.location_id, locations.building, locations.room_number,
            choice.clip_id, clip.label
        FROM hunt_clips AS choice
        JOIN location_clips AS clip ON clip.id = choice.clip_id
        JOIN locations ON locations.id = choice.location_id
        WHERE choice.hunt_id = ANY(%s) AND clip.retired_at IS NULL AND clip.created_by = %s
        ORDER BY locations.building, locations.room_number""", (hunt_ids, teacher_id),
    ).fetchall()
    clips = {hunt_id: [] for hunt_id in hunt_ids}
    for row in rows:
        clips[row.pop("hunt_id")].append(row)
    return clips


@router.post("/{class_id}/hunts", status_code=201, summary="Assign a hunt to a class; it uses the class's language")
def assign_hunt(class_id: UUID, info: HuntAssignmentRequest, user=Depends(require_teacher)):
    try:
        with get_connection() as connection:
            classroom = connection.execute(
                "SELECT teacher_id, language_code, archived_at FROM classes WHERE id = %s", (class_id,),
            ).fetchone()
            if not classroom:
                raise HTTPException(status_code=404, detail="Class not found")
            if classroom["teacher_id"] != user["id"]:
                raise HTTPException(status_code=403, detail="You can only assign hunts to your own classes")
            if classroom["archived_at"] is not None:
                raise HTTPException(status_code=409, detail="This class is archived")
            language = classroom["language_code"]
            if info.building is not None:
                ready = ready_location_ids(connection, language, info.difficulty, info.building, class_id)
                if len(ready) < LOCATIONS_PER_HUNT:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Choose a building with at least {LOCATIONS_PER_HUNT} ready locations for this class's language.",
                    )
            check_clip_choices(connection, info.clips, user["id"], language, info.difficulty)
            hunt = connection.execute(
                """INSERT INTO assigned_hunts (class_id, language_code, difficulty, due_date, building)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, class_id, language_code, difficulty, due_date, building""",
                (class_id, language, info.difficulty.value, info.due_date, info.building),
            ).fetchone()
            save_clip_choices(connection, hunt["id"], info.clips)
            return hunt
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None


@router.get("/{class_id}/hunt-buildings", summary="List building choices for a Basic hunt")
def list_hunt_buildings(class_id: UUID, access=Depends(teacher_connection)):
    connection, teacher_id = access
    classroom = owned_class(connection, class_id, teacher_id)
    if not classroom:
        raise HTTPException(status_code=404, detail="Class not found")
    locations = ready_locations(connection, classroom["language_code"], Difficulty.BASIC, class_id=class_id)
    counts = Counter(location["building"] for location in locations)
    return sorted(building for building, count in counts.items() if count >= LOCATIONS_PER_HUNT)


@router.get("/{class_id}/hunts", summary="List the hunts assigned to a class you own, newest first")
def list_hunts(class_id: UUID, access=Depends(teacher_connection)):
    connection, teacher_id = access
    if not owned_class(connection, class_id, teacher_id):
        raise HTTPException(status_code=404, detail="Class not found")
    hunts = connection.execute(
        """SELECT id, difficulty, due_date, assigned_at, building FROM assigned_hunts
        WHERE class_id = %s ORDER BY assigned_at DESC, id""", (class_id,),
    ).fetchall()
    clips = hunt_clips(connection, [hunt["id"] for hunt in hunts], teacher_id)
    return [{**hunt, "clips": clips[hunt["id"]]} for hunt in hunts]


@router.delete("/{class_id}/hunts/{hunt_id}", status_code=204, summary="Delete a hunt from a class you own")
def delete_hunt(class_id: UUID, hunt_id: UUID, user=Depends(require_teacher)):
    try:
        with get_connection() as connection:
            if not owned_class(connection, class_id, user["id"]):
                raise HTTPException(status_code=404, detail="Class not found")
            deleted = connection.execute(
                "DELETE FROM assigned_hunts WHERE id = %s AND class_id = %s", (hunt_id, class_id),
            ).rowcount
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
    if not deleted:
        raise HTTPException(status_code=404, detail="Hunt not found")
    return Response(status_code=204)
