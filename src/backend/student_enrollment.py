"""Students join a class by entering its class code."""

from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from auth import require_student
from database import get_connection
from schemas import RequiredText
from teacher_access import database_unavailable
from utils.enrollment import enroll

router = APIRouter(prefix="/api/student/classes", tags=["student"])


class JoinClassRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    class_code: Annotated[
        RequiredText,
        Field(max_length=12, description="Code the teacher shared, e.g. 'ABC123DEF456'"),
        AfterValidator(str.upper),
    ]


@router.post("/join", status_code=201, summary="Enrol the signed-in student in a class by its code")
def join_class(info: JoinClassRequest, user=Depends(require_student)):
    try:
        with get_connection() as connection:
            # An archived class's code is treated as unknown, so it doesn't reveal that the class exists.
            classroom = connection.execute(
                "SELECT id, name, language_code FROM classes WHERE class_code = %s AND archived_at IS NULL",
                (info.class_code,),
            ).fetchone()
            if not classroom:
                raise HTTPException(status_code=404, detail="Class not found")
            if not enroll(connection, classroom["id"], user["id"]):
                raise HTTPException(status_code=409, detail="Already enrolled")
            return classroom
    except (psycopg.Error, RuntimeError):
        raise database_unavailable() from None
