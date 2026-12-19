"""Colour palettes and page CSS for light and dark mode.

Look: soft pastel "bento" cards, rounded corners, a friendly greeting and
pain-scale faces. Streamlit's HTML sanitiser drops a style block whose text
contains "<" followed by a letter, and strips inline <svg>, so this CSS avoids
both: decorations are CSS gradients and emoji.
"""

from severity import SEVERITY_COLORS

# Every pair used for text was checked for at least 4.5:1 contrast
# (frontend/tests/test_components.py enforces it).
PALETTES = {
    "light": {
        "bg": "#f6f3ff",
        "surface": "#ffffff",
        "ink": "#251d3d",
        "muted": "#635a7e",
        "rule": "#e9e3fb",
        "accent": "#7354f0",
        "on_accent": "#ffffff",
        "accent_soft": "#efe9ff",
        "track": "#efeaff",
        "new_row": "#e6dcff",
        "hero_start": "#e8e0ff",
        "hero_end": "#ffe3f0",
        "hero_ink": "#251d3d",
        "tint_lilac": "#f1ecff",
        "tint_mint": "#e2f7ee",
        "tint_peach": "#fff0e2",
        "tint_sky": "#e4f1ff",
        "glow_1": "rgba(167, 139, 250, .22)",
        "glow_2": "rgba(244, 114, 182, .14)",
        "shadow": "0 1px 2px rgba(37, 29, 61, .04), 0 14px 34px -18px rgba(90, 63, 214, .28)",
    },
    "dark": {
        "bg": "#120f1c",
        "surface": "#1c1829",
        "ink": "#efeaff",
        "muted": "#aca3c8",
        "rule": "#2f2945",
        "accent": "#a78bfa",
        # Streamlit puts white text on primary buttons; on this light violet that
        # fails contrast, so dark mode uses dark button text instead.
        "on_accent": "#120f1c",
        "accent_soft": "#2a2342",
        "track": "#2a2440",
        "new_row": "#3a2d6b",
        "hero_start": "#2d2254",
        "hero_end": "#4b2346",
        "hero_ink": "#f6f1ff",
        "tint_lilac": "#261f40",
        "tint_mint": "#16302a",
        "tint_peach": "#37281c",
        "tint_sky": "#172a3e",
        "glow_1": "rgba(139, 92, 246, .18)",
        "glow_2": "rgba(236, 72, 153, .10)",
        "shadow": "0 1px 2px rgba(0, 0, 0, .3), 0 16px 36px -20px rgba(0, 0, 0, .7)",
    },
}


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
        f"[class*='st-key-severity'] [role='radiogroup'] > button:nth-child({step}), "
        f"[class*='st-key-edit_severity'] [role='radiogroup'] > button:nth-child({step}) "
        f"{{ background: {fill} !important; color: {text} !important; }}"
        for step, (fill, text) in SEVERITY_COLORS.items()
    )


BASE_CSS = f"""
/* ---------- Page ---------- */
[data-testid="stApp"] {{
  background:
    radial-gradient(1100px 520px at 8% -8%, var(--ht-glow-1), transparent 62%),
    radial-gradient(900px 480px at 105% -4%, var(--ht-glow-2), transparent 60%),
    var(--ht-bg);
}}
[data-testid="stMainBlockContainer"] {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1240px; }}
[data-testid="stHeader"] {{ background: transparent; }}
button[data-testid^="stBaseButton-primary"], button[data-testid^="stBaseButton-primary"] * {{
  color: var(--ht-on-accent) !important;
}}
button[data-testid^="stBaseButton-primary"] {{ box-shadow: 0 8px 20px -10px var(--ht-accent); }}

/* ---------- Greeting hero ---------- */
.ht-hero {{
  position: relative; overflow: hidden; border-radius: 28px; padding: 30px 34px; color: var(--ht-hero-ink);
  background: linear-gradient(120deg, var(--ht-hero-start) 0%, var(--ht-hero-end) 100%);
  display: flex; align-items: center; justify-content: space-between; gap: 24px;
}}
/* Two soft blobs for depth. */
.ht-hero::before, .ht-hero::after {{
  content: ""; position: absolute; border-radius: 50%; pointer-events: none; filter: blur(2px);
}}
.ht-hero::before {{ width: 260px; height: 260px; right: 18%; top: -140px; background: color-mix(in srgb, var(--ht-surface) 40%, transparent); }}
.ht-hero::after {{ width: 180px; height: 180px; left: -60px; bottom: -110px; background: color-mix(in srgb, var(--ht-surface) 32%, transparent); }}
.ht-hero > * {{ position: relative; }}
.ht-hero-label {{ font-size: .95rem; margin: 0; font-weight: 700; opacity: .8; }}
.ht-hero-id {{ font-size: 2.3rem; font-weight: 800; line-height: 1.15; margin: 4px 0 8px; letter-spacing: -.02em; }}
.ht-hero-meta {{ margin: 0; opacity: .85; }}
.ht-gauge {{ display: flex; align-items: center; gap: 16px; background: color-mix(in srgb, var(--ht-surface) 55%, transparent);
  border-radius: 22px; padding: 12px 18px 12px 12px; }}
.ht-ring-wrap {{ position: relative; width: 92px; height: 92px; flex-shrink: 0; }}
.ht-ring {{
  position: absolute; inset: 0; border-radius: 50%;
  background: conic-gradient(var(--ht-color) var(--ht-target), color-mix(in srgb, var(--ht-hero-ink) 14%, transparent) 0);
  -webkit-mask: radial-gradient(farthest-side, transparent calc(100% - 11px), #000 calc(100% - 10px));
  mask: radial-gradient(farthest-side, transparent calc(100% - 11px), #000 calc(100% - 10px));
}}
.ht-ring-value {{ position: absolute; inset: 0; display: grid; place-items: center; text-align: center; line-height: 1; }}
.ht-ring-value .ht-face {{ display: block; font-size: 1.7rem; }}
.ht-ring-value b {{ display: block; font-size: 1.05rem; margin-top: 2px; }}
.ht-gauge-text p {{ margin: 0; }}
.ht-gauge-title {{ opacity: .8; font-size: .9rem; }}
.ht-gauge-level {{ font-size: 1.2rem; font-weight: 800; text-transform: capitalize; }}

/* ---------- Bento stat tiles ---------- */
.ht-stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 14px; }}
.ht-stat {{
  border-radius: 22px; padding: 18px 20px; background: var(--ht-surface); border: 1px solid var(--ht-rule);
  box-shadow: var(--ht-shadow); transition: transform .2s ease;
}}
.ht-stat:nth-child(1) {{ background: var(--ht-tint-lilac); }}
.ht-stat:nth-child(2) {{ background: var(--ht-tint-peach); }}
.ht-stat:nth-child(3) {{ background: var(--ht-tint-sky); }}
.ht-stat:nth-child(4) {{ background: var(--ht-tint-mint); }}
.ht-stat-head {{ display: flex; align-items: center; gap: 10px; }}
.ht-icon {{
  width: 36px; height: 36px; border-radius: 12px; display: grid; place-items: center; font-size: 1.15rem;
  background: var(--ht-surface); box-shadow: 0 2px 6px rgba(37, 29, 61, .08);
}}
.ht-stat-label {{ color: var(--ht-muted); font-size: .9rem; margin: 0; font-weight: 600; }}
.ht-stat-value {{ font-size: 2.1rem; font-weight: 800; margin: 12px 0 10px; line-height: 1; color: var(--ht-ink); letter-spacing: -.02em; }}
.ht-stat-value small {{ font-size: .95rem; font-weight: 600; color: var(--ht-muted); margin-left: 4px; }}
.ht-bar {{ height: 8px; border-radius: 99px; background: var(--ht-surface); overflow: hidden; }}
.ht-bar span {{ display: block; height: 100%; width: var(--ht-target); background: var(--ht-color); border-radius: 99px; }}
.ht-stat-note {{ color: var(--ht-muted); font-size: .85rem; margin: 8px 0 0; }}

/* ---------- Cards: Streamlit containers keyed "card_..." ---------- */
[class*="st-key-card_"] {{
  background: var(--ht-surface); border: 1px solid var(--ht-rule); border-radius: 24px; padding: 22px 24px;
  box-shadow: var(--ht-shadow);
}}
.ht-card-title {{ font-size: 1.25rem; font-weight: 800; margin: 0; color: var(--ht-ink); letter-spacing: -.01em; }}
.ht-card-subtitle {{ color: var(--ht-muted); margin: 3px 0 0; }}
.ht-page-title {{ font-size: 1.9rem; font-weight: 800; margin: 0; color: var(--ht-ink); letter-spacing: -.02em; }}
.ht-page-subtitle {{ color: var(--ht-muted); margin: 4px 0 0; }}

/* ---------- Severity scale buttons ---------- */
[class*="st-key-severity"] [role='radiogroup'], [class*="st-key-edit_severity"] [role='radiogroup'] {{
  flex-wrap: nowrap; gap: 5px;
}}
[class*="st-key-severity"] [role='radiogroup'] > button, [class*="st-key-edit_severity"] [role='radiogroup'] > button {{
  flex: 1 1 0; min-width: 0; height: 46px; border: 0 !important; border-radius: 14px !important; font-weight: 800;
  padding: 0 !important; transition: transform .15s ease, box-shadow .15s ease;
}}
[class*="st-key-severity"] [role='radiogroup'] > button *, [class*="st-key-edit_severity"] [role='radiogroup'] > button * {{
  color: inherit !important; font-weight: inherit; font-size: 1rem; overflow: visible !important;
  text-overflow: clip !important; min-width: 0; margin: 0;
}}
[class*="st-key-severity"] [role='radiogroup'] > button:hover {{ transform: translateY(-3px); z-index: 1; }}
[class*="st-key-severity"] [role='radiogroup'] > button[aria-checked='true'],
[class*="st-key-edit_severity"] [role='radiogroup'] > button[aria-checked='true'] {{
  transform: translateY(-4px) scale(1.1); z-index: 2;
  box-shadow: 0 0 0 3px var(--ht-surface), 0 0 0 5px var(--ht-accent), 0 10px 18px -6px rgba(0, 0, 0, .35);
}}
{_severity_button_rules()}
.ht-scale-ends {{ display: flex; justify-content: space-between; color: var(--ht-muted); font-size: .85rem; margin-top: -2px; }}

/* ---------- History rows: Streamlit containers keyed "entry_..." ---------- */
[class*="st-key-entry_"] {{
  border-radius: 18px; padding: 10px 12px 6px; margin: 0 -12px; transition: background .2s ease;
}}
[class*="st-key-entry_"]:hover {{ background: var(--ht-accent-soft); }}
.ht-new-marker {{ display: none; }}
.ht-entry-date {{ font-weight: 800; margin: 0; color: var(--ht-ink); }}
.ht-entry-time {{ color: var(--ht-muted); font-size: .9rem; margin: 0; }}
.ht-entry-text {{ margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; color: var(--ht-ink); font-weight: 600; }}
.ht-entry-notes {{ margin: 4px 0 0; color: var(--ht-muted); font-size: .9rem; white-space: pre-wrap; overflow-wrap: anywhere; }}
.ht-tags {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 8px; }}
.ht-tag {{
  font-size: .78rem; font-weight: 700; padding: 3px 10px; border-radius: 99px; color: var(--ht-ink);
  background: var(--ht-tint-lilac);
}}
.ht-tag:nth-child(2) {{ background: var(--ht-tint-peach); }}
.ht-tag:nth-child(3) {{ background: var(--ht-tint-sky); }}
.ht-tag:nth-child(4) {{ background: var(--ht-tint-mint); }}
.ht-chip {{
  display: inline-flex; align-items: center; justify-content: center; gap: 4px; min-width: 3.4rem; height: 2rem;
  border-radius: 99px; font-weight: 800; padding: 0 10px;
}}
.ht-chip .ht-face {{ font-size: 1rem; }}
.ht-empty {{
  border: 2px dashed var(--ht-rule); border-radius: 20px; padding: 28px; text-align: center; color: var(--ht-muted);
  background: var(--ht-accent-soft);
}}
.ht-empty .ht-face {{ display: block; font-size: 2rem; margin-bottom: 6px; }}
.ht-legend {{ display: flex; align-items: center; gap: 4px; font-size: .8rem; color: var(--ht-muted); }}
.ht-legend span.ht-swatch {{ width: 18px; height: 12px; border-radius: 4px; display: inline-block; }}

/* ---------- Sidebar profile ---------- */
.ht-profile {{ display: flex; align-items: center; gap: 12px; padding: 12px; border-radius: 18px; background: var(--ht-accent-soft); }}
.ht-avatar {{
  width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center; font-weight: 800; color: #251d3d;
  background: linear-gradient(135deg, #c4b5fd, #f9a8d4); flex-shrink: 0;
}}
.ht-profile p {{ margin: 0; line-height: 1.25; }}
.ht-profile .ht-profile-name {{ font-weight: 800; color: var(--ht-ink); }}
.ht-profile .ht-profile-id {{ font-size: .85rem; color: var(--ht-muted); }}
.ht-brand {{ font-size: 1.35rem; font-weight: 800; color: var(--ht-ink); margin: 0 0 4px; letter-spacing: -.01em; }}

/* ---------- Login ---------- */
.ht-auth-hero {{
  position: relative; overflow: hidden; border-radius: 28px; padding: 34px 32px; color: var(--ht-hero-ink);
  margin-bottom: 18px; text-align: center;
  background: linear-gradient(135deg, var(--ht-hero-start) 0%, var(--ht-hero-end) 100%);
}}
.ht-auth-hero::before {{
  content: ""; position: absolute; width: 220px; height: 220px; border-radius: 50%; right: -60px; top: -90px;
  background: color-mix(in srgb, var(--ht-surface) 40%, transparent);
}}
.ht-auth-hero > * {{ position: relative; }}
.ht-auth-emoji {{ font-size: 2.6rem; display: block; margin-bottom: 6px; }}
.ht-auth-hero h1 {{ font-size: 2.1rem; font-weight: 800; margin: 0 0 6px; color: var(--ht-hero-ink); padding: 0; letter-spacing: -.02em; }}
.ht-auth-hero p {{ margin: 0; opacity: .85; }}
.ht-divider {{ display: flex; align-items: center; gap: 12px; color: var(--ht-muted); font-size: .85rem; margin: 4px 0; }}
.ht-divider::before, .ht-divider::after {{ content: ""; flex: 1; border-top: 1px solid var(--ht-rule); }}

/* ---------- Motion: only for people who have not asked to reduce it ---------- */
@media (prefers-reduced-motion: no-preference) {{
  .ht-hero, .ht-auth-hero, .ht-stat, [class*="st-key-card_"] {{ animation: ht-rise .55s cubic-bezier(.2, .8, .2, 1) both; }}
  .ht-stat:nth-child(2) {{ animation-delay: .06s; }}
  .ht-stat:nth-child(3) {{ animation-delay: .12s; }}
  .ht-stat:nth-child(4) {{ animation-delay: .18s; }}
  .ht-stat:hover {{ transform: translateY(-3px); }}
  .ht-ring {{ animation: ht-ring 1s cubic-bezier(.2, .8, .2, 1) both; }}
  .ht-bar span {{ animation: ht-bar 1s cubic-bezier(.2, .8, .2, 1) both; }}
  .ht-auth-emoji, .ht-hero .ht-wave {{ display: inline-block; animation: ht-wave 1.6s ease-in-out .3s 1 both; transform-origin: 70% 70%; }}
  /* The row that was just saved contains a hidden marker; :has() lets the whole row flash. */
  [class*="st-key-entry_"]:has(.ht-new-marker) {{ animation: ht-new 2.6s ease-out both; }}
}}
@keyframes ht-rise {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes ht-ring {{ from {{ transform: rotate(-120deg) scale(.6); opacity: 0; }} to {{ transform: none; opacity: 1; }} }}
@keyframes ht-bar {{ from {{ width: 0; }} }}
@keyframes ht-new {{ from {{ background: var(--ht-new-row); }} to {{ background: transparent; }} }}
@keyframes ht-wave {{
  0%, 100% {{ transform: rotate(0); }} 20% {{ transform: rotate(16deg); }} 40% {{ transform: rotate(-8deg); }}
  60% {{ transform: rotate(12deg); }} 80% {{ transform: rotate(-4deg); }}
}}

@media (max-width: 720px) {{
  .ht-hero {{ flex-direction: column; align-items: flex-start; padding: 24px; }}
  .ht-hero-id {{ font-size: 1.8rem; }}
}}
"""


def build_css(theme_type: str | None) -> str:
    return f"<style>{palette_css(theme_type)}\n{BASE_CSS}</style>"
