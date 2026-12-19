"""HTML pieces for the pages. User-entered text is always passed through html.escape."""

from datetime import datetime, timezone
from html import escape

from severity import SEVERITY_COLORS, severity_face, severity_label


def parse_utc(timestamp: str) -> datetime:
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))


def local_time(timestamp: str) -> datetime:
    return parse_utc(timestamp).astimezone()  # this computer's timezone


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


def greeting(now: datetime | None = None) -> str:
    hour = (now or datetime.now().astimezone()).hour
    if hour < 12:
        return "Good morning"
    return "Good afternoon" if hour < 18 else "Good evening"


def _face(severity: float) -> str:
    # Faces are decoration; screen readers get the number and label instead.
    return f'<span class="ht-face" aria-hidden="true">{severity_face(severity)}</span>'


def profile_html(name: str, patient_id: str) -> str:
    initials = "".join(part[0] for part in name.split()[:2]).upper() or "?"
    return (
        f'<div class="ht-profile"><span class="ht-avatar" aria-hidden="true">{escape(initials)}</span>'
        f'<div><p class="ht-profile-name">{escape(name)}</p><p class="ht-profile-id">Patient ID {escape(patient_id)}</p></div></div>'
    )


def page_header_html(title: str, subtitle: str) -> str:
    return f'<p class="ht-page-title">{escape(title)}</p><p class="ht-page-subtitle">{escape(subtitle)}</p>'


def card_title_html(title: str, subtitle: str | None = None) -> str:
    html = f'<p class="ht-card-title">{escape(title)}</p>'
    if subtitle:
        html += f'<p class="ht-card-subtitle">{escape(subtitle)}</p>'
    return html


def hero_html(name: str, patient_id: str, symptoms: list[dict], scope: str | None = None) -> str:
    wave = '<span class="ht-wave" aria-hidden="true">👋</span>'
    label = f"{greeting()} {wave}" + (f" · showing {escape(scope)}" if scope else "")
    if symptoms:
        latest = symptoms[-1]
        fill, _ = SEVERITY_COLORS[latest["severity"]]
        entries = f"{len(symptoms)} {'entry' if len(symptoms) == 1 else 'entries'}"
        meta = f"{patient_id}. {entries} recorded. Last entry logged {time_since(latest['timestamp'])}."
        gauge = (
            f'<div class="ht-ring-wrap"><div class="ht-ring" style="--ht-target: {latest["severity"] * 10}%; '
            f'--ht-color: {fill}"></div><span class="ht-ring-value"><span>{_face(latest["severity"])}'
            f'<b>{latest["severity"]}</b></span></span></div>'
            f'<div class="ht-gauge-text"><p class="ht-gauge-title">Latest severity</p>'
            f'<p class="ht-gauge-level">{severity_label(latest["severity"])}</p></div>'
        )
    else:
        meta = f"{patient_id}. No entries recorded yet."
        gauge = (
            '<div class="ht-ring-wrap"><div class="ht-ring" style="--ht-target: 0%; --ht-color: #fff"></div>'
            '<span class="ht-ring-value"><span><span class="ht-face" aria-hidden="true">🌱</span><b>–</b></span></span></div>'
            '<div class="ht-gauge-text"><p class="ht-gauge-title">Latest severity</p>'
            '<p class="ht-gauge-level">None yet</p></div>'
        )
    return (
        '<section class="ht-hero" aria-label="Patient summary">'
        f'<div><p class="ht-hero-label">{label}</p><p class="ht-hero-id">{escape(name)}</p>'
        f'<p class="ht-hero-meta">{escape(meta)}</p></div>'
        f'<div class="ht-gauge">{gauge}</div></section>'
    )


def _stat_head(icon: str, label: str) -> str:
    return f'<div class="ht-stat-head"><span class="ht-icon" aria-hidden="true">{icon}</span><p class="ht-stat-label">{label}</p></div>'


def _severity_stat(icon: str, label: str, value: float | None, note: str) -> str:
    if value is None:
        return (
            f'<div class="ht-stat">{_stat_head(icon, label)}'
            f'<p class="ht-stat-value">None</p><div class="ht-bar"></div>'
            f'<p class="ht-stat-note">No entries in this period</p></div>'
        )
    fill, _ = SEVERITY_COLORS[min(10, max(1, round(value)))]
    shown = f"{value:.1f}" if isinstance(value, float) else str(value)
    return (
        f'<div class="ht-stat">{_stat_head(icon, label)}'
        f'<p class="ht-stat-value">{shown}<small>/ 10 {severity_face(value)}</small></p>'
        f'<div class="ht-bar"><span style="--ht-target: {value * 10:.0f}%; --ht-color: {fill}"></span></div>'
        f'<p class="ht-stat-note">{note}</p></div>'
    )


def stats_html(summary: dict, medications_30d: int | None = None) -> str:
    total = summary["total_logs"]
    cards = [
        f'<div class="ht-stat">{_stat_head("📝", "Entries recorded")}'
        f'<p class="ht-stat-value">{total}</p><p class="ht-stat-note">All time</p></div>',
        _severity_stat("📊", "Average severity", summary["average_severity_30d"], "Last 30 days, all entries"),
        _severity_stat("🌡️", "Highest severity", summary["max_severity_30d"], "Last 30 days"),
    ]
    if medications_30d is not None:
        cards.append(
            f'<div class="ht-stat">{_stat_head("💊", "Medication doses")}'
            f'<p class="ht-stat-value">{medications_30d}</p><p class="ht-stat-note">Last 30 days</p></div>'
        )
    return f'<div class="ht-stats">{"".join(cards)}</div>'


def chip_html(severity: int) -> str:
    fill, text = SEVERITY_COLORS[severity]
    return (
        f'<span class="ht-chip" style="background: {fill}; color: {text}" '
        f'aria-label="Severity {severity} of 10">{_face(severity)}{severity}</span>'
    )


def entry_date_html(timestamp: str, show_date: bool) -> str:
    moment = local_time(timestamp)
    date_line = f'<p class="ht-entry-date">{moment:%a %d %b %Y}</p>' if show_date else ""
    return f'{date_line}<p class="ht-entry-time">{moment:%H:%M}</p>'


def entry_text_html(symptom: dict, is_new: bool = False) -> str:
    tags = [
        symptom.get("condition_name"),
        symptom.get("symptom_type"),
        symptom.get("body_area"),
        f"{symptom['duration_minutes']} min" if symptom.get("duration_minutes") is not None else None,
    ]
    tag_html = "".join(f'<span class="ht-tag">{escape(tag)}</span>' for tag in tags if tag)
    notes = f'<p class="ht-entry-notes">{escape(symptom["notes"])}</p>' if symptom.get("notes") else ""
    edited = ' <span class="ht-entry-time">(edited)</span>' if symptom.get("updated_at") else ""
    marker = '<span class="ht-new-marker"></span>' if is_new else ""
    return (
        f'{marker}<p class="ht-entry-text">{escape(symptom["description"])}{edited}</p>{notes}'
        + (f'<div class="ht-tags">{tag_html}</div>' if tag_html else "")
    )


def legend_html() -> str:
    swatches = "".join(
        f'<span class="ht-swatch" style="background: {fill}" title="{step}"></span>'
        for step, (fill, _) in SEVERITY_COLORS.items()
    )
    return f'<div class="ht-legend"><span>😊 Mild</span>{swatches}<span>Severe 😫</span></div>'


def empty_html(message: str, emoji: str = "🌱") -> str:
    return f'<div class="ht-empty"><span class="ht-face" aria-hidden="true">{emoji}</span>{escape(message)}</div>'
