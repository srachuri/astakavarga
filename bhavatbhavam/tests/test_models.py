from bhavatbhavam.models import Chart


def test_house_of_rashi_house_one_is_lagna_sign():
    chart = Chart(lagna_rashi=5, planets={})
    assert chart.house_of_rashi(5) == 1


def test_house_of_rashi_wraps_around_past_pisces():
    chart = Chart(lagna_rashi=11, planets={})
    # rashi 11 -> house 1; rashi 12 -> house 2; rashi 1 -> house 3 (wrapped)
    assert chart.house_of_rashi(11) == 1
    assert chart.house_of_rashi(12) == 2
    assert chart.house_of_rashi(1) == 3


def test_rashi_of_house_is_inverse_of_house_of_rashi():
    chart = Chart(lagna_rashi=7, planets={})
    for rashi in range(1, 13):
        house = chart.house_of_rashi(rashi)
        assert chart.rashi_of_house(house) == rashi


def test_rashi_of_house_one_is_lagna_rashi():
    chart = Chart(lagna_rashi=3, planets={})
    assert chart.rashi_of_house(1) == 3


def test_chart_stores_planets_and_optional_nodes():
    chart = Chart(lagna_rashi=1, planets={"Su": 1, "Mo": 4}, nodes={"Ra": 7})
    assert chart.planets["Su"] == 1
    assert chart.nodes["Ra"] == 7


def test_chart_nodes_default_to_empty():
    chart = Chart(lagna_rashi=1, planets={"Su": 1})
    assert chart.nodes == {}
