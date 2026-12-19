"""Database work and calculations. No HTTP here: routes translate the errors below."""

import secrets
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import AuthSession, Condition, Medication, SymptomLog, User
from app.schemas import MedicationCreate, RegisterRequest, SymptomCreate
from app.security import DUMMY_PASSWORD_HASH, GOOGLE_ONLY_PASSWORD_HASH, hash_password, verify_password

TREND_DAYS = 30
INSIGHT_DAYS = 7
MAX_RANGE_DAYS = 366


class RecordNotFound(Exception):
    """The record does not exist or belongs to another patient (we do not say which)."""


class AlreadyExists(Exception):
    pass


class GoogleLoginRefused(Exception):
    """The Google token was valid, but cannot be used to log in (see the message)."""


def _commit(db: Session) -> None:
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise


def _utc_midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


def to_utc_date(timestamp: datetime) -> date:
    # SQLite returns naive datetimes; they were stored in UTC.
    if timestamp.tzinfo is None:
        return timestamp.date()
    return timestamp.astimezone(timezone.utc).date()


def average(values: list[int]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None


# ---------- Accounts ----------


def _create_user(db: Session, email: str, name: str, password_hash: str) -> User:
    # The patient ID comes from the row id, which only exists after the insert.
    user = User(email=email, name=name, password_hash=password_hash, patient_id=f"new-{secrets.token_hex(6)}")
    db.add(user)
    db.flush()
    user.patient_id = f"P{user.id:03d}"
    _commit(db)
    return user


def register_user(db: Session, data: RegisterRequest) -> User:
    if db.scalar(select(User).where(User.email == data.email)):
        raise AlreadyExists("An account with this email already exists.")
    return _create_user(db, data.email, data.name, hash_password(data.password))


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(select(User).where(User.email == email))
    if user is None or user.password_hash == GOOGLE_ONLY_PASSWORD_HASH:
        verify_password(password, DUMMY_PASSWORD_HASH)  # same work as a real check
        return None
    return user if verify_password(password, user.password_hash) else None


def login_with_google(db: Session, claims: dict) -> User:
    """Find or create the account for a verified Google identity."""
    if not claims.get("email") or not claims.get("email_verified"):
        raise GoogleLoginRefused("Your Google account has no verified email address.")
    email = claims["email"].strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        name = (claims.get("name") or email.split("@")[0]).strip()[:100]
        return _create_user(db, email, name, GOOGLE_ONLY_PASSWORD_HASH)
    if user.password_hash != GOOGLE_ONLY_PASSWORD_HASH:
        # Password accounts never proved they own their email address, so linking
        # one to a Google login could hand someone else's pre-registered account
        # to this person (or this person's account to them). Keep them separate.
        raise GoogleLoginRefused(
            "This email already has a HealthTrack account with a password. Log in with your password instead."
        )
    return user


def end_session(db: Session, session: AuthSession) -> None:
    db.delete(session)
    _commit(db)


# ---------- Conditions ----------


def list_conditions(db: Session, patient_id: str) -> list[Condition]:
    return list(db.scalars(select(Condition).where(Condition.patient_id == patient_id).order_by(Condition.name)))


def create_condition(db: Session, patient_id: str, name: str, severity: int | None = None) -> Condition:
    existing = db.scalar(
        select(Condition).where(Condition.patient_id == patient_id, func.lower(Condition.name) == name.lower())
    )
    if existing:
        raise AlreadyExists(f"You already have a condition called {existing.name}.")
    condition = Condition(patient_id=patient_id, name=name, severity=severity)
    db.add(condition)
    _commit(db)
    db.refresh(condition)
    return condition


def get_owned_condition(db: Session, patient_id: str, condition_id: int) -> Condition:
    condition = db.get(Condition, condition_id)
    if condition is None or condition.patient_id != patient_id:
        raise RecordNotFound("Condition not found.")
    return condition


def delete_condition(db: Session, condition: Condition) -> None:
    # Linked symptoms and medications keep their data; the link is set to NULL.
    db.delete(condition)
    _commit(db)


def _check_condition(db: Session, patient_id: str, condition_id: int | None) -> None:
    if condition_id is not None:
        get_owned_condition(db, patient_id, condition_id)


# ---------- Symptoms ----------


def create_symptom(db: Session, symptom_data: SymptomCreate) -> SymptomLog:
    _check_condition(db, symptom_data.patient_id, symptom_data.condition_id)
    symptom = SymptomLog(**symptom_data.model_dump())
    db.add(symptom)
    _commit(db)
    db.refresh(symptom)
    return symptom


def get_patient_symptoms(
    db: Session,
    patient_id: str,
    condition_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
) -> list[SymptomLog]:
    query = select(SymptomLog).where(SymptomLog.patient_id == patient_id)
    if condition_id is not None:
        query = query.where(SymptomLog.condition_id == condition_id)
    if start is not None:
        query = query.where(SymptomLog.timestamp >= _utc_midnight(start))
    if end is not None:
        query = query.where(SymptomLog.timestamp < _utc_midnight(end + timedelta(days=1)))
    # id breaks ties so entries saved in the same instant keep insert order.
    return list(db.scalars(query.order_by(SymptomLog.timestamp, SymptomLog.id)))


def get_owned_symptom(db: Session, patient_id: str, symptom_id: int) -> SymptomLog:
    symptom = db.get(SymptomLog, symptom_id)
    if symptom is None or symptom.patient_id != patient_id:
        raise RecordNotFound("Symptom entry not found.")
    return symptom


def update_symptom(db: Session, symptom: SymptomLog, changes: dict) -> SymptomLog:
    if "condition_id" in changes:
        _check_condition(db, symptom.patient_id, changes["condition_id"])
    for field, value in changes.items():
        setattr(symptom, field, value)
    symptom.updated_at = datetime.now(timezone.utc)
    _commit(db)
    db.refresh(symptom)
    return symptom


def delete_symptom(db: Session, symptom: SymptomLog) -> None:
    db.delete(symptom)
    _commit(db)


# ---------- Medications ----------


def list_medications(db: Session, patient_id: str, start: date | None = None, end: date | None = None) -> list[Medication]:
    query = select(Medication).where(Medication.patient_id == patient_id)
    if start is not None:
        query = query.where(Medication.taken_at >= _utc_midnight(start))
    if end is not None:
        query = query.where(Medication.taken_at < _utc_midnight(end + timedelta(days=1)))
    return list(db.scalars(query.order_by(Medication.taken_at, Medication.id)))


def create_medication(db: Session, patient_id: str, data: MedicationCreate) -> Medication:
    _check_condition(db, patient_id, data.condition_id)
    values = data.model_dump(exclude_none=True)  # a missing taken_at falls back to "now"
    medication = Medication(patient_id=patient_id, **values)
    db.add(medication)
    _commit(db)
    db.refresh(medication)
    return medication


def get_owned_medication(db: Session, patient_id: str, medication_id: int) -> Medication:
    medication = db.get(Medication, medication_id)
    if medication is None or medication.patient_id != patient_id:
        raise RecordNotFound("Medication entry not found.")
    return medication


def delete_medication(db: Session, medication: Medication) -> None:
    db.delete(medication)
    _commit(db)


# ---------- Analytics ----------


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


def get_patient_trends(
    db: Session,
    patient_id: str,
    end_date: date | None = None,
    days: int = TREND_DAYS,
    condition_id: int | None = None,
) -> dict:
    end_date = end_date or datetime.now(timezone.utc).date()
    start_date = end_date - timedelta(days=days - 1)
    # The summary always covers 30 and 7 days, even when the chart shows more or fewer.
    window_start = min(start_date, end_date - timedelta(days=TREND_DAYS - 1))
    recent_logs = get_patient_symptoms(db, patient_id, condition_id, start=window_start)

    month_start = end_date - timedelta(days=TREND_DAYS - 1)
    week_start = end_date - timedelta(days=INSIGHT_DAYS - 1)
    month_severities = [log.severity for log in recent_logs if month_start <= to_utc_date(log.timestamp) <= end_date]
    week_severities = [log.severity for log in recent_logs if week_start <= to_utc_date(log.timestamp) <= end_date]

    count_query = select(func.count()).select_from(SymptomLog).where(SymptomLog.patient_id == patient_id)
    if condition_id is not None:
        count_query = count_query.where(SymptomLog.condition_id == condition_id)

    return {
        "patient_id": patient_id,
        "start_date": start_date,
        "end_date": end_date,
        "days": calculate_daily_averages(recent_logs, end_date, days),
        "summary": {
            "total_logs": db.scalar(count_query),
            "average_severity_30d": average(month_severities),
            "max_severity_30d": max(month_severities, default=None),
            "average_severity_7d": average(week_severities),
            "entries_7d": len(week_severities),
        },
    }


def build_report_data(db: Session, user: User, start: date, end: date, condition_id: int | None = None) -> dict:
    """Everything the doctor report shows, for one patient and date range."""
    condition = get_owned_condition(db, user.patient_id, condition_id) if condition_id is not None else None
    symptoms = get_patient_symptoms(db, user.patient_id, condition_id, start, end)
    medications = list_medications(db, user.patient_id, start, end)
    if condition is not None:
        medications = [m for m in medications if m.condition_id == condition.id]
    severities = [s.severity for s in symptoms]
    return {
        "patient_name": user.name,
        "patient_id": user.patient_id,
        "condition_name": condition.name if condition else None,
        "start": start,
        "end": end,
        "symptoms": symptoms,
        "medications": medications,
        "daily": calculate_daily_averages(symptoms, end, (end - start).days + 1),
        "entry_count": len(severities),
        "average_severity": average(severities),
        "max_severity": max(severities, default=None),
        "top_types": Counter(s.symptom_type for s in symptoms if s.symptom_type).most_common(5),
        "top_areas": Counter(s.body_area for s in symptoms if s.body_area).most_common(5),
    }
