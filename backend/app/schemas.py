import re
from datetime import date, datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import DESCRIPTION_MAX_LENGTH, PATIENT_ID_MAX_LENGTH

PATIENT_ID_PATTERN = re.compile(rf"[A-Za-z0-9_-]{{1,{PATIENT_ID_MAX_LENGTH}}}")
PATIENT_ID_ERROR = (
    f"Patient ID must be 1-{PATIENT_ID_MAX_LENGTH} characters "
    "using only letters, numbers, hyphens or underscores."
)


def is_valid_patient_id(patient_id: str) -> bool:
    return PATIENT_ID_PATTERN.fullmatch(patient_id) is not None


class SymptomCreate(BaseModel):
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
        value = value.strip()
        if not value:
            raise ValueError("Description must not be empty.")
        if len(value) > DESCRIPTION_MAX_LENGTH:
            raise ValueError(f"Description must be {DESCRIPTION_MAX_LENGTH} characters or fewer.")
        return value


class SymptomRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: str
    description: str
    severity: int
    timestamp: datetime

    @field_validator("timestamp")
    @classmethod
    def mark_as_utc(cls, value: datetime) -> datetime:
        # SQLite does not store timezone information, so values read back are
        # naive. They were saved in UTC, so attach UTC to serialise with a "Z".
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class SymptomCreatedResponse(BaseModel):
    message: str
    symptom: SymptomRead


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
