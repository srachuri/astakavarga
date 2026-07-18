from astakavarga.constants import BAV_TABLES

PLANETS = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"]

# Classical total bindus per planet's Ashtakavarga (sum of all 8 contributor
# rows' offset-list lengths). Su+Mo+Ma+Me+Ju+Ve+Sa == 337, the well-known
# Sarvashtakavarga total across the 7 grahas.
EXPECTED_TOTALS = {
    "Su": 48, "Mo": 49, "Ma": 39, "Me": 54, "Ju": 56, "Ve": 52, "Sa": 39,
}


def test_all_planets_present_as_targets():
    assert set(BAV_TABLES.keys()) == set(PLANETS)


def test_all_targets_have_all_contributors():
    for target in PLANETS:
        assert set(BAV_TABLES[target].keys()) == set(PLANETS)


def test_offsets_are_in_valid_range():
    for target in PLANETS:
        for contributor, offsets in BAV_TABLES[target].items():
            for offset in offsets:
                assert 1 <= offset <= 12, (target, contributor, offset)


def test_seven_graha_totals_match_classical_checksum():
    for planet, expected_total in EXPECTED_TOTALS.items():
        actual_total = sum(len(offsets) for offsets in BAV_TABLES[planet].values())
        assert actual_total == expected_total, (planet, actual_total, expected_total)


def test_su_table_matches_reference():
    assert BAV_TABLES["Su"] == {
        "Su": (1, 2, 4, 7, 8, 9, 10, 11),
        "Mo": (3, 6, 10, 11),
        "Ma": (1, 2, 4, 7, 8, 9, 10, 11),
        "Me": (3, 5, 6, 9, 10, 11, 12),
        "Ju": (5, 6, 9, 11),
        "Ve": (6, 7, 12),
        "Sa": (1, 2, 4, 7, 8, 9, 10, 11),
        "As": (3, 4, 6, 10, 11, 12),
    }


def test_mo_table_matches_reference():
    assert BAV_TABLES["Mo"] == {
        "Su": (3, 6, 7, 8, 10, 11),
        "Mo": (1, 3, 6, 7, 10, 11),
        "Ma": (2, 3, 5, 6, 9, 10, 11),
        "Me": (1, 3, 4, 5, 7, 8, 10, 11),
        "Ju": (1, 4, 7, 8, 10, 11, 12),
        "Ve": (3, 4, 5, 7, 9, 10, 11),
        "Sa": (3, 5, 6, 11),
        "As": (3, 6, 10, 11),
    }


def test_ma_table_matches_reference():
    assert BAV_TABLES["Ma"] == {
        "Su": (3, 5, 6, 10, 11),
        "Mo": (3, 6, 11),
        "Ma": (1, 2, 4, 7, 8, 10, 11),
        "Me": (3, 5, 6, 11),
        "Ju": (6, 10, 11, 12),
        "Ve": (6, 8, 11, 12),
        "Sa": (1, 4, 7, 8, 9, 10, 11),
        "As": (1, 3, 6, 10, 11),
    }


def test_me_table_matches_reference():
    assert BAV_TABLES["Me"] == {
        "Su": (5, 6, 9, 11, 12),
        "Mo": (2, 4, 6, 8, 10, 11),
        "Ma": (1, 2, 4, 7, 8, 9, 10, 11),
        "Me": (1, 3, 5, 6, 9, 10, 11, 12),
        "Ju": (6, 8, 11, 12),
        "Ve": (1, 2, 3, 4, 5, 8, 9, 11),
        "Sa": (1, 2, 4, 7, 8, 9, 10, 11),
        "As": (1, 2, 4, 6, 8, 10, 11),
    }


def test_ju_table_matches_reference():
    assert BAV_TABLES["Ju"] == {
        "Su": (1, 2, 3, 4, 7, 8, 9, 10, 11),
        "Mo": (2, 5, 7, 9, 11),
        "Ma": (1, 2, 4, 7, 8, 10, 11),
        "Me": (1, 2, 4, 5, 6, 9, 10, 11),
        "Ju": (1, 2, 3, 4, 7, 8, 10, 11),
        "Ve": (2, 5, 6, 9, 10, 11),
        "Sa": (3, 5, 6, 12),
        "As": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    }


def test_ve_table_matches_reference():
    assert BAV_TABLES["Ve"] == {
        "Su": (8, 11, 12),
        "Mo": (1, 2, 3, 4, 5, 8, 9, 11, 12),
        "Ma": (3, 4, 6, 9, 11, 12),
        "Me": (3, 5, 6, 9, 11),
        "Ju": (5, 8, 9, 10, 11),
        "Ve": (1, 2, 3, 4, 5, 8, 9, 10, 11),
        "Sa": (3, 4, 5, 8, 9, 10, 11),
        "As": (1, 2, 3, 4, 5, 8, 9, 11),
    }


def test_sa_table_matches_reference():
    assert BAV_TABLES["Sa"] == {
        "Su": (1, 2, 4, 7, 8, 10, 11),
        "Mo": (3, 6, 11),
        "Ma": (3, 5, 6, 10, 11, 12),
        "Me": (6, 8, 9, 10, 11, 12),
        "Ju": (5, 6, 11, 12),
        "Ve": (6, 11, 12),
        "Sa": (3, 5, 6, 11),
        "As": (1, 3, 4, 6, 10, 11),
    }


def test_as_table_matches_reference():
    assert BAV_TABLES["As"] == {
        "Su": (3, 4, 6, 10, 11, 12),
        "Mo": (3, 6, 10, 11),
        "Ma": (1, 3, 6, 10, 11),
        "Me": (1, 2, 4, 6, 8, 10, 11),
        "Ju": (1, 2, 4, 5, 6, 7, 9, 10, 11),
        "Ve": (1, 2, 3, 4, 5, 8, 9),
        "Sa": (1, 3, 4, 6, 10, 11),
        "As": (3, 6, 10, 11),
    }


def test_as_table_total_bindus_match_classical_checksum():
    assert sum(len(offsets) for offsets in BAV_TABLES["As"].values()) == 48


def test_no_duplicate_offsets_within_any_contributor_row():
    for target in BAV_TABLES:
        for contributor, offsets in BAV_TABLES[target].items():
            assert len(offsets) == len(set(offsets)), (target, contributor, offsets)
