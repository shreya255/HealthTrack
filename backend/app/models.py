from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

PATIENT_ID_MAX_LENGTH = 20
DESCRIPTION_MAX_LENGTH = 500
NOTES_MAX_LENGTH = 1000
NAME_MAX_LENGTH = 100
CONDITION_NAME_MAX_LENGTH = 60
BODY_AREAS = ("Head", "Chest", "Stomach", "Back", "Arms", "Legs", "Skin", "Whole body", "Other")
SYMPTOM_TYPES = ("Pain", "Nausea", "Fatigue", "Fever", "Cough", "Dizziness", "Breathing", "Other")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # The patient ID that records are filed under, e.g. "P001". Set after the
    # first insert, from the new row's id.
    patient_id: Mapped[str] = mapped_column(String(PATIENT_ID_MAX_LENGTH), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AuthSession(Base):
    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    # Only a hash of the token is stored, so a leaked database does not leak live sessions.
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped[User] = relationship()


class Condition(Base):
    __tablename__ = "conditions"
    __table_args__ = (UniqueConstraint("patient_id", "name", name="uq_conditions_patient_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.patient_id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(CONDITION_NAME_MAX_LENGTH), nullable=False)
    # How severe the condition usually is (1-10); optional.
    severity: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class SymptomLog(Base):
    __tablename__ = "symptom_logs"
    __table_args__ = (
        CheckConstraint("severity BETWEEN 1 AND 10", name="ck_symptom_logs_severity_range"),
        CheckConstraint("length(trim(description)) > 0", name="ck_symptom_logs_description_not_blank"),
        CheckConstraint("length(trim(patient_id)) > 0", name="ck_symptom_logs_patient_id_not_blank"),
        CheckConstraint("duration_minutes IS NULL OR duration_minutes >= 0", name="ck_symptom_logs_duration"),
        # Supports "all logs for one patient, oldest first" without a full table scan.
        Index("ix_symptom_logs_patient_timestamp", "patient_id", "timestamp", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[str] = mapped_column(
        String(PATIENT_ID_MAX_LENGTH), ForeignKey("users.patient_id", ondelete="CASCADE"), nullable=False
    )
    description: Mapped[str] = mapped_column(String(DESCRIPTION_MAX_LENGTH), nullable=False)
    severity: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    condition_id: Mapped[int | None] = mapped_column(ForeignKey("conditions.id", ondelete="SET NULL"))
    body_area: Mapped[str | None] = mapped_column(String(30))
    symptom_type: Mapped[str | None] = mapped_column(String(30))
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(String(NOTES_MAX_LENGTH))
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    condition: Mapped[Condition | None] = relationship()

    @property
    def condition_name(self) -> str | None:
        return self.condition.name if self.condition else None


class Medication(Base):
    __tablename__ = "medications"
    __table_args__ = (Index("ix_medications_patient_taken_at", "patient_id", "taken_at", "id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    patient_id: Mapped[str] = mapped_column(ForeignKey("users.patient_id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), nullable=False)
    dose: Mapped[str] = mapped_column(String(50), nullable=False)
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    condition_id: Mapped[int | None] = mapped_column(ForeignKey("conditions.id", ondelete="SET NULL"))
    notes: Mapped[str | None] = mapped_column(String(500))

    condition: Mapped[Condition | None] = relationship()

    @property
    def condition_name(self) -> str | None:
        return self.condition.name if self.condition else None
