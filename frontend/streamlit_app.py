"""HealthTrack. Run with: streamlit run frontend/streamlit_app.py"""

import streamlit as st

import api
import state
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


if not state.is_signed_in():
    page = st.navigation([st.Page(auth.render, title="Log in", icon=":material/login:", url_path="login")], position="hidden")
else:
    user = state.user()
    with st.sidebar:
        st.markdown("### :material/monitor_heart: HealthTrack")
        st.caption(f"Signed in as **{user['name']}**  \nPatient ID {user['patient_id']}")
        st.button("Log out", icon=":material/logout:", on_click=log_out, width="stretch")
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
