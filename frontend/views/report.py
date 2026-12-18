"""Doctor report: a PDF summary for a chosen period."""

from datetime import datetime, timedelta, timezone

import streamlit as st

import api
import state
from components import card_title_html, empty_html, page_header_html


def render() -> None:
    user = state.user()
    st.html(page_header_html(
        "Doctor report",
        "A PDF summary to bring to an appointment: statistics, the daily trend, every entry and the doses taken.",
    ))
    today = datetime.now(timezone.utc).date()
    try:
        conditions = state.call(api.fetch_conditions)
    except api.ApiError:
        st.error("Unable to load your conditions. Please check your connection and try again.")
        return
    names = {condition["id"]: condition["name"] for condition in conditions}

    with st.container(key="card_report"):
        st.html(card_title_html("Choose what to include"))
        range_column, condition_column = st.columns([1.4, 1])
        period = range_column.date_input(
            "Period (UTC dates)", value=(today - timedelta(days=29), today), max_value=today,
            min_value=today - timedelta(days=365),
        )
        condition_id = condition_column.selectbox(
            "Condition", [None, *names], format_func=lambda v: names.get(v, "All conditions")
        )
        if not isinstance(period, tuple) or len(period) != 2:
            st.info("Choose both a start and an end date.")
            return
        start, end = period
        try:
            symptoms = state.call(api.fetch_symptoms, user["patient_id"], condition_id, start, end)
        except api.ApiError as error:
            st.error(state.error_message(error, "load this period"))
            return
        if not symptoms:
            st.html(empty_html("No symptoms recorded in this period. The report would only list medications."))
        else:
            average = sum(s["severity"] for s in symptoms) / len(symptoms)
            st.write(
                f"This report covers **{len(symptoms)} entries** from {start:%d %b %Y} to {end:%d %b %Y}, "
                f"with an average severity of **{average:.1f}**."
            )
        # The callable runs only when the button is clicked, so the PDF is not built on
        # every rerun. It runs outside this session, so it cannot read session state:
        # the token is captured now.
        token = st.session_state.token
        st.download_button(
            "Download PDF report",
            data=lambda: api.fetch_report(token, user["patient_id"], start, end, condition_id),
            file_name=f"healthtrack-{user['patient_id']}-{start}-to-{end}.pdf",
            mime="application/pdf", type="primary", icon=":material/picture_as_pdf:", on_click="ignore",
        )
        st.caption("The report contains only what you recorded. It is not a diagnosis.")
