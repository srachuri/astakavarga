# Bhavat Bhavam Decipherer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `bhavatbhavam/`, a new self-contained sibling project (alongside `astakavarga/` and `shadbala/`) that computes and presents Bhavat Bhavam ("house from house") for a real-Lagna D1 chart — a 12×12 matrix showing what every house means when treated as a temporary Lagna.

**Architecture:** A pure-stdlib Python package (`bhavatbhavam/bhavatbhavam/`) with a `Chart` data model (real Lagna, sign-only placements), a small constants module (sign lordships + two templating tables), and a modular-arithmetic engine that produces `BhavatBhavamResult` rows. Results render into a single static HTML page with a client-side tab switcher (one tab per base house), served identically by a static-file generator and a stdlib `http.server` web app — mirroring the existing `astakavarga/` project's shape exactly.

**Tech Stack:** Python 3.11+ stdlib only (`dataclasses`, `http.server`, `urllib.parse`), pytest for tests, hand-rolled HTML/CSS/vanilla JS (no frontend framework, no external CSS/JS dependencies), following the "chart-caster's desk at dusk" visual theme already used by `astakavarga/` and `shadbala/`.

## Global Constraints

- Python 3.11+ required; stdlib only, no third-party runtime dependencies (pytest is a dev/test-only dependency, matching `astakavarga/`).
- Whole-sign houses only — no cusp/degree system, no D°M'S° fields anywhere in this project.
- New sibling project directory (`bhavatbhavam/`), self-contained: own package, own `tests/`, own `webapp.py`/`html_report.py`/`example.py`/`README.md`, independently runnable via `cd bhavatbhavam && python3 -m pytest` etc. — never imports across project directories.
- `theme.py` and the South-Indian diamond chart-diagram approach are **independent copies** adapted from `astakavarga/astakavarga/theme.py` and `astakavarga/astakavarga/chart_diagram.py`, not cross-project imports.
- Interpretation sentences are generated from two templating tables (`HOUSE_SIGNIFICATIONS` × `POSITIONAL_MEANING`), never a hand-curated per-combination prediction library — this must be stated as a disclaimer in `constants.py`, matching the disclaimer style already used for `BAV_TABLES` in `astakavarga/constants.py`.
- Rahu/Ketu are optional, display-only: no sign lordship, excluded from `lord`/`lord_house` logic, never required for form submission.

---

### Task 1: Package scaffold + `models.py`

**Files:**
- Create: `bhavatbhavam/bhavatbhavam/__init__.py`
- Create: `bhavatbhavam/bhavatbhavam/models.py`
- Test: `bhavatbhavam/tests/test_models.py`

**Interfaces:**
- Consumes: nothing (first task).
- Produces:
  - `PLANETS: list[str]` = `["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]`
  - `NODES: list[str]` = `["Ra", "Ke"]`
  - `RASHI_NAMES: list[str]` (12 full sign names, Aries..Pisces)
  - `RASHI_ABBR: list[str]` (12 three-letter abbreviations)
  - `class Chart`: `lagna_rashi: int`, `planets: dict[str, int]`, `nodes: dict[str, int] = field(default_factory=dict)`, methods `house_of_rashi(self, rashi: int) -> int` and `rashi_of_house(self, house: int) -> int`

- [ ] **Step 1: Create the project directory and write the failing test**

Create directories:

```bash
mkdir -p /Users/srachuri/learn/astro/astakavarga/bhavatbhavam/bhavatbhavam
mkdir -p /Users/srachuri/learn/astro/astakavarga/bhavatbhavam/tests
```

Write `bhavatbhavam/tests/test_models.py`:

```python
from bhavatbhavam.models import Chart


def test_house_of_rashi_house_one_is_lagna_sign():
    chart = Chart(lagna_rashi=5, planets={})
    assert chart.house_of_rashi(5) == 1


def test_house_of_rashi_wraps_around_past_pisces():
    chart = Chart(lagna_rashi=11, planets={})
    # rashi 11 -> house 1; rashi 12 -> house 2; rashi 1 -> house 3 (wrapped)
    assert chart.house_of_rashi(11) == 1
    assert chart.house_of_rashi(12) == 2
    assert chart.house_of_rashi(1) == 3


def test_rashi_of_house_is_inverse_of_house_of_rashi():
    chart = Chart(lagna_rashi=7, planets={})
    for rashi in range(1, 13):
        house = chart.house_of_rashi(rashi)
        assert chart.rashi_of_house(house) == rashi


def test_rashi_of_house_one_is_lagna_rashi():
    chart = Chart(lagna_rashi=3, planets={})
    assert chart.rashi_of_house(1) == 3


def test_chart_stores_planets_and_optional_nodes():
    chart = Chart(lagna_rashi=1, planets={"Su": 1, "Mo": 4}, nodes={"Ra": 7})
    assert chart.planets["Su"] == 1
    assert chart.nodes["Ra"] == 7


def test_chart_nodes_default_to_empty():
    chart = Chart(lagna_rashi=1, planets={"Su": 1})
    assert chart.nodes == {}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_models.py -v`
Expected: FAIL / ERROR with `ModuleNotFoundError: No module named 'bhavatbhavam'` (package doesn't exist yet).

- [ ] **Step 3: Write `bhavatbhavam/bhavatbhavam/__init__.py`**

Empty file (just makes the directory a package):

```python
```

- [ ] **Step 4: Write `bhavatbhavam/bhavatbhavam/models.py`**

```python
from dataclasses import dataclass, field

PLANETS: list[str] = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]
NODES: list[str] = ["Ra", "Ke"]

RASHI_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
RASHI_ABBR = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sgr", "Cap", "Aqu", "Pis"]


@dataclass
class Chart:
    lagna_rashi: int
    planets: dict[str, int]
    nodes: dict[str, int] = field(default_factory=dict)

    def house_of_rashi(self, rashi: int) -> int:
        """House number (1-12) counted from lagna_rashi. House 1 = lagna_rashi's sign."""
        return (rashi - self.lagna_rashi) % 12 + 1

    def rashi_of_house(self, house: int) -> int:
        """Inverse of house_of_rashi: which sign occupies a given house number."""
        return (self.lagna_rashi - 1 + house - 1) % 12 + 1
```

- [ ] **Step 5: Run test to verify it passes**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_models.py -v`
Expected: PASS (6 passed)

- [ ] **Step 6: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add bhavatbhavam/bhavatbhavam/__init__.py bhavatbhavam/bhavatbhavam/models.py bhavatbhavam/tests/test_models.py
git commit -m "bhavatbhavam: add Chart data model with real-lagna house/rashi conversion"
```

---

### Task 2: `constants.py`

**Files:**
- Create: `bhavatbhavam/bhavatbhavam/constants.py`
- Test: `bhavatbhavam/tests/test_constants.py`

**Interfaces:**
- Consumes: nothing new (standalone constants).
- Produces:
  - `SIGN_LORDS: dict[int, str]` (rashi 1-12 -> ruling graha abbreviation)
  - `HOUSE_SIGNIFICATIONS: dict[int, str]` (house 1-12 -> subject noun-phrase)
  - `POSITIONAL_MEANING: dict[int, str]` (offset 1-12 -> positional-meaning phrase)
  - `MARQUEE_OFFSETS: tuple[int, ...]` = `(2, 6, 11, 12)`
  - `MARQUEE_NAMED: dict[tuple[int, int], str]` (specific `(base_house, offset)` -> note)

- [ ] **Step 1: Write the failing test**

Write `bhavatbhavam/tests/test_constants.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_constants.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'bhavatbhavam.constants'`

- [ ] **Step 3: Write `bhavatbhavam/bhavatbhavam/constants.py`**

```python
"""
Bhavat Bhavam constants: sign lordships (classical Parashari rulerships,
unambiguous across sources) plus the two generation tables used to build
templated interpretation sentences — HOUSE_SIGNIFICATIONS (the "subject"
when a house is the base) and POSITIONAL_MEANING (what counting N
positions from a base conceptually represents).

HOUSE_SIGNIFICATIONS and POSITIONAL_MEANING are a generation aid, not a
hand-curated prediction library. Verify specific readings against your
preferred classical source — same spirit as the BAV_TABLES disclaimer in
astakavarga/constants.py.
"""

SIGN_LORDS: dict[int, str] = {
    1: "Ma",   # Aries
    2: "Ve",   # Taurus
    3: "Me",   # Gemini
    4: "Mo",   # Cancer
    5: "Su",   # Leo
    6: "Me",   # Virgo
    7: "Ve",   # Libra
    8: "Ma",   # Scorpio
    9: "Ju",   # Sagittarius
    10: "Sa",  # Capricorn
    11: "Sa",  # Aquarius
    12: "Ju",  # Pisces
}

HOUSE_SIGNIFICATIONS: dict[int, str] = {
    1: "self & identity",
    2: "wealth & family",
    3: "effort & siblings",
    4: "home & mother",
    5: "children & creativity",
    6: "obstacles & service",
    7: "partnership & marriage",
    8: "transformation & longevity",
    9: "fortune & dharma",
    10: "career & status",
    11: "gains & aspirations",
    12: "loss & liberation",
}

POSITIONAL_MEANING: dict[int, str] = {
    1: "the identity/self of",
    2: "the resources/support of",
    3: "the effort behind",
    4: "the comfort/foundation of",
    5: "the creative fruits of",
    6: "obstacles/debts to",
    7: "the counterpart/opposition to",
    8: "the transformation/crisis within",
    9: "the fortune/expansion of",
    10: "the culmination/action of",
    11: "the gains from",
    12: "the loss/expenditure of",
}

MARQUEE_OFFSETS: tuple[int, ...] = (2, 6, 11, 12)

MARQUEE_NAMED: dict[tuple[int, int], str] = {
    (7, 7): "7th-from-7th collapses back to the 1st — partner's partner is self.",
    (8, 8): "8th-from-8th — longevity/crisis compounded.",
    (10, 10): "10th-from-10th — career as seen through career (public standing).",
    (12, 12): "12th-from-12th — loss of loss (recovery/hidden gain).",
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_constants.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add bhavatbhavam/bhavatbhavam/constants.py bhavatbhavam/tests/test_constants.py
git commit -m "bhavatbhavam: add sign-lordship and interpretation-template constants"
```

---

### Task 3: `engine.py`

**Files:**
- Create: `bhavatbhavam/bhavatbhavam/engine.py`
- Test: `bhavatbhavam/tests/test_engine.py`

**Interfaces:**
- Consumes: `Chart`, `PLANETS`, `NODES` from Task 1's `bhavatbhavam.models`; `SIGN_LORDS`, `HOUSE_SIGNIFICATIONS`, `POSITIONAL_MEANING`, `MARQUEE_OFFSETS`, `MARQUEE_NAMED` from Task 2's `bhavatbhavam.constants`.
- Produces:
  - `ordinal(n: int) -> str`
  - `class BhavatBhavamResult`: `base_house: int`, `offset: int`, `derived_house: int`, `derived_rashi: int`, `planets_present: list[str]`, `lord: str`, `lord_house: int`, `interpretation: str`, `is_marquee: bool`, `marquee_note: str | None = None`
  - `compute_bhavat_bhavam(chart: Chart, base_house: int) -> list[BhavatBhavamResult]`
  - `compute_full_matrix(chart: Chart) -> dict[int, list[BhavatBhavamResult]]`

- [ ] **Step 1: Write the failing test**

Write `bhavatbhavam/tests/test_engine.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_engine.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'bhavatbhavam.engine'`

- [ ] **Step 3: Write `bhavatbhavam/bhavatbhavam/engine.py`**

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_engine.py -v`
Expected: PASS (9 passed)

- [ ] **Step 5: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add bhavatbhavam/bhavatbhavam/engine.py bhavatbhavam/tests/test_engine.py
git commit -m "bhavatbhavam: add house-from-house computation engine"
```

---

### Task 4: `theme.py` + `chart_diagram.py`

**Files:**
- Create: `bhavatbhavam/bhavatbhavam/theme.py`
- Create: `bhavatbhavam/bhavatbhavam/chart_diagram.py`
- Test: `bhavatbhavam/tests/test_chart_diagram.py`

**Interfaces:**
- Consumes: `Chart`, `PLANETS`, `NODES`, `RASHI_NAMES` from Task 1's `bhavatbhavam.models`.
- Produces:
  - `bhavatbhavam.theme.VIEWPORT_META: str`, `bhavatbhavam.theme.THEME_BASE: str`
  - `bhavatbhavam.chart_diagram.RASHI_GRID_POS: dict[int, tuple[int, int]]`
  - `bhavatbhavam.chart_diagram.HOUSE_POSITION_CSS: str`
  - `bhavatbhavam.chart_diagram.CSS: str`
  - `bhavatbhavam.chart_diagram.render_chart_diagram(chart: Chart) -> str`

- [ ] **Step 1: Write the failing test**

Write `bhavatbhavam/tests/test_chart_diagram.py`:

```python
from bhavatbhavam.chart_diagram import render_chart_diagram
from bhavatbhavam.models import Chart


def _sample_chart():
    return Chart(
        lagna_rashi=5,
        planets={"Su": 5, "Mo": 4, "Ma": 1, "Me": 3, "Ju": 9, "Ve": 2, "Sa": 10},
        nodes={"Ra": 11},
    )


def test_render_chart_diagram_has_twelve_rashi_cells_plus_center_panel():
    html = render_chart_diagram(_sample_chart())
    assert html.count('class="cell r-') == 12
    assert 'class="cell center-panel"' in html


def test_render_chart_diagram_labels_the_lagna_rashi_as_house_one():
    html = render_chart_diagram(_sample_chart())
    # lagna_rashi=5 (Leo) must be House 1, marked with the Lagna badge.
    assert 'House 1<span class="lagna-mark">Lagna</span><span class="rashi-note">Leo</span>' in html


def test_render_chart_diagram_numbers_other_houses_relative_to_lagna():
    html = render_chart_diagram(_sample_chart())
    # rashi 6 (Virgo) is House 2 when lagna_rashi=5.
    assert 'House 2<span class="rashi-note">Virgo</span>' in html
    # rashi 4 (Cancer) is House 12 when lagna_rashi=5 (wraps backward).
    assert 'House 12<span class="rashi-note">Cancer</span>' in html


def test_render_chart_diagram_shows_placed_planets_and_nodes_as_filled_badges():
    html = render_chart_diagram(_sample_chart())
    assert html.count('class="badge filled">Su</span>') == 1
    assert html.count('class="badge filled">Ra</span>') == 1


def test_render_chart_diagram_empty_house_shows_dash_badge():
    html = render_chart_diagram(_sample_chart())
    assert '<span class="badge">&mdash;</span>' in html
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_chart_diagram.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'bhavatbhavam.chart_diagram'`

- [ ] **Step 3: Write `bhavatbhavam/bhavatbhavam/theme.py`**

```python
"""
Shared visual theme for the Bhavat Bhavam web pages. Independent copy of
astakavarga/astakavarga/theme.py (same chart-caster's-desk-at-dusk
aesthetic) so this project stays self-contained and independently runnable.
"""

VIEWPORT_META = '<meta name="viewport" content="width=device-width, initial-scale=1">'

FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?"
    "family=Marcellus&family=Archivo:wght@400;500;600;700"
    "&family=IBM+Plex+Mono:wght@400;500;600&display=swap');"
)

THEME_BASE = f"""
{FONT_IMPORT}
:root {{
  --ink: #12142b;
  --panel: #1c1e3e;
  --panel-2: #242759;
  --brass: #c6a15b;
  --brass-dim: #6b6142;
  --parchment: #efe7d8;
  --vermillion: #d6572e;
  --muted: #7377a0;
  --font-display: 'Marcellus', Georgia, serif;
  --font-body: 'Archivo', -apple-system, BlinkMacSystemFont, sans-serif;
  --font-mono: 'IBM Plex Mono', ui-monospace, 'SFMono-Regular', monospace;
}}
* {{ box-sizing: border-box; }}
body {{
  background:
    radial-gradient(ellipse at top, rgba(198,161,91,0.07), transparent 55%),
    var(--ink);
  color: var(--parchment);
  font-family: var(--font-body);
  margin: 0;
  padding: 3rem 1.5rem 4rem;
  line-height: 1.5;
}}
.page {{ max-width: 880px; margin: 0 auto; }}
a {{ color: var(--brass); }}
::selection {{ background: var(--vermillion); color: var(--ink); }}
:focus-visible {{
  outline: 2px solid var(--vermillion);
  outline-offset: 2px;
  border-radius: 2px;
}}
.eyebrow {{
  font-family: var(--font-mono);
  font-size: 0.72rem;
  letter-spacing: 0.22em;
  text-transform: uppercase;
  color: var(--brass);
  margin: 0 0 0.6rem;
}}
h1 {{
  font-family: var(--font-display);
  font-weight: 400;
  font-size: 2.4rem;
  letter-spacing: 0.01em;
  margin: 0 0 0.75rem;
  color: var(--parchment);
}}
p.hint {{
  color: var(--muted);
  max-width: 62ch;
  margin: 0 0 2.25rem;
  font-size: 0.98rem;
}}
.btn {{
  font-family: var(--font-body);
  font-weight: 600;
  font-size: 0.95rem;
  letter-spacing: 0.02em;
  color: var(--ink);
  background: var(--vermillion);
  border: none;
  border-radius: 3px;
  padding: 0.65rem 1.4rem;
  cursor: pointer;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}}
.btn:hover {{
  box-shadow: 0 0 0 3px rgba(214,87,46,0.25);
}}
.btn:active {{ transform: translateY(1px); }}
.btn-ghost {{
  display: inline-block;
  font-family: var(--font-body);
  font-size: 0.85rem;
  color: var(--brass);
  text-decoration: none;
  border: 1px solid var(--brass-dim);
  border-radius: 3px;
  padding: 0.4rem 0.85rem;
  transition: border-color 0.15s ease, color 0.15s ease;
}}
.btn-ghost:hover {{ border-color: var(--brass); color: var(--parchment); }}
.error {{
  color: var(--vermillion);
  font-weight: 600;
}}
@media (prefers-reduced-motion: reduce) {{
  * {{ transition: none !important; animation: none !important; }}
}}
"""
```

- [ ] **Step 4: Write `bhavatbhavam/bhavatbhavam/chart_diagram.py`**

```python
"""
Read-only rendering of a bhavatbhavam Chart as a South Indian Rasi-chart
diamond. Cells are fixed by rashi (Aries always top-left of the top row,
proceeding clockwise, matching the classical South Indian layout) — unlike
Kalapurusha charts, the real Lagna determines which cell is labelled
"House 1", not which cell holds Aries. Grid positions are an independent
copy of astakavarga/chart_diagram.py's HOUSE_GRID_POS, not a cross-project
import.
"""

from bhavatbhavam.models import Chart, NODES, PLANETS, RASHI_NAMES

RASHI_GRID_POS = {
    12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4),
    11: (2, 1), 4: (2, 4),
    10: (3, 1), 5: (3, 4),
    9: (4, 1), 8: (4, 2), 7: (4, 3), 6: (4, 4),
}

HOUSE_POSITION_CSS = "\n".join(
    f".r-{rashi} {{ grid-column: {col}; grid-row: {row}; }}"
    for rashi, (row, col) in RASHI_GRID_POS.items()
)

CSS = f"""
.chart-diagram {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, minmax(92px, auto));
  gap: 3px;
  background: var(--brass-dim);
  border: 1px solid var(--brass-dim);
  border-radius: 4px;
  padding: 3px;
  margin: 0 0 1.5rem;
}}
.chart-diagram .cell {{
  background: var(--panel);
  padding: 0.5rem 0.55rem 0.6rem;
  min-width: 0;
}}
{HOUSE_POSITION_CSS}
.chart-diagram .center-panel {{
  grid-column: 2 / 4;
  grid-row: 2 / 4;
  background: var(--panel-2);
  display: flex;
  align-items: center;
  justify-content: center;
}}
.chart-diagram .center-mark {{
  font-family: var(--font-display);
  color: var(--brass);
  font-size: 1.5rem;
  letter-spacing: 0.3em;
}}
.cell-label {{
  font-family: var(--font-mono);
  font-size: 0.68rem;
  letter-spacing: 0.06em;
  color: var(--brass);
  margin: 0 0 0.35rem;
}}
.cell-label .rashi-note {{
  display: block;
  color: var(--muted);
  font-weight: 400;
}}
.cell-label .lagna-mark {{
  display: inline-block;
  margin-left: 0.35rem;
  font-size: 0.62rem;
  color: var(--vermillion);
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}}
.badges {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.2rem;
}}
.badge {{
  font-family: var(--font-mono);
  font-size: 0.7rem;
  padding: 0.12rem 0.38rem;
  border-radius: 2px;
  border: 1px solid var(--brass-dim);
  color: var(--muted);
}}
.badge.filled {{
  background: var(--vermillion);
  border-color: var(--vermillion);
  color: var(--ink);
  font-weight: 600;
}}
@media (max-width: 640px) {{
  .chart-diagram {{
    grid-template-columns: 1fr;
    grid-template-rows: none;
  }}
  .chart-diagram .cell {{ grid-column: auto; grid-row: auto; }}
  .chart-diagram .center-panel {{ order: -1; }}
}}
"""


def _rashi_cell_html(chart: Chart, rashi: int) -> str:
    house_number = chart.house_of_rashi(rashi)
    rashi_name = RASHI_NAMES[rashi - 1]
    occupants = [p for p in PLANETS if chart.planets.get(p) == rashi]
    occupants += [n for n in NODES if chart.nodes.get(n) == rashi]
    badges = "".join(f'<span class="badge filled">{p}</span>' for p in occupants)
    if not badges:
        badges = '<span class="badge">&mdash;</span>'
    lagna_mark = '<span class="lagna-mark">Lagna</span>' if house_number == 1 else ""
    return (
        f'<div class="cell r-{rashi}">'
        f'<div class="cell-label">House {house_number}{lagna_mark}'
        f'<span class="rashi-note">{rashi_name}</span></div>'
        f'<div class="badges">{badges}</div>'
        f"</div>"
    )


def render_chart_diagram(chart: Chart) -> str:
    cells = "".join(_rashi_cell_html(chart, rashi) for rashi in range(1, 13))
    center = '<div class="cell center-panel"><div class="center-mark">&#10022;</div></div>'
    return f'<div class="chart-diagram">{cells}{center}</div>'
```

- [ ] **Step 5: Run test to verify it passes**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_chart_diagram.py -v`
Expected: PASS (5 passed)

- [ ] **Step 6: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add bhavatbhavam/bhavatbhavam/theme.py bhavatbhavam/bhavatbhavam/chart_diagram.py bhavatbhavam/tests/test_chart_diagram.py
git commit -m "bhavatbhavam: add theme and real-lagna South Indian chart diagram"
```

---

### Task 5: `form.py`

**Files:**
- Create: `bhavatbhavam/bhavatbhavam/form.py`
- Test: `bhavatbhavam/tests/test_form.py`

**Interfaces:**
- Consumes: `HOUSE_POSITION_CSS` from Task 4's `bhavatbhavam.chart_diagram`; `PLANETS`, `NODES`, `RASHI_NAMES` from Task 1's `bhavatbhavam.models`; `THEME_BASE`, `VIEWPORT_META` from Task 4's `bhavatbhavam.theme`.
- Produces: `bhavatbhavam.form.generate_form_html() -> str`

- [ ] **Step 1: Write the failing test**

Write `bhavatbhavam/tests/test_form.py`:

```python
from bhavatbhavam.form import generate_form_html
from bhavatbhavam.models import NODES, PLANETS, RASHI_NAMES


def test_form_has_all_twelve_rashi_blocks():
    html = generate_form_html()
    assert html.count("<fieldset") == 12


def test_form_labels_each_cell_with_its_rashi_name():
    html = generate_form_html()
    for rashi_name in RASHI_NAMES:
        assert rashi_name in html


def test_form_has_one_lagna_radio_per_rashi_sharing_the_same_group_name():
    html = generate_form_html()
    assert html.count('name="lagna_rashi"') == 12
    assert html.count('type="radio"') == 12


def test_form_has_a_planet_and_node_checkbox_per_rashi():
    html = generate_form_html()
    for rashi in range(1, 13):
        for point in PLANETS + NODES:
            assert f'name="rashi_{rashi}__{point}"' in html


def test_form_submits_to_compute_endpoint():
    html = generate_form_html()
    assert 'action="/compute"' in html
    assert 'method="post"' in html
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_form.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'bhavatbhavam.form'`

- [ ] **Step 3: Write `bhavatbhavam/bhavatbhavam/form.py`**

```python
"""
Chart-input form: mark the Lagna rashi (radio, one choice across all 12
cells) and place each of the 7 planets (plus optional Ra/Ke) into the
rashi it occupies. Reuses chart_diagram's fixed rashi grid positions so
the input layout and the rendered result always agree on cell placement.
"""

from bhavatbhavam.chart_diagram import HOUSE_POSITION_CSS
from bhavatbhavam.models import NODES, PLANETS, RASHI_NAMES
from bhavatbhavam.theme import THEME_BASE, VIEWPORT_META

CSS = f"""
{THEME_BASE}
.chart-grid {{
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-template-rows: repeat(4, minmax(130px, auto));
  gap: 3px;
  background: var(--brass-dim);
  border: 1px solid var(--brass-dim);
  border-radius: 4px;
  padding: 3px;
}}
.cell {{
  background: var(--panel);
  border: none;
  margin: 0;
  padding: 0.5rem 0.55rem 0.6rem;
  min-width: 0;
}}
{HOUSE_POSITION_CSS}
.center-panel {{
  grid-column: 2 / 4;
  grid-row: 2 / 4;
  background: var(--panel-2);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 0.6rem;
  padding: 1rem;
}}
.center-mark {{
  font-family: var(--font-display);
  color: var(--brass);
  font-size: 1.5rem;
  letter-spacing: 0.3em;
}}
legend {{
  font-family: var(--font-mono);
  font-size: 0.68rem;
  letter-spacing: 0.08em;
  color: var(--brass);
  padding: 0;
  margin-bottom: 0.4rem;
}}
.lagna-row {{ margin-bottom: 0.35rem; }}
.points {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.2rem;
}}
.chip {{ position: relative; }}
.chip input {{
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  margin: 0;
}}
.chip label {{
  display: block;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  text-align: center;
  color: var(--muted);
  border: 1px solid var(--brass-dim);
  border-radius: 2px;
  padding: 0.2rem 0;
  cursor: pointer;
  user-select: none;
  transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}}
.chip label:hover {{ border-color: var(--brass); color: var(--parchment); }}
.chip input:checked + label {{
  background: var(--vermillion);
  border-color: var(--vermillion);
  color: var(--ink);
  font-weight: 600;
}}
.chip input:focus-visible + label {{
  outline: 2px solid var(--vermillion);
  outline-offset: 2px;
}}
.lagna-chip label {{
  color: var(--brass);
  border-color: var(--brass);
}}
.lagna-chip input:checked + label {{
  background: var(--brass);
  border-color: var(--brass);
  color: var(--ink);
}}
@media (max-width: 640px) {{
  .chart-grid {{
    grid-template-columns: 1fr;
    grid-template-rows: none;
  }}
  .chart-grid .cell {{ grid-column: auto; grid-row: auto; }}
  .center-panel {{ order: -1; }}
}}
"""

JS = """
function enforceSinglePlacement(changedBox) {
  if (!changedBox.checked) return;
  var planet = changedBox.dataset.planet;
  document.querySelectorAll('input[data-planet="' + planet + '"]').forEach(function (box) {
    if (box !== changedBox) box.checked = false;
  });
}
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('input[type=checkbox][data-planet]').forEach(function (box) {
    box.addEventListener('change', function () { enforceSinglePlacement(box); });
  });
});
"""


def _rashi_cell_html(rashi: int) -> str:
    rashi_name = RASHI_NAMES[rashi - 1]
    lagna_radio = (
        f'<span class="chip lagna-chip"><input type="radio" id="lagna_{rashi}" '
        f'name="lagna_rashi" value="{rashi}">'
        f'<label for="lagna_{rashi}">Lagna</label></span>'
    )
    point_chips = "".join(
        f'<span class="chip"><input type="checkbox" id="rashi_{rashi}__{point}" '
        f'name="rashi_{rashi}__{point}" data-planet="{point}">'
        f'<label for="rashi_{rashi}__{point}">{point}</label></span>'
        for point in PLANETS + NODES
    )
    return (
        f'<fieldset class="cell r-{rashi}">'
        f"<legend>{rashi_name}</legend>"
        f'<div class="lagna-row">{lagna_radio}</div>'
        f'<div class="points">{point_chips}</div>'
        f"</fieldset>"
    )


def generate_form_html() -> str:
    rashi_cells = "".join(_rashi_cell_html(rashi) for rashi in range(1, 13))

    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        "<title>Bhavat Bhavam Chart Input</title>\n"
        f"<style>{CSS}</style>\n</head>\n"
        "<body>\n<div class=\"page\">\n"
        "<div class=\"eyebrow\">Bhavat Bhavam &middot; chart worksheet</div>\n"
        "<h1>Cast the Chart</h1>\n"
        "<p class=\"hint\">Mark which rashi is your Lagna (Ascendant), then "
        "place each of the 7 planets into the rashi it occupies. Rahu and "
        "Ketu are optional and shown for reference only &mdash; they have "
        "no sign lordship and are not required to submit.</p>\n"
        '<form method="post" action="/compute" class="chart-grid">\n'
        f"{rashi_cells}\n"
        '<div class="cell center-panel">\n'
        '<div class="center-mark">&#10022;</div>\n'
        '<button type="submit" class="btn">Decipher Bhavat Bhavam</button>\n'
        "</div>\n"
        "</form>\n"
        "</div>\n"
        f"<script>{JS}</script>\n"
        "</body>\n</html>\n"
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_form.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add bhavatbhavam/bhavatbhavam/form.py bhavatbhavam/tests/test_form.py
git commit -m "bhavatbhavam: add Lagna + planet placement chart-input form"
```

---

### Task 6: `report.py`

**Files:**
- Create: `bhavatbhavam/bhavatbhavam/report.py`
- Test: `bhavatbhavam/tests/test_report.py`

**Interfaces:**
- Consumes: `CSS`, `render_chart_diagram` from Task 4's `bhavatbhavam.chart_diagram`; `BhavatBhavamResult`, `ordinal` from Task 3's `bhavatbhavam.engine`; `Chart`, `RASHI_ABBR` from Task 1's `bhavatbhavam.models`; `THEME_BASE`, `VIEWPORT_META` from Task 4's `bhavatbhavam.theme`.
- Produces: `bhavatbhavam.report.render_report(chart: Chart, matrix: dict[int, list[BhavatBhavamResult]], title: str = "Bhavat Bhavam Report") -> str`

- [ ] **Step 1: Write the failing test**

Write `bhavatbhavam/tests/test_report.py`:

```python
from bhavatbhavam.engine import compute_full_matrix
from bhavatbhavam.models import Chart
from bhavatbhavam.report import render_report


def _sample_chart_and_matrix():
    chart = Chart(
        lagna_rashi=1,
        planets={"Su": 5, "Mo": 4, "Ma": 1, "Me": 3, "Ju": 9, "Ve": 2, "Sa": 10},
        nodes={"Ra": 11, "Ke": 5},
    )
    return chart, compute_full_matrix(chart)


def test_render_report_has_all_twelve_tab_buttons_and_panels():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    for house in range(1, 13):
        assert f'data-house="{house}"' in html


def test_render_report_first_tab_and_panel_are_active_by_default():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    assert 'class="tab-btn active" data-house="1"' in html
    assert 'class="tab-panel active" data-house="1"' in html


def test_render_report_highlights_at_least_one_marquee_row():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    assert 'class="marquee"' in html


def test_render_report_includes_chart_diagram():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    assert "Your Chart" in html
    assert 'class="chart-diagram"' in html


def test_render_report_each_panel_has_a_header_row_plus_twelve_data_rows():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    # 12 panels: 1 header row + 12 data rows each = 13 * 12 = 156 <tr> tags.
    assert html.count("<tr") == 156


def test_render_report_is_well_formed_document():
    chart, matrix = _sample_chart_and_matrix()
    html = render_report(chart, matrix)
    assert html.startswith("<!doctype html>")
    assert html.count("<table") == html.count("</table>")
    assert "<title>Bhavat Bhavam Report</title>" in html
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_report.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'bhavatbhavam.report'`

- [ ] **Step 3: Write `bhavatbhavam/bhavatbhavam/report.py`**

```python
"""
Single-page Bhavat Bhavam report: the input chart's diagram, followed by a
client-side tab switcher over all 12 base houses. Each tab's panel is a
12-row table (one row per offset 1-12) built from
bhavatbhavam.engine.compute_full_matrix's output. House 1's tab/panel is
marked active server-side so the page is meaningful even before JS runs;
the JS only handles switching after that.
"""

from bhavatbhavam.chart_diagram import CSS as CHART_DIAGRAM_CSS
from bhavatbhavam.chart_diagram import render_chart_diagram
from bhavatbhavam.engine import BhavatBhavamResult, ordinal
from bhavatbhavam.models import Chart, RASHI_ABBR
from bhavatbhavam.theme import THEME_BASE, VIEWPORT_META

CSS = f"""
{THEME_BASE}
{CHART_DIAGRAM_CSS}
h2 {{
  font-family: var(--font-display);
  font-weight: 400;
  font-size: 1.5rem;
  color: var(--parchment);
  margin: 3rem 0 0.9rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid var(--brass-dim);
}}
h2:first-of-type {{ margin-top: 0.5rem; }}
p.table-caption {{
  font-size: 0.85rem;
  color: var(--muted);
  margin: -0.3rem 0 1.1rem;
  max-width: 62ch;
}}
.tabs {{
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
  margin: 0 0 1.25rem;
}}
.tab-btn {{
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--muted);
  background: var(--panel);
  border: 1px solid var(--brass-dim);
  border-radius: 3px;
  padding: 0.4rem 0.75rem;
  cursor: pointer;
}}
.tab-btn:hover {{ border-color: var(--brass); color: var(--parchment); }}
.tab-btn.active {{
  background: var(--vermillion);
  border-color: var(--vermillion);
  color: var(--ink);
  font-weight: 600;
}}
.tab-panel {{ display: none; }}
.tab-panel.active {{ display: block; }}
.table-scroll {{
  overflow-x: auto;
  margin: 0 0 1.5rem;
}}
table {{
  border-collapse: collapse;
  margin: 0;
  width: 100%;
  background: var(--panel);
  font-family: var(--font-mono);
  font-size: 0.8rem;
}}
th, td {{
  border: 1px solid var(--brass-dim);
  padding: 0.4rem 0.6rem;
  text-align: center;
  color: var(--parchment);
}}
th {{
  background: var(--panel-2);
  color: var(--brass);
  font-weight: 600;
  font-size: 0.7rem;
  letter-spacing: 0.04em;
}}
td.interp {{
  text-align: left;
  max-width: 34ch;
}}
tr.marquee td {{
  box-shadow: inset 0 0 0 2px var(--brass);
}}
.marquee-note {{
  display: block;
  color: var(--muted);
  font-size: 0.76rem;
  margin-top: 0.25rem;
}}
"""

JS = """
function showTab(n) {
  document.querySelectorAll('.tab-btn').forEach(function (btn) {
    btn.classList.toggle('active', btn.dataset.house === String(n));
  });
  document.querySelectorAll('.tab-panel').forEach(function (panel) {
    panel.classList.toggle('active', panel.dataset.house === String(n));
  });
}
"""


def _row_html(result: BhavatBhavamResult) -> str:
    tr_open = '<tr class="marquee">' if result.is_marquee else "<tr>"
    planets = ", ".join(result.planets_present) if result.planets_present else "&mdash;"
    note = f'<span class="marquee-note">{result.marquee_note}</span>' if result.marquee_note else ""
    return (
        f"{tr_open}"
        f"<td>{ordinal(result.offset)}</td>"
        f"<td>{result.derived_house}</td>"
        f"<td>{RASHI_ABBR[result.derived_rashi - 1]}</td>"
        f"<td>{planets}</td>"
        f"<td>{result.lord}</td>"
        f"<td>{result.lord_house}</td>"
        f'<td class="interp">{result.interpretation}{note}</td>'
        f"</tr>"
    )


def _panel_html(base_house: int, results: list[BhavatBhavamResult]) -> str:
    classes = "tab-panel active" if base_house == 1 else "tab-panel"
    header = (
        "<tr><th>Offset</th><th>Derived House</th><th>Sign</th>"
        "<th>Planets</th><th>Lord</th><th>Lord's House</th><th>Interpretation</th></tr>"
    )
    rows = "".join(_row_html(r) for r in results)
    return (
        f'<div class="{classes}" data-house="{base_house}">'
        f'<div class="table-scroll"><table>{header}{rows}</table></div>'
        f"</div>"
    )


def _tab_button_html(base_house: int) -> str:
    classes = "tab-btn active" if base_house == 1 else "tab-btn"
    return (
        f'<button type="button" class="{classes}" data-house="{base_house}" '
        f'onclick="showTab({base_house})">House {base_house}</button>'
    )


def render_report(
    chart: Chart,
    matrix: dict[int, list[BhavatBhavamResult]],
    title: str = "Bhavat Bhavam Report",
) -> str:
    tabs = "".join(_tab_button_html(h) for h in range(1, 13))
    panels = "".join(_panel_html(h, matrix[h]) for h in range(1, 13))
    chart_section = f"<h2>Your Chart</h2>{render_chart_diagram(chart)}"
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        f"<title>{title}</title>\n<style>{CSS}</style>\n</head>\n"
        f'<body>\n<div class="page">\n'
        '<div class="eyebrow">Bhavat Bhavam</div>\n'
        f"<h1>{title}</h1>\n{chart_section}\n"
        "<h2>House-from-House Matrix</h2>\n"
        '<p class="table-caption">Select a base house to see all 12 positions '
        "counted from it as a temporary Lagna. Highlighted rows mark the "
        "classically significant offsets (2nd/6th/11th/12th) or a "
        "specifically named combination.</p>\n"
        f'<div class="tabs">{tabs}</div>\n'
        f"{panels}\n"
        f"</div>\n<script>{JS}</script>\n</body>\n</html>\n"
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_report.py -v`
Expected: PASS (6 passed)

- [ ] **Step 5: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add bhavatbhavam/bhavatbhavam/report.py bhavatbhavam/tests/test_report.py
git commit -m "bhavatbhavam: add tab-switcher report page"
```

---

### Task 7: `server.py`

**Files:**
- Create: `bhavatbhavam/bhavatbhavam/server.py`
- Test: `bhavatbhavam/tests/test_server.py`

**Interfaces:**
- Consumes: `Chart`, `PLANETS`, `NODES` from Task 1's `bhavatbhavam.models`; `generate_form_html` from Task 5's `bhavatbhavam.form`; `compute_full_matrix` from Task 3's `bhavatbhavam.engine`; `render_report` from Task 6's `bhavatbhavam.report`; `THEME_BASE`, `VIEWPORT_META` from Task 4's `bhavatbhavam.theme`.
- Produces:
  - `parse_chart_fields(fields: dict[str, list[str]]) -> tuple[Chart | None, list[str]]`
  - `class BhavatBhavamRequestHandler(BaseHTTPRequestHandler)`
  - `run(port: int = 8000) -> None`

- [ ] **Step 1: Write the failing test**

Write `bhavatbhavam/tests/test_server.py`:

```python
import threading
import urllib.error
import urllib.request
from contextlib import contextmanager
from http.server import HTTPServer
from urllib.parse import urlencode

from bhavatbhavam.server import BhavatBhavamRequestHandler, parse_chart_fields


@contextmanager
def running_server():
    server = HTTPServer(("127.0.0.1", 0), BhavatBhavamRequestHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()


def test_parse_chart_fields_reports_missing_planets():
    fields = {
        "lagna_rashi": ["5"],
        "rashi_5__Su": ["on"],
        "rashi_10__Mo": ["on"],
    }
    chart, missing = parse_chart_fields(fields)
    assert chart is None
    assert set(missing) == {"Ma", "Me", "Ju", "Ve", "Sa"}


def test_parse_chart_fields_builds_chart_when_lagna_and_all_planets_present():
    fields = {
        "lagna_rashi": ["5"],
        "rashi_3__Su": ["on"],
        "rashi_10__Mo": ["on"],
        "rashi_7__Ma": ["on"],
        "rashi_4__Me": ["on"],
        "rashi_1__Ju": ["on"],
        "rashi_4__Ve": ["on"],
        "rashi_1__Sa": ["on"],
        "rashi_2__Ra": ["on"],
    }
    chart, missing = parse_chart_fields(fields)
    assert missing == []
    assert chart.lagna_rashi == 5
    assert chart.planets == {"Su": 3, "Mo": 10, "Ma": 7, "Me": 4, "Ju": 1, "Ve": 4, "Sa": 1}
    assert chart.nodes == {"Ra": 2}


def test_parse_chart_fields_reports_missing_lagna():
    fields = {"rashi_3__Su": ["on"]}
    chart, missing = parse_chart_fields(fields)
    assert chart is None
    assert "Lagna" in missing


def test_get_root_serves_the_input_form():
    with running_server() as base_url:
        with urllib.request.urlopen(f"{base_url}/") as response:
            assert response.status == 200
            body = response.read().decode("utf-8")
            assert "Bhavat Bhavam Chart Input" in body
            assert 'action="/compute"' in body


def test_get_unknown_path_returns_404():
    with running_server() as base_url:
        try:
            urllib.request.urlopen(f"{base_url}/nope")
            assert False, "expected HTTPError"
        except urllib.error.HTTPError as exc:
            assert exc.code == 404


def test_post_compute_with_full_chart_returns_report():
    form_data = {
        "lagna_rashi": "5",
        "rashi_3__Su": "on",
        "rashi_10__Mo": "on",
        "rashi_7__Ma": "on",
        "rashi_4__Me": "on",
        "rashi_1__Ju": "on",
        "rashi_4__Ve": "on",
        "rashi_1__Sa": "on",
    }
    with running_server() as base_url:
        data = urlencode(form_data).encode("utf-8")
        request = urllib.request.Request(f"{base_url}/compute", data=data, method="POST")
        with urllib.request.urlopen(request) as response:
            assert response.status == 200
            body = response.read().decode("utf-8")
            assert "House-from-House Matrix" in body
            assert 'href="/"' in body


def test_post_compute_with_missing_lagna_returns_400_with_error():
    form_data = {"rashi_3__Su": "on"}
    with running_server() as base_url:
        data = urlencode(form_data).encode("utf-8")
        request = urllib.request.Request(f"{base_url}/compute", data=data, method="POST")
        try:
            urllib.request.urlopen(request)
            assert False, "expected HTTPError"
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
            body = exc.read().decode("utf-8")
            assert "Missing placement" in body
            assert "Lagna" in body
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_server.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'bhavatbhavam.server'`

- [ ] **Step 3: Write `bhavatbhavam/bhavatbhavam/server.py`**

```python
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from bhavatbhavam.engine import compute_full_matrix
from bhavatbhavam.form import generate_form_html
from bhavatbhavam.models import Chart, NODES, PLANETS
from bhavatbhavam.report import render_report
from bhavatbhavam.theme import THEME_BASE, VIEWPORT_META


def _message_page(title: str, message_html: str) -> str:
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        f"<title>{title}</title>\n<style>{THEME_BASE}</style>\n</head>\n"
        f'<body>\n<div class="page">\n<h1>{title}</h1>\n{message_html}\n'
        "</div>\n</body>\n</html>\n"
    )


def parse_chart_fields(fields: dict[str, list[str]]) -> tuple[Chart | None, list[str]]:
    """
    fields: output of urllib.parse.parse_qs on a submitted form body.
    Returns (chart, missing). missing lists "Lagna" and/or any of the 7
    planets not placed; Ra/Ke are optional. chart is None when anything
    required is missing.
    """
    lagna_values = fields.get("lagna_rashi")
    lagna_rashi = int(lagna_values[0]) if lagna_values else None

    planets: dict[str, int] = {}
    nodes: dict[str, int] = {}
    for rashi in range(1, 13):
        for planet in PLANETS:
            if fields.get(f"rashi_{rashi}__{planet}"):
                planets[planet] = rashi
        for node in NODES:
            if fields.get(f"rashi_{rashi}__{node}"):
                nodes[node] = rashi

    missing = []
    if lagna_rashi is None:
        missing.append("Lagna")
    missing += [planet for planet in PLANETS if planet not in planets]

    if missing:
        return None, missing

    return Chart(lagna_rashi=lagna_rashi, planets=planets, nodes=nodes), []


class BhavatBhavamRequestHandler(BaseHTTPRequestHandler):
    def _send_html(self, html: str, status: int = 200) -> None:
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/":
            self._send_html(generate_form_html())
        else:
            self._send_html(
                _message_page("404 Not Found", '<p><a href="/" class="btn-ghost">Back to chart</a></p>'),
                status=404,
            )

    def do_POST(self) -> None:
        if self.path != "/compute":
            self._send_html(
                _message_page("404 Not Found", '<p><a href="/" class="btn-ghost">Back to chart</a></p>'),
                status=404,
            )
            return

        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length).decode("utf-8")
        fields = parse_qs(raw_body)

        chart, missing = parse_chart_fields(fields)

        if missing:
            self._send_html(
                _message_page(
                    "Missing placement",
                    f'<p class="error">Please place: {", ".join(missing)}</p>'
                    '<p><a href="/" class="btn-ghost">Back to chart</a></p>',
                ),
                status=400,
            )
            return

        matrix = compute_full_matrix(chart)
        html = render_report(chart, matrix)
        html = html.replace(
            "</div>\n</body>",
            '<p style="margin-top:2rem"><a href="/" class="btn-ghost">New chart</a></p>\n</div>\n</body>',
        )
        self._send_html(html)

    def log_message(self, format: str, *args) -> None:
        pass


def run(port: int = 8000) -> None:
    server = HTTPServer(("127.0.0.1", port), BhavatBhavamRequestHandler)
    print(f"Bhavat Bhavam form running at http://127.0.0.1:{port}/")
    server.serve_forever()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest tests/test_server.py -v`
Expected: PASS (7 passed)

- [ ] **Step 5: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add bhavatbhavam/bhavatbhavam/server.py bhavatbhavam/tests/test_server.py
git commit -m "bhavatbhavam: add HTTP form/compute server"
```

---

### Task 8: Entry-point scripts + READMEs

**Files:**
- Create: `bhavatbhavam/html_report.py`
- Create: `bhavatbhavam/example.py`
- Create: `bhavatbhavam/webapp.py`
- Create: `bhavatbhavam/README.md`
- Modify: `README.md` (repo root)

**Interfaces:**
- Consumes: `Chart` from Task 1's `bhavatbhavam.models`; `compute_bhavat_bhavam`, `compute_full_matrix`, `ordinal` from Task 3's `bhavatbhavam.engine`; `RASHI_ABBR` from Task 1's `bhavatbhavam.models`; `render_report` from Task 6's `bhavatbhavam.report`; `run` from Task 7's `bhavatbhavam.server`.
- Produces: no new importable interfaces — these are terminal entry-point scripts, verified by running them directly (no pytest, matching how `astakavarga/html_report.py`/`example.py`/`webapp.py` are handled today).

- [ ] **Step 1: Write `bhavatbhavam/html_report.py`**

```python
from bhavatbhavam.engine import compute_full_matrix
from bhavatbhavam.models import Chart
from bhavatbhavam.report import render_report

OUTPUT_PATH = "bhavatbhavam_report.html"


def main():
    chart = Chart(
        lagna_rashi=5,
        planets={"Su": 3, "Mo": 10, "Ma": 7, "Me": 4, "Ju": 1, "Ve": 4, "Sa": 1},
        nodes={"Ra": 2, "Ke": 8},
    )

    matrix = compute_full_matrix(chart)
    html = render_report(chart, matrix)

    with open(OUTPUT_PATH, "w") as f:
        f.write(html)

    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run it and verify the output file**

Run:

```bash
cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 html_report.py
```

Expected: prints `Wrote bhavatbhavam_report.html`.

Then verify content:

```bash
grep -c 'tab-btn' /Users/srachuri/learn/astro/astakavarga/bhavatbhavam/bhavatbhavam_report.html
```

Expected: a nonzero count (24 — 12 tab buttons via `_tab_button_html` classes plus 12 `.active`-matched occurrences from CSS/markup overlap is fine; any positive count confirms the tabs rendered).

- [ ] **Step 3: Write `bhavatbhavam/example.py`**

```python
from bhavatbhavam.engine import compute_bhavat_bhavam, ordinal
from bhavatbhavam.models import Chart, RASHI_ABBR

BASE_HOUSE = 5  # edit to inspect a different base house


def main():
    chart = Chart(
        lagna_rashi=5,
        planets={"Su": 3, "Mo": 10, "Ma": 7, "Me": 4, "Ju": 1, "Ve": 4, "Sa": 1},
        nodes={"Ra": 2, "Ke": 8},
    )

    results = compute_bhavat_bhavam(chart, BASE_HOUSE)

    print(f"Bhavat Bhavam from House {BASE_HOUSE}\n")
    for r in results:
        planets = ", ".join(r.planets_present) if r.planets_present else "-"
        marker = " *" if r.is_marquee else ""
        print(
            f"{ordinal(r.offset):>4s} -> House {r.derived_house:>2d} "
            f"({RASHI_ABBR[r.derived_rashi - 1]}){marker}  "
            f"Lord: {r.lord} (House {r.lord_house})  Planets: {planets}"
        )
        print(f"      {r.interpretation}")
        if r.marquee_note:
            print(f"      Note: {r.marquee_note}")

    print("\n* = classically significant offset (2nd/6th/11th/12th) or named combination")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run it and verify output**

Run:

```bash
cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 example.py
```

Expected: first line `Bhavat Bhavam from House 5`, followed by 12 blocks (one per offset), ending with the `* = classically significant...` legend line.

- [ ] **Step 5: Write `bhavatbhavam/webapp.py`**

```python
from bhavatbhavam.server import run

if __name__ == "__main__":
    run()
```

- [ ] **Step 6: Write `bhavatbhavam/README.md`**

```markdown
# Bhavat Bhavam

Computes Bhavat Bhavam ("house from house") for a D1 chart with a real
Lagna: treats every house (1-12) in turn as a temporary Lagna and counts
all 12 positions from it, reporting the derived house, its sign, any
planets occupying it, its lord, the lord's own house, and a templated
interpretation. Classically significant offsets (2nd/6th/11th/12th from
any house) and a handful of specifically named combinations (7th-from-7th,
8th-from-8th, 10th-from-10th, 12th-from-12th) are highlighted.

Requires Python 3.11+ and [pytest](https://pytest.org) (stdlib only
otherwise, no other dependencies).

## Run it as a web form

```
python3 webapp.py
```

Then open `http://127.0.0.1:8000/` in a browser. Mark your Lagna and place
each of the 7 planets (Rahu/Ketu optional) into their rashi, then submit
to see the full house-from-house matrix.

## Generate an HTML report file

```
python3 html_report.py
```

Computes a fixed demo chart (edit the `Chart(...)` call in
[html_report.py](html_report.py) to use your own) and writes the result to
`bhavatbhavam_report.html` in the project root. Open that file in a
browser.

## Run the console example directly

```
python3 example.py
```

Prints one base house's full house-from-house table to the terminal (edit
`BASE_HOUSE` and the `Chart(...)` call in [example.py](example.py) to use
your own).

## Run the tests

```
python3 -m pytest
```
```

- [ ] **Step 7: Update the repo root `README.md`**

Replace the full contents of `/Users/srachuri/learn/astro/astakavarga/README.md` with:

```markdown
# Vedic Astrology Calculators

Three independent, self-contained calculators live in this repo, each in
its own project directory:

- **[astakavarga/](astakavarga/README.md)** — Bhinnashtakavarga
  (classical Parashari Ashtakavarga) for a D1 chart.
- **[shadbala/](shadbala/README.md)** — Shadbala (six-fold planetary
  strength), Bhava Bala, and Ishta/Kashta Phala.
- **[bhavatbhavam/](bhavatbhavam/README.md)** — Bhavat Bhavam ("house
  from house"): a 12×12 matrix showing each house's meaning when treated
  as a temporary Lagna.

Each directory has its own README with run instructions (web form, HTML
report, console example) and its own test suite (`python3 -m pytest`, run
from inside that directory).
```

- [ ] **Step 8: Run the full test suite one more time**

Run: `cd /Users/srachuri/learn/astro/astakavarga/bhavatbhavam && python3 -m pytest -v`
Expected: all tests across `test_models.py`, `test_constants.py`, `test_engine.py`, `test_chart_diagram.py`, `test_form.py`, `test_report.py`, `test_server.py` PASS.

- [ ] **Step 9: Commit**

```bash
cd /Users/srachuri/learn/astro/astakavarga
git add bhavatbhavam/html_report.py bhavatbhavam/example.py bhavatbhavam/webapp.py bhavatbhavam/README.md README.md bhavatbhavam/bhavatbhavam_report.html
git commit -m "bhavatbhavam: add entry-point scripts and project README"
```

---

## Self-Review Notes

- **Spec coverage:** `Chart`/house-rashi conversion (Task 1), `SIGN_LORDS`/`HOUSE_SIGNIFICATIONS`/`POSITIONAL_MEANING`/marquee constants (Task 2), `BhavatBhavamResult`/`compute_bhavat_bhavam`/`compute_full_matrix` (Task 3), theme + real-lagna diamond diagram (Task 4), chart-input form (Task 5), single-page tab-switcher report (Task 6), HTTP server wiring form → report (Task 7), and the three entry-point scripts + READMEs (Task 8) — every section of the design spec has a corresponding task.
- **Placeholder scan:** no TBD/TODO markers; every step has complete, runnable code.
- **Type consistency:** `Chart`, `BhavatBhavamResult`, `PLANETS`/`NODES`/`RASHI_NAMES`/`RASHI_ABBR`, and every constants-table name are used identically (same names, same shapes) across all 8 tasks' Interfaces blocks and code.
- **Out of scope for this pass** (per spec): divisional-chart Bhavat Bhavam, aspect (drishti) analysis on derived houses, and planetary-strength judgment of the derived house's lord — none of that is implemented here, matching the spec.

---

**Plan complete and saved to `docs/superpowers/plans/2026-07-26-bhavatbhavam-implementation.md`.** Two execution options:

**1. Subagent-Driven (recommended)** — I dispatch a fresh subagent per task, review between tasks, fast iteration.

**2. Inline Execution** — Execute tasks in this session using executing-plans, batch execution with checkpoints.

**Which approach?**
