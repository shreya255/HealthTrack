"""HTTP client for the HealthTrack API. The Streamlit server calls it directly."""

import os
from datetime import date
from urllib.parse import quote

import requests

# 127.0.0.1 rather than "localhost": on Windows, "localhost" is tried as IPv6 (::1)
# first, and the API only listens on IPv4, so every call would wait about two
# seconds for that attempt to fail.
API_BASE_URL = os.getenv("HEALTHTRACK_API_URL", "http://127.0.0.1:8000")
TIMEOUT_SECONDS = 10

# One shared session reuses connections instead of opening a new one per call.
_http = requests.Session()


class ApiError(Exception):
    def __init__(self, kind: str, message: str, field_errors: list[dict] | None = None):
        super().__init__(message)
        # "network": unreachable, "auth": not logged in (401), "validation": 422,
        # "conflict": 409, "not_found": 404 or 403, "server": anything else.
        self.kind = kind
        self.field_errors = field_errors or []


def _detail(response: requests.Response, fallback: str) -> tuple[str, list[dict]]:
    try:
        body = response.json()
    except ValueError:
        return fallback, []
    detail = body.get("detail", fallback)
    return (detail if isinstance(detail, str) else fallback), body.get("errors", [])


def _request(method: str, path: str, token: str | None = None, **kwargs) -> requests.Response:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        response = _http.request(
            method, f"{API_BASE_URL}{path}", headers=headers, timeout=TIMEOUT_SECONDS, **kwargs
        )
    except requests.RequestException as error:
        raise ApiError("network", "Could not reach the server.") from error

    if response.ok:
        return response
    message, field_errors = _detail(response, "The server could not complete the request.")
    kind = {401: "auth", 403: "not_found", 404: "not_found", 409: "conflict", 422: "validation"}.get(
        response.status_code, "server"
    )
    if kind == "server":
        message = "The server could not complete the request."
    raise ApiError(kind, message, field_errors)


def _json(method: str, path: str, token: str | None = None, **kwargs):
    response = _request(method, path, token, **kwargs)
    return response.json() if response.content else None


def _patient(patient_id: str) -> str:
    return f"/api/patients/{quote(patient_id, safe='')}"


def _clean(params: dict) -> dict:
    return {key: value for key, value in params.items() if value is not None}


# ---------- Accounts ----------


def register(email: str, name: str, password: str) -> dict:
    return _json("POST", "/api/auth/register", json={"email": email, "name": name, "password": password})


def login(email: str, password: str) -> dict:
    return _json("POST", "/api/auth/login", json={"email": email, "password": password})


def login_with_google(id_token: str) -> dict:
    return _json("POST", "/api/auth/google", json={"id_token": id_token})


def logout(token: str) -> None:
    _request("POST", "/api/auth/logout", token)


# ---------- Symptoms ----------


def fetch_symptoms(
    token: str, patient_id: str, condition_id: int | None = None, start: date | None = None, end: date | None = None
) -> list[dict]:
    params = _clean({"condition_id": condition_id, "start": start, "end": end})
    return _json("GET", f"{_patient(patient_id)}/symptoms", token, params=params)


def create_symptom(token: str, patient_id: str, description: str, severity: int, **details) -> dict:
    payload = {"patient_id": patient_id, "description": description, "severity": severity, **details}
    return _json("POST", "/api/symptoms", token, json=payload)


def update_symptom(token: str, symptom_id: int, changes: dict) -> dict:
    return _json("PATCH", f"/api/symptoms/{symptom_id}", token, json=changes)


def delete_symptom(token: str, symptom_id: int) -> None:
    _request("DELETE", f"/api/symptoms/{symptom_id}", token)


def fetch_trends(token: str, patient_id: str, days: int = 30, condition_id: int | None = None) -> dict:
    params = _clean({"days": days, "condition_id": condition_id})
    return _json("GET", f"{_patient(patient_id)}/trends", token, params=params)


# ---------- Conditions ----------


def fetch_conditions(token: str) -> list[dict]:
    return _json("GET", "/api/conditions", token)


def create_condition(token: str, name: str, severity: int | None = None) -> dict:
    return _json("POST", "/api/conditions", token, json={"name": name, "severity": severity})


def delete_condition(token: str, condition_id: int) -> None:
    _request("DELETE", f"/api/conditions/{condition_id}", token)


# ---------- Medications ----------


def fetch_medications(token: str, start: date | None = None, end: date | None = None) -> list[dict]:
    return _json("GET", "/api/medications", token, params=_clean({"start": start, "end": end}))


def create_medication(token: str, **fields) -> dict:
    return _json("POST", "/api/medications", token, json=fields)


def delete_medication(token: str, medication_id: int) -> None:
    _request("DELETE", f"/api/medications/{medication_id}", token)


# ---------- Report ----------


def fetch_report(token: str, patient_id: str, start: date, end: date, condition_id: int | None = None) -> bytes:
    params = _clean({"start": start, "end": end, "condition_id": condition_id})
    return _request("GET", f"{_patient(patient_id)}/report", token, params=params).content
