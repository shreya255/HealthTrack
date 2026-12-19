from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import api
from api import ApiError

FRONTEND = Path(__file__).resolve().parents[1]
USER = {"patient_id": "P001", "email": "alex@example.com", "name": "Alex Morgan"}
PASSWORD = "correct-horse-battery"


def iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeApi:
    """In-memory stand-in for the backend, so UI tests run without a server."""

    def __init__(self):
        now = datetime.now(timezone.utc)
        self.conditions = [{"id": 1, "name": "Migraine"}]
        self.symptoms = [
            self._symptom(1, "Headache", 6, now - timedelta(days=1), condition_id=1),
            self._symptom(2, "Tired", 2, now - timedelta(days=2)),
        ]
        self.medications = [
            {"id": 1, "name": "Ibuprofen", "dose": "400 mg", "taken_at": iso(now - timedelta(days=1)),
             "condition_id": 1, "condition_name": "Migraine", "notes": None}
        ]
        self.next_id = 10
        self.calls = []
        self.fail_saves = False
        self.fail_loads = False
        self.expired = False
        self.google_error = None

    def _symptom(self, symptom_id, description, severity, moment, condition_id=None, **details):
        names = {c["id"]: c["name"] for c in getattr(self, "conditions", [])}
        return {"id": symptom_id, "patient_id": "P001", "description": description, "severity": severity,
                "timestamp": iso(moment), "condition_id": condition_id, "condition_name": names.get(condition_id),
                "body_area": details.get("body_area"), "symptom_type": details.get("symptom_type"),
                "duration_minutes": details.get("duration_minutes"), "notes": details.get("notes"), "updated_at": None}

    def _check(self, token, loading=True):
        if self.expired:
            raise ApiError("auth", "Your session has expired. Please log in again.")
        if loading and self.fail_loads:
            raise ApiError("network", "Could not reach the server.")

    # Accounts
    def login(self, email, password):
        if (email, password) != (USER["email"], PASSWORD):
            raise ApiError("auth", "Incorrect email or password.")
        return {"token": "token-1", "user": USER}

    def register(self, email, name, password):
        self.calls.append(("register", email, name))
        return {"token": "token-2", "user": {"patient_id": "P002", "email": email, "name": name}}

    def login_with_google(self, id_token):
        self.calls.append(("login_with_google", id_token))
        if self.google_error:
            raise self.google_error
        return {"token": "token-google", "user": {"patient_id": "P003", "email": "jamie@gmail.com", "name": "Jamie Rivera"}}

    def logout(self, token):
        self.calls.append(("logout",))

    # Symptoms
    def fetch_symptoms(self, token, patient_id, condition_id=None, start=None, end=None):
        self._check(token)
        self.calls.append(("fetch_symptoms", condition_id))
        return [s for s in self.symptoms if condition_id is None or s["condition_id"] == condition_id]

    def create_symptom(self, token, patient_id, description, severity, **details):
        self._check(token, loading=False)
        if self.fail_saves:
            raise ApiError("network", "Could not reach the server.")
        self.calls.append(("create_symptom", description, severity, details))
        symptom = self._symptom(self.next_id, description, severity, datetime.now(timezone.utc), **details)
        self.next_id += 1
        self.symptoms.append(symptom)
        return {"message": "Symptom recorded successfully.", "symptom": symptom}

    def update_symptom(self, token, symptom_id, changes):
        self.calls.append(("update_symptom", symptom_id, changes))
        return {}

    def delete_symptom(self, token, symptom_id):
        self.calls.append(("delete_symptom", symptom_id))

    def fetch_trends(self, token, patient_id, days=30, condition_id=None):
        self._check(token)
        records = [s for s in self.symptoms if condition_id is None or s["condition_id"] == condition_id]
        severities = [s["severity"] for s in records]
        today = datetime.now(timezone.utc).date()
        day_list = []
        for offset in range(days - 1, -1, -1):
            day = today - timedelta(days=offset)
            values = [s["severity"] for s in records if s["timestamp"].startswith(day.isoformat())]
            day_list.append({"day": day.isoformat(), "entry_count": len(values),
                             "average_severity": round(sum(values) / len(values), 1) if values else None})
        average = round(sum(severities) / len(severities), 1) if severities else None
        return {"days": day_list, "summary": {
            "total_logs": len(records), "average_severity_30d": average, "max_severity_30d": max(severities, default=None),
            "average_severity_7d": average, "entries_7d": len(records)}}

    # Conditions
    def fetch_conditions(self, token):
        self._check(token)
        return list(self.conditions)

    def create_condition(self, token, name, severity=None):
        if any(c["name"].lower() == name.lower() for c in self.conditions):
            raise ApiError("conflict", f"You already have a condition called {name}.")
        condition = {"id": self.next_id, "name": name, "severity": severity}
        self.next_id += 1
        self.conditions.append(condition)
        return condition

    def delete_condition(self, token, condition_id):
        self.calls.append(("delete_condition", condition_id))

    # Medications
    def fetch_medications(self, token, start=None, end=None):
        self._check(token)
        return list(self.medications)

    def create_medication(self, token, **fields):
        self.calls.append(("create_medication", fields))
        medication = {"id": self.next_id, "condition_name": None, **fields}
        self.next_id += 1
        self.medications.append(medication)
        return medication

    def delete_medication(self, token, medication_id):
        self.calls.append(("delete_medication", medication_id))

    def fetch_report(self, token, patient_id, start, end, condition_id=None):
        return b"%PDF-1.4 fake"


@pytest.fixture
def fake_api(monkeypatch):
    fake = FakeApi()
    # Views call `api.<function>` through the module, so patching the module is enough.
    for name in dir(fake):
        if not name.startswith("_") and hasattr(api, name) and callable(getattr(fake, name)):
            monkeypatch.setattr(api, name, getattr(fake, name))
    return fake


def start_app(signed_in: bool = True) -> AppTest:
    app = AppTest.from_file(str(FRONTEND / "streamlit_app.py"), default_timeout=30)
    if signed_in:
        app.session_state["token"] = "token-1"
        app.session_state["user"] = USER
    app.run()
    return app


def run_view(module: str) -> AppTest:
    """Run one page on its own, already signed in."""
    script = (
        "import streamlit as st\n"
        "st.session_state.setdefault('token', 'token-1')\n"
        f"st.session_state.setdefault('user', {USER!r})\n"
        f"from views import {module}\n"
        f"{module}.render()\n"
    )
    app = AppTest.from_string(script, default_timeout=30)
    app.run()
    return app


@pytest.fixture
def start(fake_api):
    return start_app


@pytest.fixture
def view(fake_api):
    return run_view
