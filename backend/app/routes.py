from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.models import User
from app.report import render_report
from app.schemas import (
    PATIENT_ID_ERROR,
    ConditionCreate,
    ConditionRead,
    MedicationCreate,
    MedicationRead,
    SymptomCreate,
    SymptomCreatedResponse,
    SymptomRead,
    SymptomUpdate,
    TrendResponse,
    is_valid_patient_id,
)
from app.security import get_current_user

router = APIRouter(prefix="/api")

FORBIDDEN_MESSAGE = "You can only access your own records."


def check_owner(patient_id: str, user: User) -> None:
    if patient_id != user.patient_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, FORBIDDEN_MESSAGE)


def own_patient_id(patient_id: str, user: User = Depends(get_current_user)) -> str:
    """Path dependency: a valid patient ID that belongs to the logged-in user."""
    if not is_valid_patient_id(patient_id):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=PATIENT_ID_ERROR)
    check_owner(patient_id, user)
    return patient_id


def checked_range(start: date | None, end: date | None, default_days: int = 30) -> tuple[date, date]:
    end = end or datetime.now(timezone.utc).date()
    start = start or end - timedelta(days=default_days - 1)
    if start > end:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The start date must be on or before the end date.")
    if (end - start).days + 1 > services.MAX_RANGE_DAYS:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose a range of one year or less.")
    return start, end


# ---------- Symptoms ----------


@router.post("/symptoms", status_code=status.HTTP_201_CREATED, response_model=SymptomCreatedResponse)
def submit_symptom(symptom_data: SymptomCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    check_owner(symptom_data.patient_id, user)
    symptom = services.create_symptom(db, symptom_data)
    return {"message": "Symptom recorded successfully.", "symptom": symptom}


@router.get("/patients/{patient_id}/symptoms", response_model=list[SymptomRead])
def list_patient_symptoms(
    patient_id: str = Depends(own_patient_id),
    condition_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    return services.get_patient_symptoms(db, patient_id, condition_id, start, end)


@router.patch("/symptoms/{symptom_id}", response_model=SymptomRead)
def edit_symptom(
    symptom_id: int, changes: SymptomUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    symptom = services.get_owned_symptom(db, user.patient_id, symptom_id)
    # Only fields the client actually sent are changed (so notes can be cleared with null).
    return services.update_symptom(db, symptom, changes.model_dump(include=changes.model_fields_set))


@router.delete("/symptoms/{symptom_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_symptom(symptom_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    services.delete_symptom(db, services.get_owned_symptom(db, user.patient_id, symptom_id))


@router.get("/patients/{patient_id}/trends", response_model=TrendResponse)
def read_patient_trends(
    patient_id: str = Depends(own_patient_id),
    days: int = Query(services.TREND_DAYS, ge=7, le=services.MAX_RANGE_DAYS),
    condition_id: int | None = None,
    db: Session = Depends(get_db),
):
    return services.get_patient_trends(db, patient_id, days=days, condition_id=condition_id)


# ---------- Conditions ----------


@router.get("/conditions", response_model=list[ConditionRead])
def list_conditions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return services.list_conditions(db, user.patient_id)


@router.post("/conditions", status_code=status.HTTP_201_CREATED, response_model=ConditionRead)
def add_condition(data: ConditionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return services.create_condition(db, user.patient_id, data.name, data.severity)


@router.delete("/conditions/{condition_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_condition(condition_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    services.delete_condition(db, services.get_owned_condition(db, user.patient_id, condition_id))


# ---------- Medications ----------


@router.get("/medications", response_model=list[MedicationRead])
def list_medications(
    start: date | None = None,
    end: date | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return services.list_medications(db, user.patient_id, start, end)


@router.post("/medications", status_code=status.HTTP_201_CREATED, response_model=MedicationRead)
def add_medication(data: MedicationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return services.create_medication(db, user.patient_id, data)


@router.delete("/medications/{medication_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_medication(medication_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    services.delete_medication(db, services.get_owned_medication(db, user.patient_id, medication_id))


# ---------- Doctor report ----------


@router.get("/patients/{patient_id}/report", response_class=Response)
def download_report(
    patient_id: str = Depends(own_patient_id),
    start: date | None = None,
    end: date | None = None,
    condition_id: int | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    start, end = checked_range(start, end)
    pdf = render_report(services.build_report_data(db, user, start, end, condition_id))
    filename = f"healthtrack-{patient_id}-{start}-to-{end}.pdf"
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})
