"""Shared class creation for teacher and admin routes."""

from typing import Annotated

import psycopg
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from schemas import RequiredText


class ClassCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: RequiredText
    language_code: Annotated[RequiredText, Field(max_length=5, description="Language code, e.g. 'fr'")]


def insert_class(connection, teacher_id, info: ClassCreate):
    try:
        return connection.execute(
            """INSERT INTO classes (teacher_id, name, language_code) VALUES (%s, %s, %s)
            RETURNING id, name, language_code, class_code""",
            (teacher_id, info.name, info.language_code),
        ).fetchone()
    except psycopg.errors.ForeignKeyViolation as error:
        if error.diag.constraint_name == "classes_language_code_fkey":
            raise HTTPException(status_code=422, detail="Unknown language") from None
        raise
