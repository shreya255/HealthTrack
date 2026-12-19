import csv
import io
import re
from datetime import date, datetime, timezone

import pytest

from charts import build_calendar_option, build_monthly_option, build_trend_option
from components import chip_html, entry_text_html, greeting, hero_html, profile_html, time_since
from export import symptoms_to_csv
from progress import days_logged, monthly_summary, progress_sentence
from severity import SEVERITY_COLORS, severity_face
from theme import PALETTES, build_css

LIGHT = PALETTES["light"]


def symptom(record_id, description, severity, timestamp, **details):
    return {"id": record_id, "patient_id": "P001", "description": description, "severity": severity,
            "timestamp": timestamp, **details}


# ---------- HTML ----------


def test_entry_text_escapes_user_text():
    html = entry_text_html(symptom(1, "<script>alert(1)</script>", 4, "2026-12-18T09:00:00Z", notes="<b>note</b>"))

    assert "<script>" not in html and "<b>note" not in html
    assert "&lt;script&gt;" in html and "&lt;b&gt;note" in html


def test_entry_text_shows_details_as_tags_and_marks_new_rows():
    entry = symptom(1, "Headache", 6, "2026-12-18T09:00:00Z", condition_name="Migraine", symptom_type="Pain",
                    body_area="Head", duration_minutes=45, updated_at="2026-12-18T10:00:00Z")

    html = entry_text_html(entry, is_new=True)

    assert re.findall(r'class="ht-tag">([^<]+)<', html) == ["Migraine", "Pain", "Head", "45 min"]
    assert "(edited)" in html
    assert 'class="ht-new-marker"' in html


def test_hero_uses_the_latest_entry():
    rows = [symptom(1, "Headache", 3, "2026-12-17T09:00:00Z"), symptom(2, "Migraine", 9, "2026-12-18T09:00:00Z")]

    html = hero_html("Alex Morgan", "P001", rows)

    assert '<span class="ht-face" aria-hidden="true">😫</span><b>9</b>' in html  # face plus the number
    assert "severe" in html
    assert "P001. 2 entries recorded" in html


def test_faces_follow_the_severity_scale():
    assert [severity_face(n) for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10)] == list("😊😊🙂🙂😐😐😣😣😫😫")
    assert severity_face(6.4) == "😐"  # averages are rounded


def test_chip_shows_the_number_with_a_decorative_face():
    html = chip_html(7)

    assert 'aria-label="Severity 7 of 10"' in html
    assert '<span class="ht-face" aria-hidden="true">😣</span>7' in html


@pytest.mark.parametrize(("hour", "expected"), [(6, "Good morning"), (13, "Good afternoon"), (21, "Good evening")])
def test_greeting_depends_on_the_time_of_day(hour, expected):
    assert greeting(datetime(2026, 12, 18, hour, 0)) == expected


def test_profile_shows_initials_and_escapes_the_name():
    html = profile_html("<b>Alex</b> Morgan", "P001")

    assert "&lt;b&gt;Alex&lt;/b&gt; Morgan" in html and "<b>Alex" not in html
    assert ">&lt;M<" in html  # initials of the escaped name


def test_hero_escapes_the_name():
    assert "&lt;i&gt;" in hero_html("<i>Alex</i>", "P001", [])


def test_time_since():
    now = datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc)
    assert time_since("2026-12-18T11:59:30Z", now) == "just now"
    assert time_since("2026-12-18T11:00:00Z", now) == "1 hour ago"
    assert time_since("2026-12-17T11:00:00Z", now) == "yesterday"
    assert time_since("2026-12-10T12:00:00Z", now) == "8 days ago"


# ---------- Charts ----------


def test_trend_option_keeps_missing_days_as_gaps_and_marks_doses():
    days = [
        {"day": "2026-12-16", "average_severity": 6.0, "entry_count": 3},
        {"day": "2026-12-17", "average_severity": None, "entry_count": 0},
        {"day": "2026-12-18", "average_severity": 2.5, "entry_count": 2},
    ]
    doses = [{"name": "Ibuprofen", "dose": "400 mg", "taken_at": "2026-12-17T08:00:00Z"}]

    option = build_trend_option(days, LIGHT, doses)
    line, markers = option["series"]

    assert [point if point is None else point["value"] for point in line["data"]] == [6.0, None, 2.5]
    assert line["connectNulls"] is False and line["showAllSymbol"] is True
    assert markers["data"] == [{"value": ["17 Dec", 1.4], "name": "Ibuprofen 400 mg"}]


def test_trend_option_without_doses_has_one_series():
    days = [{"day": "2026-12-18", "average_severity": 4.0, "entry_count": 1}]

    assert len(build_trend_option(days, LIGHT, [])["series"]) == 1


def test_calendar_option_covers_the_range_and_skips_empty_days():
    days = [
        {"day": "2026-12-16", "average_severity": None, "entry_count": 0},
        {"day": "2026-12-17", "average_severity": 7.0, "entry_count": 1},
    ]

    option = build_calendar_option(days, LIGHT)

    assert option["calendar"]["range"] == ["2026-12-16", "2026-12-17"]
    assert option["series"][0]["data"] == [["2026-12-17", 7.0]]


def test_monthly_option_leaves_empty_months_blank():
    months = [{"label": "Nov 2026", "average": None, "entries": 0}, {"label": "Dec 2026", "average": 4.5, "entries": 2}]

    data = build_monthly_option(months, LIGHT)["series"][0]["data"]

    assert data[0] is None and data[1]["value"] == 4.5


# ---------- Progress ----------


def test_monthly_summary_averages_each_month():
    rows = [
        symptom(1, "a", 6, "2026-11-03T09:00:00Z"),
        symptom(2, "b", 4, "2026-11-20T09:00:00Z"),
        symptom(3, "c", 3, "2026-12-01T09:00:00Z"),
    ]

    months = monthly_summary(rows, date(2026, 12, 18), months=3)

    assert months == [
        {"label": "Oct 2026", "average": None, "entries": 0},
        {"label": "Nov 2026", "average": 5.0, "entries": 2},
        {"label": "Dec 2026", "average": 3.0, "entries": 1},
    ]


def test_monthly_summary_crosses_a_year_boundary():
    labels = [month["label"] for month in monthly_summary([], date(2027, 1, 5), months=3)]

    assert labels == ["Nov 2026", "Dec 2026", "Jan 2027"]


@pytest.mark.parametrize(
    ("previous", "current", "expected"),
    [
        (5.6, 4.2, "Your average recorded severity this month is 4.2, down 1.4 from 5.6 last month."),
        (3.0, 4.0, "Your average recorded severity this month is 4.0, up 1.0 from 3.0 last month."),
        (5.0, 5.0, "Your average recorded severity this month is 5.0, the same as last month."),
        (None, 4.0, "Record entries in two consecutive months to compare them here."),
    ],
)
def test_progress_sentence(previous, current, expected):
    months = [{"label": "Nov", "average": previous, "entries": 1}, {"label": "Dec", "average": current, "entries": 1}]

    assert progress_sentence(months) == expected


def test_days_logged():
    assert days_logged([{"entry_count": 0}, {"entry_count": 2}, {"entry_count": 1}]) == 2


# ---------- Theme ----------


def _contrast(foreground: str, background: str) -> float:
    def luminance(colour: str) -> float:
        channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        channels = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]

    light, dark = sorted((luminance(foreground), luminance(background)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_palette_text_meets_contrast_guidelines(theme):
    palette = PALETTES[theme]

    for text in ("ink", "muted"):
        for background in ("bg", "surface"):
            assert _contrast(palette[text], palette[background]) >= 4.5, (text, background)
    assert _contrast(palette["on_accent"], palette["accent"]) >= 4.5


def test_severity_chip_text_meets_contrast_guidelines():
    for step, (fill, text) in SEVERITY_COLORS.items():
        assert _contrast(text, fill) >= 4.5, step


@pytest.mark.parametrize("theme_type", ["light", "dark", None])
def test_css_has_no_markup_that_streamlit_would_strip(theme_type):
    # Streamlit drops a <style> block whose text contains "<" followed by a letter.
    inner = build_css(theme_type).removeprefix("<style>").removesuffix("</style>")
    assert re.search(r"<[/\w!]", inner) is None


def test_css_follows_the_system_setting_before_the_theme_is_known():
    assert "prefers-color-scheme: dark" in build_css(None)
    assert "prefers-color-scheme" not in build_css("light")


# ---------- Export ----------


def test_csv_export_escapes_quotes_and_neutralises_formulas():
    rows = list(csv.reader(io.StringIO(symptoms_to_csv([
        symptom(1, '=HYPERLINK("x") "quoted", comma', 2, "2026-12-18T09:00:00Z"),
        symptom(2, "-3 degrees outside", 4, "2026-12-18T10:00:00Z"),
    ]))))

    assert rows[0] == ["Timestamp (UTC)", "Symptom", "Severity (1-10)"]
    assert rows[1] == ["2026-12-18T09:00:00Z", "'=HYPERLINK(\"x\") \"quoted\", comma", "2"]
    assert rows[2][1] == "'-3 degrees outside"
