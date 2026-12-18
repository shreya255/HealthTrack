"""Login state and API calls on behalf of the logged-in user."""

import streamlit as st

import api
from theme import PALETTES


def palette() -> dict:
    # st.context.theme.type can be None on the very first load; light is the default.
    return PALETTES.get(st.context.theme.type or "light", PALETTES["light"])


def is_signed_in() -> bool:
    return "token" in st.session_state


def user() -> dict:
    return st.session_state["user"]


def sign_in(result: dict) -> None:
    st.session_state.token = result["token"]
    st.session_state.user = result["user"]


def sign_out(notice: str | None = None) -> None:
    # Forget everything about the previous user, including form contents.
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    if notice:
        st.session_state.auth_notice = notice


def google_login_available() -> bool:
    """True when .streamlit/secrets.toml has a Google section (see .streamlit/secrets.example.toml)."""
    try:
        return "google" in st.secrets.get("auth", {})
    except Exception:  # no secrets file at all
        return False


def signed_in_with_google() -> bool:
    return bool(st.user.get("is_logged_in"))


def finish_google_login() -> None:
    """Swap the Google ID token for a HealthTrack session. Tried once per visit, so a failure cannot loop."""
    st.session_state.google_attempted = True
    try:
        result = api.login_with_google(st.user.tokens["id"])
    except KeyError:
        st.session_state.google_error = 'Google login needs expose_tokens = "id" in .streamlit/secrets.toml.'
        return
    except api.ApiError as error:
        if error.kind in ("conflict", "auth"):
            st.session_state.google_error = str(error)
        else:
            st.session_state.google_error = error_message(error, "finish signing in with Google")
        return
    sign_in(result)
    flash(f"Signed in with Google as {result['user']['name']}")


def call(function, *args, **kwargs):
    """Call the API with the current token. An expired session goes back to the login page."""
    try:
        return function(st.session_state.token, *args, **kwargs)
    except api.ApiError as error:
        if error.kind == "auth":
            sign_out("Your session has expired. Please log in again.")
            st.rerun()
        raise


def flash(message: str) -> None:
    """Show a toast on the next run (a toast shown right before st.rerun() would be lost)."""
    st.session_state.toast = message


def show_flash() -> None:
    if message := st.session_state.pop("toast", None):
        st.toast(message, icon=":material/check_circle:")


def error_message(error: api.ApiError, action: str) -> str:
    if error.kind == "network":
        return f"Unable to {action}. Please check your connection and try again."
    if error.kind == "validation":
        messages = [field_error["message"] for field_error in error.field_errors]
        return " ".join(messages) if messages else str(error)
    if error.kind in ("conflict", "not_found"):
        return str(error)
    return f"Something went wrong while trying to {action}. Please try again."
