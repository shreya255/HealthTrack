"""The symptom form, and the edit and delete dialogs."""

import streamlit as st

import api
import state
from severity import SEVERITY_COLORS

MAX_DESCRIPTION_LENGTH = 500
MAX_NOTES_LENGTH = 1000
BODY_AREAS = ["Head", "Chest", "Stomach", "Back", "Arms", "Legs", "Skin", "Whole body", "Other"]
SYMPTOM_TYPES = ["Pain", "Nausea", "Fatigue", "Fever", "Cough", "Dizziness", "Breathing", "Other"]
FORM_KEYS = {"description": "", "severity": None, "condition": None, "symptom_type": None,
             "body_area": None, "duration": None, "notes": ""}


def validate(description: str, severity: int | None) -> dict[str, str]:
    errors = {}
    if not description.strip():
        errors["description"] = "Describe the symptom before saving."
    elif len(description.strip()) > MAX_DESCRIPTION_LENGTH:
        errors["description"] = f"Keep the description to {MAX_DESCRIPTION_LENGTH} characters or fewer."
    if severity is None:
        errors["severity"] = "Choose a severity from 1 to 10."
    return errors


def _condition_label(conditions: list[dict]):
    names = {condition["id"]: condition["name"] for condition in conditions}
    return lambda condition_id: names.get(condition_id, "None")


def _detail_inputs(conditions: list[dict], values: dict | None = None) -> dict:
    """Inputs for the optional details; returns the chosen values.

    Without `values` the widgets are keyed, so the new-entry form keeps (and can
    clear) them in session state. With `values` (the edit dialog) they start
    from the entry's current details instead.
    """
    keyed = values is None
    values = values or {}
    condition_ids = [None] + [condition["id"] for condition in conditions]
    type_options, area_options = [None] + SYMPTOM_TYPES, [None] + BODY_AREAS

    def start_from(name: str, options: list | None = None) -> dict:
        # Keyed widgets read their value from session state; passing one too makes Streamlit warn.
        if keyed:
            return {"key": name}
        if options is not None:
            value = values.get(name)
            return {"index": options.index(value) if value in options else 0}
        return {"value": values.get(name)}

    left, right = st.columns(2)
    condition_id = left.selectbox(
        "Condition", condition_ids, format_func=_condition_label(conditions),
        **({"key": "condition"} if keyed else start_from("condition_id", condition_ids)),
    )
    symptom_type = right.selectbox(
        "Type", type_options, format_func=lambda v: v or "None", **start_from("symptom_type", type_options)
    )
    body_area = left.selectbox(
        "Body area", area_options, format_func=lambda v: v or "None", **start_from("body_area", area_options)
    )
    duration = right.number_input(
        "Duration (minutes)", min_value=0, max_value=43200, step=5,
        **({"key": "duration"} if keyed else {"value": values.get("duration_minutes")}),
    )
    notes = st.text_area(
        "Notes or triggers", max_chars=MAX_NOTES_LENGTH, placeholder="For example: after screen time",
        **({"key": "notes"} if keyed else {"value": values.get("notes") or ""}),
    )
    return {"condition_id": condition_id, "symptom_type": symptom_type, "body_area": body_area,
            "duration_minutes": duration, "notes": notes}


# ---------- Logging a new symptom ----------


def _on_save_clicked() -> None:
    # The button is disabled while a save runs, but a click can still arrive
    # just before the page re-renders, so check again here.
    if st.session_state.get("saving"):
        return
    st.session_state.form_message = None
    errors = validate(st.session_state.description, st.session_state.severity)
    st.session_state.field_errors = errors
    if not errors:
        st.session_state.saving = True


def _save_pending(patient_id: str) -> None:
    details = {
        "condition_id": st.session_state.condition,
        "symptom_type": st.session_state.symptom_type,
        "body_area": st.session_state.body_area,
        "duration_minutes": st.session_state.duration,
        "notes": st.session_state.notes.strip() or None,
    }
    try:
        with st.spinner("Saving…"):
            result = state.call(
                api.create_symptom, patient_id, st.session_state.description.strip(), st.session_state.severity,
                **{key: value for key, value in details.items() if value is not None},
            )
    except api.ApiError as error:
        # The entered values stay in the form so the patient can retry.
        st.session_state.form_message = ("error", state.error_message(error, "save your symptom"))
    else:
        st.session_state.form_message = ("success", "Symptom saved to your record.")
        st.session_state.last_saved_id = result["symptom"]["id"]
        st.session_state.clear_form = True
        state.flash("Symptom saved")
    finally:
        st.session_state.saving = False
    st.rerun()


def symptom_form(patient_id: str, conditions: list[dict], default_condition: int | None) -> None:
    for key, value in FORM_KEYS.items():
        st.session_state.setdefault(key, value)
    # Widget values can only be reset before the widgets are drawn in a run.
    if st.session_state.pop("clear_form", False):
        for key, value in FORM_KEYS.items():
            st.session_state[key] = value
    if st.session_state.condition is None and default_condition is not None:
        st.session_state.condition = default_condition

    errors = st.session_state.get("field_errors", {})
    saving = st.session_state.get("saving", False)
    with st.form("symptom_form", border=False, enter_to_submit=False):
        st.text_area(
            "What are you experiencing?", key="description", max_chars=MAX_DESCRIPTION_LENGTH, height=96,
            placeholder="For example: headache since morning, worse when standing",
        )
        if "description" in errors:
            st.error(errors["description"], icon=":material/error:")
        st.segmented_control("How severe is it?", options=list(SEVERITY_COLORS), key="severity", width="stretch")
        st.html('<div class="ht-scale-ends"><span>😊 Mild</span><span>Severe 😫</span></div>')
        if "severity" in errors:
            st.error(errors["severity"], icon=":material/error:")
        with st.expander("Add details (optional)", icon=":material/tune:"):
            _detail_inputs(conditions)
        st.form_submit_button(
            "Saving…" if saving else "Save symptom", type="primary", icon=":material/add:",
            on_click=_on_save_clicked, disabled=saving, width="stretch",
        )

    if message := st.session_state.get("form_message"):
        kind, text = message
        (st.success if kind == "success" else st.error)(text)
    if saving:
        _save_pending(patient_id)


# ---------- Editing and deleting ----------


@st.dialog("Edit entry", width="medium")
def edit_dialog(symptom: dict, conditions: list[dict]) -> None:
    with st.form(f"edit_form_{symptom['id']}", border=False):
        description = st.text_area("Description", value=symptom["description"], max_chars=MAX_DESCRIPTION_LENGTH)
        severity = st.segmented_control(
            "Severity", options=list(SEVERITY_COLORS), default=symptom["severity"],
            key=f"edit_severity_{symptom['id']}", width="stretch",
        )
        details = _detail_inputs(conditions, values=symptom)
        submitted = st.form_submit_button("Save changes", type="primary", icon=":material/check:", width="stretch")
    if not submitted:
        return
    errors = validate(description, severity)
    if errors:
        st.error(" ".join(errors.values()))
        return
    changes = {"description": description.strip(), "severity": severity, **details}
    changes["notes"] = (changes["notes"] or "").strip() or None
    # Send only what changed, so the API's "updated" time means something.
    changes = {key: value for key, value in changes.items() if value != symptom.get(key)}
    if not changes:
        st.info("Nothing has changed.")
        return
    try:
        state.call(api.update_symptom, symptom["id"], changes)
    except api.ApiError as error:
        st.error(state.error_message(error, "update this entry"))
        return
    state.flash("Entry updated")
    st.rerun()


@st.dialog("Delete this entry?")
def delete_dialog(symptom: dict) -> None:
    st.write(f"**{symptom['description']}** (severity {symptom['severity']})")
    st.caption("This removes the entry from your record and from reports. It cannot be undone.")
    cancel, confirm = st.columns(2)
    if cancel.button("Cancel", width="stretch"):
        st.rerun()
    if confirm.button("Delete entry", type="primary", icon=":material/delete:", width="stretch"):
        try:
            state.call(api.delete_symptom, symptom["id"])
        except api.ApiError as error:
            st.error(state.error_message(error, "delete this entry"))
            return
        state.flash("Entry deleted")
        st.rerun()
