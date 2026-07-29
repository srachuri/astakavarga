"""
Single-page Bhavat Bhavam report: the input chart's diagram, followed by a
client-side tab switcher over all 12 base houses. Each tab's panel is a
12-row table (one row per offset 1-12) built from
bhavatbhavam.engine.compute_full_matrix's output. House 1's tab/panel is
marked active server-side so the page is meaningful even before JS runs;
the JS only handles switching after that.
"""

from bhavatbhavam.chart_diagram import CSS as CHART_DIAGRAM_CSS
from bhavatbhavam.chart_diagram import render_chart_diagram
from bhavatbhavam.engine import BhavatBhavamResult, ordinal
from bhavatbhavam.models import Chart, RASHI_ABBR
from bhavatbhavam.theme import THEME_BASE, VIEWPORT_META

CSS = f"""
{THEME_BASE}
{CHART_DIAGRAM_CSS}
h2 {{
  font-family: var(--font-display);
  font-weight: 400;
  font-size: 1.5rem;
  color: var(--parchment);
  margin: 3rem 0 0.9rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--brass-dim);
}}
h2:first-of-type {{ margin-top: 0.5rem; }}
p.table-caption {{
  font-size: 0.85rem;
  color: var(--muted);
  margin: -0.3rem 0 1.1rem;
  max-width: 62ch;
}}
.tabs {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
  margin: 0 0 1.25rem;
}}
.tab-btn {{
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--muted);
  background: var(--panel);
  border: 1px solid var(--brass-dim);
  border-radius: 3px;
  padding: 0.4rem 0.75rem;
  cursor: pointer;
}}
.tab-btn:hover {{ border-color: var(--brass); color: var(--parchment); }}
.tab-btn.active {{
  background: var(--vermillion);
  border-color: var(--vermillion);
  color: var(--ink);
  font-weight: 600;
}}
.tab-panel {{ display: none; }}
.tab-panel.active {{ display: block; }}
.table-scroll {{
  overflow-x: auto;
  margin: 0 0 1.5rem;
}}
table {{
  border-collapse: collapse;
  margin: 0;
  width: 100%;
  background: var(--panel);
  font-family: var(--font-mono);
  font-size: 0.8rem;
}}
th, td {{
  border: 1px solid var(--brass-dim);
  padding: 0.4rem 0.6rem;
  text-align: center;
  color: var(--parchment);
}}
th {{
  background: var(--panel-2);
  color: var(--brass);
  font-weight: 600;
  font-size: 0.7rem;
  letter-spacing: 0.04em;
}}
td.interp {{
  text-align: left;
  max-width: 34ch;
}}
tr.marquee td {{
  box-shadow: inset 0 0 0 2px var(--brass);
}}
.marquee-note {{
  display: block;
  color: var(--muted);
  font-size: 0.76rem;
  margin-top: 0.25rem;
}}
"""

JS = """
function showTab(n) {
  document.querySelectorAll('.tab-btn').forEach(function (btn) {
    btn.classList.toggle('active', btn.dataset.house === String(n));
  });
  document.querySelectorAll('.tab-panel').forEach(function (panel) {
    panel.classList.toggle('active', panel.dataset.house === String(n));
  });
}
"""


def _row_html(result: BhavatBhavamResult) -> str:
    tr_open = '<tr class="marquee">' if result.is_marquee else "<tr>"
    planets = ", ".join(result.planets_present) if result.planets_present else "&mdash;"
    note = f'<span class="marquee-note">{result.marquee_note}</span>' if result.marquee_note else ""
    return (
        f"{tr_open}"
        f"<td>{ordinal(result.offset)}</td>"
        f"<td>{result.derived_house}</td>"
        f"<td>{RASHI_ABBR[result.derived_rashi - 1]}</td>"
        f"<td>{planets}</td>"
        f"<td>{result.lord}</td>"
        f"<td>{result.lord_house}</td>"
        f'<td class="interp">{result.interpretation}{note}</td>'
        f"</tr>"
    )


def _panel_html(base_house: int, results: list[BhavatBhavamResult]) -> str:
    classes = "tab-panel active" if base_house == 1 else "tab-panel"
    header = (
        "<tr><th>Offset</th><th>Derived House</th><th>Sign</th>"
        "<th>Planets</th><th>Lord</th><th>Lord's House</th><th>Interpretation</th></tr>"
    )
    rows = "".join(_row_html(r) for r in results)
    return (
        f'<div class="{classes}" data-house="{base_house}">'
        f'<div class="table-scroll"><table>{header}{rows}</table></div>'
        f"</div>"
    )


def _tab_button_html(base_house: int) -> str:
    classes = "tab-btn active" if base_house == 1 else "tab-btn"
    return (
        f'<button type="button" class="{classes}" data-house="{base_house}" '
        f'onclick="showTab({base_house})">House {base_house}</button>'
    )


def render_report(
    chart: Chart,
    matrix: dict[int, list[BhavatBhavamResult]],
    title: str = "Bhavat Bhavam Report",
) -> str:
    tabs = "".join(_tab_button_html(h) for h in range(1, 13))
    panels = "".join(_panel_html(h, matrix[h]) for h in range(1, 13))
    chart_section = f"<h2>Your Chart</h2>{render_chart_diagram(chart)}"
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        f"<title>{title}</title>\n<style>{CSS}</style>\n</head>\n"
        f'<body>\n<div class="page">\n'
        '<div class="eyebrow">Bhavat Bhavam</div>\n'
        f"<h1>{title}</h1>\n{chart_section}\n"
        "<h2>House-from-House Matrix</h2>\n"
        '<p class="table-caption">Select a base house to see all 12 positions '
        "counted from it as a temporary Lagna. Highlighted rows mark the "
        "classically significant offsets (2nd/6th/11th/12th) or a "
        "specifically named combination.</p>\n"
        f'<div class="tabs">{tabs}</div>\n'
        f"{panels}\n"
        f"</div>\n<script>{JS}</script>\n</body>\n</html>\n"
    )
