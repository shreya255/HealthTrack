from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import SymptomLog
from app.schemas import SymptomCreate


def create_symptom(db: Session, symptom_data: SymptomCreate) -> SymptomLog:
    symptom = SymptomLog(**symptom_data.model_dump())
    try:
        db.add(symptom)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(symptom)
    return symptom


def get_patient_symptoms(db: Session, patient_id: str) -> list[SymptomLog]:
    query = (
        select(SymptomLog)
        .where(SymptomLog.patient_id == patient_id)
        # id breaks ties so entries saved in the same instant keep insert order.
        .order_by(SymptomLog.timestamp, SymptomLog.id)
    )
    return list(db.scalars(query))


TREND_DAYS = 30
INSIGHT_DAYS = 7


def average(values: list[int]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


def to_utc_date(timestamp: datetime) -> date:
    # SQLite returns naive datetimes; they were stored in UTC.
    if timestamp.tzinfo is None:
        return timestamp.date()
    return timestamp.astimezone(timezone.utc).date()


def calculate_daily_averages(logs: list[SymptomLog], end_date: date, days: int = TREND_DAYS) -> list[dict]:
    """One entry per calendar day in the window; days without logs get None, not 0."""
    start_date = end_date - timedelta(days=days - 1)
    severities_by_day: dict[date, list[int]] = defaultdict(list)
    for log in logs:
        log_date = to_utc_date(log.timestamp)
        if start_date <= log_date <= end_date:
            severities_by_day[log_date].append(log.severity)

    daily_averages = []
    for offset in range(days):
        day = start_date + timedelta(days=offset)
        severities = severities_by_day.get(day, [])
        daily_averages.append(
            {"day": day, "average_severity": average(severities), "entry_count": len(severities)}
        )
    return daily_averages


def get_patient_trends(db: Session, patient_id: str, end_date: date | None = None) -> dict:
    end_date = end_date or datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=TREND_DAYS - 1)
    window_start = datetime.combine(start_date, time.min, tzinfo=timezone.utc)

    recent_logs = list(
        db.scalars(
            select(SymptomLog).where(
                SymptomLog.patient_id == patient_id, SymptomLog.timestamp >= window_start
            )
        )
    )
    daily_averages = calculate_daily_averages(recent_logs, end_date)
    # Filtering by date again keeps the summary consistent with the chart if a
    # log is dated after end_date.
    window_logs = [log for log in recent_logs if start_date <= to_utc_date(log.timestamp) <= end_date]
    window_severities = [log.severity for log in window_logs]
    week_start = end_date - timedelta(days=INSIGHT_DAYS - 1)
    week_severities = [log.severity for log in window_logs if to_utc_date(log.timestamp) >= week_start]
    total_logs = db.scalar(
        select(func.count()).select_from(SymptomLog).where(SymptomLog.patient_id == patient_id)
    )

    return {
        "patient_id": patient_id,
        "start_date": start_date,
        "end_date": end_date,
        "days": daily_averages,
        "summary": {
            "total_logs": total_logs,
            "average_severity_30d": average(window_severities),
            "max_severity_30d": max(window_severities, default=None),
            "average_severity_7d": average(week_severities),
            "entries_7d": len(week_severities),
        },
    }
