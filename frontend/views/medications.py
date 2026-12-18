"""Medication log: record doses and see recent ones."""

from collections import Counter
from datetime import datetime, timedelta, timezone

import streamlit as st

import api
import state
from components import card_title_html, empty_html, local_time, page_header_html

HISTORY_DAYS = 90


@st.dialog("Delete this dose?")
def _delete_dialog(medication: dict) -> None:
    st.write(f"**{medication['name']} {medication['dose']}**, {local_time(medication['taken_at']):%a %d %b %Y %H:%M}")
    cancel, confirm = st.columns(2)
    if cancel.button("Cancel", width="stretch"):
        st.rerun()
    if confirm.button("Delete dose", type="primary", icon=":material/delete:", width="stretch"):
        try:
            state.call(api.delete_medication, medication["id"])
        except api.ApiError as error:
            st.error(state.error_message(error, "delete this dose"))
            return
        state.flash("Dose deleted")
        st.rerun()


def _log_form(conditions: list[dict], known_names: list[str]) -> None:
    names = {condition["id"]: condition["name"] for condition in conditions}
    with st.form("medication_form", clear_on_submit=False, border=False):
        name = st.selectbox(
            "Medication", known_names, index=None, accept_new_options=True,
            placeholder="Choose or type a medication name",
        )
        dose = st.text_input("Dose", placeholder="For example: 400 mg or 2 puffs", max_chars=50)
        condition_id = st.selectbox("For condition", [None, *names], format_func=lambda v: names.get(v, "None"))
        day_column, time_column = st.columns(2)
        taken_day = day_column.date_input("Date taken", value="today", max_value="today")
        taken_time = time_column.time_input("Time taken", value="now", step=300)
        notes = st.text_input("Notes", max_chars=500)
        submitted = st.form_submit_button("Log dose", type="primary", icon=":material/add:", width="stretch")
    if not submitted:
        return
    if not (name or "").strip() or not dose.strip():
        st.error("Enter the medication name and the dose.")
        return
    # The date and time are entered in this computer's timezone; the API stores UTC.
    taken_at = datetime.combine(taken_day, taken_time).astimezone().astimezone(timezone.utc)
    try:
        state.call(
            api.create_medication, name=name.strip(), dose=dose.strip(), taken_at=taken_at.isoformat(),
            condition_id=condition_id, notes=notes.strip() or None,
        )
    except api.ApiError as error:
        st.error(state.error_message(error, "log this dose"))
        return
    state.flash(f"Logged {name.strip()} {dose.strip()}")
    st.rerun()


def render() -> None:
    st.html(page_header_html("Medications", "Log each dose. Doses also appear as markers on your severity trend."))
    since = datetime.now(timezone.utc).date() - timedelta(days=HISTORY_DAYS - 1)
    try:
        conditions = state.call(api.fetch_conditions)
        medications = state.call(api.fetch_medications)
    except api.ApiError:
        st.error("Unable to load your medications. Please check your connection and try again.")
        st.button("Retry", icon=":material/refresh:", key="retry_medications")
        return

    known_names = sorted({m["name"] for m in medications})
    form_column, list_column = st.columns([1, 1.5], gap="medium")
    with form_column, st.container(key="card_medication_form"):
        st.html(card_title_html("Log a dose"))
        _log_form(conditions, known_names)

    with list_column, st.container(key="card_medication_list"):
        recent = [m for m in medications if local_time(m["taken_at"]).date() >= since]
        counts = Counter(m["name"] for m in recent)
        subtitle = (
            "Most taken: " + ", ".join(f"{name} ({count})" for name, count in counts.most_common(3))
            if counts else None
        )
        st.html(card_title_html(f"Last {HISTORY_DAYS} days", subtitle))
        if not recent:
            st.html(empty_html("No doses logged in this period."))
        for medication in reversed(recent):  # newest first, like a pill diary
            with st.container(key=f"entry_med_{medication['id']}"):
                when, what, action = st.columns([1.4, 3.6, 0.5], vertical_alignment="center")
                moment = local_time(medication["taken_at"])
                when.markdown(f"**{moment:%a %d %b}**  \n{moment:%H:%M}")
                details = " · ".join(part for part in (medication["condition_name"], medication["notes"]) if part)
                what.markdown(f"**{medication['name']}** {medication['dose']}" + (f"  \n:gray[{details}]" if details else ""))
                if action.button("", icon=":material/delete:", key=f"delete_med_{medication['id']}", help="Delete dose"):
                    _delete_dialog(medication)
