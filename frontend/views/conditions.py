"""Conditions: the diseases or problems a patient tracks separately."""

import streamlit as st

import api
import state
from components import card_title_html, chip_html, empty_html, page_header_html, stats_html
from severity import SEVERITY_COLORS


@st.dialog("Delete this condition?")
def _delete_dialog(condition: dict) -> None:
    st.write(f"**{condition['name']}**")
    st.caption("Symptoms and doses linked to it are kept; they just stop being linked to a condition.")
    cancel, confirm = st.columns(2)
    if cancel.button("Cancel", width="stretch"):
        st.rerun()
    if confirm.button("Delete condition", type="primary", icon=":material/delete:", width="stretch"):
        try:
            state.call(api.delete_condition, condition["id"])
        except api.ApiError as error:
            st.error(state.error_message(error, "delete this condition"))
            return
        state.flash(f"Deleted {condition['name']}")
        st.rerun()


def render() -> None:
    patient_id = state.user()["patient_id"]
    st.html(page_header_html("Conditions", "Track several diseases or problems separately, and filter every page by them."))

    with st.container(key="card_condition_form"):
        with st.form("condition_form", clear_on_submit=True, border=False):
            name_column, button_column = st.columns([4, 1], vertical_alignment="bottom")
            name = name_column.text_input("Add a condition", max_chars=60, placeholder="For example: Migraine, Asthma")
            submitted = button_column.form_submit_button("Add", type="primary", icon=":material/add:", width="stretch")
            severity = st.segmented_control("How severe is it usually? (optional)", options=list(SEVERITY_COLORS), key="condition_severity", width="stretch")
            st.html('<div class="ht-scale-ends"><span>😊 Mild</span><span>Severe 😫</span></div>')
        if submitted:
            if not name.strip():
                st.error("Enter a name for the condition.")
            else:
                try:
                    state.call(api.create_condition, name.strip(), severity)
                except api.ApiError as error:
                    st.error(state.error_message(error, "add this condition"))
                else:
                    state.flash(f"Added {name.strip()}")
                    st.rerun()

    try:
        conditions = state.call(api.fetch_conditions)
    except api.ApiError:
        st.error("Unable to load your conditions. Please check your connection and try again.")
        st.button("Retry", icon=":material/refresh:", key="retry_conditions")
        return
    if not conditions:
        st.html(empty_html("No conditions yet. Add one above, then pick it when you log a symptom."))
        return

    for condition in conditions:
        with st.container(key=f"card_condition_{condition['id']}"):
            title, chip, action = st.columns([6, 1, 1], vertical_alignment="center")
            title.html(card_title_html(condition["name"]))
            if condition.get("severity"):
                chip.html(chip_html(condition["severity"]))
            if action.button("Delete", icon=":material/delete:", key=f"delete_condition_{condition['id']}"):
                _delete_dialog(condition)
            try:
                summary = state.call(api.fetch_trends, patient_id, 30, condition["id"])["summary"]
            except api.ApiError:
                st.caption("Statistics are not available right now.")
                continue
            st.html(stats_html(summary))
