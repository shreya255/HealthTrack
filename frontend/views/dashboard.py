"""Dashboard: summary, logging form, trend chart and editable history."""

from datetime import datetime, timedelta, timezone

import streamlit as st

import api
import state
from charts import build_trend_option
from components import (
    card_title_html,
    chip_html,
    empty_html,
    entry_date_html,
    entry_text_html,
    hero_html,
    local_time,
    stats_html,
)
from export import symptoms_to_csv
from views.entry_forms import delete_dialog, edit_dialog, symptom_form

RANGE_OPTIONS = [7, 14, 30, 90]
HISTORY_PAGE_SIZE = 25

ALL_CONDITIONS = 0  # pills cannot show None as a selected option


def _weekly_insight(summary: dict) -> str:
    if not summary["entries_7d"]:
        return "Nothing recorded in the last 7 days."
    entries = f"{summary['entries_7d']} {'entry' if summary['entries_7d'] == 1 else 'entries'}"
    return f"Your average recorded severity over the last 7 days was {summary['average_severity_7d']:.1f}, from {entries}."


def _trend_card(trends: dict, condition_id: int | None, medications: list[dict]) -> None:
    st.html(card_title_html("Severity trend", _weekly_insight(trends["summary"])))
    range_days = st.segmented_control(
        "Chart range", RANGE_OPTIONS, default=30, required=True, key="dashboard_range",
        format_func=lambda days: f"{days} days", label_visibility="collapsed",
    )
    if not any(day["entry_count"] for day in trends["days"]):
        st.html(empty_html(f"Nothing recorded in the last {range_days} days. Saved entries are plotted here."))
        return
    option = build_trend_option(trends["days"], state.palette(), medications)
    st.echarts_chart(option, height=300, theme=None, key=f"trend_{condition_id}_{range_days}")
    st.caption("Daily average of all entries (UTC dates). Gaps are days with nothing recorded. Triangles mark medication doses.")


def _history_card(patient_id: str, symptoms: list[dict], conditions: list[dict]) -> None:
    title, search, export = st.columns([2, 3, 1.4], vertical_alignment="center")
    title.html(card_title_html("History"))
    if not symptoms:
        st.html(empty_html("Nothing recorded yet. Entries saved with the form appear here, oldest first."))
        return
    query = search.text_input(
        "Search symptoms", placeholder="Search descriptions and notes", label_visibility="collapsed",
        icon=":material/search:",
    ).strip().lower()
    export.download_button(
        "Export CSV", data=symptoms_to_csv(symptoms), file_name=f"healthtrack-{patient_id}-symptoms.csv",
        mime="text/csv", icon=":material/download:", on_click="ignore", width="stretch",
    )

    matches = [
        s for s in symptoms if query in s["description"].lower() or query in (s.get("notes") or "").lower()
    ]
    show_all = st.session_state.get("history_show_all", False)
    visible = matches if show_all else matches[-HISTORY_PAGE_SIZE:]
    hidden = len(matches) - len(visible)
    summary = f"Showing {len(matches)} of {len(symptoms)} entries" if query else f"{len(symptoms)} entries, oldest first"
    st.caption(summary + (f". {hidden} earlier entries are hidden." if hidden else "."))
    if hidden and st.button(f"Show {hidden} earlier entries", icon=":material/expand_less:"):
        st.session_state.history_show_all = True
        st.rerun()
    if not matches:
        st.html(empty_html(f"No entries match “{query}”."))
        return

    previous_day = None
    for symptom in visible:
        day = local_time(symptom["timestamp"]).date()
        with st.container(key=f"entry_{symptom['id']}"):
            date_column, text_column, severity_column, action_column = st.columns(
                [1.3, 4.6, 0.6, 0.5], vertical_alignment="top"
            )
            date_column.html(entry_date_html(symptom["timestamp"], show_date=day != previous_day))
            text_column.html(entry_text_html(symptom, is_new=symptom["id"] == st.session_state.get("last_saved_id")))
            severity_column.html(chip_html(symptom["severity"]))
            with action_column.popover("", icon=":material/more_horiz:", help="Edit or delete"):
                if st.button("Edit", icon=":material/edit:", key=f"edit_{symptom['id']}", width="stretch"):
                    edit_dialog(symptom, conditions)
                if st.button("Delete", icon=":material/delete:", key=f"delete_{symptom['id']}", width="stretch"):
                    delete_dialog(symptom)
        previous_day = day


def render() -> None:
    user = state.user()
    patient_id = user["patient_id"]
    try:
        conditions = state.call(api.fetch_conditions)
    except api.ApiError:
        conditions = None

    names = {condition["id"]: condition["name"] for condition in conditions or []}
    condition_id = None
    if names:
        condition_id = st.pills(
            "Show", [ALL_CONDITIONS, *names], format_func=lambda value: names.get(value, "All conditions"),
            default=ALL_CONDITIONS, required=True, key="dashboard_condition",
        ) or None  # 0 stands for "all conditions"; None means "no filter" for the API

    try:
        with st.spinner("Loading your record…"):
            # Fetched fresh on every run for the logged-in patient only.
            symptoms = state.call(api.fetch_symptoms, patient_id, condition_id)
            # One trends call serves both the stats and the chart: the summary always
            # covers 30 and 7 days, whatever range the chart shows.
            trends = state.call(api.fetch_trends, patient_id, st.session_state.get("dashboard_range", 30), condition_id)
            summary = trends["summary"]
            since = datetime.now(timezone.utc).date() - timedelta(days=89)
            medications = state.call(api.fetch_medications, since)
    except api.ApiError:
        st.error("Unable to load your symptom history. Please check your connection and try again.")
        st.button("Retry", icon=":material/refresh:", key="retry")
        return

    scope = names.get(condition_id)
    st.html(hero_html(user["name"], patient_id, symptoms, scope))
    month_ago = datetime.now(timezone.utc) - timedelta(days=30)
    recent_doses = sum(1 for m in medications if datetime.fromisoformat(m["taken_at"].replace("Z", "+00:00")) >= month_ago)
    st.html(stats_html(summary, recent_doses))

    form_column, chart_column = st.columns([1, 1.6], gap="medium")
    with form_column, st.container(key="card_form"):
        st.html(card_title_html("Log a symptom", "Saved to your record with the current time."))
        symptom_form(patient_id, conditions or [], condition_id)
    with chart_column, st.container(key="card_trend"):
        _trend_card(trends, condition_id, medications)

    with st.container(key="card_history"):
        _history_card(patient_id, symptoms, conditions or [])
