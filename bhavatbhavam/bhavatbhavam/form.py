"""
Chart-input form: mark the Lagna rashi (radio, one choice across all 12
cells) and place each of the 7 planets (plus optional Ra/Ke) into the
rashi it occupies. Reuses chart_diagram's fixed rashi grid positions so
the input layout and the rendered result always agree on cell placement.
"""

from bhavatbhavam.chart_diagram import HOUSE_POSITION_CSS
from bhavatbhavam.models import NODES, PLANETS, RASHI_NAMES
from bhavatbhavam.theme import THEME_BASE, VIEWPORT_META

CSS = f"""
{THEME_BASE}
.chart-grid {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, minmax(130px, auto));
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
{HOUSE_POSITION_CSS}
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
.lagna-row {{ margin-bottom: 0.35rem; }}
.points {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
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
.lagna-chip label {{
  color: var(--brass);
  border-color: var(--brass);
}}
.lagna-chip input:checked + label {{
  background: var(--brass);
  border-color: var(--brass);
  color: var(--ink);
}}
@media (max-width: 640px) {{
  .chart-grid {{
    grid-template-columns: 1fr;
    grid-template-rows: none;
  }}
  .chart-grid .cell {{ grid-column: auto; grid-row: auto; }}
  .center-panel {{ order: -1; }}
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


def _rashi_cell_html(rashi: int) -> str:
    rashi_name = RASHI_NAMES[rashi - 1]
    lagna_radio = (
        f'<span class="chip lagna-chip"><input type="radio" id="lagna_{rashi}" '
        f'name="lagna_rashi" value="{rashi}">'
        f'<label for="lagna_{rashi}">Lagna</label></span>'
    )
    point_chips = "".join(
        f'<span class="chip"><input type="checkbox" id="rashi_{rashi}__{point}" '
        f'name="rashi_{rashi}__{point}" data-planet="{point}">'
        f'<label for="rashi_{rashi}__{point}">{point}</label></span>'
        for point in PLANETS + NODES
    )
    return (
        f'<fieldset class="cell r-{rashi}">'
        f"<legend>{rashi_name}</legend>"
        f'<div class="lagna-row">{lagna_radio}</div>'
        f'<div class="points">{point_chips}</div>'
        f"</fieldset>"
    )


def generate_form_html() -> str:
    rashi_cells = "".join(_rashi_cell_html(rashi) for rashi in range(1, 13))

    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        "<title>Bhavat Bhavam Chart Input</title>\n"
        f"<style>{CSS}</style>\n</head>\n"
        "<body>\n<div class=\"page\">\n"
        "<div class=\"eyebrow\">Bhavat Bhavam &middot; chart worksheet</div>\n"
        "<h1>Cast the Chart</h1>\n"
        "<p class=\"hint\">Mark which rashi is your Lagna (Ascendant), then "
        "place each of the 7 planets into the rashi it occupies. Rahu and "
        "Ketu are optional and shown for reference only &mdash; they have "
        "no sign lordship and are not required to submit.</p>\n"
        '<form method="post" action="/compute" class="chart-grid">\n'
        f"{rashi_cells}\n"
        '<div class="cell center-panel">\n'
        '<div class="center-mark">&#10022;</div>\n'
        '<button type="submit" class="btn">Decipher Bhavat Bhavam</button>\n'
        "</div>\n"
        "</form>\n"
        "</div>\n"
        f"<script>{JS}</script>\n"
        "</body>\n</html>\n"
    )
