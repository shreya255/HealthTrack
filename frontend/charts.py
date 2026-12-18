"""ECharts configuration for the severity trend. Built as a plain dict so it is easy to test."""

from datetime import date

from severity import SEVERITY_COLORS

INK = "#13233a"
MUTED = "#56677a"
RULE = "#dfe7ea"


def build_trend_option(days: list[dict]) -> dict:
    """Daily averages as a line. None stays None, which ECharts draws as a gap."""
    labels = [date.fromisoformat(day["day"]).strftime("%d %b") for day in days]
    points = []
    for day in days:
        average = day["average_severity"]
        if average is None:
            points.append(None)
            continue
        fill, _ = SEVERITY_COLORS[min(10, max(1, round(average)))]
        points.append({"value": average, "itemStyle": {"color": fill}})

    return {
        "animationDuration": 900,
        "animationEasing": "cubicOut",
        "grid": {"left": 36, "right": 16, "top": 24, "bottom": 32},
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "line", "lineStyle": {"color": MUTED, "type": "dashed"}}},
        "xAxis": {
            "type": "category",
            "data": labels,
            "boundaryGap": False,
            "axisLine": {"lineStyle": {"color": INK}},
            "axisTick": {"show": False},
            "axisLabel": {"color": MUTED, "hideOverlap": True},
        },
        "yAxis": {
            "type": "value",
            "min": 1,
            "max": 10,
            "interval": 3,
            "axisLabel": {"color": MUTED},
            "splitLine": {"lineStyle": {"color": RULE, "type": "dashed"}},
        },
        # Colours the line by value along the same pale-to-deep severity scale.
        "visualMap": {
            "show": False,
            "type": "continuous",
            "min": 1,
            "max": 10,
            "inRange": {"color": [fill for fill, _ in SEVERITY_COLORS.values()]},
        },
        "series": [
            {
                "name": "Daily average severity",
                "type": "line",
                "data": points,
                "connectNulls": False,
                "smooth": 0.25,
                "symbol": "circle",
                # Without this ECharts hides points that fall between axis labels.
                "showAllSymbol": True,
                "symbolSize": 11,
                "lineStyle": {"width": 3},
                "itemStyle": {"borderColor": INK, "borderWidth": 1.5},
                "emphasis": {"scale": 1.6},
            }
        ],
    }
