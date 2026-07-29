from bhavatbhavam.engine import compute_full_matrix
from bhavatbhavam.models import Chart
from bhavatbhavam.report import render_report


def _sample_chart_and_matrix():
    chart = Chart(
        lagna_rashi=1,
        planets={"Su": 5, "Mo": 4, "Ma": 1, "Me": 3, "Ju": 9, "Ve": 2, "Sa": 10},
        nodes={"Ra": 11, "Ke": 5},
    )
    return chart, compute_full_matrix(chart)


def test_render_report_has_all_twelve_tab_buttons_and_panels():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    for house in range(1, 13):
        assert f'data-house="{house}"' in html


def test_render_report_first_tab_and_panel_are_active_by_default():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    assert 'class="tab-btn active" data-house="1"' in html
    assert 'class="tab-panel active" data-house="1"' in html


def test_render_report_highlights_at_least_one_marquee_row():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    assert 'class="marquee"' in html


def test_render_report_includes_chart_diagram():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    assert "Your Chart" in html
    assert 'class="chart-diagram"' in html


def test_render_report_each_panel_has_a_header_row_plus_twelve_data_rows():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    # 12 panels: 1 header row + 12 data rows each = 13 * 12 = 156 <tr> tags.
    assert html.count("<tr") == 156


def test_render_report_is_well_formed_document():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    assert html.startswith("<!doctype html>")
    assert html.count("<table") == html.count("</table>")
    assert "<title>Bhavat Bhavam Report</title>" in html
