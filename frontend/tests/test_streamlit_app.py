import re

PASSWORD = "correct-horse-battery"  # matches the fake API in conftest


def page_html(app) -> str:
    """The page's HTML content, without the CSS block (which mentions every class name)."""
    return " ".join(element.value for element in app.html if not element.value.startswith("<style>"))


def all_errors(app) -> str:
    return " ".join(error.value for error in app.error)


# ---------- Login ----------


def test_login_page_is_shown_when_signed_out(start):
    app = start(signed_in=False)

    assert "ht-auth-hero" in page_html(app)
    assert "ht-hero-id" not in page_html(app)


def test_wrong_password_shows_an_error(start):
    app = start(signed_in=False)
    app.text_input[0].input("alex@example.com")
    app.text_input[1].input("wrong")

    app.form_submit_button[0].click().run()

    assert "Incorrect email or password." in all_errors(app)
    assert "token" not in app.session_state


def test_successful_login_opens_the_dashboard(start):
    app = start(signed_in=False)
    app.text_input[0].input("alex@example.com")
    app.text_input[1].input(PASSWORD)

    app.form_submit_button[0].click().run()

    assert '<p class="ht-hero-id">Alex Morgan</p>' in page_html(app)


def test_registration_checks_the_passwords_match(start, fake_api):
    app = start(signed_in=False)
    app.text_input(key="register_email").input("new@example.com")
    app.text_input(key="register_password").input("long-enough-1")
    app.text_input[2].input("Jordan")  # name
    app.text_input[5].input("long-enough-2")  # confirm

    app.form_submit_button[1].click().run()

    assert "The two passwords do not match." in all_errors(app)
    assert fake_api.calls == []


# ---------- Dashboard ----------


def test_dashboard_shows_the_users_record(start):
    app = start()

    html = page_html(app)
    assert not app.exception
    assert '<p class="ht-hero-id">Alex Morgan</p>' in html
    assert '<p class="ht-stat-value">2</p>' in html  # entries recorded
    assert "Headache" in html and "Tired" in html


def test_empty_submission_shows_errors_and_saves_nothing(start, fake_api):
    app = start()

    app.form_submit_button[0].click().run()

    assert "Describe the symptom before saving." in all_errors(app)
    assert "Choose a severity from 1 to 10." in all_errors(app)
    assert not [call for call in fake_api.calls if call[0] == "create_symptom"]


def test_saving_with_details_sends_them_and_clears_the_form(start, fake_api):
    app = start()
    app.text_area(key="description").input("  Nausea after lunch  ")
    app.segmented_control(key="severity").set_value(8)
    app.selectbox(key="condition").set_value(1)
    app.selectbox(key="symptom_type").set_value("Nausea")
    app.selectbox(key="body_area").set_value("Stomach")
    app.number_input(key="duration").set_value(30)
    app.text_area(key="notes").input("Spicy food")

    app.form_submit_button[0].click().run()

    saved = [call for call in fake_api.calls if call[0] == "create_symptom"]
    assert saved == [("create_symptom", "Nausea after lunch", 8, {
        "condition_id": 1, "symptom_type": "Nausea", "body_area": "Stomach", "duration_minutes": 30, "notes": "Spicy food"})]
    assert app.text_area(key="description").value == ""
    assert app.segmented_control(key="severity").value is None
    assert app.selectbox(key="symptom_type").value is None
    html = page_html(app)
    assert '<p class="ht-stat-value">3</p>' in html
    assert re.search(r'ht-new-marker.*Nausea after lunch', html)  # the new row is highlighted


def test_failed_save_keeps_the_entered_values(start, fake_api):
    fake_api.fail_saves = True
    app = start()
    app.text_area(key="description").input("Dizzy")
    app.segmented_control(key="severity").set_value(4)

    app.form_submit_button[0].click().run()

    assert "Unable to save your symptom. Please check your connection and try again." in all_errors(app)
    assert app.text_area(key="description").value == "Dizzy"
    assert app.segmented_control(key="severity").value == 4


def test_failed_load_shows_a_retry_button(start, fake_api):
    fake_api.fail_loads = True
    app = start()

    assert "Unable to load your symptom history" in all_errors(app)
    fake_api.fail_loads = False
    app.button(key="retry").click().run()
    assert "Headache" in page_html(app)


def test_condition_filter_limits_the_record(start, fake_api):
    app = start()

    app.pills(key="dashboard_condition").set_value(1).run()

    html = page_html(app)
    assert "Headache" in html and "Tired" not in html
    assert ("fetch_symptoms", 1) in fake_api.calls


def test_expired_session_returns_to_login(start, fake_api):
    app = start()
    fake_api.expired = True

    app.run()

    assert "ht-auth-hero" in page_html(app)
    assert any("session has expired" in info.value for info in app.info)
    assert "token" not in app.session_state


def test_log_out_forgets_the_session(start, fake_api):
    app = start()

    app.sidebar.button[0].click().run()

    assert ("logout",) in fake_api.calls
    assert "token" not in app.session_state
    assert "ht-auth-hero" in page_html(app)
