from astakavarga.models import PLANETS
from astakavarga.theme import THEME_BASE, VIEWPORT_META

RASHI_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
RASHI_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sgr", "Cap", "Aqu", "Pis"]

CSS = f"""
{THEME_BASE}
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
h3 {{
  font-family: var(--font-mono);
  font-size: 0.72rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--brass);
  margin: 0 0 0.5rem;
}}
.table-scroll {{
  overflow-x: auto;
  margin: 0 0 1.5rem;
}}
table {{
  border-collapse: collapse;
  margin: 0;
  background: var(--panel);
  font-family: var(--font-mono);
  font-size: 0.85rem;
}}
th, td {{
  border: 1px solid var(--brass-dim);
  padding: 0.4rem 0.65rem;
  text-align: center;
  color: var(--parchment);
}}
th {{
  background: var(--panel-2);
  color: var(--brass);
  font-weight: 600;
  font-size: 0.72rem;
  letter-spacing: 0.04em;
}}
td.row-label {{
  background: var(--panel-2);
  color: var(--brass);
  font-weight: 600;
}}
td.bindu {{
  background: var(--vermillion);
  color: var(--ink);
  font-weight: 700;
}}
td.rekha {{ color: var(--muted); }}
td.total {{
  font-weight: 700;
  color: var(--ink);
  background: var(--brass);
}}
.section-total {{
  font-family: var(--font-mono);
  font-size: 0.85rem;
  color: var(--brass);
  font-weight: 600;
  margin: -0.75rem 0 0;
}}
"""


def _prastharaka_table_html(matrix: dict[str, list[int]]) -> str:
    header = "<tr><th></th>" + "".join(f"<th>{a}</th>" for a in RASHI_ABBR) + "</tr>"
    rows = []
    for contributor in PLANETS:
        row = matrix[contributor]
        cells = "".join(f'<td class="{"bindu" if v else "rekha"}">{v}</td>' for v in row)
        rows.append(f'<tr><td class="row-label">{contributor}</td>{cells}</tr>')
    return f'<div class="table-scroll"><table>{header}{"".join(rows)}</table></div>'


def _totals_table_html(totals: list[int]) -> str:
    header = "<tr>" + "".join(f"<th>{n}</th>" for n in RASHI_NAMES) + "</tr>"
    cells = "".join(f'<td class="total">{v}</td>' for v in totals)
    return f'<div class="table-scroll"><table><tbody>{header}<tr>{cells}</tr></tbody></table></div>'


def generate_html(result: dict, title: str = "Ashtakavarga Report") -> str:
    """
    result: output of astakavarga.engine.compute_all_bhinnashtakavarga(chart)
    -> {planet: {"matrix": {...}, "totals": [...]}} for all 8 PLANETS.
    """
    sections = []
    for planet in PLANETS:
        matrix = result[planet]["matrix"]
        totals = result[planet]["totals"]
        sections.append(
            f"<h2>{planet} Ashtakavarga</h2>"
            f"<h3>Prastharaka</h3>"
            f"{_prastharaka_table_html(matrix)}"
            f"<h3>Bhinnashtakavarga totals</h3>"
            f"{_totals_table_html(totals)}"
            f'<div class="section-total">Total bindus: {sum(totals)}</div>'
        )
    body = "\n".join(sections)
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        f"<title>{title}</title>\n<style>{CSS}</style>\n</head>\n"
        f'<body>\n<div class="page">\n'
        '<div class="eyebrow">Bhinnashtakavarga</div>\n'
        f"<h1>{title}</h1>\n{body}\n"
        "</div>\n</body>\n</html>\n"
    )
