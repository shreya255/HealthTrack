def page_text(app) -> str:
    parts = [e.value for e in app.html if not e.value.startswith("<style>")]
    parts += [e.value for e in app.markdown] + [e.value for e in app.caption]
    return " ".join(parts)


def test_calendar_shows_logged_days_and_a_monthly_comparison(view):
    app = view("calendar_view")

    assert not app.exception
    text = page_text(app)
    assert "You recorded symptoms on 2 of 182 days" in text
    # The fake data is all in one month, so there is nothing to compare yet.
    assert "Record entries in two consecutive months to compare them here." in text


def test_conditions_page_adds_a_condition(view, fake_api):
    app = view("conditions")
    app.text_input[0].input("Asthma")

    app.form_submit_button[0].click().run()

    assert [c["name"] for c in fake_api.conditions] == ["Migraine", "Asthma"]


def test_conditions_page_rejects_a_duplicate(view):
    app = view("conditions")
    app.text_input[0].input("migraine")

    app.form_submit_button[0].click().run()

    assert "You already have a condition called migraine." in " ".join(e.value for e in app.error)


def test_medication_needs_a_name_and_dose(view, fake_api):
    app = view("medications")

    app.form_submit_button[0].click().run()

    assert "Enter the medication name and the dose." in " ".join(e.value for e in app.error)
    assert not [call for call in fake_api.calls if call[0] == "create_medication"]


def test_medication_is_logged_with_a_utc_time(view, fake_api):
    app = view("medications")
    app.selectbox[0].set_value("Ibuprofen")
    app.text_input[0].input("200 mg")

    app.form_submit_button[0].click().run()

    logged = [call[1] for call in fake_api.calls if call[0] == "create_medication"]
    assert len(logged) == 1
    assert (logged[0]["name"], logged[0]["dose"]) == ("Ibuprofen", "200 mg")
    assert logged[0]["taken_at"].endswith("+00:00")


def test_report_page_summarises_the_period(view):
    app = view("report")

    assert not app.exception
    assert "This report covers **2 entries**" in page_text(app)
    assert app.get("download_button")[0].proto.label == "Download PDF report"
