from datetime import date, datetime, timedelta, timezone

from app.models import SymptomLog
from app.services import TREND_DAYS, calculate_daily_averages, get_patient_trends

END_DATE = date(2026, 12, 18)


def log_at(timestamp: datetime, severity: int) -> SymptomLog:
    return SymptomLog(patient_id="P001", description="Symptom", severity=severity, timestamp=timestamp)


def utc(year: int, month: int, day: int, hour: int = 12, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)


def days_by_date(daily_averages: list[dict]) -> dict[date, dict]:
    return {entry["day"]: entry for entry in daily_averages}


def test_same_day_severities_are_averaged():
    logs = [log_at(utc(2026, 12, 18, 8), 6), log_at(utc(2026, 12, 18, 12), 4), log_at(utc(2026, 12, 18, 20), 8)]

    today = days_by_date(calculate_daily_averages(logs, END_DATE))[END_DATE]

    assert today["average_severity"] == 6
    assert today["entry_count"] == 3


def test_average_is_rounded_to_one_decimal():
    logs = [log_at(utc(2026, 12, 18, 8), 5), log_at(utc(2026, 12, 18, 9), 5), log_at(utc(2026, 12, 18, 10), 6)]

    today = days_by_date(calculate_daily_averages(logs, END_DATE))[END_DATE]

    assert today["average_severity"] == 5.3


def test_window_covers_exactly_thirty_days_including_today():
    daily_averages = calculate_daily_averages([], END_DATE)

    assert len(daily_averages) == TREND_DAYS
    assert daily_averages[0]["day"] == END_DATE - timedelta(days=29)
    assert daily_averages[-1]["day"] == END_DATE


def test_records_older_than_thirty_days_are_excluded():
    first_day = END_DATE - timedelta(days=29)
    logs = [
        log_at(utc(2026, 11, 18, 23, 59), 9),  # one minute before the window starts
        log_at(datetime.combine(first_day, datetime.min.time(), tzinfo=timezone.utc), 2),
    ]

    daily_averages = calculate_daily_averages(logs, END_DATE)

    assert first_day == date(2026, 11, 19)
    assert days_by_date(daily_averages)[first_day]["average_severity"] == 2
    assert sum(entry["entry_count"] for entry in daily_averages) == 1


def test_days_without_records_are_none_not_zero():
    logs = [log_at(utc(2026, 12, 10), 7)]

    by_day = days_by_date(calculate_daily_averages(logs, END_DATE))

    assert by_day[date(2026, 12, 10)]["average_severity"] == 7
    assert by_day[date(2026, 12, 11)] == {"day": date(2026, 12, 11), "average_severity": None, "entry_count": 0}


def test_records_are_grouped_by_utc_date():
    # 23:30 UTC and 00:30 UTC are one hour apart but on different UTC days.
    logs = [log_at(utc(2026, 12, 16, 23, 30), 2), log_at(utc(2026, 12, 17, 0, 30), 8)]

    by_day = days_by_date(calculate_daily_averages(logs, END_DATE))

    assert by_day[date(2026, 12, 16)]["average_severity"] == 2
    assert by_day[date(2026, 12, 17)]["average_severity"] == 8


def test_naive_timestamps_from_sqlite_are_treated_as_utc():
    logs = [log_at(datetime(2026, 12, 17, 23, 30), 4)]

    by_day = days_by_date(calculate_daily_averages(logs, END_DATE))

    assert by_day[date(2026, 12, 17)]["average_severity"] == 4


def test_trends_summary_uses_only_the_thirty_day_window(db_session, add_symptom):
    add_symptom("P001", 10, utc(2026, 10, 1))  # old: counted in total only
    add_symptom("P001", 4, utc(2026, 12, 1))
    add_symptom("P001", 8, utc(2026, 12, 18))
    add_symptom("P002", 9, utc(2026, 12, 18))  # other patient

    trends = get_patient_trends(db_session, "P001", end_date=END_DATE)

    assert trends["summary"] == {
        "total_logs": 3,
        "average_severity_30d": 6.0,
        "max_severity_30d": 8,
        "average_severity_7d": 8.0,
        "entries_7d": 1,
    }
    assert sum(entry["entry_count"] for entry in trends["days"]) == 2


def test_seven_day_average_starts_six_days_before_end_date(db_session, add_symptom):
    add_symptom("P001", 9, utc(2026, 12, 11, 23, 59))  # 7 days before: outside the week
    add_symptom("P001", 2, utc(2026, 12, 12, 0, 0))  # first day of the week
    add_symptom("P001", 5, utc(2026, 12, 18))

    summary = get_patient_trends(db_session, "P001", end_date=END_DATE)["summary"]

    assert summary["average_severity_7d"] == 3.5
    assert summary["entries_7d"] == 2
    assert summary["average_severity_30d"] == 5.3


def test_trends_for_patient_without_records(db_session):
    trends = get_patient_trends(db_session, "P999", end_date=END_DATE)

    assert len(trends["days"]) == TREND_DAYS
    assert all(entry["average_severity"] is None for entry in trends["days"])
    assert trends["summary"] == {
        "total_logs": 0,
        "average_severity_30d": None,
        "max_severity_30d": None,
        "average_severity_7d": None,
        "entries_7d": 0,
    }


def test_trends_endpoint_returns_todays_average(client):
    for severity in (6, 4, 8):
        client.post("/api/symptoms", json={"patient_id": "P001", "description": "Symptom", "severity": severity})

    response = client.get("/api/patients/P001/trends")

    assert response.status_code == 200
    body = response.json()
    today = datetime.now(timezone.utc).date().isoformat()
    assert body["end_date"] == today
    assert body["days"][-1] == {"day": today, "average_severity": 6.0, "entry_count": 3}
    assert body["days"][0]["average_severity"] is None
    assert body["summary"]["average_severity_7d"] == 6.0
    assert body["summary"]["entries_7d"] == 3


def test_trends_endpoint_rejects_invalid_patient_id(client):
    assert client.get("/api/patients/no spaces/trends").status_code == 422
