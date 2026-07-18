from astakavarga.models import build_chart, PLANETS
from astakavarga.engine import compute_all_bhinnashtakavarga
from astakavarga.report import generate_html


def _sample_result():
    chart = build_chart(
        lagna_rashi=1,
        planet_houses={"Su": 10, "Mo": 2, "Ma": 5, "Me": 11, "Ju": 4, "Ve": 12, "Sa": 7, "As": 1},
    )
    return compute_all_bhinnashtakavarga(chart)


def test_generate_html_includes_every_planet_section():
    html = generate_html(_sample_result())
    for planet in PLANETS:
        assert f"<h2>{planet} Ashtakavarga</h2>" in html


def test_generate_html_bindu_cell_count_matches_totals():
    result = _sample_result()
    html = generate_html(result)
    assert html.count('class="bindu"') == sum(sum(result[p]["totals"]) for p in PLANETS)


def test_generate_html_is_well_formed_document():
    html = generate_html(_sample_result())
    assert html.startswith("<!doctype html>")
    assert html.count("<table>") == html.count("</table>")
    assert "<title>Ashtakavarga Report</title>" in html
