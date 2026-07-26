from bhavatbhavam.form import generate_form_html
from bhavatbhavam.models import NODES, PLANETS, RASHI_NAMES


def test_form_has_all_twelve_rashi_blocks():
    html = generate_form_html()
    assert html.count("<fieldset") == 12


def test_form_labels_each_cell_with_its_rashi_name():
    html = generate_form_html()
    for rashi_name in RASHI_NAMES:
        assert rashi_name in html


def test_form_has_one_lagna_radio_per_rashi_sharing_the_same_group_name():
    html = generate_form_html()
    assert html.count('name="lagna_rashi"') == 12
    assert html.count('type="radio"') == 12


def test_form_has_a_planet_and_node_checkbox_per_rashi():
    html = generate_form_html()
    for rashi in range(1, 13):
        for point in PLANETS + NODES:
            assert f'name="rashi_{rashi}__{point}"' in html


def test_form_submits_to_compute_endpoint():
    html = generate_form_html()
    assert 'action="/compute"' in html
    assert 'method="post"' in html
