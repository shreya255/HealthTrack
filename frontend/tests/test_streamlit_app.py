import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


def start_app() -> AppTest:
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.run()
    return app


def page_html(app: AppTest) -> str:
    return " ".join(element.value for element in app.html)


def all_errors(app: AppTest) -> str:
    return " ".join(error.value for error in app.error)


def test_shows_the_selected_patients_record(fake_api):
    app = start_app()

    html = page_html(app)
    assert not app.exception
    assert '<p class="ht-hero-id">P001</p>' in html
    assert '<p class="ht-stat-value">1</p>' in html  # entries recorded
    assert "6.0<small>/ 10</small>" in html  # 30-day average
    assert "Headache" in html


def test_empty_submission_shows_errors_and_saves_nothing(fake_api):
    app = start_app()

    app.form_submit_button[0].click().run()

    assert "Describe the symptom before saving." in all_errors(app)
    assert "Choose a severity from 1 to 10." in all_errors(app)
    assert fake_api.saved == []


def test_whitespace_description_is_rejected(fake_api):
    app = start_app()
    app.text_area(key="description").input("   ")
    app.segmented_control(key="severity").set_value(5)

    app.form_submit_button[0].click().run()

    assert "Describe the symptom before saving." in all_errors(app)
    assert fake_api.saved == []


def test_valid_submission_saves_clears_the_form_and_refreshes(fake_api):
    app = start_app()
    app.text_area(key="description").input("  Nausea after lunch  ")
    app.segmented_control(key="severity").set_value(8)

    app.form_submit_button[0].click().run()

    assert [(r["description"], r["severity"]) for r in fake_api.saved] == [("Nausea after lunch", 8)]
    assert app.success[0].value == "Symptom saved to the record."
    assert app.text_area(key="description").value == ""
    assert app.segmented_control(key="severity").value is None
    html = page_html(app)
    assert '<p class="ht-stat-value">2</p>' in html
    assert html.index("Headache") < html.index("Nausea after lunch")  # newest at the bottom
    assert re.search(r'<tr class="[^"]*\bht-new\b[^"]*">', html)  # the saved row is highlighted


def test_failed_save_keeps_the_entered_values(fake_api):
    fake_api.fail_saves = True
    app = start_app()
    app.text_area(key="description").input("Dizzy")
    app.segmented_control(key="severity").set_value(4)

    app.form_submit_button[0].click().run()

    assert "Unable to save your symptom. Please check your connection and try again." in all_errors(app)
    assert app.text_area(key="description").value == "Dizzy"
    assert app.segmented_control(key="severity").value == 4


def test_failed_load_shows_a_retry_button(fake_api):
    fake_api.fail_loads = True
    app = start_app()

    assert "Unable to load symptom history for P001" in all_errors(app)
    assert "Headache" not in page_html(app)

    fake_api.fail_loads = False
    app.button(key="retry").click().run()
    assert "Headache" in page_html(app)


def test_switching_patient_shows_only_that_patients_data(fake_api):
    app = start_app()

    app.pills(key="demo_patient").set_value("P002").run()

    html = page_html(app)
    assert '<p class="ht-hero-id">P002</p>' in html
    assert "Cough" in html
    assert "Headache" not in html


def test_invalid_patient_id_is_rejected(fake_api):
    app = start_app()

    app.text_input(key="patient_input").input("bad id!").run()

    assert "Use 1–20 letters, numbers, hyphens or underscores." in all_errors(app)
    assert '<p class="ht-hero-id">P001</p>' in page_html(app)


def test_patient_without_records_shows_empty_states(fake_api):
    app = start_app()

    app.text_input(key="patient_input").input("P999").run()

    html = page_html(app)
    assert '<p class="ht-hero-id">P999</p>' in html
    assert "No entries recorded yet." in html
    assert "Nothing recorded for this patient yet" in html
