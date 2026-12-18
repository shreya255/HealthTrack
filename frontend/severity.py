"""The 1-10 severity scale: soft yellow to deep red, light to dark, so a higher number always looks heavier."""

# (fill colour, text colour). Each text colour keeps at least 4.5:1 contrast on its fill.
SEVERITY_COLORS = {
    1: ("#fff3c4", "#13233a"),
    2: ("#ffe38c", "#13233a"),
    3: ("#fecf5d", "#13233a"),
    4: ("#fdb447", "#13233a"),
    5: ("#fb9a3d", "#13233a"),
    6: ("#f47b36", "#13233a"),
    7: ("#d4432b", "#ffffff"),
    8: ("#cc3a2d", "#ffffff"),
    9: ("#a82529", "#ffffff"),
    10: ("#7d1424", "#ffffff"),
}


def severity_label(severity: float) -> str:
    if severity <= 3:
        return "mild"
    return "moderate" if severity <= 6 else "severe"


def severity_css(severity: int) -> str:
    fill, text = SEVERITY_COLORS[severity]
    return f"background-color: {fill}; color: {text}; font-weight: 700; text-align: center"
