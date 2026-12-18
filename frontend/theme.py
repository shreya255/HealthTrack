"""Colour palettes and page CSS for light and dark mode.

Streamlit's HTML sanitiser drops a style block whose text contains "<" followed
by a letter, and strips inline <svg>. So the CSS avoids raw "<", animations use
transforms and widths, and the heartbeat line is a URL-encoded background image.
"""

from urllib.parse import quote

from severity import SEVERITY_COLORS

# Every pair used for text was checked for at least 4.5:1 contrast.
PALETTES = {
    "light": {
        "bg": "#f7f6fb",
        "surface": "#ffffff",
        "ink": "#1f1a30",
        "muted": "#625c78",
        "rule": "#e4e0f0",
        "accent": "#6a4fd0",
        "on_accent": "#ffffff",
        "accent_soft": "#efebfd",
        "track": "#efedf6",
        "new_row": "#e6defc",
        "hero_start": "#2b1d63",
        "hero_end": "#5b3fc4",
    },
    "dark": {
        "bg": "#14111f",
        "surface": "#1d1a2c",
        "ink": "#ece9f6",
        "muted": "#a7a1bf",
        "rule": "#332d4a",
        "accent": "#a593ff",
        # Streamlit puts white text on primary buttons; on this light purple that is
        # only 2.6:1, so dark mode uses dark button text instead (7.3:1).
        "on_accent": "#14111f",
        "accent_soft": "#2a2442",
        "track": "#2a2640",
        "new_row": "#3a2f6b",
        "hero_start": "#24184f",
        "hero_end": "#4a33a0",
    },
}

HEART_LINE_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1400 80' preserveAspectRatio='none'>"
    "<path fill='none' stroke='white' stroke-width='2' d='M0 40 H260 L280 40 L292 12 L306 66 L318 28 L328 40 "
    "H560 L580 40 L592 18 L606 60 L616 34 L626 40 H900 L920 40 L932 8 L946 70 L958 26 L968 40 H1400'/></svg>"
)
HEART_LINE_URL = f"data:image/svg+xml,{quote(HEART_LINE_SVG)}"


def _variables(palette: dict) -> str:
    return " ".join(f"--ht-{name.replace('_', '-')}: {value};" for name, value in palette.items())


def palette_css(theme_type: str | None) -> str:
    """CSS variables for the active theme. Before Streamlit reports the theme, follow the system setting."""
    if theme_type in PALETTES:
        return f":root {{ {_variables(PALETTES[theme_type])} }}"
    return (
        f":root {{ {_variables(PALETTES['light'])} }} "
        f"@media (prefers-color-scheme: dark) {{ :root {{ {_variables(PALETTES['dark'])} }} }}"
    )


def _severity_button_rules() -> str:
    # Colour each 1-10 button with its step on the severity scale.
    return "\n".join(
        f".st-key-severity [role='radiogroup'] > button:nth-child({step}), "
        f"[class*='st-key-edit_severity'] [role='radiogroup'] > button:nth-child({step}) "
        f"{{ background: {fill} !important; color: {text} !important; }}"
        for step, (fill, text) in SEVERITY_COLORS.items()
    )


BASE_CSS = f"""
[data-testid="stMainBlockContainer"] {{ padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1240px; }}
[data-testid="stHeader"] {{ background: transparent; }}

button[data-testid^="stBaseButton-primary"], button[data-testid^="stBaseButton-primary"] * {{
  color: var(--ht-on-accent) !important;
}}

/* ---------- Hero ---------- */
.ht-hero {{
  position: relative; overflow: hidden; border-radius: 14px; padding: 28px 32px; color: #fff;
  background: linear-gradient(120deg, var(--ht-hero-start) 0%, var(--ht-hero-end) 100%);
  display: flex; align-items: center; justify-content: space-between; gap: 24px;
}}
.ht-hero::before {{
  content: ""; position: absolute; left: 0; right: 0; bottom: 14px; height: 70px; opacity: .16; pointer-events: none;
  background: url("{HEART_LINE_URL}") no-repeat center / 100% 100%;
}}
.ht-hero > * {{ position: relative; }}
.ht-hero-label {{ font-size: .9rem; opacity: .85; margin: 0; }}
.ht-hero-id {{ font-size: 2.4rem; font-weight: 700; line-height: 1.1; margin: 2px 0 6px; letter-spacing: -.01em; }}
.ht-hero-meta {{ margin: 0; opacity: .92; }}
.ht-gauge {{ display: flex; align-items: center; gap: 16px; }}
.ht-ring-wrap {{ position: relative; width: 104px; height: 104px; flex-shrink: 0; }}
.ht-ring {{
  position: absolute; inset: 0; border-radius: 50%;
  background: conic-gradient(var(--ht-color) var(--ht-target), rgba(255,255,255,.18) 0);
  /* Cut out the middle so the ring sits on the hero's gradient. */
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 12px), #000 calc(100% - 11px));
  mask: radial-gradient(farthest-side, transparent calc(100% - 12px), #000 calc(100% - 11px));
}}
.ht-ring-value {{ position: absolute; inset: 0; display: grid; place-items: center; font-size: 2.1rem; font-weight: 700; }}
.ht-gauge-text p {{ margin: 0; }}
.ht-gauge-title {{ opacity: .85; font-size: .9rem; }}
.ht-gauge-level {{ font-size: 1.15rem; font-weight: 700; text-transform: capitalize; }}

/* ---------- Stat cards ---------- */
.ht-stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; }}
.ht-stat {{
  background: var(--ht-surface); border: 1px solid var(--ht-rule); border-radius: 12px; padding: 18px 20px;
}}
.ht-stat-label {{ color: var(--ht-muted); font-size: .9rem; margin: 0; }}
.ht-stat-value {{ font-size: 2rem; font-weight: 700; margin: 4px 0 10px; line-height: 1; color: var(--ht-ink); }}
.ht-stat-value small {{ font-size: .95rem; font-weight: 400; color: var(--ht-muted); margin-left: 4px; }}
.ht-bar {{ height: 8px; border-radius: 99px; background: var(--ht-track); overflow: hidden; }}
.ht-bar span {{ display: block; height: 100%; width: var(--ht-target); background: var(--ht-color); border-radius: 99px; }}
.ht-stat-note {{ color: var(--ht-muted); font-size: .85rem; margin: 8px 0 0; }}

/* ---------- Cards: Streamlit containers keyed "card_..." ---------- */
[class*="st-key-card_"] {{
  background: var(--ht-surface); border: 1px solid var(--ht-rule); border-radius: 12px; padding: 20px 22px;
}}
.ht-card-title {{ font-size: 1.2rem; font-weight: 700; margin: 0; color: var(--ht-ink); }}
.ht-card-subtitle {{ color: var(--ht-muted); margin: 2px 0 0; }}
.ht-page-title {{ font-size: 1.7rem; font-weight: 700; margin: 0; color: var(--ht-ink); }}
.ht-page-subtitle {{ color: var(--ht-muted); margin: 2px 0 0; }}

/* ---------- Severity scale buttons ---------- */
[class*="st-key-severity"] [role='radiogroup'], [class*="st-key-edit_severity"] [role='radiogroup'] {{ flex-wrap: nowrap; gap: 0; }}
[class*="st-key-severity"] [role='radiogroup'] > button, [class*="st-key-edit_severity"] [role='radiogroup'] > button {{
  flex: 1 1 0; min-width: 0; height: 44px; border: 0; border-radius: 0; font-weight: 700; padding: 0 !important;
  transition: transform .15s ease, box-shadow .15s ease;
}}
[class*="st-key-severity"] [role='radiogroup'] > button *, [class*="st-key-edit_severity"] [role='radiogroup'] > button * {{
  color: inherit !important; font-weight: inherit; font-size: 1rem; overflow: visible !important;
  text-overflow: clip !important; min-width: 0; margin: 0;
}}
[class*="st-key-severity"] [role='radiogroup'] > button:first-child,
[class*="st-key-edit_severity"] [role='radiogroup'] > button:first-child {{ border-radius: 8px 0 0 8px; }}
[class*="st-key-severity"] [role='radiogroup'] > button:last-child,
[class*="st-key-edit_severity"] [role='radiogroup'] > button:last-child {{ border-radius: 0 8px 8px 0; }}
[class*="st-key-severity"] [role='radiogroup'] > button:hover {{ transform: translateY(-2px); z-index: 1; }}
[class*="st-key-severity"] [role='radiogroup'] > button[aria-checked='true'],
[class*="st-key-edit_severity"] [role='radiogroup'] > button[aria-checked='true'] {{
  transform: translateY(-3px) scale(1.08); z-index: 2; font-weight: 800;
  box-shadow: 0 0 0 3px var(--ht-surface), 0 0 0 5px var(--ht-ink), 0 6px 14px rgba(0,0,0,.25);
}}
{_severity_button_rules()}
.ht-scale-ends {{ display: flex; justify-content: space-between; color: var(--ht-muted); font-size: .85rem; margin-top: -4px; }}

/* ---------- History rows: Streamlit containers keyed "entry_..." ---------- */
[class*="st-key-entry_"] {{ border-top: 1px solid var(--ht-rule); padding: 10px 0 6px; }}
.ht-new-marker {{ display: none; }}
.ht-entry-date {{ font-weight: 700; margin: 0; color: var(--ht-ink); }}
.ht-entry-time {{ color: var(--ht-muted); font-size: .9rem; margin: 0; }}
.ht-entry-text {{ margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; color: var(--ht-ink); }}
.ht-entry-notes {{ margin: 4px 0 0; color: var(--ht-muted); font-size: .9rem; white-space: pre-wrap; overflow-wrap: anywhere; }}
.ht-tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }}
.ht-tag {{
  font-size: .78rem; padding: 2px 8px; border-radius: 99px; background: var(--ht-accent-soft); color: var(--ht-ink);
  border: 1px solid var(--ht-rule);
}}
.ht-chip {{
  display: inline-flex; align-items: center; justify-content: center; min-width: 2.3rem; height: 1.9rem;
  border-radius: 6px; font-weight: 700; padding: 0 8px;
}}
.ht-empty {{ border: 1px dashed var(--ht-rule); border-radius: 10px; padding: 28px; text-align: center; color: var(--ht-muted); }}
.ht-legend {{ display: flex; align-items: center; gap: 4px; font-size: .8rem; color: var(--ht-muted); }}
.ht-legend span.ht-swatch {{ width: 16px; height: 12px; border-radius: 3px; display: inline-block; }}

/* ---------- Login ---------- */
.ht-divider {{ display: flex; align-items: center; gap: 12px; color: var(--ht-muted); font-size: .85rem; margin: 4px 0; }}
.ht-divider::before, .ht-divider::after {{ content: ""; flex: 1; border-top: 1px solid var(--ht-rule); }}
.ht-auth-hero {{
  position: relative; overflow: hidden; border-radius: 14px; padding: 36px 32px; color: #fff; margin-bottom: 18px;
  background: linear-gradient(120deg, var(--ht-hero-start) 0%, var(--ht-hero-end) 100%);
}}
.ht-auth-hero::before {{
  content: ""; position: absolute; left: 0; right: 0; bottom: 10px; height: 60px; opacity: .18;
  background: url("{HEART_LINE_URL}") no-repeat center / 100% 100%;
}}
.ht-auth-hero h1 {{ font-size: 2rem; margin: 0 0 6px; color: #fff; padding: 0; }}
.ht-auth-hero p {{ margin: 0; opacity: .9; }}

/* ---------- Motion: only for people who have not asked to reduce it ---------- */
@media (prefers-reduced-motion: no-preference) {{
  .ht-hero, .ht-auth-hero, .ht-stat, [class*="st-key-card_"] {{ animation: ht-rise .5s ease-out both; }}
  .ht-stat:nth-child(2) {{ animation-delay: .06s; }}
  .ht-stat:nth-child(3) {{ animation-delay: .12s; }}
  .ht-stat:nth-child(4) {{ animation-delay: .18s; }}
  .ht-hero::before, .ht-auth-hero::before {{ animation: ht-sweep 1.8s ease-out both; }}
  .ht-ring {{ animation: ht-ring 1s cubic-bezier(.2,.8,.2,1) both; }}
  .ht-stat-value {{ animation: ht-rise .6s ease-out both; }}
  .ht-bar span {{ animation: ht-bar 1s cubic-bezier(.2,.8,.2,1) both; }}
  /* The row that was just saved contains a hidden marker; :has() lets the whole row flash. */
  [class*="st-key-entry_"]:has(.ht-new-marker) {{ animation: ht-new 2.6s ease-out both; }}
}}
@keyframes ht-rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes ht-sweep {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
@keyframes ht-ring {{ from {{ transform: rotate(-120deg) scale(.6); opacity: 0; }} to {{ transform: none; opacity: 1; }} }}
@keyframes ht-bar {{ from {{ width: 0; }} }}
@keyframes ht-new {{ from {{ background: var(--ht-new-row); }} to {{ background: transparent; }} }}

@media (max-width: 720px) {{
  .ht-hero {{ flex-direction: column; align-items: flex-start; padding: 22px; }}
  .ht-hero-id {{ font-size: 1.9rem; }}
}}
"""


def build_css(theme_type: str | None) -> str:
    return f"<style>{palette_css(theme_type)}\n{BASE_CSS}</style>"
