"""
Bhavat Bhavam engine: pure relabeling arithmetic (which house is the Nth
from a given base house) plus the chart-specific facts (occupying planets,
house lord, lord's own house) needed to read that relabeled position.
Interpretation sentences are templated from constants.HOUSE_SIGNIFICATIONS
and constants.POSITIONAL_MEANING — see the disclaimer there.
"""

from dataclasses import dataclass

from bhavatbhavam.constants import (
    HOUSE_SIGNIFICATIONS,
    MARQUEE_NAMED,
    MARQUEE_OFFSETS,
    POSITIONAL_MEANING,
    SIGN_LORDS,
)
from bhavatbhavam.models import Chart, NODES, PLANETS

_ORDINAL_SUFFIXES = {1: "st", 2: "nd", 3: "rd"}


def ordinal(n: int) -> str:
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = _ORDINAL_SUFFIXES.get(n % 10, "th")
    return f"{n}{suffix}"


@dataclass
class BhavatBhavamResult:
    base_house: int
    offset: int
    derived_house: int
    derived_rashi: int
    planets_present: list[str]
    lord: str
    lord_house: int
    interpretation: str
    is_marquee: bool
    marquee_note: str | None = None


def _planets_in_house(chart: Chart, house: int) -> list[str]:
    present = [
        p for p in PLANETS
        if p in chart.planets and chart.house_of_rashi(chart.planets[p]) == house
    ]
    present += [
        n for n in NODES
        if n in chart.nodes and chart.house_of_rashi(chart.nodes[n]) == house
    ]
    return present


def compute_bhavat_bhavam(chart: Chart, base_house: int) -> list[BhavatBhavamResult]:
    results = []
    for offset in range(1, 13):
        derived_house = (base_house - 1 + offset - 1) % 12 + 1
        derived_rashi = chart.rashi_of_house(derived_house)
        lord = SIGN_LORDS[derived_rashi]
        lord_house = chart.house_of_rashi(chart.planets[lord])
        interpretation = (
            f"The {ordinal(offset)} house from the {ordinal(base_house)} "
            f"({HOUSE_SIGNIFICATIONS[base_house]}) is house {derived_house}: "
            f"{POSITIONAL_MEANING[offset]} {HOUSE_SIGNIFICATIONS[base_house]}."
        )
        marquee_note = MARQUEE_NAMED.get((base_house, offset))
        is_marquee = offset in MARQUEE_OFFSETS or marquee_note is not None
        results.append(
            BhavatBhavamResult(
                base_house=base_house,
                offset=offset,
                derived_house=derived_house,
                derived_rashi=derived_rashi,
                planets_present=_planets_in_house(chart, derived_house),
                lord=lord,
                lord_house=lord_house,
                interpretation=interpretation,
                is_marquee=is_marquee,
                marquee_note=marquee_note,
            )
        )
    return results


def compute_full_matrix(chart: Chart) -> dict[int, list[BhavatBhavamResult]]:
    return {base_house: compute_bhavat_bhavam(chart, base_house) for base_house in range(1, 13)}
