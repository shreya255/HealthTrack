"""Pure calculations for the progress calendar page."""

from collections import defaultdict
from datetime import date

from components import parse_utc


def _shift_month(year: int, month: int, offset: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + offset
    return index // 12, index % 12 + 1


def monthly_summary(symptoms: list[dict], today: date, months: int = 6) -> list[dict]:
    """Average severity and entry count for each of the last `months` calendar months (UTC), oldest first."""
    severities: dict[tuple[int, int], list[int]] = defaultdict(list)
    for symptom in symptoms:
        moment = parse_utc(symptom["timestamp"])
        severities[(moment.year, moment.month)].append(symptom["severity"])

    summary = []
    for offset in range(-(months - 1), 1):
        year, month = _shift_month(today.year, today.month, offset)
        values = severities.get((year, month), [])
        summary.append(
            {
                "label": date(year, month, 1).strftime("%b %Y"),
                "average": round(sum(values) / len(values), 1) if values else None,
                "entries": len(values),
            }
        )
    return summary


def progress_sentence(months: list[dict]) -> str:
    """A factual comparison of this month with last month. No advice or prediction."""
    current, previous = months[-1], months[-2]
    if current["average"] is None or previous["average"] is None:
        return "Record entries in two consecutive months to compare them here."
    difference = round(current["average"] - previous["average"], 1)
    if difference == 0:
        change = "the same as last month"
    else:
        direction = "down" if difference < 0 else "up"
        change = f"{direction} {abs(difference):.1f} from {previous['average']:.1f} last month"
    return f"Your average recorded severity this month is {current['average']:.1f}, {change}."


def days_logged(days: list[dict]) -> int:
    return sum(1 for day in days if day["entry_count"])
