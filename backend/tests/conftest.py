from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import SymptomLog


@pytest.fixture
def db_session():
    # A fresh in-memory database per test. StaticPool reuses one connection,
    # which is required because each new connection to ":memory:" is empty.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def client(db_session: Session):
    app.dependency_overrides[get_db] = lambda: db_session
    # Not used as a context manager on purpose: that would run the app's
    # startup hook, which creates the real database file.
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def add_symptom(db_session: Session):
    """Insert a log with an explicit timestamp, which the API never accepts."""

    def _add(patient_id: str, severity: int, timestamp: datetime, description: str = "Headache") -> SymptomLog:
        symptom = SymptomLog(
            patient_id=patient_id, description=description, severity=severity, timestamp=timestamp
        )
        db_session.add(symptom)
        db_session.commit()
        return symptom

    return _add
