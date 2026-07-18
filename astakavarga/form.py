from astakavarga.models import PLANETS
from astakavarga.report import RASHI_NAMES
from astakavarga.theme import THEME_BASE, VIEWPORT_META

# South Indian Rasi-chart layout: houses are fixed to rashi (House N ==
# rashi N, per Kalapurusha), and a real chart draws them in this exact
# diamond arrangement — Pisces at top-left, proceeding clockwise, with the
# four center cells merged. Row/col are 1-indexed CSS grid lines.
HOUSE_GRID_POS = {
    12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4),
    11: (2, 1), 4: (2, 4),
    10: (3, 1), 5: (3, 4),
    9: (4, 1), 8: (4, 2), 7: (4, 3), 6: (4, 4),
}

_HOUSE_POSITION_RULES = "\n".join(
    f".h-{house} {{ grid-column: {col}; grid-row: {row}; }}"
    for house, (row, col) in HOUSE_GRID_POS.items()
)

CSS = f"""
{THEME_BASE}
.chart-grid {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, minmax(112px, auto));
  gap: 3px;
  background: var(--brass-dim);
  border: 1px solid var(--brass-dim);
  border-radius: 4px;
  padding: 3px;
}}
.cell {{
  background: var(--panel);
  border: none;
  margin: 0;
  padding: 0.5rem 0.55rem 0.6rem;
  min-width: 0;
}}
{_HOUSE_POSITION_RULES}
.center-panel {{
  grid-column: 2 / 4;
  grid-row: 2 / 4;
  background: var(--panel-2);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 0.6rem;
  padding: 1rem;
}}
.center-mark {{
  font-family: var(--font-display);
  color: var(--brass);
  font-size: 1.5rem;
  letter-spacing: 0.3em;
}}
legend {{
  font-family: var(--font-mono);
  font-size: 0.68rem;
  letter-spacing: 0.08em;
  color: var(--brass);
  padding: 0;
  margin-bottom: 0.4rem;
}}
legend .rashi-note {{ color: var(--muted); }}
legend .house-num {{ color: var(--parchment); font-weight: 600; }}
.points {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.2rem;
}}
.chip {{ position: relative; }}
.chip input {{
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  margin: 0;
}}
.chip label {{
  display: block;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  text-align: center;
  color: var(--muted);
  border: 1px solid var(--brass-dim);
  border-radius: 2px;
  padding: 0.2rem 0;
  cursor: pointer;
  user-select: none;
  transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}}
.chip label:hover {{ border-color: var(--brass); color: var(--parchment); }}
.chip input:checked + label {{
  background: var(--vermillion);
  border-color: var(--vermillion);
  color: var(--ink);
  font-weight: 600;
}}
.chip input:focus-visible + label {{
  outline: 2px solid var(--vermillion);
  outline-offset: 2px;
}}
@media (max-width: 640px) {{
  .chart-grid {{
    grid-template-columns: 1fr;
    grid-template-rows: none;
  }}
  .chart-grid .cell {{ grid-column: auto; grid-row: auto; }}
  .center-panel {{ order: -1; }}
  .points {{ grid-template-columns: repeat(8, 1fr); }}
}}
"""

JS = """
function enforceSinglePlacement(changedBox) {
  if (!changedBox.checked) return;
  var planet = changedBox.dataset.planet;
  document.querySelectorAll('input[data-planet="' + planet + '"]').forEach(function (box) {
    if (box !== changedBox) box.checked = false;
  });
}
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('input[type=checkbox][data-planet]').forEach(function (box) {
    box.addEventListener('change', function () { enforceSinglePlacement(box); });
  });
});
"""


def _house_cell_html(house: int) -> str:
    rashi_name = RASHI_NAMES[house - 1]
    chips = "".join(
        f'<span class="chip"><input type="checkbox" id="house_{house}__{planet}" '
        f'name="house_{house}__{planet}" data-planet="{planet}">'
        f'<label for="house_{house}__{planet}">{planet}</label></span>'
        for planet in PLANETS
    )
    return (
        f'<fieldset class="cell h-{house}">'
        f'<legend><span class="house-num">House {house}</span><br>'
        f'<span class="rashi-note">{rashi_name}</span></legend>'
        f'<div class="points">{chips}</div>'
        f"</fieldset>"
    )


def generate_form_html() -> str:
    house_cells = "".join(_house_cell_html(house) for house in range(1, 13))

    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        "<title>Astakavarga Chart Input</title>\n"
        f"<style>{CSS}</style>\n</head>\n"
        "<body>\n<div class=\"page\">\n"
        "<div class=\"eyebrow\">Bhinnashtakavarga &middot; Kalapurusha worksheet</div>\n"
        "<h1>Cast the Chart</h1>\n"
        "<p class=\"hint\">Houses are fixed per Kalapurusha: House 1 is always "
        "Aries, House 2 is always Taurus, and so on through House 12 = "
        "Pisces &mdash; laid out below exactly as a Rasi chart is drawn. "
        "Check each of the 7 planets and the Ascendant (As) in the house it "
        "occupies. A point can only be checked in one house at a time.</p>\n"
        '<form method="post" action="/compute" class="chart-grid">\n'
        f"{house_cells}\n"
        '<div class="cell center-panel">\n'
        '<div class="center-mark">&#10022;</div>\n'
        '<button type="submit" class="btn">Compute Ashtakavarga</button>\n'
        "</div>\n"
        "</form>\n"
        "</div>\n"
        f"<script>{JS}</script>\n"
        "</body>\n</html>\n"
    )
