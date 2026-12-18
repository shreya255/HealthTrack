from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError

from app import services
from app.models import SymptomLog, User

VALID_PAYLOAD = {"patient_id": "P001", "description": "Headache since morning", "severity": 6}


def post_symptom(client, **overrides):
    return client.post("/api/symptoms", json={**VALID_PAYLOAD, **overrides})


def error_fields(response) -> list[str]:
    return [error["field"] for error in response.json()["errors"]]


def test_create_symptom_returns_201_with_saved_record(client):
    response = post_symptom(client, description="  Headache since morning  ")

    assert response.status_code == 201
    body = response.json()
    assert body["message"] == "Symptom recorded successfully."
    symptom = body["symptom"]
    assert symptom["id"] > 0
    assert symptom["patient_id"] == "P001"
    assert symptom["description"] == "Headache since morning"
    assert symptom["severity"] == 6
    assert symptom["timestamp"].endswith("Z")


def test_timestamp_is_generated_by_backend(client):
    response = post_symptom(client, timestamp="2000-01-01T00:00:00Z")

    assert response.status_code == 201
    assert not response.json()["symptom"]["timestamp"].startswith("2000")


@pytest.mark.parametrize("severity", [1, 10])
def test_boundary_severity_values_are_accepted(client, severity):
    response = post_symptom(client, severity=severity)

    assert response.status_code == 201
    assert response.json()["symptom"]["severity"] == severity


def test_description_at_max_length_is_accepted(client):
    assert post_symptom(client, description="a" * 500).status_code == 201


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"description": ""}, "description"),
        ({"description": "   \n\t "}, "description"),
        ({"description": "a" * 501}, "description"),
        ({"patient_id": ""}, "patient_id"),
        ({"patient_id": "   "}, "patient_id"),
        ({"patient_id": "P001; DROP TABLE"}, "patient_id"),
        ({"patient_id": "P" * 21}, "patient_id"),
        ({"patient_id": 1}, "patient_id"),
        ({"severity": 0}, "severity"),
        ({"severity": 11}, "severity"),
        ({"severity": -3}, "severity"),
        ({"severity": 6.5}, "severity"),
        ({"severity": 6.0}, "severity"),
        ({"severity": True}, "severity"),
        ({"severity": "6"}, "severity"),
        ({"severity": None}, "severity"),
    ],
    ids=[
        "empty-description",
        "whitespace-description",
        "too-long-description",
        "empty-patient-id",
        "whitespace-patient-id",
        "patient-id-with-symbols",
        "too-long-patient-id",
        "numeric-patient-id",
        "severity-0",
        "severity-11",
        "negative-severity",
        "decimal-severity",
        "whole-float-severity",
        "boolean-severity",
        "string-severity",
        "null-severity",
    ],
)
def test_invalid_values_are_rejected(client, overrides, field):
    response = post_symptom(client, **overrides)

    assert response.status_code == 422
    assert error_fields(response) == [field]


@pytest.mark.parametrize("missing_field", ["patient_id", "description", "severity"])
def test_missing_required_fields_are_rejected(client, missing_field):
    payload = {key: value for key, value in VALID_PAYLOAD.items() if key != missing_field}

    response = client.post("/api/symptoms", json=payload)

    assert response.status_code == 422
    assert error_fields(response) == [missing_field]


def test_malformed_json_is_rejected(client):
    response = client.post(
        "/api/symptoms", content="{bad json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    assert error_fields(response) == ["body"]


def test_invalid_submission_is_not_saved(client):
    post_symptom(client, severity=11)

    assert client.get("/api/patients/P001/symptoms").json() == []


def test_database_failure_returns_generic_500(client, monkeypatch):
    def failing_create(db, symptom_data):
        raise OperationalError("INSERT INTO symptom_logs ...", {}, Exception("disk I/O error"))

    monkeypatch.setattr(services, "create_symptom", failing_create)

    response = post_symptom(client)

    assert response.status_code == 500
    assert response.json() == {"detail": "A database error occurred. Please try again later."}
    assert "disk I/O" not in response.text


@pytest.mark.parametrize("severity", [0, 11])
def test_database_constraint_rejects_out_of_range_severity(db_session, severity):
    # The patient must exist, so the only thing wrong with this row is the severity.
    db_session.add(User(patient_id="P001", email="p1@example.com", name="P1", password_hash="x"))
    db_session.commit()
    db_session.add(SymptomLog(patient_id="P001", description="Bypassing the API", severity=severity))

    with pytest.raises(IntegrityError):
        db_session.commit()


def test_retrieves_five_records_with_distinct_timestamps(client, add_symptom):
    start = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    for day in range(5):
        add_symptom("P001", severity=day + 1, timestamp=start + timedelta(days=day))

    response = client.get("/api/patients/P001/symptoms")

    assert response.status_code == 200
    symptoms = response.json()
    assert len(symptoms) == 5
    assert len({symptom["timestamp"] for symptom in symptoms}) == 5
    assert symptoms[0]["timestamp"] == "2026-12-01T09:00:00Z"


def test_records_are_sorted_oldest_first_even_when_inserted_out_of_order(client, add_symptom):
    base = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    add_symptom("P001", 3, base + timedelta(hours=5), description="newest")
    add_symptom("P001", 5, base, description="oldest")
    add_symptom("P001", 4, base + timedelta(hours=2), description="middle")

    descriptions = [s["description"] for s in client.get("/api/patients/P001/symptoms").json()]

    assert descriptions == ["oldest", "middle", "newest"]


def test_identical_timestamps_are_sorted_by_id(client, add_symptom):
    same_time = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    first = add_symptom("P001", 3, same_time, description="first")
    second = add_symptom("P001", 4, same_time, description="second")

    symptoms = client.get("/api/patients/P001/symptoms").json()

    assert [s["id"] for s in symptoms] == [first.id, second.id]


def test_only_the_requested_patients_records_are_returned(client, other_client):
    post_symptom(client, patient_id="P001", description="P001 headache")
    post_symptom(other_client, patient_id="P002", description="P002 nausea")

    symptoms = other_client.get("/api/patients/P002/symptoms").json()

    assert [s["description"] for s in symptoms] == ["P002 nausea"]


def test_patient_without_records_gets_empty_list(client):
    response = client.get("/api/patients/P001/symptoms")

    assert response.status_code == 200
    assert response.json() == []


def test_invalid_patient_id_in_url_is_rejected(client):
    response = client.get("/api/patients/bad id!/symptoms")

    assert response.status_code == 422
    assert "Patient ID" in response.json()["detail"]


@pytest.mark.parametrize(
    ("origin", "allowed"),
    [
        ("http://localhost:8501", True),
        ("http://127.0.0.1:8501", True),
        ("http://localhost:5173", False),
        ("https://example.com", False),
    ],
)
def test_cors_only_allows_the_frontend_origin(client, origin, allowed):
    response = client.options(
        "/api/symptoms",
        headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
    )

    assert (response.headers.get("access-control-allow-origin") == origin) is allowed


def test_valid_entry_gets_a_success_message(client):
    response = post_symptom(client)

    assert response.status_code == 201
    assert response.json()["message"] == "Symptom recorded successfully."


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"description": ""}, "Description must not be empty."),
        ({"description": "   "}, "Description must not be empty."),
        ({"description": "a" * 501}, "Description must be 500 characters or fewer."),
        ({"severity": 0}, "Severity must be a whole number from 1 to 10."),
        ({"severity": 11}, "Severity must be a whole number from 1 to 10."),
        ({"severity": 6.5}, "Severity must be a whole number from 1 to 10."),
        ({"severity": True}, "Severity must be a whole number from 1 to 10."),
        ({"severity": "6"}, "Severity must be a whole number from 1 to 10."),
        ({"severity": None}, "Severity must be a whole number from 1 to 10."),
        ({"description": 42}, "Description must be text."),
        ({"body_area": "Elbow"}, "Body area must be one of: Head, Chest, Stomach, Back, Arms, Legs, Skin, Whole body, Other."),
        ({"duration_minutes": -1}, "Duration must be a whole number of minutes from 0 to 43200."),
    ],
    ids=[
        "empty-description", "whitespace-description", "long-description", "severity-0", "severity-11",
        "decimal-severity", "boolean-severity", "string-severity", "null-severity", "numeric-description",
        "unknown-body-area", "negative-duration",
    ],
)
def test_invalid_input_gets_a_readable_message(client, overrides, message):
    response = post_symptom(client, **overrides)

    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "Some of the submitted values are invalid."
    assert [error["message"] for error in body["errors"]] == [message]


@pytest.mark.parametrize(
    ("missing_field", "message"),
    [("description", "Description is required."), ("severity", "Severity is required."),
     ("patient_id", "Patient ID is required.")],
)
def test_missing_fields_get_a_readable_message(client, missing_field, message):
    payload = {key: value for key, value in VALID_PAYLOAD.items() if key != missing_field}

    response = client.post("/api/symptoms", json=payload)

    assert [error["message"] for error in response.json()["errors"]] == [message]


def test_malformed_json_gets_a_readable_message(client):
    response = client.post("/api/symptoms", content="{bad json", headers={"Content-Type": "application/json"})

    assert response.json()["errors"] == [{"field": "body", "message": "The request body is not valid JSON."}]


def test_several_problems_are_reported_together(client):
    response = client.post("/api/symptoms", json={"patient_id": "P001", "description": " ", "severity": 12})

    assert {error["field"]: error["message"] for error in response.json()["errors"]} == {
        "description": "Description must not be empty.",
        "severity": "Severity must be a whole number from 1 to 10.",
    }
