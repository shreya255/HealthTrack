from sqlalchemy import select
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
