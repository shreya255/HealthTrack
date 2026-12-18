import pytest

from app import security

PASSWORD = "correct-horse-battery"  # the password conftest registers users with
CLIENT_ID = "test-client.apps.googleusercontent.com"
GOOD_CLAIMS = {"email": "Jamie@Gmail.com", "email_verified": True, "name": "Jamie Rivera", "aud": CLIENT_ID}


@pytest.fixture
def google(monkeypatch):
    """Pretend Google verified the token; tests choose the claims or a failure."""
    state = {"claims": dict(GOOD_CLAIMS), "error": None, "tokens": []}

    def fake_verify(token: str) -> dict:
        state["tokens"].append(token)
        if state["error"]:
            raise ValueError(state["error"])
        return state["claims"]

    monkeypatch.setattr(security, "GOOGLE_CLIENT_ID", CLIENT_ID)
    monkeypatch.setattr(security, "verify_google_id_token", fake_verify)
    return state


def google_login(client, token="a-google-id-token"):
    return client.post("/api/auth/google", json={"id_token": token})


def test_first_google_login_creates_an_account(anon_client, google):
    response = google_login(anon_client)

    assert response.status_code == 200
    assert response.json()["user"] == {"patient_id": "P001", "email": "jamie@gmail.com", "name": "Jamie Rivera"}
    assert google["tokens"] == ["a-google-id-token"]  # the token was checked, not trusted


def test_next_google_login_returns_the_same_account(anon_client, google):
    first = google_login(anon_client).json()
    second = google_login(anon_client).json()

    assert first["user"] == second["user"]
    assert first["token"] != second["token"]  # each login gets its own session


def test_google_session_token_works_for_records(anon_client, google):
    token = google_login(anon_client).json()["token"]

    response = anon_client.post(
        "/api/symptoms",
        json={"patient_id": "P001", "description": "Headache", "severity": 5},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201


def test_token_that_fails_verification_is_rejected(anon_client, google):
    google["error"] = "Token expired"

    response = google_login(anon_client)

    assert response.status_code == 401
    assert response.json()["detail"] == "Google sign-in could not be verified. Please try again."


def test_unverified_google_email_is_refused(anon_client, google):
    google["claims"] = {**GOOD_CLAIMS, "email_verified": False}

    response = google_login(anon_client)

    assert response.status_code == 409
    assert "no verified email" in response.json()["detail"]


def test_google_login_does_not_take_over_a_password_account(client, anon_client, google):
    google["claims"] = {**GOOD_CLAIMS, "email": "alex@example.com"}  # registered with a password in conftest

    response = google_login(anon_client)

    assert response.status_code == 409
    assert "Log in with your password instead" in response.json()["detail"]


def test_google_accounts_cannot_use_password_login(anon_client, google):
    google_login(anon_client)

    for password in ("", "!google-account", PASSWORD):
        response = anon_client.post("/api/auth/login", json={"email": "jamie@gmail.com", "password": password})
        assert response.status_code == 401


def test_google_login_is_unavailable_until_configured(anon_client, google, monkeypatch):
    monkeypatch.setattr(security, "GOOGLE_CLIENT_ID", "")

    response = google_login(anon_client)

    assert response.status_code == 503
    assert google["tokens"] == []  # nothing is verified against an unknown client


def test_empty_token_is_rejected(anon_client, google):
    assert google_login(anon_client, token="").status_code == 422
