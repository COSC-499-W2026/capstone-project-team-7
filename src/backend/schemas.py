"""Request validation for student signup; persistence belongs to the service."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

from utils.passwords import validate_password

RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Username = Annotated[RequiredText, Field(max_length=50)]


class StudentSignupRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", hide_input_in_errors=True)

    email: EmailStr
    password: str = Field(min_length=8, repr=False)
    first_name: RequiredText
    last_name: RequiredText
    # Ignored. Remove in M2 once the signup page stops sending it.
    student_number: str | None = Field(default=None, exclude=True, repr=False)
    username: Username

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password(value)
