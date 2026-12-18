"""Global CSS for the app. Streamlit adds a <style>-only st.html block to the page without taking space.

Streamlit's HTML sanitiser drops a style block whose text contains "<" followed
by a letter (as in @property's '<integer>' syntax) and strips inline <svg>. So the
CSS avoids raw "<", animations use transforms and widths, and the heartbeat line
is a URL-encoded CSS background image.
"""

from urllib.parse import quote

from severity import SEVERITY_COLORS

INK = "#13233a"
HERO_START = "#0e3b4f"
HERO_END = "#145a69"
ACCENT = "#0f7480"
PAPER = "#f4f7f8"
RULE = "#dfe7ea"
MUTED = "#56677a"

HEART_LINE_SVG = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1400 80' preserveAspectRatio='none'>"
    "<path fill='none' stroke='white' stroke-width='2' d='M0 40 H260 L280 40 L292 12 L306 66 L318 28 L328 40 "
    "H560 L580 40 L592 18 L606 60 L616 34 L626 40 H900 L920 40 L932 8 L946 70 L958 26 L968 40 H1400'/></svg>"
)
HEART_LINE_URL = f"data:image/svg+xml,{quote(HEART_LINE_SVG)}"


def _severity_button_rules() -> str:
    # Colour each 1-10 button with its step on the severity scale.
    rules = []
    for step, (fill, text) in SEVERITY_COLORS.items():
        rules.append(
            f".st-key-severity [role='radiogroup'] > button:nth-child({step}) "
            f"{{ background: {fill} !important; color: {text} !important; }}"
        )
    return "\n".join(rules)


CSS = f"""
<style>
[data-testid="stMainBlockContainer"] {{ padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1240px; }}
[data-testid="stHeader"] {{ background: transparent; }}

/* ---------- Hero ---------- */
.ht-hero {{
  position: relative; overflow: hidden; border-radius: 14px; padding: 28px 32px; color: #fff;
  background: linear-gradient(120deg, {HERO_START} 0%, {HERO_END} 100%); display: flex; align-items: center; justify-content: space-between; gap: 24px;
}}
.ht-hero::before {{
  content: ""; position: absolute; left: 0; right: 0; bottom: 14px; height: 70px; opacity: .16; pointer-events: none;
  background: url("{HEART_LINE_URL}") no-repeat center / 100% 100%;
}}
.ht-hero > * {{ position: relative; }}
.ht-hero-label {{ font-size: .9rem; opacity: .8; margin: 0; }}
.ht-hero-id {{ font-size: 2.6rem; font-weight: 700; line-height: 1.1; margin: 2px 0 6px; letter-spacing: -.01em; }}
.ht-hero-meta {{ margin: 0; opacity: .9; }}
.ht-gauge {{ display: flex; align-items: center; gap: 16px; position: relative; }}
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
.ht-gauge-text .ht-gauge-title {{ opacity: .8; font-size: .9rem; }}
.ht-gauge-text .ht-gauge-level {{ font-size: 1.15rem; font-weight: 700; text-transform: capitalize; }}

/* ---------- Stat cards ---------- */
.ht-stats {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }}
.ht-stat {{
  background: #fff; border: 1px solid {RULE}; border-radius: 12px; padding: 18px 20px;
  box-shadow: 0 1px 2px rgba(19,35,58,.05);
}}
.ht-stat-label {{ color: {MUTED}; font-size: .9rem; margin: 0; }}
.ht-stat-value {{ font-size: 2.1rem; font-weight: 700; margin: 4px 0 10px; line-height: 1; color: {INK}; }}
.ht-stat-value small {{ font-size: .95rem; font-weight: 400; color: {MUTED}; margin-left: 4px; }}
.ht-bar {{ height: 8px; border-radius: 99px; background: {PAPER}; overflow: hidden; }}
.ht-bar span {{ display: block; height: 100%; width: var(--ht-target); background: var(--ht-color); border-radius: 99px; }}
.ht-stat-note {{ color: {MUTED}; font-size: .85rem; margin: 8px 0 0; }}

/* ---------- Cards (Streamlit containers keyed "card_...") ---------- */
[class*="st-key-card_"] {{
  background: #fff; border: 1px solid {RULE}; border-radius: 12px; padding: 20px 22px;
  box-shadow: 0 1px 2px rgba(19,35,58,.05);
}}
.ht-card-title {{ font-size: 1.2rem; font-weight: 700; margin: 0; color: {INK}; }}
.ht-card-subtitle {{ color: {MUTED}; margin: 2px 0 0; }}

/* ---------- Severity scale buttons ---------- */
.st-key-severity [role='radiogroup'] {{ flex-wrap: nowrap; gap: 0; }}
.st-key-severity [role='radiogroup'] > button {{
  flex: 1 1 0; min-width: 0; height: 46px; border: 0; border-radius: 0; font-weight: 700; font-size: 1rem;
  transition: transform .15s ease, box-shadow .15s ease;
}}
.st-key-severity [role='radiogroup'] > button:first-child {{ border-radius: 8px 0 0 8px; }}
.st-key-severity [role='radiogroup'] > button:last-child {{ border-radius: 0 8px 8px 0; }}
.st-key-severity [role='radiogroup'] > button:hover {{ transform: translateY(-2px); z-index: 1; }}
.st-key-severity [role='radiogroup'] > button[aria-checked='true'] {{
  transform: translateY(-3px) scale(1.08); z-index: 2; font-weight: 800;
  box-shadow: 0 0 0 3px #fff, 0 0 0 5px {INK}, 0 6px 14px rgba(19,35,58,.25);
}}
.st-key-severity [role='radiogroup'] > button {{ padding: 0 !important; }}
.st-key-severity [role='radiogroup'] > button * {{
  color: inherit !important; font-weight: inherit; font-size: 1rem; overflow: visible !important;
  text-overflow: clip !important; min-width: 0; margin: 0;
}}
{_severity_button_rules()}
.ht-scale-ends {{ display: flex; justify-content: space-between; color: {MUTED}; font-size: .85rem; margin-top: -4px; }}

/* ---------- History ---------- */
.ht-history {{ max-height: 460px; overflow-y: auto; display: flex; flex-direction: column-reverse; }}
.ht-table {{ width: 100%; border-collapse: collapse; }}
.ht-table th {{
  position: sticky; top: 0; background: #fff; text-align: left; font-weight: 400; color: {MUTED};
  font-size: .9rem; padding: 8px 12px 8px 0; border-bottom: 2px solid {INK}; z-index: 1;
}}
.ht-table td {{ padding: 12px 12px 12px 0; vertical-align: top; border-top: 1px solid rgba(214,222,221,.5); }}
.ht-table tr.ht-day-start td {{ border-top: 1px solid {RULE}; }}
.ht-table .ht-date {{ white-space: nowrap; width: 11rem; }}
.ht-table .ht-date b {{ display: block; }}
.ht-table .ht-time {{ color: {MUTED}; font-size: .9rem; }}
.ht-table .ht-desc {{ white-space: pre-wrap; overflow-wrap: anywhere; }}
.ht-table .ht-sev {{ text-align: right; width: 5rem; }}
.ht-chip {{
  display: inline-flex; align-items: center; justify-content: center; min-width: 2.2rem; height: 1.8rem;
  border-radius: 6px; font-weight: 700; padding: 0 8px;
}}
.ht-sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }}
.ht-empty {{ border: 1px dashed {RULE}; border-radius: 10px; padding: 32px; text-align: center; color: {MUTED}; }}

/* ---------- Motion: only for people who have not asked to reduce it ---------- */
@media (prefers-reduced-motion: no-preference) {{
  .ht-hero, .ht-stat, [class*="st-key-card_"] {{ animation: ht-rise .5s ease-out both; }}
  .ht-stat:nth-child(2) {{ animation-delay: .06s; }}
  .ht-stat:nth-child(3) {{ animation-delay: .12s; }}
  .ht-hero::before {{ animation: ht-sweep 1.8s ease-out both; }}
  .ht-ring {{ animation: ht-ring 1s cubic-bezier(.2,.8,.2,1) both; }}
  .ht-stat-value {{ animation: ht-rise .6s ease-out both; }}
  .ht-bar span {{ animation: ht-bar 1s cubic-bezier(.2,.8,.2,1) both; }}
  .ht-table tr.ht-new td {{ animation: ht-new 2.6s ease-out both; }}
}}
@keyframes ht-rise {{ from {{ opacity: 0; transform: translateY(8px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes ht-sweep {{ from {{ clip-path: inset(0 100% 0 0); }} to {{ clip-path: inset(0 0 0 0); }} }}
@keyframes ht-ring {{ from {{ transform: rotate(-120deg) scale(.6); opacity: 0; }} to {{ transform: none; opacity: 1; }} }}
@keyframes ht-bar {{ from {{ width: 0; }} }}
@keyframes ht-new {{ from {{ background: #cfe6e3; }} to {{ background: transparent; }} }}

@media (max-width: 720px) {{
  .ht-hero {{ flex-direction: column; align-items: flex-start; padding: 22px; }}
  .ht-hero-id {{ font-size: 2rem; }}
  .ht-stats {{ grid-template-columns: 1fr; }}
  .ht-table .ht-date {{ width: auto; white-space: normal; }}
}}
</style>
"""
