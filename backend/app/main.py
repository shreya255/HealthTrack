import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

from app.auth_routes import router as auth_router
from app.database import Base, engine
from app.models import BODY_AREAS, SYMPTOM_TYPES
from app.routes import router
from app.services import AlreadyExists, RecordNotFound

# Comma-separated list of browser origins allowed to call the API. The
# Streamlit frontend calls the API from its own server, so CORS does not apply
# to it; this list stops scripts on other websites from calling the API.
FRONTEND_ORIGINS = os.getenv(
    "FRONTEND_ORIGINS", "http://localhost:8501,http://127.0.0.1:8501"
).split(",")

logger = logging.getLogger("healthtrack")


def check_database_is_current() -> None:
    # create_all() adds missing tables but never changes existing ones, so a
    # database from the first version (no accounts) cannot be used as it is.
    inspector = inspect(engine)
    if inspector.has_table("conditions") and "severity" not in {c["name"] for c in inspector.get_columns("conditions")}:
        with engine.begin() as connection:  # a nullable column can be added in place, keeping the data
            connection.execute(text("ALTER TABLE conditions ADD COLUMN severity INTEGER"))
    if inspector.has_table("symptom_logs"):
        columns = {column["name"] for column in inspector.get_columns("symptom_logs")}
        if "body_area" not in columns:
            raise RuntimeError(
                "The database was created by an older version of HealthTrack. Stop the app, delete "
                "backend/healthtrack.db and start again (python run.py --seed recreates the demo data)."
            )


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_database_is_current()
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="HealthTrack API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


FIELD_LABELS = {
    "patient_id": "Patient ID",
    "description": "Description",
    "severity": "Severity",
    "condition_id": "Condition",
    "body_area": "Body area",
    "symptom_type": "Symptom type",
    "duration_minutes": "Duration",
    "notes": "Notes",
    "email": "Email",
    "name": "Name",
    "password": "Password",
    "dose": "Dose",
    "taken_at": "Time taken",
}
# One clear sentence per numeric field, whatever exactly was wrong with the value
# (out of range, a decimal, a boolean, a string or null).
NUMBER_RULES = {
    "severity": "Severity must be a whole number from 1 to 10.",
    "duration_minutes": "Duration must be a whole number of minutes from 0 to 43200.",
    "condition_id": "Condition must be the id of one of your conditions.",
}
ALLOWED_VALUES = {"body_area": BODY_AREAS, "symptom_type": SYMPTOM_TYPES}


def readable_message(field: str, error: dict) -> str:
    """Turn a Pydantic error into a sentence a patient (or a frontend) can show as-is."""
    label = FIELD_LABELS.get(field, field.replace("_", " ").capitalize())
    if error["type"] == "missing":
        return f"{label} is required."
    if error["type"] == "json_invalid":
        return "The request body is not valid JSON."
    if field in NUMBER_RULES and error["type"] != "value_error":
        return NUMBER_RULES[field]
    if field in ALLOWED_VALUES and error["type"] == "literal_error":
        return f"{label} must be one of: {', '.join(ALLOWED_VALUES[field])}."
    if error["type"] == "string_type":
        return f"{label} must be text."
    # Messages from our own validators in schemas.py are already written for people.
    return error["msg"].removeprefix("Value error, ")


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = []
    for error in exc.errors():
        field = error["loc"][-1]
        # Errors that are not about a named field (e.g. malformed JSON) end in
        # a character position instead of a field name.
        if not isinstance(field, str):
            field = "body"
        errors.append({"field": field, "message": readable_message(field, error)})
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": "Some of the submitted values are invalid.", "errors": errors},
    )


@app.exception_handler(RecordNotFound)
async def handle_not_found(request: Request, exc: RecordNotFound) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(AlreadyExists)
async def handle_conflict(request: Request, exc: AlreadyExists) -> JSONResponse:
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


@app.exception_handler(SQLAlchemyError)
async def handle_database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
    # Log the real error for developers, but never send it to the client.
    logger.exception("Database error while handling %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "A database error occurred. Please try again later."},
    )


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth_router)
app.include_router(router)
