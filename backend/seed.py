"""Create two fictional demo accounts with conditions, symptoms and medications.

Dates are relative to today so the charts always have data. An account that
already exists is skipped, so running the script again does not duplicate data.

The demo password comes from the HEALTHTRACK_DEMO_PASSWORD environment variable.
If it is not set, a random one is generated, saved to demo_password.txt (ignored
by Git) and printed. Run from the backend folder: python seed.py
"""

import os
import secrets
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

from sqlalchemy import select

from app.database import Base, SessionLocal, engine
from app.models import Condition, Medication, SymptomLog, User
from app.schemas import RegisterRequest
from app.services import register_user

PASSWORD_FILE = Path(__file__).resolve().parent / "demo_password.txt"

# (days ago, UTC hour, minute, description, severity, condition, symptom type, body area, minutes, notes)
DEMO_ACCOUNTS = {
    "alex@healthtrack.test": {
        "name": "Alex Morgan",
        "conditions": ["Migraine", "Lower back pain"],
        "symptoms": [
            (75, 9, 0, "Headache behind the eyes", 6, "Migraine", "Pain", "Head", 180, None),
            (62, 18, 30, "Stiff lower back after gardening", 5, "Lower back pain", "Pain", "Back", 240, None),
            (45, 9, 15, "Mild headache after a long day at work", 3, "Migraine", "Pain", "Head", 60, None),
            (27, 8, 0, "Headache since waking up", 5, "Migraine", "Pain", "Head", 120, "Slept badly"),
            (24, 14, 30, "Tiredness in the afternoon", 4, None, "Fatigue", "Whole body", None, None),
            (20, 7, 45, "Sore throat and slight fever", 6, None, "Fever", "Whole body", None, None),
            (20, 13, 10, "Fatigue, needed to rest", 4, None, "Fatigue", "Whole body", 90, None),
            (20, 21, 5, "Nausea after dinner", 8, "Migraine", "Nausea", "Stomach", 45, None),
            (15, 10, 20, "Sore throat improving", 3, None, "Pain", "Other", None, None),
            (9, 9, 0, "Migraine with sensitivity to light", 8, "Migraine", "Pain", "Head", 300, "Bright office lights"),
            (8, 18, 40, "Lingering headache", 6, "Migraine", "Pain", "Head", 120, None),
            (4, 11, 25, "Back pain after lifting boxes", 5, "Lower back pain", "Pain", "Back", 180, None),
            (1, 16, 0, "Mild back stiffness", 3, "Lower back pain", "Pain", "Back", 60, None),
        ],
        # (days ago, UTC hour, name, dose, condition)
        "medications": [
            (27, 8, "Ibuprofen", "400 mg", "Migraine"),
            (9, 9, "Sumatriptan", "50 mg", "Migraine"),
            (8, 19, "Ibuprofen", "400 mg", "Migraine"),
            (4, 12, "Paracetamol", "1 g", "Lower back pain"),
        ],
    },
    "sam@healthtrack.test": {
        "name": "Sam Lee",
        "conditions": ["Asthma", "Seasonal allergies"],
        "symptoms": [
            (29, 12, 0, "Seasonal allergies, sneezing", 4, "Seasonal allergies", "Other", "Head", None, None),
            (21, 9, 30, "Itchy eyes", 3, "Seasonal allergies", "Other", "Head", None, None),
            (14, 15, 45, "Shortness of breath while climbing stairs", 7, "Asthma", "Breathing", "Chest", 20, None),
            (14, 20, 15, "Chest tightness in the evening", 6, "Asthma", "Breathing", "Chest", 40, None),
            (6, 8, 10, "Cough in the morning", 5, "Asthma", "Cough", "Chest", None, None),
            (2, 19, 50, "Cough mostly gone", 2, "Asthma", "Cough", "Chest", None, None),
        ],
        "medications": [
            (14, 16, "Salbutamol inhaler", "2 puffs", "Asthma"),
            (21, 10, "Cetirizine", "10 mg", "Seasonal allergies"),
        ],
    },
    "test@healthtrack.test": {
        "name": "Test User",
        "conditions": ["Migraine", "Fatigue"],
        "symptoms": [
            (5, 9, 0, "Morning headache", 6, "Migraine", "Pain", "Head", 90, "Started after waking up"),
            (3, 15, 30, "Afternoon tiredness", 4, "Fatigue", "Fatigue", "Whole body", 120, None),
            (1, 11, 0, "Mild headache", 3, "Migraine", "Pain", "Head", 45, None),
        ],
        "medications": [
            (5, 9, "Ibuprofen", "400 mg", "Migraine"),
            (1, 11, "Paracetamol", "500 mg", "Migraine"),
        ],
    },
}


def demo_password() -> str:
    if os.getenv("HEALTHTRACK_DEMO_PASSWORD"):
        return os.environ["HEALTHTRACK_DEMO_PASSWORD"]
    if PASSWORD_FILE.exists():
        return PASSWORD_FILE.read_text().strip()
    password = secrets.token_urlsafe(9)
    PASSWORD_FILE.write_text(password + "\n")
    return password


def at(today, days_ago: int, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(today - timedelta(days=days_ago), time(hour, minute), tzinfo=timezone.utc)


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    today = datetime.now(timezone.utc).date()
    password = demo_password()

    with SessionLocal() as db:
        for email, account in DEMO_ACCOUNTS.items():
            if db.scalar(select(User).where(User.email == email)):
                print(f"{email}: already exists, skipping.")
                continue
            user = register_user(db, RegisterRequest(email=email, name=account["name"], password=password))
            conditions = {name: Condition(patient_id=user.patient_id, name=name) for name in account["conditions"]}
            db.add_all(conditions.values())
            db.flush()

            for days_ago, hour, minute, description, severity, condition, kind, area, minutes, notes in account["symptoms"]:
                db.add(
                    SymptomLog(
                        patient_id=user.patient_id,
                        description=description,
                        severity=severity,
                        timestamp=at(today, days_ago, hour, minute),
                        condition_id=conditions[condition].id if condition else None,
                        symptom_type=kind,
                        body_area=area,
                        duration_minutes=minutes,
                        notes=notes,
                    )
                )
            for days_ago, hour, name, dose, condition in account["medications"]:
                db.add(
                    Medication(
                        patient_id=user.patient_id,
                        name=name,
                        dose=dose,
                        taken_at=at(today, days_ago, hour),
                        condition_id=conditions[condition].id,
                    )
                )
            db.commit()
            print(f"{email}: created as {user.patient_id} with {len(account['symptoms'])} symptoms.")

    print(f"\nDemo login: alex@healthtrack.test or sam@healthtrack.test, password: {password}")


if __name__ == "__main__":
    seed()
