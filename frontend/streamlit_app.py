"""HealthTrack. Run with: streamlit run frontend/streamlit_app.py"""

import streamlit as st

import api
import state
from components import profile_html
from theme import build_css
from views import auth, calendar_view, conditions, dashboard, medications, report

st.set_page_config(page_title="HealthTrack", page_icon=":material/monitor_heart:", layout="wide")
st.html(build_css(st.context.theme.type))
state.show_flash()


def log_out() -> None:
    try:
        state.call(api.logout)
    except api.ApiError:
        pass  # the session is forgotten locally either way
    state.sign_out("You have been logged out.")
    if state.signed_in_with_google():
        # Also end the Google sign-in, or its cookie would log this browser straight back in.
        st.logout()
    st.rerun()


# Back from Google's sign-in page (or a returning visit with a valid Google cookie):
# swap the Google identity for a HealthTrack session, once per visit.
if not state.is_signed_in() and state.signed_in_with_google() and not st.session_state.get("google_attempted"):
    state.finish_google_login()
    if state.is_signed_in():
        st.rerun()

if not state.is_signed_in():
    page = st.navigation([st.Page(auth.render, title="Log in", icon=":material/login:", url_path="login")], position="hidden")
else:
    user = state.user()
    with st.sidebar:
        st.html('<p class="ht-brand">🩺 HealthTrack</p>')
        st.html(profile_html(user["name"], user["patient_id"]))
        if st.button("Log out", icon=":material/logout:", width="stretch"):
            log_out()
        st.caption(
            "Switch between light and dark mode from the ⋮ menu (Settings). "
            "Demo application with fictional data; it does not give medical advice."
        )
    page = st.navigation(
        {
            "Your record": [
                st.Page(dashboard.render, title="Dashboard", icon=":material/dashboard:", url_path="dashboard", default=True),
                st.Page(calendar_view.render, title="Progress calendar", icon=":material/calendar_month:", url_path="calendar"),
                st.Page(medications.render, title="Medications", icon=":material/medication:", url_path="medications"),
                st.Page(conditions.render, title="Conditions", icon=":material/stethoscope:", url_path="conditions"),
            ],
            "Share": [
                st.Page(report.render, title="Doctor report", icon=":material/description:", url_path="report"),
            ],
        }
    )
page.run()
