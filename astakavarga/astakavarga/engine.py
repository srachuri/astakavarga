from astakavarga.models import D1Chart, PLANETS
from astakavarga.constants import BAV_TABLES


def build_prastharaka(
    chart: D1Chart, target_planet: str, tables: dict = BAV_TABLES
) -> dict[str, list[int]]:
    offsets_by_contributor = tables[target_planet]
    matrix: dict[str, list[int]] = {}
    for contributor, offsets in offsets_by_contributor.items():
        contributor_rashi = chart.planet_rashi(contributor)
        row = [0] * 12
        for offset in offsets:
            target_rashi = (contributor_rashi - 1 + offset - 1) % 12 + 1
            row[target_rashi - 1] = 1
        matrix[contributor] = row
    return matrix


def bhinnashtakavarga(matrix: dict[str, list[int]]) -> list[int]:
    return [sum(row[i] for row in matrix.values()) for i in range(12)]


def compute_all_bhinnashtakavarga(
    chart: D1Chart, tables: dict = BAV_TABLES
) -> dict[str, dict]:
    result = {}
    for planet in PLANETS:
        matrix = build_prastharaka(chart, planet, tables=tables)
        result[planet] = {"matrix": matrix, "totals": bhinnashtakavarga(matrix)}
    return result
