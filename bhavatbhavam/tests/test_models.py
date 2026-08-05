import pytest

from bhavatbhavam.models import Chart


def _complete_planets():
    """Helper to create a dict with all 7 planets."""
    return {"Su": 1, "Mo": 2, "Ma": 3, "Me": 4, "Ju": 5, "Ve": 6, "Sa": 7}


def test_house_of_rashi_house_one_is_lagna_sign():
    chart = Chart(lagna_rashi=5, planets=_complete_planets())
    assert chart.house_of_rashi(5) == 1


def test_house_of_rashi_wraps_around_past_pisces():
    chart = Chart(lagna_rashi=11, planets=_complete_planets())
    # rashi 11 -> house 1; rashi 12 -> house 2; rashi 1 -> house 3 (wrapped)
    assert chart.house_of_rashi(11) == 1
    assert chart.house_of_rashi(12) == 2
    assert chart.house_of_rashi(1) == 3


def test_rashi_of_house_is_inverse_of_house_of_rashi():
    chart = Chart(lagna_rashi=7, planets=_complete_planets())
    for rashi in range(1, 13):
        house = chart.house_of_rashi(rashi)
        assert chart.rashi_of_house(house) == rashi


def test_rashi_of_house_one_is_lagna_rashi():
    chart = Chart(lagna_rashi=3, planets=_complete_planets())
    assert chart.rashi_of_house(1) == 3


def test_chart_stores_planets_and_optional_nodes():
    chart = Chart(lagna_rashi=1, planets=_complete_planets(), nodes={"Ra": 7})
    assert chart.planets["Su"] == 1
    assert chart.nodes["Ra"] == 7


def test_chart_nodes_default_to_empty():
    chart = Chart(lagna_rashi=1, planets=_complete_planets())
    assert chart.nodes == {}


def test_chart_raises_on_missing_planets():
    """Chart should reject sparse planet dict missing any of the 7 required planets."""
    with pytest.raises(ValueError) as exc_info:
        Chart(lagna_rashi=1, planets={"Su": 1})
    assert "missing required planet(s)" in str(exc_info.value).lower()
    # Verify that all 6 missing planets are mentioned
    error_msg = str(exc_info.value)
    for planet in ["Mo", "Ma", "Me", "Ju", "Ve", "Sa"]:
        assert planet in error_msg
