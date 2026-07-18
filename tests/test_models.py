from astakavarga.models import build_chart


def test_build_chart_houses_have_fixed_kalapurusha_rashi():
    chart = build_chart(planet_houses={"Su": 1, "Mo": 5})
    # House N always has rashi N, regardless of any actual ascendant.
    assert chart.houses[0].rashi == 1
    assert chart.houses[4].rashi == 5
    assert chart.houses[11].rashi == 12


def test_build_chart_places_planets_in_correct_houses():
    chart = build_chart(planet_houses={"Su": 1, "Mo": 1, "Ma": 4})
    assert sorted(chart.houses[0].planets) == ["Mo", "Su"]
    assert chart.houses[3].planets == ["Ma"]
    assert chart.houses[1].planets == []


def test_build_chart_places_ascendant_in_any_house_like_a_planet():
    chart = build_chart(planet_houses={"As": 7})
    assert chart.houses[6].planets == ["As"]
    assert chart.houses[6].rashi == 7


def test_planet_rashi_looks_up_by_scanning_houses():
    chart = build_chart(planet_houses={"Ju": 9})
    assert chart.planet_rashi("Ju") == 9


def test_planet_rashi_raises_for_planet_not_in_chart():
    chart = build_chart(planet_houses={"Su": 1})
    try:
        chart.planet_rashi("Mo")
        assert False, "expected ValueError"
    except ValueError:
        pass
