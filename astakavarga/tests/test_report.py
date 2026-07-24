from astakavarga.constants import BAV_TABLES
from astakavarga.models import build_chart, PLANETS
from astakavarga.engine import compute_all_bhinnashtakavarga
from astakavarga.report import generate_html


def _sample_chart_and_result():
    chart = build_chart(
        planet_houses={"Su": 10, "Mo": 2, "Ma": 5, "Me": 11, "Ju": 4, "Ve": 12, "Sa": 7, "As": 1},
    )
    return chart, compute_all_bhinnashtakavarga(chart)


def test_generate_html_includes_every_planet_section():
    chart, result = _sample_chart_and_result()
    html = generate_html(result, chart)
    for planet in PLANETS:
        assert f"<h2>{planet} Ashtakavarga</h2>" in html


def test_generate_html_bindu_cell_count_matches_prastharaka_totals():
    chart, result = _sample_chart_and_result()
    html = generate_html(result, chart)
    # The constants table no longer uses bindu/rekha cells (it's a plain
    # list of offsets), so only the prastharaka grids contribute here.
    assert html.count('class="bindu"') == sum(sum(result[p]["totals"]) for p in PLANETS)


def test_generate_html_includes_benefic_points_constants_table():
    chart, result = _sample_chart_and_result()
    html = generate_html(result, chart)
    assert html.count("<h3>Benefic points</h3>") == len(PLANETS)
    # Values are published exactly as written in constants.py, not
    # expanded into a 1/0 grid.
    su_offsets = ", ".join(str(n) for n in BAV_TABLES["Su"]["Su"])
    assert f'<td class="offsets">{su_offsets}</td>' in html


def test_generate_html_includes_chart_diagram_with_placed_points():
    chart, result = _sample_chart_and_result()
    html = generate_html(result, chart)
    assert "Your Chart" in html
    assert 'class="chart-diagram"' in html
    # House 10 has Su per the sample chart's placement.
    assert html.count('class="badge filled">Su</span>') == 1


def test_generate_html_is_well_formed_document():
    chart, result = _sample_chart_and_result()
    html = generate_html(result, chart)
    assert html.startswith("<!doctype html>")
    assert html.count("<table>") == html.count("</table>")
    assert "<title>Ashtakavarga Report</title>" in html
