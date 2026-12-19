"""ECharts options, built as plain dicts so they are easy to test."""

from collections import defaultdict
from datetime import date

from components import parse_utc
from severity import SEVERITY_COLORS

SEVERITY_RAMP = [fill for fill, _ in SEVERITY_COLORS.values()]


def _fill(value: float) -> str:
    return SEVERITY_COLORS[min(10, max(1, round(value)))][0]


def _tooltip(palette: dict, trigger: str) -> dict:
    return {
        "trigger": trigger,
        "backgroundColor": palette["surface"],
        "borderColor": palette["rule"],
        "borderRadius": 12,
        "padding": [8, 12],
        "textStyle": {"color": palette["ink"]},
    }


def _label(day: date) -> str:
    return day.strftime("%d %b")


def build_trend_option(days: list[dict], palette: dict, medications: list[dict] | None = None) -> dict:
    """Daily averages as a line; None stays None, which ECharts draws as a gap."""
    labels = [_label(date.fromisoformat(day["day"])) for day in days]
    points = [
        None if day["average_severity"] is None
        else {"value": day["average_severity"], "itemStyle": {"color": _fill(day["average_severity"])}}
        for day in days
    ]
    series = [
        {
            "name": "Daily average severity",
            "type": "line",
            "data": points,
            "connectNulls": False,
            "smooth": 0.25,
            "symbol": "circle",
            "symbolSize": 12,
            # Without this ECharts hides points that fall between axis labels.
            "showAllSymbol": True,
            "lineStyle": {"width": 3.5, "cap": "round"},
            "itemStyle": {"borderColor": palette["ink"], "borderWidth": 1.5},
            "emphasis": {"scale": 1.6},
        }
    ]

    # Medication doses as markers along the bottom, on the UTC day they were taken.
    doses_by_label: dict[str, list[str]] = defaultdict(list)
    for medication in medications or []:
        label = _label(parse_utc(medication["taken_at"]).date())
        doses_by_label[label].append(f"{medication['name']} {medication['dose']}")
    dose_points = [
        {"value": [label, 1.4], "name": ", ".join(doses_by_label[label])} for label in labels if label in doses_by_label
    ]
    if dose_points:
        series.append(
            {
                "name": "Medication taken",
                "type": "scatter",
                "data": dose_points,
                "symbol": "triangle",
                "symbolSize": 12,
                "itemStyle": {"color": palette["accent"]},
                "tooltip": {"formatter": "{a}: {b}"},
            }
        )

    return {
        "animationDuration": 900,
        "animationEasing": "cubicOut",
        "grid": {"left": 36, "right": 16, "top": 24, "bottom": 32},
        "tooltip": _tooltip(palette, "item"),
        "xAxis": {
            "type": "category",
            "data": labels,
            "boundaryGap": False,
            "axisLine": {"lineStyle": {"color": palette["muted"]}},
            "axisTick": {"show": False},
            "axisLabel": {"color": palette["muted"], "hideOverlap": True},
        },
        "yAxis": {
            "type": "value",
            "min": 1,
            "max": 10,
            "interval": 3,
            "axisLabel": {"color": palette["muted"]},
            "splitLine": {"lineStyle": {"color": palette["rule"], "type": "dashed"}},
        },
        # Colours the line by value along the same yellow-to-red severity scale.
        "visualMap": {
            "show": False,
            "type": "continuous",
            "seriesIndex": 0,
            "min": 1,
            "max": 10,
            "inRange": {"color": SEVERITY_RAMP},
        },
        "series": series,
    }


def build_calendar_option(days: list[dict], palette: dict) -> dict:
    """Calendar heatmap: each recorded day is coloured by its average severity."""
    data = [[day["day"], day["average_severity"]] for day in days if day["average_severity"] is not None]
    return {
        "tooltip": {**_tooltip(palette, "item"), "formatter": "{c}"},
        "visualMap": {"show": False, "min": 1, "max": 10, "inRange": {"color": SEVERITY_RAMP}},
        "calendar": {
            "range": [days[0]["day"], days[-1]["day"]],
            "top": 30,
            "left": 40,
            "right": 16,
            "cellSize": ["auto", 22],
            "dayLabel": {"firstDay": 1, "nameMap": "en", "color": palette["muted"]},
            "monthLabel": {"color": palette["muted"]},
            "yearLabel": {"show": False},
            "splitLine": {"show": False},
            "itemStyle": {"color": palette["track"], "borderColor": palette["surface"], "borderWidth": 3},
        },
        "series": [{"type": "heatmap", "coordinateSystem": "calendar", "data": data}],
    }


def build_monthly_option(months: list[dict], palette: dict) -> dict:
    """Bars of each month's average severity, coloured with the severity scale."""
    return {
        "animationDuration": 800,
        "grid": {"left": 36, "right": 16, "top": 20, "bottom": 30},
        "tooltip": _tooltip(palette, "item"),
        "xAxis": {
            "type": "category",
            "data": [month["label"] for month in months],
            "axisLine": {"lineStyle": {"color": palette["muted"]}},
            "axisTick": {"show": False},
            "axisLabel": {"color": palette["muted"]},
        },
        "yAxis": {
            "type": "value",
            "min": 0,
            "max": 10,
            "interval": 2,
            "axisLabel": {"color": palette["muted"]},
            "splitLine": {"lineStyle": {"color": palette["rule"], "type": "dashed"}},
        },
        "series": [
            {
                "name": "Average severity",
                "type": "bar",
                "barMaxWidth": 46,
                # Months without entries stay empty instead of showing a zero bar.
                "data": [
                    None
                    if month["average"] is None
                    else {"value": month["average"], "itemStyle": {"color": _fill(month["average"]), "borderRadius": [6, 6, 0, 0]}}
                    for month in months
                ],
                "label": {"show": True, "position": "top", "color": palette["ink"]},
            }
        ],
    }
