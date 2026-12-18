"""Load fictional demo symptoms for patients P001 and P002.

Dates are relative to today so the 30-day chart always has data. A patient
who already has records is skipped, so running the script twice does not
create duplicates. Run from the backend folder: python seed.py
"""

from datetime import datetime, time, timedelta, timezone

from sqlalchemy import func, select

from app.database import Base, SessionLocal, engine
from app.models import SymptomLog

# (days ago, UTC hour, minute, description, severity)
DEMO_SYMPTOMS = {
    "P001": [
        (45, 9, 15, "Mild headache after a long day at work", 3),
        (27, 8, 0, "Headache since waking up", 5),
        (24, 14, 30, "Tiredness in the afternoon", 4),
        (20, 7, 45, "Sore throat and slight fever", 6),
        (20, 13, 10, "Fatigue, needed to rest", 4),
        (20, 21, 5, "Nausea after dinner", 8),
        (15, 10, 20, "Sore throat improving", 3),
        (9, 9, 0, "Migraine with sensitivity to light", 8),
        (8, 18, 40, "Lingering headache", 6),
        (4, 11, 25, "Back pain after lifting boxes", 5),
        (1, 16, 0, "Mild back stiffness", 3),
    ],
    "P002": [
        (29, 12, 0, "Seasonal allergies, sneezing", 4),
        (21, 9, 30, "Itchy eyes", 3),
        (14, 15, 45, "Shortness of breath while climbing stairs", 7),
        (14, 20, 15, "Chest tightness in the evening", 6),
        (6, 8, 10, "Cough in the morning", 5),
        (2, 19, 50, "Cough mostly gone", 2),
    ],
}


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    today = datetime.now(timezone.utc).date()

    with SessionLocal() as db:
        for patient_id, symptoms in DEMO_SYMPTOMS.items():
            existing = db.scalar(
                select(func.count()).select_from(SymptomLog).where(SymptomLog.patient_id == patient_id)
            )
            if existing:
                print(f"{patient_id}: already has {existing} records, skipping.")
                continue

            for days_ago, hour, minute, description, severity in symptoms:
                timestamp = datetime.combine(
                    today - timedelta(days=days_ago), time(hour, minute), tzinfo=timezone.utc
                )
                db.add(
                    SymptomLog(
                        patient_id=patient_id,
                        description=description,
                        severity=severity,
                        timestamp=timestamp,
                    )
                )
            db.commit()
            print(f"{patient_id}: added {len(symptoms)} records.")


if __name__ == "__main__":
    seed()
