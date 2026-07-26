from bhavatbhavam.constants import MARQUEE_NAMED, SIGN_LORDS
from bhavatbhavam.engine import compute_bhavat_bhavam, compute_full_matrix, ordinal
from bhavatbhavam.models import Chart


def test_ordinal_suffixes():
    assert ordinal(1) == "1st"
    assert ordinal(2) == "2nd"
    assert ordinal(3) == "3rd"
    assert ordinal(4) == "4th"
    assert ordinal(11) == "11th"
    assert ordinal(12) == "12th"
    assert ordinal(13) == "13th"


def _aries_lagna_chart():
    # Aries lagna: house number always equals rashi number, so expected
    # derived houses can be checked by hand without extra arithmetic.
    return Chart(
        lagna_rashi=1,
        planets={"Su": 5, "Mo": 4, "Ma": 1, "Me": 3, "Ju": 9, "Ve": 2, "Sa": 10},
    )


def test_first_house_from_any_base_is_the_base_itself():
    chart = _aries_lagna_chart()
    for base_house in range(1, 13):
        results = compute_bhavat_bhavam(chart, base_house)
        first = results[0]
        assert first.offset == 1
        assert first.derived_house == base_house


def test_eleventh_from_fifth_lands_on_house_three_with_gains_interpretation():
    chart = _aries_lagna_chart()
    results = compute_bhavat_bhavam(chart, base_house=5)
    eleventh = results[10]  # offset 11 is index 10
    assert eleventh.offset == 11
    assert eleventh.derived_house == 3
    assert eleventh.derived_rashi == 3  # Aries lagna: house == rashi
    assert eleventh.lord == "Me"        # SIGN_LORDS[3]
    assert eleventh.lord_house == 3     # Me placed at rashi 3 -> house 3
    assert eleventh.planets_present == ["Me"]
    assert eleventh.interpretation == (
        "The 11th house from the 5th (children & creativity) is house 3: "
        "the gains from children & creativity."
    )
    assert eleventh.is_marquee is True    # offset 11 is a marquee offset
    assert eleventh.marquee_note is None  # not a specifically-named combo


def test_seventh_from_seventh_collapses_to_first_house_and_is_named_marquee():
    chart = _aries_lagna_chart()
    results = compute_bhavat_bhavam(chart, base_house=7)
    seventh = results[6]  # offset 7 is index 6
    assert seventh.derived_house == 1
    assert seventh.is_marquee is True
    assert seventh.marquee_note == MARQUEE_NAMED[(7, 7)]


def test_non_marquee_offset_has_no_note():
    chart = _aries_lagna_chart()
    results = compute_bhavat_bhavam(chart, base_house=3)
    third = results[2]  # offset 3: not in MARQUEE_OFFSETS, not named at (3,3)
    assert third.is_marquee is False
    assert third.marquee_note is None


def test_compute_bhavat_bhavam_derived_houses_are_a_permutation_of_all_twelve():
    chart = _aries_lagna_chart()
    for base_house in range(1, 13):
        results = compute_bhavat_bhavam(chart, base_house)
        assert sorted(r.derived_house for r in results) == list(range(1, 13))


def test_derived_rashi_and_lord_house_stay_consistent_with_chart_for_non_aries_lagna():
    # Lagna in Aquarius (11): verifies engine wiring against Chart's own
    # house/rashi conversions rather than re-deriving the arithmetic here.
    chart = Chart(
        lagna_rashi=11,
        planets={"Su": 5, "Mo": 4, "Ma": 1, "Me": 3, "Ju": 9, "Ve": 2, "Sa": 10},
    )
    for base_house in (1, 6, 9, 12):
        for result in compute_bhavat_bhavam(chart, base_house):
            assert result.derived_rashi == chart.rashi_of_house(result.derived_house)
            assert result.lord == SIGN_LORDS[result.derived_rashi]
            assert result.lord_house == chart.house_of_rashi(chart.planets[result.lord])


def test_compute_full_matrix_covers_all_twelve_base_houses_with_twelve_results_each():
    chart = _aries_lagna_chart()
    matrix = compute_full_matrix(chart)
    assert set(matrix.keys()) == set(range(1, 13))
    for base_house, results in matrix.items():
        assert len(results) == 12
        assert all(r.base_house == base_house for r in results)


def test_planets_present_includes_nodes_when_placed_in_derived_house():
    chart = Chart(
        lagna_rashi=1,
        planets={"Su": 5, "Mo": 4, "Ma": 1, "Me": 3, "Ju": 9, "Ve": 2, "Sa": 10},
        nodes={"Ra": 3, "Ke": 9},
    )
    results = compute_bhavat_bhavam(chart, base_house=5)
    eleventh = results[10]
    assert eleventh.derived_house == 3
    assert sorted(eleventh.planets_present) == ["Me", "Ra"]
