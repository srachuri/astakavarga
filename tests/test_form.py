from astakavarga.models import PLANETS
from astakavarga.form import generate_form_html
from astakavarga.report import RASHI_NAMES


def test_form_has_all_twelve_house_blocks():
    html = generate_form_html()
    assert html.count("<fieldset") == 12
    for house in range(1, 13):
        assert f"House {house}<" in html


def test_form_has_checkbox_per_point_per_house():
    html = generate_form_html()
    for house in range(1, 13):
        for planet in PLANETS:
            assert f'name="house_{house}__{planet}"' in html


def test_form_has_no_lagna_dropdown():
    html = generate_form_html()
    assert 'name="lagna_rashi"' not in html
    assert "<select" not in html


def test_form_labels_each_house_with_its_fixed_kalapurusha_rashi():
    html = generate_form_html()
    for rashi_name in RASHI_NAMES:
        assert rashi_name in html


def test_form_submits_to_compute_endpoint():
    html = generate_form_html()
    assert 'action="/compute"' in html
    assert 'method="post"' in html
