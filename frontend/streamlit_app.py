"""HealthTrack patient dashboard. Run with: streamlit run frontend/streamlit_app.py"""

import re
from html import escape

import streamlit as st

from api import ApiError, create_symptom, fetch_symptoms, fetch_trends
from charts import build_trend_option
from components import empty_html, hero_html, history_html, stats_html
from export import symptoms_to_csv
from severity import SEVERITY_COLORS
from styles import CSS

PATIENT_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,20}")
PATIENT_ID_ERROR = "Use 1–20 letters, numbers, hyphens or underscores."
DEMO_PATIENT_IDS = ["P001", "P002"]
MAX_DESCRIPTION_LENGTH = 500
RANGE_OPTIONS = [7, 14, 30]

st.set_page_config(page_title="HealthTrack", page_icon=":material/monitor_heart:", layout="wide")
st.html(CSS)

DEFAULT_STATE = {
    "patient_id": "P001",
    "patient_input": "P001",
    "patient_error": "",
    "description": "",
    "severity": None,
    "field_errors": {},
    "form_message": None,
    "saving": False,
    "clear_form": False,
    "last_saved_id": None,
    "toast": None,
}
for key, value in DEFAULT_STATE.items():
    st.session_state.setdefault(key, value)


# ---------- Patient selection ----------


def open_patient(patient_id: str) -> None:
    st.session_state.patient_id = patient_id
    st.session_state.patient_input = patient_id
    st.session_state.patient_error = ""
    st.session_state.form_message = None
    st.session_state.field_errors = {}
    st.session_state.last_saved_id = None


def on_patient_input_change() -> None:
    value = st.session_state.patient_input.strip()
    if PATIENT_ID_PATTERN.fullmatch(value):
        open_patient(value)
    else:
        st.session_state.patient_error = PATIENT_ID_ERROR


def on_demo_patient_pick() -> None:
    if st.session_state.demo_patient:
        open_patient(st.session_state.demo_patient)


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown("### :material/monitor_heart: HealthTrack")
        st.caption("A symptom diary you can share with your care team.")
        st.text_input("Patient ID", key="patient_input", on_change=on_patient_input_change, help="Press Enter to open")
        if st.session_state.patient_error:
            st.error(st.session_state.patient_error)
        st.session_state.demo_patient = (
            st.session_state.patient_id if st.session_state.patient_id in DEMO_PATIENT_IDS else None
        )
        st.pills("Demo patients", DEMO_PATIENT_IDS, key="demo_patient", on_change=on_demo_patient_pick)
        st.divider()
        st.caption(
            "Demo application with fictional data. Patient IDs are labels, not logins, so do not enter real "
            "health information. HealthTrack records symptoms; it does not give medical advice."
        )


# ---------- Symptom form ----------


def validate(description: str, severity: int | None) -> dict[str, str]:
    errors = {}
    if not description.strip():
        errors["description"] = "Describe the symptom before saving."
    elif len(description.strip()) > MAX_DESCRIPTION_LENGTH:
        errors["description"] = f"Keep the description to {MAX_DESCRIPTION_LENGTH} characters or fewer."
    if severity is None:
        errors["severity"] = "Choose a severity from 1 to 10."
    return errors


def save_error_message(error: ApiError) -> str:
    if error.kind == "network":
        return "Unable to save your symptom. Please check your connection and try again."
    if error.kind == "validation":
        messages = [field_error["message"] for field_error in error.field_errors]
        return " ".join(messages) if messages else str(error)
    return "Something went wrong while saving your symptom. Please try again."


def on_save_clicked() -> None:
    # The button is disabled while a save runs, but a click can still arrive
    # just before the page re-renders, so check again here.
    if st.session_state.saving:
        return
    st.session_state.form_message = None
    errors = validate(st.session_state.description, st.session_state.severity)
    st.session_state.field_errors = errors
    if not errors:
        st.session_state.saving = True


def save_pending_symptom(patient_id: str) -> None:
    try:
        with st.spinner("Saving…"):
            result = create_symptom(patient_id, st.session_state.description.strip(), st.session_state.severity)
    except ApiError as error:
        # The entered values stay in the form so the patient can retry.
        st.session_state.form_message = ("error", save_error_message(error))
    else:
        st.session_state.form_message = ("success", "Symptom saved to the record.")
        st.session_state.last_saved_id = result["symptom"]["id"]
        st.session_state.toast = f"Saved to {patient_id}'s record"
        st.session_state.clear_form = True
    finally:
        st.session_state.saving = False
    st.rerun()


def render_form(patient_id: str) -> None:
    # Widget values can only be reset before the widgets are drawn in a run.
    if st.session_state.clear_form:
        st.session_state.description = ""
        st.session_state.severity = None
        st.session_state.clear_form = False

    st.html(
        '<p class="ht-card-title">Log a symptom</p>'
        f'<p class="ht-card-subtitle">Adds an entry to {escape(patient_id)}\'s record, dated now.</p>'
    )
    errors = st.session_state.field_errors
    with st.form("symptom_form", border=False, enter_to_submit=False):
        st.text_area(
            "What are you experiencing?",
            key="description",
            max_chars=MAX_DESCRIPTION_LENGTH,
            height=110,
            placeholder="For example: headache since morning, worse when standing",
        )
        if "description" in errors:
            st.error(errors["description"], icon=":material/error:")

        st.segmented_control("How severe is it?", options=list(SEVERITY_COLORS), key="severity", width="stretch")
        st.html('<div class="ht-scale-ends"><span>Mild</span><span>Severe</span></div>')
        if "severity" in errors:
            st.error(errors["severity"], icon=":material/error:")

        st.form_submit_button(
            "Saving…" if st.session_state.saving else "Save symptom",
            type="primary",
            icon=":material/add:",
            on_click=on_save_clicked,
            disabled=st.session_state.saving,
            width="stretch",
        )

    if st.session_state.form_message:
        kind, message = st.session_state.form_message
        (st.success if kind == "success" else st.error)(message)

    if st.session_state.saving:
        save_pending_symptom(patient_id)


# ---------- Patient record ----------


def weekly_insight(summary: dict) -> str:
    if not summary["entries_7d"]:
        return "Nothing recorded in the last 7 days."
    entries = f"{summary['entries_7d']} {'entry' if summary['entries_7d'] == 1 else 'entries'}"
    return f"Your average recorded severity over the last 7 days was {summary['average_severity_7d']:.1f}, from {entries}."


def render_trend(patient_id: str, trends: dict) -> None:
    st.html(
        '<p class="ht-card-title">Severity trend</p>'
        f'<p class="ht-card-subtitle">{weekly_insight(trends["summary"])}</p>'
    )
    range_days = st.segmented_control(
        "Chart range",
        options=RANGE_OPTIONS,
        default=30,
        required=True,
        format_func=lambda days: f"{days} days",
        key=f"range_{patient_id}",
        label_visibility="collapsed",
    )
    # The API always returns 30 days; shorter ranges are the most recent slice.
    visible_days = trends["days"][-range_days:]
    if not any(day["entry_count"] for day in visible_days):
        st.html(empty_html(f"Nothing recorded in the last {range_days} days. Saved entries are plotted here."))
        return
    st.echarts_chart(build_trend_option(visible_days), height=300, theme=None, key=f"chart_{patient_id}")
    st.caption("Daily average of all entries (UTC dates). Gaps are days with nothing recorded.")


def render_history(patient_id: str, symptoms: list[dict]) -> None:
    title, search, export = st.columns([2, 3, 1.4], vertical_alignment="center")
    title.html('<p class="ht-card-title">History</p>')
    if not symptoms:
        st.html(empty_html("Nothing recorded for this patient yet. Entries saved with the form appear here, oldest first."))
        return
    query = search.text_input(
        "Search symptoms", placeholder="Search symptoms", label_visibility="collapsed", icon=":material/search:"
    )
    export.download_button(
        "Export CSV",
        data=symptoms_to_csv(symptoms),
        file_name=f"healthtrack-{patient_id}-symptoms.csv",
        mime="text/csv",
        icon=":material/download:",
        on_click="ignore",
        width="stretch",
    )

    query = query.strip()
    matches = [s for s in symptoms if query.lower() in s["description"].lower()]
    st.caption(f"Showing {len(matches)} of {len(symptoms)} entries" if query else f"{len(symptoms)} entries, oldest first")
    if not matches:
        st.html(empty_html(f"No entries match “{query}”."))
        return
    st.html(history_html(matches, st.session_state.last_saved_id))


def load_record(patient_id: str) -> tuple[list[dict], dict] | None:
    try:
        with st.spinner("Loading record…"):
            # Fetched fresh on every run for the selected patient only, so
            # another patient's data can never be shown.
            return fetch_symptoms(patient_id), fetch_trends(patient_id)
    except ApiError:
        return None


# ---------- Page ----------

render_sidebar()
if st.session_state.toast:
    st.toast(st.session_state.toast, icon=":material/check_circle:")
    st.session_state.toast = None

current_patient = st.session_state.patient_id
record = load_record(current_patient)

if record is None:
    st.html(hero_html(current_patient, []))
    st.error(f"Unable to load symptom history for {current_patient}. Please check your connection and try again.")
    st.button("Retry", icon=":material/refresh:", key="retry")
    symptoms, trends = None, None
else:
    symptoms, trends = record
    st.html(hero_html(current_patient, symptoms))
    st.html(stats_html(trends["summary"]))

form_column, chart_column = st.columns([1, 1.6], gap="medium")
with form_column:
    with st.container(key="card_form"):
        render_form(current_patient)
with chart_column:
    with st.container(key="card_trend"):
        if trends is None:
            st.html(empty_html("The trend appears once the record loads."))
        else:
            render_trend(current_patient, trends)

with st.container(key="card_history"):
    if symptoms is None:
        st.html(empty_html("The history appears once the record loads."))
    else:
        render_history(current_patient, symptoms)
