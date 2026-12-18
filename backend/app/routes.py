from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import (
    PATIENT_ID_ERROR,
    SymptomCreate,
    SymptomCreatedResponse,
    SymptomRead,
    TrendResponse,
    is_valid_patient_id,
)

router = APIRouter(prefix="/api")


def valid_patient_id(patient_id: str) -> str:
    if not is_valid_patient_id(patient_id):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=PATIENT_ID_ERROR)
    return patient_id


@router.post("/symptoms", status_code=status.HTTP_201_CREATED, response_model=SymptomCreatedResponse)
def submit_symptom(symptom_data: SymptomCreate, db: Session = Depends(get_db)):
    symptom = services.create_symptom(db, symptom_data)
    return {"message": "Symptom recorded successfully.", "symptom": symptom}


@router.get("/patients/{patient_id}/symptoms", response_model=list[SymptomRead])
def list_patient_symptoms(patient_id: str = Depends(valid_patient_id), db: Session = Depends(get_db)):
    return services.get_patient_symptoms(db, patient_id)


@router.get("/patients/{patient_id}/trends", response_model=TrendResponse)
def read_patient_trends(patient_id: str = Depends(valid_patient_id), db: Session = Depends(get_db)):
    return services.get_patient_trends(db, patient_id)
