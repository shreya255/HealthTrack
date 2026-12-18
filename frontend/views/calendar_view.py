"""Progress calendar: a heatmap of daily severity and month-by-month averages."""

from datetime import datetime, timedelta, timezone

import streamlit as st

import api
import state
from charts import build_calendar_option, build_monthly_option
from components import card_title_html, chip_html, empty_html, entry_text_html, legend_html, page_header_html, parse_utc
from progress import days_logged, monthly_summary, progress_sentence

CALENDAR_DAYS = 26 * 7  # half a year of whole weeks

ALL_CONDITIONS = 0  # pills cannot show None as a selected option


def render() -> None:
    patient_id = state.user()["patient_id"]
    st.html(page_header_html("Progress calendar", "Each day is coloured by its average severity, so changes over the months stand out."))

    try:
        conditions = state.call(api.fetch_conditions)
        names = {condition["id"]: condition["name"] for condition in conditions}
        condition_id = st.pills(
            "Show", [ALL_CONDITIONS, *names], format_func=lambda value: names.get(value, "All conditions"),
            default=ALL_CONDITIONS, required=True, key="calendar_condition",
        ) or None  # 0 stands for "all conditions"; None means "no filter" for the API if names else None
        today = datetime.now(timezone.utc).date()
        trends = state.call(api.fetch_trends, patient_id, CALENDAR_DAYS, condition_id)
        symptoms = state.call(api.fetch_symptoms, patient_id, condition_id, today - timedelta(days=CALENDAR_DAYS))
    except api.ApiError:
        st.error("Unable to load your calendar. Please check your connection and try again.")
        st.button("Retry", icon=":material/refresh:", key="retry_calendar")
        return

    months = monthly_summary(symptoms, today)
    logged = days_logged(trends["days"])
    with st.container(key="card_calendar"):
        st.html(card_title_html(
            "Last 26 weeks",
            f"You recorded symptoms on {logged} of {CALENDAR_DAYS} days. Dates are UTC calendar days.",
        ))
        if logged:
            st.echarts_chart(build_calendar_option(trends["days"], state.palette()), height=230, theme=None,
                             key=f"calendar_{condition_id}")
            st.html(legend_html())
        else:
            st.html(empty_html("Nothing recorded in the last 26 weeks. Days you log will fill in here."))

    months_column, day_column = st.columns([1.4, 1], gap="medium")
    with months_column, st.container(key="card_months"):
        st.html(card_title_html("Month by month", progress_sentence(months)))
        if any(month["average"] is not None for month in months):
            st.echarts_chart(build_monthly_option(months, state.palette()), height=260, theme=None,
                             key=f"months_{condition_id}")
            st.caption("Average severity of all entries in each month. " + ", ".join(
                f"{month['label']}: {month['entries']}" for month in months if month["entries"]
            ) + " entries.")
        else:
            st.html(empty_html("No entries in the last six months."))

    with day_column, st.container(key="card_day"):
        st.html(card_title_html("Look at a day"))
        chosen = st.date_input("Day (UTC)", value=today, min_value=today - timedelta(days=CALENDAR_DAYS), max_value=today)
        entries = [symptom for symptom in symptoms if parse_utc(symptom["timestamp"]).date() == chosen]
        if not entries:
            st.html(empty_html(f"Nothing recorded on {chosen:%a %d %b %Y}."))
        for symptom in entries:
            text_column, severity_column = st.columns([5, 1])
            text_column.html(entry_text_html(symptom))
            severity_column.html(chip_html(symptom["severity"]))
