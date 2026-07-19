"""
Read-only rendering of a D1Chart as a South Indian Rasi-chart diamond —
the same fixed diamond layout astakavarga.form uses for input, but showing
where the planets actually landed instead of taking clicks.
"""

from astakavarga.models import D1Chart, PLANETS, RASHI_NAMES

# South Indian Rasi-chart layout: houses are fixed to rashi (House N ==
# rashi N, per Kalapurusha). A real chart draws them in this exact diamond
# arrangement — Pisces at top-left, proceeding clockwise, with the four
# center cells merged. Row/col are 1-indexed CSS grid lines. This mapping
# is the single source of truth shared with astakavarga.form so the input
# grid and the rendered result always agree on where each house sits.
HOUSE_GRID_POS = {
    12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4),
    11: (2, 1), 4: (2, 4),
    10: (3, 1), 5: (3, 4),
    9: (4, 1), 8: (4, 2), 7: (4, 3), 6: (4, 4),
}

HOUSE_POSITION_CSS = "\n".join(
    f".h-{house} {{ grid-column: {col}; grid-row: {row}; }}"
    for house, (row, col) in HOUSE_GRID_POS.items()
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


def _house_cell_html(house_number: int, occupants: list[str]) -> str:
    rashi_name = RASHI_NAMES[house_number - 1]
    ordered = [p for p in PLANETS if p in occupants]
    badges = "".join(f'<span class="badge filled">{p}</span>' for p in ordered)
    if not badges:
        badges = '<span class="badge">&mdash;</span>'
    return (
        f'<div class="cell h-{house_number}">'
        f'<div class="cell-label">House {house_number}'
        f'<span class="rashi-note">{rashi_name}</span></div>'
        f'<div class="badges">{badges}</div>'
        f"</div>"
    )


def render_chart_diagram(chart: D1Chart) -> str:
    cells = "".join(_house_cell_html(house.number, house.planets) for house in chart.houses)
    center = '<div class="cell center-panel"><div class="center-mark">&#10022;</div></div>'
    return f'<div class="chart-diagram">{cells}{center}</div>'
