import re
from datetime import date, datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import (
    BODY_AREAS,
    CONDITION_NAME_MAX_LENGTH,
    DESCRIPTION_MAX_LENGTH,
    NAME_MAX_LENGTH,
    NOTES_MAX_LENGTH,
    PATIENT_ID_MAX_LENGTH,
    SYMPTOM_TYPES,
)

PATIENT_ID_PATTERN = re.compile(rf"[A-Za-z0-9_-]{{1,{PATIENT_ID_MAX_LENGTH}}}")
PATIENT_ID_ERROR = (
    f"Patient ID must be 1-{PATIENT_ID_MAX_LENGTH} characters "
    "using only letters, numbers, hyphens or underscores."
)
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PASSWORD_MIN_LENGTH = 8

BodyArea = Literal[BODY_AREAS]
SymptomType = Literal[SYMPTOM_TYPES]


def is_valid_patient_id(patient_id: str) -> bool:
    return PATIENT_ID_PATTERN.fullmatch(patient_id) is not None


def as_utc(value: datetime) -> datetime:
    # SQLite does not store timezone information, so values read back are
    # naive. They were saved in UTC, so attach UTC to serialise with a "Z".
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def required_text(value: str, label: str, max_length: int) -> str:
    value = value.strip()
    if not value:
        raise ValueError(f"{label} must not be empty.")
    if len(value) > max_length:
        raise ValueError(f"{label} must be {max_length} characters or fewer.")
    return value


def optional_text(value: str | None, label: str, max_length: int) -> str | None:
    if value is None or not value.strip():
        return None
    return required_text(value, label, max_length)


# ---------- Accounts ----------


class RegisterRequest(BaseModel):
    email: str
    name: str
    password: str

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()
        if len(value) > 254 or not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("Enter a valid email address.")
        return value

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return required_text(value, "Name", NAME_MAX_LENGTH)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value) < PASSWORD_MIN_LENGTH:
            raise ValueError(f"Password must be at least {PASSWORD_MIN_LENGTH} characters.")
        if len(value) > 128:
            raise ValueError("Password must be 128 characters or fewer.")
        return value


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalise_email(cls, value: str) -> str:
        return value.strip().lower()


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(min_length=1, max_length=4096)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    patient_id: str
    email: str
    name: str


class AuthResponse(BaseModel):
    token: str
    user: UserRead


# ---------- Conditions ----------


class ConditionCreate(BaseModel):
    name: str
    severity: int | None = Field(default=None, strict=True, ge=1, le=10)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return required_text(value, "Condition name", CONDITION_NAME_MAX_LENGTH)


class ConditionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    severity: int | None = None


# ---------- Symptoms ----------


class SymptomDetails(BaseModel):
    """Optional details shared by create and update."""

    condition_id: int | None = None
    body_area: BodyArea | None = None
    symptom_type: SymptomType | None = None
    duration_minutes: int | None = Field(default=None, strict=True, ge=0, le=60 * 24 * 30)
    notes: str | None = None

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        return optional_text(value, "Notes", NOTES_MAX_LENGTH)


class SymptomCreate(SymptomDetails):
    patient_id: str
    description: str
    # strict=True stops Pydantic from converting 6.0, true or "6" into an int.
    severity: int = Field(strict=True, ge=1, le=10)

    @field_validator("patient_id")
    @classmethod
    def validate_patient_id(cls, value: str) -> str:
        value = value.strip()
        if not is_valid_patient_id(value):
            raise ValueError(PATIENT_ID_ERROR)
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        return required_text(value, "Description", DESCRIPTION_MAX_LENGTH)


class SymptomUpdate(SymptomDetails):
    """Every field is optional; only the fields sent are changed."""

    description: str | None = None
    severity: int | None = Field(default=None, strict=True, ge=1, le=10)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Description must not be empty.")
        return required_text(value, "Description", DESCRIPTION_MAX_LENGTH)

    @field_validator("severity")
    @classmethod
    def severity_not_null(cls, value: int | None) -> int:
        if value is None:
            raise ValueError("Severity must be a whole number from 1 to 10.")
        return value


class SymptomRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: str
    description: str
    severity: int
    timestamp: datetime
    condition_id: int | None
    condition_name: str | None
    body_area: str | None
    symptom_type: str | None
    duration_minutes: int | None
    notes: str | None
    updated_at: datetime | None

    @field_validator("timestamp", "updated_at")
    @classmethod
    def mark_as_utc(cls, value: datetime | None) -> datetime | None:
        return as_utc(value) if value else value


class SymptomCreatedResponse(BaseModel):
    message: str
    symptom: SymptomRead


# ---------- Medications ----------


class MedicationCreate(BaseModel):
    name: str
    dose: str
    taken_at: datetime | None = None
    condition_id: int | None = None
    notes: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return required_text(value, "Medication name", NAME_MAX_LENGTH)

    @field_validator("dose")
    @classmethod
    def validate_dose(cls, value: str) -> str:
        return required_text(value, "Dose", 50)

    @field_validator("taken_at")
    @classmethod
    def validate_taken_at(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        value = as_utc(value)
        # A few minutes of leeway allows for clocks that are slightly out of sync.
        if value > datetime.now(timezone.utc) + timedelta(minutes=5):
            raise ValueError("Time taken cannot be in the future.")
        return value

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, value: str | None) -> str | None:
        return optional_text(value, "Notes", 500)


class MedicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    dose: str
    taken_at: datetime
    condition_id: int | None
    condition_name: str | None
    notes: str | None

    @field_validator("taken_at")
    @classmethod
    def mark_as_utc(cls, value: datetime) -> datetime:
        return as_utc(value)


# ---------- Trends ----------


class DailySeverity(BaseModel):
    day: date
    average_severity: float | None
    entry_count: int


class TrendSummary(BaseModel):
    total_logs: int
    average_severity_30d: float | None
    max_severity_30d: int | None
    average_severity_7d: float | None
    entries_7d: int


class TrendResponse(BaseModel):
    patient_id: str
    start_date: date
    end_date: date
    days: list[DailySeverity]
    summary: TrendSummary
