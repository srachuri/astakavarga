from astakavarga.models import PLANETS

RASHI_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
RASHI_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sgr", "Cap", "Aqu", "Pis"]

CSS = """
body { font-family: -apple-system, Arial, sans-serif; margin: 2rem; color: #1a1a1a; background: #fafafa; }
h1 { margin-bottom: 0.25rem; }
h2 { margin-top: 2.5rem; border-bottom: 2px solid #333; padding-bottom: 0.25rem; }
h3 { margin-bottom: 0.25rem; color: #444; }
table { border-collapse: collapse; margin: 0.5rem 0 1.5rem; }
th, td { border: 1px solid #ccc; padding: 0.35rem 0.6rem; text-align: center; font-size: 0.9rem; }
th { background: #eee; }
td.row-label { background: #f0f0f0; font-weight: bold; }
td.bindu { background: #2e7d32; color: #fff; font-weight: bold; }
td.rekha { color: #999; }
td.total { font-weight: bold; background: #fff3cd; }
.section-total { font-weight: bold; margin-top: -0.75rem; }
"""


def _prastharaka_table_html(matrix: dict[str, list[int]]) -> str:
    header = "<tr><th></th>" + "".join(f"<th>{a}</th>" for a in RASHI_ABBR) + "</tr>"
    rows = []
    for contributor in PLANETS:
        row = matrix[contributor]
        cells = "".join(f'<td class="{"bindu" if v else "rekha"}">{v}</td>' for v in row)
        rows.append(f'<tr><td class="row-label">{contributor}</td>{cells}</tr>')
    return f"<table>{header}{''.join(rows)}</table>"


def _totals_table_html(totals: list[int]) -> str:
    header = "<tr>" + "".join(f"<th>{n}</th>" for n in RASHI_NAMES) + "</tr>"
    cells = "".join(f'<td class="total">{v}</td>' for v in totals)
    return f"<table><tbody>{header}<tr>{cells}</tr></tbody></table>"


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
        f"<title>{title}</title>\n<style>{CSS}</style>\n</head>\n"
        f"<body>\n<h1>{title}</h1>\n{body}\n</body>\n</html>\n"
    )
