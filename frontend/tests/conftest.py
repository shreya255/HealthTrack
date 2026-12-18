from datetime import datetime, timedelta, timezone

import pytest

import api
from api import ApiError

class FakeApi:
    """In-memory stand-in for the backend so UI tests run without a server."""

    def __init__(self):
        self.records = {
            "P001": [self._record(1, "P001", "Headache", 6, days_ago=1)],
            "P002": [self._record(2, "P002", "Cough", 3, days_ago=2)],
        }
        self.next_id = 3
        self.saved = []
        self.fail_saves = False
        self.fail_loads = False

    @staticmethod
    def _record(record_id, patient_id, description, severity, days_ago=0):
        timestamp = (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"id": record_id, "patient_id": patient_id, "description": description,
                "severity": severity, "timestamp": timestamp}

    def fetch_symptoms(self, patient_id):
        if self.fail_loads:
            raise ApiError("network", "Could not reach the server.")
        return list(self.records.get(patient_id, []))

    def fetch_trends(self, patient_id):
        if self.fail_loads:
            raise ApiError("network", "Could not reach the server.")
        records = self.records.get(patient_id, [])
        severities = [record["severity"] for record in records]
        today = datetime.now(timezone.utc).date()
        days = []
        for offset in range(29, -1, -1):
            day = today - timedelta(days=offset)
            values = [r["severity"] for r in records if r["timestamp"].startswith(day.isoformat())]
            days.append({"day": day.isoformat(), "entry_count": len(values),
                         "average_severity": round(sum(values) / len(values), 1) if values else None})
        average = round(sum(severities) / len(severities), 1) if severities else None
        return {"patient_id": patient_id, "days": days, "summary": {
            "total_logs": len(records), "average_severity_30d": average,
            "max_severity_30d": max(severities, default=None),
            "average_severity_7d": average, "entries_7d": len(records)}}

    def create_symptom(self, patient_id, description, severity):
        if self.fail_saves:
            raise ApiError("network", "Could not reach the server.")
        record = self._record(self.next_id, patient_id, description, severity)
        self.next_id += 1
        self.records.setdefault(patient_id, []).append(record)
        self.saved.append(record)
        return {"message": "Symptom recorded successfully.", "symptom": record}


@pytest.fixture
def fake_api(monkeypatch):
    fake = FakeApi()
    # The app does `from api import ...` on every run, so patching the module is enough.
    for name in ("fetch_symptoms", "fetch_trends", "create_symptom"):
        monkeypatch.setattr(api, name, getattr(fake, name))
    return fake
