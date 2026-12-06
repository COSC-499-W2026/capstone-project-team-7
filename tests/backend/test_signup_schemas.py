import pytest
from pydantic import ValidationError

from schemas import StudentSignupRequest


@pytest.fixture
def signup():
    return {
        "email": "student@example.com",
        "password": "MysecretPassword123",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "username": "ada",
    }


def test_valid_signup_normalizes_profile_but_preserves_password(signup):
    signup.update(first_name=" Ada ", last_name=" Lovelace ", username=" ada ",
                  email=" student@EXAMPLE.COM ",
                  password=" password with spaces ")
    request = StudentSignupRequest(**signup)
    assert request.model_dump() == {
        **signup, "first_name": "Ada", "last_name": "Lovelace", "username": "ada",
        "email": "student@example.com",
    }
    assert signup["password"] not in repr(request)


@pytest.mark.parametrize("email", ["Ada@example.com", "ada@example.com", " ADA@EXAMPLE.COM "])
def test_email_case_variants_normalize_to_same_address(signup, email):
    signup["email"] = email
    assert StudentSignupRequest(**signup).email == "ada@example.com"


@pytest.mark.parametrize("field", [
    "email", "password", "first_name", "last_name", "username",
])
@pytest.mark.parametrize("invalid", ["missing", None, "", "   ", 123])
def test_required_fields_reject_missing_blank_and_non_string_values(signup, field, invalid):
    if invalid == "missing":
        signup.pop(field)
    else:
        signup[field] = invalid
    with pytest.raises(ValidationError) as error:
        StudentSignupRequest(**signup)
    assert error.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize("email", [
    "student", "student@", "@example.com", "student@example", "a b@example.com",
])
def test_invalid_email_is_rejected(signup, email):
    signup["email"] = email
    with pytest.raises(ValidationError):
        StudentSignupRequest(**signup)


@pytest.mark.parametrize("field, value", [
    ("password", "a" * 7), ("password", " " * 8),
    ("password", "a" * 73), ("password", "é" * 37),
    ("username", "u" * 51),
])
def test_field_limits_are_enforced(signup, field, value):
    signup[field] = value
    with pytest.raises(ValidationError):
        StudentSignupRequest(**signup)


@pytest.mark.parametrize("password", ["a" * 8, "a" * 72, "é" * 36])
def test_password_boundaries_are_accepted(signup, password):
    signup.update(password=password, username="u" * 50)
    assert StudentSignupRequest(**signup).password == password


def test_client_cannot_supply_role(signup):
    with pytest.raises(ValidationError) as error:
        StudentSignupRequest(**signup, role="admin")
    assert error.value.errors()[0]["type"] == "extra_forbidden"


def test_student_number_is_optional():
    assert StudentSignupRequest(email="ada@example.com", password="MysecretPassword123",
                                first_name="Ada", last_name="Lovelace", username="ada").username == "ada"


def test_student_number_sent_anyway_is_ignored(signup):
    request = StudentSignupRequest(**signup, student_number="00123456")
    assert "student_number" not in request.model_dump()
    assert "00123456" not in repr(request)
