from astakavarga.models import build_chart
from astakavarga.engine import (
    build_prastharaka,
    bhinnashtakavarga,
    compute_all_bhinnashtakavarga,
)

# Fake tables, deliberately NOT the real classical BAV_TABLES, so these
# tests verify engine math only (offset counting, wraparound, summing),
# independent of whether the real constants are transcribed correctly.
FAKE_TABLES = {
    "Su": {
        "Su": (1,),       # offset 1 = contributor's own rashi
        "Mo": (1, 3),     # own rashi + 2 rashis ahead
        "Ma": (),
        "Me": (),
        "Ju": (),
        "Ve": (),
        "Sa": (),
        "As": (),
    },
}


def test_build_prastharaka_marks_own_rashi_for_offset_one():
    # Su at rashi 5: offset 1 -> bindu at rashi 5 (index 4)
    chart = build_chart(lagna_rashi=1, planet_houses={"Su": 5, "Mo": 1, "Ma": 1, "Me": 1, "Ju": 1, "Ve": 1, "Sa": 1, "As": 1})
    matrix = build_prastharaka(chart, "Su", tables=FAKE_TABLES)
    assert matrix["Su"][4] == 1
    assert sum(matrix["Su"]) == 1


def test_build_prastharaka_wraps_around_past_pisces():
    # Mo at rashi 11: offsets (1, 3) -> rashi 11 (index 10) and rashi 1 (index 0, wrapped)
    chart = build_chart(lagna_rashi=1, planet_houses={"Su": 1, "Mo": 11, "Ma": 1, "Me": 1, "Ju": 1, "Ve": 1, "Sa": 1, "As": 1})
    matrix = build_prastharaka(chart, "Su", tables=FAKE_TABLES)
    assert matrix["Mo"][10] == 1  # rashi 11
    assert matrix["Mo"][0] == 1   # rashi 1 (wrapped from 11 + 3 - 1 = 13 -> 1)
    assert sum(matrix["Mo"]) == 2


def test_build_prastharaka_empty_offsets_give_all_zero_row():
    chart = build_chart(lagna_rashi=1, planet_houses={"Su": 1, "Mo": 1, "Ma": 1, "Me": 1, "Ju": 1, "Ve": 1, "Sa": 1, "As": 1})
    matrix = build_prastharaka(chart, "Su", tables=FAKE_TABLES)
    assert matrix["Ma"] == [0] * 12


def test_bhinnashtakavarga_sums_columns_across_contributors():
    matrix = {
        "Su": [1, 0, 0] + [0] * 9,
        "Mo": [1, 1, 0] + [0] * 9,
    }
    totals = bhinnashtakavarga(matrix)
    assert totals[0] == 2
    assert totals[1] == 1
    assert totals[2] == 0
    assert len(totals) == 12


def test_compute_all_bhinnashtakavarga_covers_all_eight_planets():
    tables = {p: FAKE_TABLES["Su"] for p in ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"]}
    chart = build_chart(lagna_rashi=1, planet_houses={"Su": 1, "Mo": 1, "Ma": 1, "Me": 1, "Ju": 1, "Ve": 1, "Sa": 1, "As": 1})
    result = compute_all_bhinnashtakavarga(chart, tables=tables)
    assert set(result.keys()) == {"Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"}
    for planet_result in result.values():
        assert set(planet_result.keys()) == {"matrix", "totals"}
        assert len(planet_result["totals"]) == 12
        assert set(planet_result["matrix"].keys()) == {"Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"}
