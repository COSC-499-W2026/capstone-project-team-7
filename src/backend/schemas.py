"""Request validation for student signup and account profile edits."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator, model_validator

from utils.passwords import validate_password

RequiredText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Username = Annotated[RequiredText, Field(max_length=50)]


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: RequiredText | None = None
    last_name: RequiredText | None = None
    username: Username | None = None

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set or any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("Provide at least one name or username and omit fields you want to keep")
        return self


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
