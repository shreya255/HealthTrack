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
