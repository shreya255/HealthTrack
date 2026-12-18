"""HTML pieces for the page. User-entered text is always passed through html.escape."""

from datetime import datetime, timezone
from html import escape

from severity import SEVERITY_COLORS, severity_label

def parse_utc(timestamp: str) -> datetime:
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))


def time_since(timestamp: str, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    seconds = (now - parse_utc(timestamp)).total_seconds()
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        minutes = int(seconds // 60)
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    if seconds < 86400:
        hours = int(seconds // 3600)
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    days = int(seconds // 86400)
    return "yesterday" if days == 1 else f"{days} days ago"


def hero_html(patient_id: str, symptoms: list[dict]) -> str:
    if symptoms:
        latest = symptoms[-1]
        fill, _ = SEVERITY_COLORS[latest["severity"]]
        entries = f"{len(symptoms)} {'entry' if len(symptoms) == 1 else 'entries'}"
        meta = f"{entries} recorded. Last entry logged {time_since(latest['timestamp'])}."
        gauge = (
            f'<div class="ht-ring-wrap"><div class="ht-ring" style="--ht-target: {latest["severity"] * 10}%; '
            f'--ht-color: {fill}"></div><span class="ht-ring-value">{latest["severity"]}</span></div>'
            f'<div class="ht-gauge-text"><p class="ht-gauge-title">Latest severity</p>'
            f'<p class="ht-gauge-level">{severity_label(latest["severity"])}</p></div>'
        )
    else:
        meta = "No entries recorded yet."
        gauge = (
            '<div class="ht-ring-wrap"><div class="ht-ring" style="--ht-target: 0%; --ht-color: #fff"></div>'
            '<span class="ht-ring-value">–</span></div>'
            '<div class="ht-gauge-text"><p class="ht-gauge-title">Latest severity</p>'
            '<p class="ht-gauge-level">None yet</p></div>'
        )
    return (
        '<section class="ht-hero" aria-label="Patient summary">'
        f'<div><p class="ht-hero-label">Symptom record</p><p class="ht-hero-id">{escape(patient_id)}</p>'
        f'<p class="ht-hero-meta">{escape(meta)}</p></div>'
        f'<div class="ht-gauge">{gauge}</div></section>'
    )


def _severity_stat(label: str, value: float | None, note: str) -> str:
    if value is None:
        return (
            f'<div class="ht-stat"><p class="ht-stat-label">{label}</p>'
            f'<p class="ht-stat-value">None</p><div class="ht-bar"></div>'
            f'<p class="ht-stat-note">No entries in the last 30 days</p></div>'
        )
    fill, _ = SEVERITY_COLORS[min(10, max(1, round(value)))]
    shown = f"{value:.1f}" if isinstance(value, float) else str(value)
    return (
        f'<div class="ht-stat"><p class="ht-stat-label">{label}</p>'
        f'<p class="ht-stat-value">{shown}<small>/ 10</small></p>'
        f'<div class="ht-bar"><span style="--ht-target: {value * 10:.0f}%; --ht-color: {fill}"></span></div>'
        f'<p class="ht-stat-note">{note}</p></div>'
    )


def stats_html(summary: dict) -> str:
    total = summary["total_logs"]
    return (
        '<div class="ht-stats">'
        f'<div class="ht-stat"><p class="ht-stat-label">Entries recorded</p>'
        f'<p class="ht-stat-value">{total}</p>'
        f'<p class="ht-stat-note">All time, for this patient</p></div>'
        f'{_severity_stat("Average severity", summary["average_severity_30d"], "Last 30 days, all entries")}'
        f'{_severity_stat("Highest severity", summary["max_severity_30d"], "Last 30 days")}'
        "</div>"
    )


def history_html(symptoms: list[dict], highlight_id: int | None = None) -> str:
    rows = []
    previous_day = None
    for symptom in symptoms:
        moment = parse_utc(symptom["timestamp"]).astimezone()  # this computer's timezone
        day = moment.strftime("%a %d %b %Y")
        is_first_of_day = day != previous_day
        previous_day = day
        fill, text = SEVERITY_COLORS[symptom["severity"]]
        classes = " ".join(
            name
            for name, applies in (("ht-day-start", is_first_of_day), ("ht-new", symptom["id"] == highlight_id))
            if applies
        )
        date_cell = f"<b>{day}</b>" if is_first_of_day else f'<span class="ht-sr">{day}, </span>'
        rows.append(
            f'<tr class="{classes}">'
            f'<td class="ht-date">{date_cell}<span class="ht-time">{moment.strftime("%H:%M")}</span></td>'
            f'<td class="ht-desc">{escape(symptom["description"])}</td>'
            f'<td class="ht-sev"><span class="ht-chip" style="background: {fill}; color: {text}" '
            f'aria-label="Severity {symptom["severity"]} of 10">{symptom["severity"]}</span></td>'
            "</tr>"
        )
    return (
        '<div class="ht-history"><table class="ht-table">'
        "<caption hidden>Symptom history, oldest first</caption>"
        '<thead><tr><th>Date and time</th><th>Symptom</th><th class="ht-sev">Severity</th></tr></thead>'
        f"<tbody>{''.join(rows)}</tbody></table></div>"
    )


def empty_html(message: str) -> str:
    return f'<div class="ht-empty">{escape(message)}</div>'
