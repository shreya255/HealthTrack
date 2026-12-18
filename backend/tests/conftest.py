from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, enable_sqlite_foreign_keys, get_db
from app.main import app
from app.models import SymptomLog, User

PASSWORD = "correct-horse-battery"


@pytest.fixture
def db_session():
    # A fresh in-memory database per test. StaticPool reuses one connection,
    # which is required because each new connection to ":memory:" is empty.
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", enable_sqlite_foreign_keys)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def anon_client(db_session: Session):
    app.dependency_overrides[get_db] = lambda: db_session
    # Not used as a context manager on purpose: that would run the app's
    # startup hook, which creates the real database file.
    yield TestClient(app)
    app.dependency_overrides.clear()


def register(client: TestClient, email: str, name: str) -> TestClient:
    response = client.post("/api/auth/register", json={"email": email, "name": name, "password": PASSWORD})
    assert response.status_code == 201, response.text
    return TestClient(app, headers={"Authorization": f"Bearer {response.json()['token']}"})


@pytest.fixture
def client(anon_client: TestClient) -> TestClient:
    """Logged in as the first registered patient, P001."""
    return register(anon_client, "alex@example.com", "Alex Morgan")


@pytest.fixture
def other_client(client: TestClient, anon_client: TestClient) -> TestClient:
    """Logged in as a second patient, P002."""
    return register(anon_client, "sam@example.com", "Sam Lee")


@pytest.fixture
def add_symptom(db_session: Session):
    """Insert a log with an explicit timestamp, which the API never accepts."""

    def _add(patient_id: str, severity: int, timestamp: datetime, description: str = "Headache", **details) -> SymptomLog:
        if db_session.scalar(select(User).where(User.patient_id == patient_id)) is None:
            db_session.add(User(patient_id=patient_id, email=f"{patient_id}@example.com", name=patient_id, password_hash="x"))
            db_session.flush()  # the user row must exist before the symptom that refers to it
        symptom = SymptomLog(
            patient_id=patient_id, description=description, severity=severity, timestamp=timestamp, **details
        )
        db_session.add(symptom)
        db_session.commit()
        return symptom

    return _add
