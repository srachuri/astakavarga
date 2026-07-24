from astakavarga.models import build_chart, PLANETS
from astakavarga.engine import compute_all_bhinnashtakavarga


def test_full_chart_produces_bav_for_all_eight_points_with_real_tables():
    # A complete D1 chart: Kalapurusha-fixed houses (House N == rashi N),
    # each of the 8 points placed in a house.
    chart = build_chart(
        planet_houses={
            "Su": 10,  # rashi 10 (Capricorn) — Sun exalted, arbitrary demo placement
            "Mo": 2,
            "Ma": 5,
            "Me": 11,
            "Ju": 4,
            "Ve": 12,
            "Sa": 7,
            "As": 1,
        },
    )
    result = compute_all_bhinnashtakavarga(chart)

    assert set(result.keys()) == set(PLANETS)
    for planet in PLANETS:
        totals = result[planet]["totals"]
        assert len(totals) == 12
        assert all(0 <= v <= 8 for v in totals)
        # Every classical BAV table has at least one bindu somewhere across
        # the 12 rashis for any real chart placement.
        assert sum(totals) > 0

    # Sun's total bindu count across all 12 rashis must equal the classical
    # checksum for Sun's Ashtakavarga (48), regardless of chart placement —
    # every offset lands in exactly one rashi, so the total point count is
    # placement-invariant.
    assert sum(result["Su"]["totals"]) == 48
    assert sum(result["Mo"]["totals"]) == 49
    assert sum(result["Ma"]["totals"]) == 39
    assert sum(result["Me"]["totals"]) == 54
    assert sum(result["Ju"]["totals"]) == 56
    assert sum(result["Ve"]["totals"]) == 52
    assert sum(result["Sa"]["totals"]) == 39
