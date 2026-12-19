from datetime import datetime, timedelta, timezone

import pytest

SYMPTOM = {"patient_id": "P001", "description": "Headache", "severity": 6}


def create_symptom(client, **fields):
    response = client.post("/api/symptoms", json={**SYMPTOM, **fields})
    assert response.status_code == 201, response.text
    return response.json()["symptom"]


def create_condition(client, name="Migraine"):
    response = client.post("/api/conditions", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()


# ---------- Richer entry details ----------


def test_symptom_details_are_saved(client):
    condition = create_condition(client)

    symptom = create_symptom(
        client,
        condition_id=condition["id"],
        body_area="Head",
        symptom_type="Pain",
        duration_minutes=90,
        notes="  After screen time  ",
    )

    assert symptom["condition_name"] == "Migraine"
    assert (symptom["body_area"], symptom["symptom_type"], symptom["duration_minutes"]) == ("Head", "Pain", 90)
    assert symptom["notes"] == "After screen time"


@pytest.mark.parametrize(
    ("details", "field"),
    [
        ({"body_area": "Elbow"}, "body_area"),
        ({"symptom_type": "Sneezing fit"}, "symptom_type"),
        ({"duration_minutes": -5}, "duration_minutes"),
        ({"duration_minutes": 1.5}, "duration_minutes"),
        ({"notes": "x" * 1001}, "notes"),
    ],
    ids=["unknown-body-area", "unknown-type", "negative-duration", "decimal-duration", "long-notes"],
)
def test_invalid_details_are_rejected(client, details, field):
    response = client.post("/api/symptoms", json={**SYMPTOM, **details})

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == [field]


def test_cannot_link_another_patients_condition(client, other_client):
    others_condition = create_condition(other_client, "Asthma")

    response = client.post("/api/symptoms", json={**SYMPTOM, "condition_id": others_condition["id"]})

    assert response.status_code == 404


# ---------- Edit and delete ----------


def test_edit_changes_only_the_fields_sent(client):
    symptom = create_symptom(client, notes="First note")

    response = client.patch(f"/api/symptoms/{symptom['id']}", json={"severity": 3, "notes": None})

    assert response.status_code == 200
    edited = response.json()
    assert (edited["severity"], edited["notes"], edited["description"]) == (3, None, "Headache")
    assert edited["timestamp"] == symptom["timestamp"]  # the original time is kept
    assert edited["updated_at"] is not None


@pytest.mark.parametrize(
    "changes",
    [{"description": "   "}, {"description": None}, {"severity": None}, {"severity": 11}, {"severity": True}],
    ids=["blank-description", "null-description", "null-severity", "severity-11", "boolean-severity"],
)
def test_invalid_edits_are_rejected(client, changes):
    symptom = create_symptom(client)

    assert client.patch(f"/api/symptoms/{symptom['id']}", json=changes).status_code == 422


def test_delete_removes_the_entry(client):
    symptom = create_symptom(client)

    assert client.delete(f"/api/symptoms/{symptom['id']}").status_code == 204
    assert client.get("/api/patients/P001/symptoms").json() == []
    assert client.delete(f"/api/symptoms/{symptom['id']}").status_code == 404


def test_cannot_edit_or_delete_another_patients_entry(client, other_client):
    symptom = create_symptom(client)

    assert other_client.patch(f"/api/symptoms/{symptom['id']}", json={"severity": 1}).status_code == 404
    assert other_client.delete(f"/api/symptoms/{symptom['id']}").status_code == 404
    assert client.get("/api/patients/P001/symptoms").json()[0]["severity"] == 6


# ---------- Conditions ----------


def test_conditions_are_listed_alphabetically_and_per_patient(client, other_client):
    create_condition(client, "Migraine")
    create_condition(client, "Asthma")
    create_condition(other_client, "Eczema")

    assert [c["name"] for c in client.get("/api/conditions").json()] == ["Asthma", "Migraine"]


def test_duplicate_condition_names_are_rejected_ignoring_case(client):
    create_condition(client, "Migraine")

    assert client.post("/api/conditions", json={"name": "migraine"}).status_code == 409


def test_deleting_a_condition_keeps_its_symptoms(client):
    condition = create_condition(client)
    create_symptom(client, condition_id=condition["id"])

    assert client.delete(f"/api/conditions/{condition['id']}").status_code == 204

    symptoms = client.get("/api/patients/P001/symptoms").json()
    assert len(symptoms) == 1
    assert symptoms[0]["condition_id"] is None


def test_symptoms_can_be_filtered_by_condition(client):
    migraine = create_condition(client, "Migraine")
    create_symptom(client, description="Aura", condition_id=migraine["id"])
    create_symptom(client, description="Unrelated")

    symptoms = client.get(f"/api/patients/P001/symptoms?condition_id={migraine['id']}").json()

    assert [s["description"] for s in symptoms] == ["Aura"]


# ---------- Medications ----------


def test_medication_is_logged_and_listed(client):
    taken_at = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()

    response = client.post("/api/medications", json={"name": "Ibuprofen", "dose": "400 mg", "taken_at": taken_at})

    assert response.status_code == 201
    medications = client.get("/api/medications").json()
    assert [(m["name"], m["dose"]) for m in medications] == [("Ibuprofen", "400 mg")]
    assert medications[0]["taken_at"].endswith("Z")


def test_medication_time_defaults_to_now(client):
    medication = client.post("/api/medications", json={"name": "Paracetamol", "dose": "500 mg"}).json()

    taken_at = datetime.fromisoformat(medication["taken_at"].replace("Z", "+00:00"))
    assert abs(datetime.now(timezone.utc) - taken_at) < timedelta(minutes=1)


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"name": " ", "dose": "1 tablet"}, "name"),
        ({"name": "Ibuprofen", "dose": ""}, "dose"),
        ({"name": "Ibuprofen", "dose": "400 mg", "taken_at": "2999-01-01T00:00:00Z"}, "taken_at"),
    ],
    ids=["blank-name", "blank-dose", "future-time"],
)
def test_invalid_medications_are_rejected(client, payload, field):
    response = client.post("/api/medications", json=payload)

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == [field]


def test_medications_are_private_and_deletable(client, other_client):
    medication = client.post("/api/medications", json={"name": "Ibuprofen", "dose": "400 mg"}).json()

    assert other_client.get("/api/medications").json() == []
    assert other_client.delete(f"/api/medications/{medication['id']}").status_code == 404
    assert client.delete(f"/api/medications/{medication['id']}").status_code == 204
    assert client.get("/api/medications").json() == []


# ---------- Trends and report ----------


def test_trends_accept_a_longer_range_for_the_calendar(client):
    create_symptom(client)

    body = client.get("/api/patients/P001/trends?days=90").json()

    assert len(body["days"]) == 90
    assert body["days"][-1]["entry_count"] == 1


@pytest.mark.parametrize("days", [6, 367])
def test_trend_range_is_limited(client, days):
    assert client.get(f"/api/patients/P001/trends?days={days}").status_code == 422


def test_trends_can_be_limited_to_one_condition(client):
    migraine = create_condition(client)
    create_symptom(client, severity=9, condition_id=migraine["id"])
    create_symptom(client, severity=1)

    summary = client.get(f"/api/patients/P001/trends?condition_id={migraine['id']}").json()["summary"]

    assert (summary["total_logs"], summary["average_severity_30d"]) == (1, 9.0)


def test_report_is_a_pdf(client):
    condition = create_condition(client)
    create_symptom(client, condition_id=condition["id"], body_area="Head", symptom_type="Pain", notes="Café visit")
    client.post("/api/medications", json={"name": "Ibuprofen", "dose": "400 mg"})

    response = client.get("/api/patients/P001/report")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert "attachment" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF")


def test_report_rejects_a_backwards_range(client):
    response = client.get("/api/patients/P001/report?start=2026-12-10&end=2026-12-01")

    assert response.status_code == 422


def test_condition_severity_is_optional_and_validated(client):
    assert create_condition(client, "Asthma")["severity"] is None
    response = client.post("/api/conditions", json={"name": "Migraine", "severity": 7})
    assert response.status_code == 201 and response.json()["severity"] == 7
    for bad in (0, 11, "high"):
        assert client.post("/api/conditions", json={"name": "Eczema", "severity": bad}).status_code == 422
