"""
Read-only rendering of a bhavatbhavam Chart as a South Indian Rasi-chart
diamond. Cells are fixed by rashi (Aries always top-left of the top row,
proceeding clockwise, matching the classical South Indian layout) — unlike
Kalapurusha charts, the real Lagna determines which cell is labelled
"House 1", not which cell holds Aries. Grid positions are an independent
copy of astakavarga/chart_diagram.py's HOUSE_GRID_POS, not a cross-project
import.
"""

from bhavatbhavam.models import Chart, NODES, PLANETS, RASHI_NAMES

RASHI_GRID_POS = {
    12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4),
    11: (2, 1), 4: (2, 4),
    10: (3, 1), 5: (3, 4),
    9: (4, 1), 8: (4, 2), 7: (4, 3), 6: (4, 4),
}

HOUSE_POSITION_CSS = "\n".join(
    f".r-{rashi} {{ grid-column: {col}; grid-row: {row}; }}"
    for rashi, (row, col) in RASHI_GRID_POS.items()
)

CSS = f"""
.chart-diagram {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, minmax(92px, auto));
  gap: 3px;
  background: var(--brass-dim);
  border: 1px solid var(--brass-dim);
  border-radius: 4px;
  padding: 3px;
  margin: 0 0 1.5rem;
}}
.chart-diagram .cell {{
  background: var(--panel);
  padding: 0.5rem 0.55rem 0.6rem;
  min-width: 0;
}}
{HOUSE_POSITION_CSS}
.chart-diagram .center-panel {{
  grid-column: 2 / 4;
  grid-row: 2 / 4;
  background: var(--panel-2);
  display: flex;
  align-items: center;
  justify-content: center;
}}
.chart-diagram .center-mark {{
  font-family: var(--font-display);
  color: var(--brass);
  font-size: 1.5rem;
  letter-spacing: 0.3em;
}}
.cell-label {{
  font-family: var(--font-mono);
  font-size: 0.68rem;
  letter-spacing: 0.06em;
  color: var(--brass);
  margin: 0 0 0.35rem;
}}
.cell-label .rashi-note {{
  display: block;
  color: var(--muted);
  font-weight: 400;
}}
.cell-label .lagna-mark {{
  display: inline-block;
  margin-left: 0.35rem;
  font-size: 0.62rem;
  color: var(--vermillion);
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}}
.badges {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.2rem;
}}
.badge {{
  font-family: var(--font-mono);
  font-size: 0.7rem;
  padding: 0.12rem 0.38rem;
  border-radius: 2px;
  border: 1px solid var(--brass-dim);
  color: var(--muted);
}}
.badge.filled {{
  background: var(--vermillion);
  border-color: var(--vermillion);
  color: var(--ink);
  font-weight: 600;
}}
@media (max-width: 640px) {{
  .chart-diagram {{
    grid-template-columns: 1fr;
    grid-template-rows: none;
  }}
  .chart-diagram .cell {{ grid-column: auto; grid-row: auto; }}
  .chart-diagram .center-panel {{ order: -1; }}
}}
"""


def _rashi_cell_html(chart: Chart, rashi: int) -> str:
    house_number = chart.house_of_rashi(rashi)
    rashi_name = RASHI_NAMES[rashi - 1]
    occupants = [p for p in PLANETS if chart.planets.get(p) == rashi]
    occupants += [n for n in NODES if chart.nodes.get(n) == rashi]
    badges = "".join(f'<span class="badge filled">{p}</span>' for p in occupants)
    if not badges:
        badges = '<span class="badge">&mdash;</span>'
    lagna_mark = '<span class="lagna-mark">Lagna</span>' if house_number == 1 else ""
    return (
        f'<div class="cell r-{rashi}">'
        f'<div class="cell-label">House {house_number}{lagna_mark}'
        f'<span class="rashi-note">{rashi_name}</span></div>'
        f'<div class="badges">{badges}</div>'
        f"</div>"
    )


def render_chart_diagram(chart: Chart) -> str:
    cells = "".join(_rashi_cell_html(chart, rashi) for rashi in range(1, 13))
    center = '<div class="cell center-panel"><div class="center-mark">&#10022;</div></div>'
    return f'<div class="chart-diagram">{cells}{center}</div>'
