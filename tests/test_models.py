from astakavarga.models import build_chart


def test_build_chart_houses_have_correct_rashi_from_lagna():
    chart = build_chart(lagna_rashi=3, planet_houses={"Su": 1, "Mo": 5})
    # house 1 rashi == lagna_rashi
    assert chart.houses[0].rashi == 3
    # house 5 rashi wraps correctly: (3-1 + 5-1) % 12 + 1 = 7
    assert chart.houses[4].rashi == 7
    # house 12 wraps back to just before lagna: (3-1+12-1)%12+1 = 2
    assert chart.houses[11].rashi == 2


def test_build_chart_places_planets_in_correct_houses():
    chart = build_chart(lagna_rashi=1, planet_houses={"Su": 1, "Mo": 1, "Ma": 4})
    assert sorted(chart.houses[0].planets) == ["Mo", "Su"]
    assert chart.houses[3].planets == ["Ma"]
    assert chart.houses[1].planets == []


def test_build_chart_lagna_treated_as_at_house_1():
    chart = build_chart(lagna_rashi=1, planet_houses={"As": 1})
    assert chart.houses[0].planets == ["As"]


def test_planet_rashi_looks_up_by_scanning_houses():
    chart = build_chart(lagna_rashi=5, planet_houses={"Ju": 9})
    # house 9 rashi from lagna 5: (5-1+9-1)%12+1 = 1
    assert chart.planet_rashi("Ju") == 1


def test_planet_rashi_raises_for_planet_not_in_chart():
    chart = build_chart(lagna_rashi=1, planet_houses={"Su": 1})
    try:
        chart.planet_rashi("Mo")
        assert False, "expected ValueError"
    except ValueError:
        pass
