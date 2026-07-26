from bhavatbhavam.constants import (
    HOUSE_SIGNIFICATIONS,
    MARQUEE_NAMED,
    MARQUEE_OFFSETS,
    POSITIONAL_MEANING,
    SIGN_LORDS,
)


def test_sign_lords_covers_all_twelve_signs_with_valid_grahas():
    valid_grahas = {"Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"}
    assert set(SIGN_LORDS.keys()) == set(range(1, 13))
    assert set(SIGN_LORDS.values()) <= valid_grahas


def test_sign_lords_matches_classical_rulerships():
    assert SIGN_LORDS[1] == "Ma"    # Aries
    assert SIGN_LORDS[2] == "Ve"    # Taurus
    assert SIGN_LORDS[3] == "Me"    # Gemini
    assert SIGN_LORDS[4] == "Mo"    # Cancer
    assert SIGN_LORDS[5] == "Su"    # Leo
    assert SIGN_LORDS[6] == "Me"    # Virgo
    assert SIGN_LORDS[7] == "Ve"    # Libra
    assert SIGN_LORDS[8] == "Ma"    # Scorpio
    assert SIGN_LORDS[9] == "Ju"    # Sagittarius
    assert SIGN_LORDS[10] == "Sa"   # Capricorn
    assert SIGN_LORDS[11] == "Sa"   # Aquarius
    assert SIGN_LORDS[12] == "Ju"   # Pisces


def test_house_significations_and_positional_meaning_cover_all_houses():
    assert set(HOUSE_SIGNIFICATIONS.keys()) == set(range(1, 13))
    assert set(POSITIONAL_MEANING.keys()) == set(range(1, 13))
    for text in HOUSE_SIGNIFICATIONS.values():
        assert isinstance(text, str) and text
    for text in POSITIONAL_MEANING.values():
        assert isinstance(text, str) and text


def test_marquee_offsets_are_wealth_obstacle_gain_loss():
    assert set(MARQUEE_OFFSETS) == {2, 6, 11, 12}


def test_marquee_named_includes_classical_self_referential_combos():
    assert (7, 7) in MARQUEE_NAMED
    assert (8, 8) in MARQUEE_NAMED
    assert (10, 10) in MARQUEE_NAMED
    assert (12, 12) in MARQUEE_NAMED
    for note in MARQUEE_NAMED.values():
        assert isinstance(note, str) and note
