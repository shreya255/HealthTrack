import csv
import io
import re
from datetime import datetime, timezone

from charts import build_trend_option
from components import hero_html, history_html, time_since
from export import symptoms_to_csv
from styles import CSS


def symptom(record_id, description, severity, timestamp):
    return {"id": record_id, "patient_id": "P001", "description": description, "severity": severity, "timestamp": timestamp}


def test_history_escapes_user_text():
    html = history_html([symptom(1, "<script>alert(1)</script>", 4, "2026-12-18T09:00:00Z")])

    assert "<script>" not in html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html


def test_history_shows_each_date_once_and_marks_the_new_row():
    rows = [
        symptom(1, "Headache", 6, "2026-12-18T09:00:00Z"),
        symptom(2, "Fatigue", 4, "2026-12-18T09:30:00Z"),
    ]

    html = history_html(rows, highlight_id=2)

    assert html.count('<tr class="ht-day-start">') == 1
    assert '<tr class="ht-new">' in html
    assert "Severity 6 of 10" in html  # the number is always available, not only the colour


def test_hero_uses_the_latest_entry():
    rows = [symptom(1, "Headache", 3, "2026-12-17T09:00:00Z"), symptom(2, "Migraine", 9, "2026-12-18T09:00:00Z")]

    html = hero_html("P001", rows)

    assert '<span class="ht-ring-value">9</span>' in html
    assert "severe" in html
    assert "2 entries recorded" in html


def test_hero_without_entries():
    assert "No entries recorded yet." in hero_html("P009", [])


def test_time_since():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    assert time_since("2026-12-18T11:59:30Z", now) == "just now"
    assert time_since("2026-12-18T11:00:00Z", now) == "1 hour ago"
    assert time_since("2026-12-17T11:00:00Z", now) == "yesterday"
    assert time_since("2026-12-10T12:00:00Z", now) == "8 days ago"


def test_trend_option_keeps_missing_days_as_gaps():
    days = [
        {"day": "2026-12-16", "average_severity": 6.0, "entry_count": 3},
        {"day": "2026-12-17", "average_severity": None, "entry_count": 0},
        {"day": "2026-12-18", "average_severity": 2.5, "entry_count": 2},
    ]

    option = build_trend_option(days)
    series = option["series"][0]

    assert option["xAxis"]["data"] == ["16 Dec", "17 Dec", "18 Dec"]
    assert [point if point is None else point["value"] for point in series["data"]] == [6.0, None, 2.5]
    assert series["connectNulls"] is False
    assert series["showAllSymbol"] is True
    assert (option["yAxis"]["min"], option["yAxis"]["max"]) == (1, 10)


def test_css_has_no_markup_that_streamlit_would_strip():
    # Streamlit drops a <style> block whose text contains "<" followed by a letter.
    inner = CSS.strip().removeprefix("<style>").removesuffix("</style>")
    assert re.search(r"<[/\w!]", inner) is None


def test_csv_export_escapes_quotes_and_neutralises_formulas():
    rows = list(csv.reader(io.StringIO(symptoms_to_csv([
        symptom(1, '=HYPERLINK("x") "quoted", comma', 2, "2026-12-18T09:00:00Z"),
        symptom(2, "-3 degrees outside", 4, "2026-12-18T10:00:00Z"),
    ]))))

    assert rows[0] == ["Timestamp (UTC)", "Symptom", "Severity (1-10)"]
    assert rows[1] == ["2026-12-18T09:00:00Z", "'=HYPERLINK(\"x\") \"quoted\", comma", "2"]
    assert rows[2][1] == "'-3 degrees outside"
