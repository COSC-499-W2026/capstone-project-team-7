"""Rank completed guest runs by time within a language and difficulty."""

import psycopg
from fastapi import APIRouter, Depends

from auth import require_role
from database import get_connection
from difficulties import Difficulty
from game_session import GameLanguage
from teacher_access import database_unavailable

router = APIRouter(prefix="/api/guest-runs", tags=["leaderboards"])
require_staff = require_role("teacher", "admin")


@router.get("", dependencies=[Depends(require_staff)], summary="List the fastest completed guest runs")
def leaderboard(language_code: GameLanguage = "fr", difficulty: Difficulty = Difficulty.BASIC):
    try:
        with get_connection() as connection:
            return connection.execute(
                """WITH runs AS (
                    SELECT id, finished_at, finished_at - started_at AS elapsed
                    FROM game_sessions WHERE guest_id IS NOT NULL
                    AND finished_at IS NOT NULL AND quit_at IS NULL
                    AND language_code = %s AND difficulty = %s
                ) SELECT RANK() OVER (ORDER BY elapsed) AS rank,
                    FLOOR(EXTRACT(EPOCH FROM elapsed) * 1000)::bigint AS duration_ms
                FROM runs ORDER BY elapsed, finished_at, id LIMIT 10""",
                (language_code, difficulty.value),
            ).fetchall()
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
