from bhavatbhavam.chart_diagram import render_chart_diagram
from bhavatbhavam.models import Chart


def _sample_chart():
    return Chart(
        lagna_rashi=5,
        planets={"Su": 5, "Mo": 4, "Ma": 1, "Me": 3, "Ju": 9, "Ve": 2, "Sa": 10},
        nodes={"Ra": 11},
    )


def test_render_chart_diagram_has_twelve_rashi_cells_plus_center_panel():
    html = render_chart_diagram(_sample_chart())
    assert html.count('class="cell r-') == 12
    assert 'class="cell center-panel"' in html


def test_render_chart_diagram_labels_the_lagna_rashi_as_house_one():
    html = render_chart_diagram(_sample_chart())
    # lagna_rashi=5 (Leo) must be House 1, marked with the Lagna badge.
    assert 'House 1<span class="lagna-mark">Lagna</span><span class="rashi-note">Leo</span>' in html


def test_render_chart_diagram_numbers_other_houses_relative_to_lagna():
    html = render_chart_diagram(_sample_chart())
    # rashi 6 (Virgo) is House 2 when lagna_rashi=5.
    assert 'House 2<span class="rashi-note">Virgo</span>' in html
    # rashi 4 (Cancer) is House 12 when lagna_rashi=5 (wraps backward).
    assert 'House 12<span class="rashi-note">Cancer</span>' in html


def test_render_chart_diagram_shows_placed_planets_and_nodes_as_filled_badges():
    html = render_chart_diagram(_sample_chart())
    assert html.count('class="badge filled">Su</span>') == 1
    assert html.count('class="badge filled">Ra</span>') == 1


def test_render_chart_diagram_empty_house_shows_dash_badge():
    html = render_chart_diagram(_sample_chart())
    assert '<span class="badge">&mdash;</span>' in html
