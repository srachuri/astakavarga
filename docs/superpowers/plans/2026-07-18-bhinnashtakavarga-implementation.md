# Bhinnashtakavarga Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Given a D1 chart (all planets placed in 12 rashis, including lagna), compute the Bhinnashtakavarga (8x12 prastharaka matrix + 12-value totals) for each of Su, Mo, Ma, Me, Ju, Ve, Sa, As.

**Architecture:** Pure-Python, stdlib-only. A `D1Chart` dataclass holds 12 `House`s (each with rashi + planets). `BAV_TABLES` is a dict-of-dicts constants table (8 target planets x 8 contributor offset-lists) transcribed from classical Parashari Ashtakavarga. An engine module derives each contributor's rashi from the chart, marks bindu/rekha points per the offset table, and sums columns into the 12-rashi Bhinnashtakavarga total.

**Tech Stack:** Python 3.11, pytest (already installed, verified via `python3 -m pytest --version` -> 8.2.2). No other dependencies.

## Global Constraints

- No external dependencies beyond the Python stdlib and pytest (per spec: "Pure Python (stdlib only)" approach, chosen to keep this simple and dependency-free).
- Ashtakavarga is computed only for Su, Mo, Ma, Me, Ju, Ve, Sa, As — Rahu/Ketu are never reference or contributor points (per spec purpose statement).
- Sarvashtakavarga and any CLI/display layer are out of scope for this plan (per spec "Out of scope").
- Constants must match the classical checksum: Su=48, Mo=49, Ma=39, Me=54, Ju=56, Ve=52, Sa=39 total bindus per planet (sum of all offset-list lengths in that planet's table), which together sum to the well-known Sarvashtakavarga total of 337.

---

### Task 1: Data model — D1Chart, House, build_chart()

**Files:**
- Create: `astakavarga/__init__.py` (empty)
- Create: `astakavarga/models.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Consumes: nothing (first task)
- Produces:
  - `House` dataclass: fields `number: int`, `rashi: int`, `planets: list[str]`
  - `D1Chart` dataclass: field `houses: list[House]` (12 entries, `houses[0].number == 1`), method `planet_rashi(self, planet: str) -> int`
  - `build_chart(lagna_rashi: int, planet_houses: dict[str, int]) -> D1Chart`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_models.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest tests/test_models.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'astakavarga'` (or similar import error)

- [ ] **Step 3: Write minimal implementation**

Create `astakavarga/__init__.py` (empty file).

Create `astakavarga/models.py`:

```python
from dataclasses import dataclass, field


@dataclass
class House:
    number: int
    rashi: int
    planets: list[str] = field(default_factory=list)


@dataclass
class D1Chart:
    houses: list[House]

    def planet_rashi(self, planet: str) -> int:
        for house in self.houses:
            if planet in house.planets:
                return house.rashi
        raise ValueError(f"Planet {planet!r} not placed in chart")


def build_chart(lagna_rashi: int, planet_houses: dict[str, int]) -> D1Chart:
    houses = [
        House(number=n, rashi=((lagna_rashi - 1 + n - 1) % 12) + 1, planets=[])
        for n in range(1, 13)
    ]
    for planet, house_number in planet_houses.items():
        houses[house_number - 1].planets.append(planet)
    return D1Chart(houses=houses)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest tests/test_models.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add astakavarga/__init__.py astakavarga/models.py tests/test_models.py
git commit -m "feat: add D1Chart data model with build_chart helper"
```

---

### Task 2: Ashtakavarga constants — BAV_TABLES

**Files:**
- Create: `astakavarga/constants.py`
- Test: `tests/test_constants.py`

**Interfaces:**
- Consumes: nothing (constants only, no dependency on Task 1)
- Produces: `BAV_TABLES: dict[str, dict[str, tuple[int, ...]]]` — keys `"Su","Mo","Ma","Me","Ju","Ve","Sa","As"` at both levels (target planet, then contributor).

- [ ] **Step 1: Write the failing tests**

Create `tests/test_constants.py`:

```python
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


def test_sun_su_row_matches_reference():
    assert BAV_TABLES["Su"]["Su"] == (1, 2, 4, 7, 8, 9, 10, 11)


def test_saturn_ve_row_matches_reference():
    assert BAV_TABLES["Sa"]["Ve"] == (6, 11, 12)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest tests/test_constants.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'astakavarga.constants'`

- [ ] **Step 3: Write minimal implementation**

Create `astakavarga/constants.py`:

```python
# BAV_TABLES[target_planet][contributor] = tuple of offsets (1-12), counted
# inclusively from the contributor's own rashi, that are benefic ("bindu")
# points for target_planet. Transcribed from classical Parashari
# Ashtakavarga (BPHS). Verified against the well-known checksum: total
# bindus per planet are Su=48, Mo=49, Ma=39, Me=54, Ju=56, Ve=52, Sa=39,
# summing to 337 (the standard Sarvashtakavarga total across the 7 grahas).
# The "As" (Lagnashtakavarga) table is less universally standardized across
# sources than the 7 planet tables — verify against your preferred source
# before relying on it for real chart readings.

BAV_TABLES: dict[str, dict[str, tuple[int, ...]]] = {
    "Su": {
        "Su": (1, 2, 4, 7, 8, 9, 10, 11),
        "Mo": (3, 6, 10, 11),
        "Ma": (1, 2, 4, 7, 8, 9, 10, 11),
        "Me": (3, 5, 6, 9, 10, 11, 12),
        "Ju": (5, 6, 9, 11),
        "Ve": (6, 7, 12),
        "Sa": (1, 2, 4, 7, 8, 9, 10, 11),
        "As": (3, 4, 6, 10, 11, 12),
    },
    "Mo": {
        "Su": (3, 6, 7, 8, 10, 11),
        "Mo": (1, 3, 6, 7, 10, 11),
        "Ma": (2, 3, 5, 6, 9, 10, 11),
        "Me": (1, 3, 4, 5, 7, 8, 10, 11),
        "Ju": (1, 4, 7, 8, 10, 11, 12),
        "Ve": (3, 4, 5, 7, 9, 10, 11),
        "Sa": (3, 5, 6, 11),
        "As": (3, 6, 10, 11),
    },
    "Ma": {
        "Su": (3, 5, 6, 10, 11),
        "Mo": (3, 6, 11),
        "Ma": (1, 2, 4, 7, 8, 10, 11),
        "Me": (3, 5, 6, 11),
        "Ju": (6, 10, 11, 12),
        "Ve": (6, 8, 11, 12),
        "Sa": (1, 4, 7, 8, 9, 10, 11),
        "As": (1, 3, 6, 10, 11),
    },
    "Me": {
        "Su": (5, 6, 9, 11, 12),
        "Mo": (2, 4, 6, 8, 10, 11),
        "Ma": (1, 2, 4, 7, 8, 9, 10, 11),
        "Me": (1, 3, 5, 6, 9, 10, 11, 12),
        "Ju": (6, 8, 11, 12),
        "Ve": (1, 2, 3, 4, 5, 8, 9, 11),
        "Sa": (1, 2, 4, 7, 8, 9, 10, 11),
        "As": (1, 2, 4, 6, 8, 10, 11),
    },
    "Ju": {
        "Su": (1, 2, 3, 4, 7, 8, 9, 10, 11),
        "Mo": (2, 5, 7, 9, 11),
        "Ma": (1, 2, 4, 7, 8, 10, 11),
        "Me": (1, 2, 4, 5, 6, 9, 10, 11),
        "Ju": (1, 2, 3, 4, 7, 8, 10, 11),
        "Ve": (2, 5, 6, 9, 10, 11),
        "Sa": (3, 5, 6, 12),
        "As": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    },
    "Ve": {
        "Su": (8, 11, 12),
        "Mo": (1, 2, 3, 4, 5, 8, 9, 11, 12),
        "Ma": (3, 4, 6, 9, 11, 12),
        "Me": (3, 5, 6, 9, 11),
        "Ju": (5, 8, 9, 10, 11),
        "Ve": (1, 2, 3, 4, 5, 8, 9, 10, 11),
        "Sa": (3, 4, 5, 8, 9, 10, 11),
        "As": (1, 2, 3, 4, 5, 8, 9, 11),
    },
    "Sa": {
        "Su": (1, 2, 4, 7, 8, 10, 11),
        "Mo": (3, 6, 11),
        "Ma": (3, 5, 6, 10, 11, 12),
        "Me": (6, 8, 9, 10, 11, 12),
        "Ju": (5, 6, 11, 12),
        "Ve": (6, 11, 12),
        "Sa": (3, 5, 6, 11),
        "As": (1, 3, 4, 6, 10, 11),
    },
    "As": {
        "Su": (3, 4, 6, 10, 11, 12),
        "Mo": (3, 6, 10, 11),
        "Ma": (1, 3, 6, 10, 11),
        "Me": (1, 2, 4, 6, 8, 10, 11),
        "Ju": (1, 2, 4, 5, 6, 7, 9, 10, 11),
        "Ve": (1, 2, 3, 4, 5, 8, 9),
        "Sa": (1, 3, 4, 6, 10, 11),
        "As": (3, 6, 10, 11),
    },
}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest tests/test_constants.py -v`
Expected: PASS (6 passed)

- [ ] **Step 5: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add astakavarga/constants.py tests/test_constants.py
git commit -m "feat: add classical Ashtakavarga BAV_TABLES constants"
```

---

### Task 3: Engine — build_prastharaka, bhinnashtakavarga, compute_all_bhinnashtakavarga

**Files:**
- Create: `astakavarga/engine.py`
- Test: `tests/test_engine.py`

**Interfaces:**
- Consumes:
  - `astakavarga.models.D1Chart`, `astakavarga.models.build_chart` (Task 1)
  - `astakavarga.constants.BAV_TABLES` (Task 2)
- Produces:
  - `build_prastharaka(chart: D1Chart, target_planet: str, tables: dict = BAV_TABLES) -> dict[str, list[int]]`
  - `bhinnashtakavarga(matrix: dict[str, list[int]]) -> list[int]`
  - `compute_all_bhinnashtakavarga(chart: D1Chart, tables: dict = BAV_TABLES) -> dict[str, dict]` — returns `{planet: {"matrix": {...}, "totals": [...]}}` for all 8 planets in `astakavarga.models.PLANETS` order

Note: `build_prastharaka` and `compute_all_bhinnashtakavarga` take `tables` as a keyword-defaultable parameter (defaulting to the real `BAV_TABLES`) specifically so engine-logic tests can pass in small fake tables and verify the offset/wraparound math independent of whether the real classical constants are transcribed correctly (per spec testing strategy).

Add `PLANETS = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"]` to `astakavarga/models.py` in this task (small addition, used by `compute_all_bhinnashtakavarga` for iteration order).

- [ ] **Step 1: Write the failing tests**

Create `tests/test_engine.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest tests/test_engine.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'astakavarga.engine'`

- [ ] **Step 3: Write minimal implementation**

Add `PLANETS` to `astakavarga/models.py` (append to the end of the file):

```python
PLANETS = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"]
```

Create `astakavarga/engine.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest tests/test_engine.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add astakavarga/models.py astakavarga/engine.py tests/test_engine.py
git commit -m "feat: add Bhinnashtakavarga engine (prastharaka + totals)"
```

---

### Task 4: End-to-end example — compute and print BAV for all planets from a full D1 chart

**Files:**
- Create: `example.py`
- Test: `tests/test_example_end_to_end.py`

**Interfaces:**
- Consumes: `astakavarga.models.build_chart`, `astakavarga.engine.compute_all_bhinnashtakavarga`, `astakavarga.models.PLANETS` (Tasks 1-3)
- Produces: `example.py` is a runnable script (`python3 example.py`) demonstrating the full flow with a real chart and printing each planet's 12-rashi Bhinnashtakavarga totals. No new library functions — this is the integration/demo layer the user directly asked for ("output the BAV for each of the planets").

- [ ] **Step 1: Write the failing test**

Create `tests/test_example_end_to_end.py`:

```python
from astakavarga.models import build_chart, PLANETS
from astakavarga.engine import compute_all_bhinnashtakavarga


def test_full_chart_produces_bav_for_all_eight_points_with_real_tables():
    # A complete D1 chart: lagna in Aries (1), each planet placed in a rashi.
    chart = build_chart(
        lagna_rashi=1,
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest tests/test_example_end_to_end.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'astakavarga.engine'` if Tasks 1-3 aren't done yet; if they are done, this test should already PASS since it only exercises existing engine code — confirming the engine works correctly against the real constants before writing the demo script.

- [ ] **Step 3: Write minimal implementation**

Create `example.py`:

```python
from astakavarga.models import build_chart, PLANETS
from astakavarga.engine import compute_all_bhinnashtakavarga

RASHI_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]


def main():
    chart = build_chart(
        lagna_rashi=1,
        planet_houses={
            "Su": 10,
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

    for planet in PLANETS:
        totals = result[planet]["totals"]
        print(f"\n{planet} Ashtakavarga (total bindus: {sum(totals)})")
        for rashi_index, count in enumerate(totals):
            print(f"  {RASHI_NAMES[rashi_index]:12s}: {count}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run test to verify it passes, then run the example**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest tests/test_example_end_to_end.py -v`
Expected: PASS (1 passed)

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 example.py`
Expected: prints a Bhinnashtakavarga block (12 rashi lines) for each of Su, Mo, Ma, Me, Ju, Ve, Sa, As, with each planet's total bindu count matching the classical checksums (Su 48, Mo 49, Ma 39, Me 54, Ju 56, Ve 52, Sa 39).

- [ ] **Step 5: Run the full test suite**

Run: `cd /Users/srachuri/learn/astro/astakavarga && python3 -m pytest -v`
Expected: all tests pass (models, constants, engine, example — 17 passed)

- [ ] **Step 6: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add example.py tests/test_example_end_to_end.py
git commit -m "feat: add end-to-end example computing BAV for all planets from a D1 chart"
```

---

## Post-plan note

This plan covers Bhinnashtakavarga only, per the spec's stated scope. Sarvashtakavarga (summing the 7 graha totals into one combined table) and any CLI/display layer are natural follow-ons but are out of scope here.
