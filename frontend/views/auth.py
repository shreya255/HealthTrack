"""Login and registration page."""

import re

import streamlit as st

import api
import state

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PASSWORD_MIN_LENGTH = 8


def _log_in(email: str, password: str) -> None:
    if not email.strip() or not password:
        st.error("Enter your email and password.")
        return
    try:
        with st.spinner("Logging in…"):
            result = api.login(email.strip(), password)
    except api.ApiError as error:
        st.error(state.error_message(error, "log in") if error.kind != "auth" else str(error))
        return
    state.sign_in(result)
    state.flash(f"Welcome back, {result['user']['name']}")
    st.rerun()


def _register(name: str, email: str, password: str, confirm: str) -> None:
    problems = []
    if not name.strip():
        problems.append("Enter your name.")
    if not EMAIL_PATTERN.fullmatch(email.strip()):
        problems.append("Enter a valid email address.")
    if len(password) < PASSWORD_MIN_LENGTH:
        problems.append(f"Use a password of at least {PASSWORD_MIN_LENGTH} characters.")
    elif password != confirm:
        problems.append("The two passwords do not match.")
    if problems:
        st.error(" ".join(problems))
        return
    try:
        with st.spinner("Creating your account…"):
            result = api.register(email.strip(), name.strip(), password)
    except api.ApiError as error:
        st.error(state.error_message(error, "create your account"))
        return
    state.sign_in(result)
    state.flash(f"Account created. Your patient ID is {result['user']['patient_id']}")
    st.rerun()


def _google_section() -> None:
    if error := st.session_state.get("google_error"):
        st.error(error, icon=":material/error:")
        # Signing out of Google here lets the person pick a different Google account.
        if st.button("Use a different Google account", icon=":material/switch_account:", width="stretch"):
            st.logout()
    elif st.button("Continue with Google", icon=":material/account_circle:", type="primary", width="stretch"):
        st.login("google")
    st.html('<p class="ht-divider"><span>or use your email</span></p>')


def render() -> None:
    _, middle, _ = st.columns([1, 1.6, 1])
    with middle:
        st.html(
            '<div class="ht-auth-hero"><span class="ht-auth-emoji" aria-hidden="true">🩺</span><h1>HealthTrack</h1>'
            "<p>Your gentle symptom diary. Note how you feel, watch it change over time, "
            "and share a clear summary with your care team.</p>"
            "</div>"
        )
        if notice := st.session_state.pop("auth_notice", None):
            st.info(notice, icon=":material/info:")

        with st.container(key="card_auth"):
            if state.google_login_available():
                _google_section()
            log_in_tab, register_tab = st.tabs(["Log in", "Create account"])
            with log_in_tab:
                with st.form("login_form", border=False):
                    email = st.text_input("Email", autocomplete="email")
                    password = st.text_input("Password", type="password", autocomplete="current-password")
                    if st.form_submit_button("Log in", type="primary", icon=":material/login:", width="stretch"):
                        _log_in(email, password)
            with register_tab:
                with st.form("register_form", border=False):
                    name = st.text_input("Your name", autocomplete="name")
                    new_email = st.text_input("Email", key="register_email", autocomplete="email")
                    new_password = st.text_input(
                        "Password", type="password", key="register_password", autocomplete="new-password",
                        help=f"At least {PASSWORD_MIN_LENGTH} characters",
                    )
                    confirm = st.text_input("Confirm password", type="password", autocomplete="new-password")
                    if st.form_submit_button("Create account", type="primary", icon=":material/person_add:", width="stretch"):
                        _register(name, new_email, new_password, confirm)

        st.caption(
            "Demo application with fictional data. Do not enter real health information. "
            "Demo accounts and their password are created by the seed script (see the README)."
        )
