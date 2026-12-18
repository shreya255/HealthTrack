import streamlit
from api import ApiError

import state


class FakeGoogleUser(dict):
    """Stands in for st.user after Google has signed someone in."""

    def __init__(self, tokens: dict):
        super().__init__(is_logged_in=True, email="jamie@gmail.com", name="Jamie Rivera")
        self.tokens = tokens


def page_html(app) -> str:
    return " ".join(e.value for e in app.html if not e.value.startswith("<style>"))


def button_labels(app) -> list[str]:
    return [button.label for button in app.button]


def test_google_button_is_hidden_until_configured(start):
    app = start(signed_in=False)

    assert "Continue with Google" not in button_labels(app)


def test_google_button_is_shown_when_configured(start, monkeypatch):
    monkeypatch.setattr(state, "google_login_available", lambda: True)

    app = start(signed_in=False)

    assert "Continue with Google" in button_labels(app)


def test_returning_from_google_signs_in_with_the_id_token(start, fake_api, monkeypatch):
    monkeypatch.setattr(streamlit, "user", FakeGoogleUser({"id": "google-id-token"}))

    app = start(signed_in=False)

    assert ("login_with_google", "google-id-token") in fake_api.calls
    assert app.session_state["token"] == "token-google"
    assert '<p class="ht-hero-id">Jamie Rivera</p>' in page_html(app)


def test_refused_google_login_explains_why_and_is_not_retried(start, fake_api, monkeypatch):
    monkeypatch.setattr(streamlit, "user", FakeGoogleUser({"id": "google-id-token"}))
    monkeypatch.setattr(state, "google_login_available", lambda: True)
    fake_api.google_error = ApiError(
        "conflict", "This email already has a HealthTrack account with a password. Log in with your password instead."
    )

    app = start(signed_in=False)
    app.run()  # a second run must not try again

    assert [call for call in fake_api.calls if call[0] == "login_with_google"] == [("login_with_google", "google-id-token")]
    assert any("Log in with your password instead" in error.value for error in app.error)
    assert "Use a different Google account" in button_labels(app)
    assert "token" not in app.session_state


def test_missing_token_setting_is_explained(start, fake_api, monkeypatch):
    monkeypatch.setattr(streamlit, "user", FakeGoogleUser({}))  # expose_tokens not configured
    monkeypatch.setattr(state, "google_login_available", lambda: True)

    app = start(signed_in=False)

    assert any('expose_tokens = "id"' in error.value for error in app.error)
