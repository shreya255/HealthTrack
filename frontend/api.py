"""HTTP client for the HealthTrack API. The Streamlit server calls it directly."""

import os
from urllib.parse import quote

import requests

API_BASE_URL = os.getenv("HEALTHTRACK_API_URL", "http://localhost:8000")
TIMEOUT_SECONDS = 5


class ApiError(Exception):
    def __init__(self, kind: str, message: str, field_errors: list[dict] | None = None):
        super().__init__(message)
        # "network": server unreachable, "validation": 422, "server": anything else.
        self.kind = kind
        self.field_errors = field_errors or []


def _request(method: str, path: str, **kwargs) -> dict | list:
    try:
        response = requests.request(method, f"{API_BASE_URL}{path}", timeout=TIMEOUT_SECONDS, **kwargs)
    except requests.RequestException as error:
        raise ApiError("network", "Could not reach the server.") from error

    if response.ok:
        return response.json()
    if response.status_code == 422:
        try:
            body = response.json()
        except ValueError:
            body = {}
        raise ApiError("validation", body.get("detail", "Some values are invalid."), body.get("errors", []))
    raise ApiError("server", "The server could not complete the request.")


def fetch_symptoms(patient_id: str) -> list[dict]:
    return _request("GET", f"/api/patients/{quote(patient_id, safe='')}/symptoms")


def fetch_trends(patient_id: str) -> dict:
    return _request("GET", f"/api/patients/{quote(patient_id, safe='')}/trends")


def create_symptom(patient_id: str, description: str, severity: int) -> dict:
    payload = {"patient_id": patient_id, "description": description, "severity": severity}
    return _request("POST", "/api/symptoms", json=payload)
