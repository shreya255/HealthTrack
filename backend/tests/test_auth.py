from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models import AuthSession, User
from app.security import hash_password, verify_password

PASSWORD = "correct-horse-battery"  # the password conftest registers users with


def test_register_returns_a_token_and_patient_id(anon_client):
    response = anon_client.post(
        "/api/auth/register", json={"email": " Alex@Example.com ", "name": "Alex Morgan", "password": PASSWORD}
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user"] == {"patient_id": "P001", "email": "alex@example.com", "name": "Alex Morgan"}
    assert len(body["token"]) > 30


def test_password_is_stored_hashed(client, db_session):
    user = db_session.scalar(select(User))

    assert PASSWORD not in user.password_hash
    assert user.password_hash.startswith("scrypt$")
    assert verify_password(PASSWORD, user.password_hash)


def test_hashes_are_salted():
    assert hash_password(PASSWORD) != hash_password(PASSWORD)


def test_session_token_is_stored_hashed(anon_client, db_session):
    token = anon_client.post(
        "/api/auth/register", json={"email": "a@example.com", "name": "A", "password": PASSWORD}
    ).json()["token"]

    assert db_session.scalar(select(AuthSession)).token_hash != token


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({"email": "not-an-email", "name": "A", "password": PASSWORD}, "email"),
        ({"email": "a@example.com", "name": "   ", "password": PASSWORD}, "name"),
        ({"email": "a@example.com", "name": "A", "password": "short"}, "password"),
    ],
    ids=["invalid-email", "blank-name", "short-password"],
)
def test_invalid_registration_is_rejected(anon_client, payload, field):
    response = anon_client.post("/api/auth/register", json=payload)

    assert response.status_code == 422
    assert [error["field"] for error in response.json()["errors"]] == [field]


def test_duplicate_email_is_rejected(client, anon_client):
    response = anon_client.post(
        "/api/auth/register", json={"email": "ALEX@example.com", "name": "Someone", "password": PASSWORD}
    )

    assert response.status_code == 409


def test_login_with_correct_password(client, anon_client):
    response = anon_client.post("/api/auth/login", json={"email": "alex@example.com", "password": PASSWORD})

    assert response.status_code == 200
    assert response.json()["user"]["patient_id"] == "P001"


@pytest.mark.parametrize(
    "credentials",
    [{"email": "alex@example.com", "password": "wrong-password"}, {"email": "nobody@example.com", "password": PASSWORD}],
    ids=["wrong-password", "unknown-email"],
)
def test_failed_login_gives_the_same_message(client, anon_client, credentials):
    response = anon_client.post("/api/auth/login", json=credentials)

    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password."


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/auth/me"),
        ("get", "/api/patients/P001/symptoms"),
        ("get", "/api/patients/P001/trends"),
        ("post", "/api/symptoms"),
        ("get", "/api/conditions"),
        ("get", "/api/medications"),
        ("get", "/api/patients/P001/report"),
    ],
)
def test_endpoints_require_login(client, anon_client, method, path):
    assert getattr(anon_client, method)(path).status_code == 401


def test_invalid_token_is_rejected(anon_client):
    response = anon_client.get("/api/auth/me", headers={"Authorization": "Bearer not-a-real-token"})

    assert response.status_code == 401


def test_expired_session_is_rejected(client, db_session):
    session = db_session.scalar(select(AuthSession))
    session.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()

    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert "expired" in response.json()["detail"]


def test_logout_ends_the_session(client):
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_patients_cannot_read_each_others_records(client, other_client):
    client.post("/api/symptoms", json={"patient_id": "P001", "description": "Private", "severity": 5})

    for path in ("/api/patients/P001/symptoms", "/api/patients/P001/trends", "/api/patients/P001/report"):
        response = other_client.get(path)
        assert response.status_code == 403
        assert "Private" not in response.text


def test_patients_cannot_write_to_another_record(client, other_client):
    response = other_client.post("/api/symptoms", json={"patient_id": "P001", "description": "Forged", "severity": 5})

    assert response.status_code == 403
    assert client.get("/api/patients/P001/symptoms").json() == []
