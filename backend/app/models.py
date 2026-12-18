from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base

PATIENT_ID_MAX_LENGTH = 20
DESCRIPTION_MAX_LENGTH = 500


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SymptomLog(Base):
    __tablename__ = "symptom_logs"
    __table_args__ = (
        CheckConstraint("severity BETWEEN 1 AND 10", name="ck_symptom_logs_severity_range"),
        CheckConstraint("length(trim(description)) > 0", name="ck_symptom_logs_description_not_blank"),
        CheckConstraint("length(trim(patient_id)) > 0", name="ck_symptom_logs_patient_id_not_blank"),
        # Supports "all logs for one patient, oldest first" without a full table scan.
        Index("ix_symptom_logs_patient_timestamp", "patient_id", "timestamp", "id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    patient_id: Mapped[str] = mapped_column(String(PATIENT_ID_MAX_LENGTH), nullable=False)
    description: Mapped[str] = mapped_column(String(DESCRIPTION_MAX_LENGTH), nullable=False)
    severity: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
