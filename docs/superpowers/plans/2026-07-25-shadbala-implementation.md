# Shadbala Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a self-contained `shadbala/` project that computes all six Shadbala components, Bhava Bala, and Ishta/Kashta Phala for a 7-graha chart, renders the 7 Saptavarga divisional charts, and presents everything as a multi-page, accordion-style HTML report + live web app, matching Ashtakavarga's project layout and visual theme.

**Architecture:** One Python module per bala (pure functions, no I/O), a shared `models.py` for chart/result types, a `report/` sub-package of page-builders that both the static-file writer and the `http.server`-based web app call into, and root-level `webapp.py` / `html_report.py` / `example.py` entry points mirroring `astakavarga/`.

**Tech Stack:** Python 3.11+ stdlib only (`dataclasses`, `datetime`, `math`, `http.server`, `urllib.parse`), pytest for tests. No third-party dependencies, matching Ashtakavarga.

## Global Constraints

- Project lives at `shadbala/` (sibling to `astakavarga/`), fully self-contained: its own package `shadbala/shadbala/`, `tests/`, `webapp.py`, `html_report.py`, `example.py`, `README.md`.
- Shadbala covers exactly 7 grahas: Su, Mo, Ma, Me, Ju, Ve, Sa. Rahu/Ketu are chart-placement-only (never enter bala math).
- All virupa values are `float`; report totals also show rupas (`virupas / 60`).
- Every classical constant table gets a one-line "transcribed from classical texts (BPHS) — verify against your preferred source" comment, matching `astakavarga/astakavarga/constants.py`'s style.
- Every documented simplification (declination without ayanamsa correction, calendar-cyclical Abda/Masa lord approximation, equal-house Bhava madhya, whole-sign Drik Bala, smoothed Chesta Bala curve, fixed-hierarchy Yuddha Bala tiebreak, next-sunrise approximated as sunrise+24h) must appear as a comment in the code AND as visible copy in the report — never silently applied.
- Reuse `astakavarga/astakavarga/theme.py`'s CSS variables and page skeleton conventions (dark indigo/brass theme) by copying and adapting into `shadbala/shadbala/theme.py` — do not import across the two project directories.
- Visual/report work should read as intentional, not templated — reuse the existing brass/indigo aesthetic's spirit but this is a new deliverable, so apply care to hierarchy, spacing, and the new accordion interaction pattern (see Task 14).

---

### Task 1: Project scaffold + core models

**Files:**
- Create: `shadbala/shadbala/__init__.py` (empty)
- Create: `shadbala/shadbala/models.py`
- Test: `shadbala/tests/test_models.py`
- Create: `shadbala/tests/__init__.py` (empty, so pytest can find the package cleanly)

**Interfaces:**
- Produces: `Longitude(rashi, deg=0, min=0, sec=0)` with `.to_decimal_deg() -> float` (0-30, position within the rashi) and `.absolute_deg() -> float` (0-360, position in the full zodiac). `PlanetPosition(longitude, retrograde=False, daily_motion=None)`. `BirthContext(birth_date, birth_time, sunrise, sunset)`. `Chart(lagna, planets, nodes, birth)`. `angular_distance(a_deg, b_deg) -> float` (shorter-arc distance, 0-180). `SubBalaResult(label, inputs, rule, virupas)`. `BalaResult(planet, sub_results, total_virupas)`. `GRAHAS = ["Su","Mo","Ma","Me","Ju","Ve","Sa"]`.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_models.py
from shadbala.models import Longitude, angular_distance, Chart, PlanetPosition, BirthContext, GRAHAS
from datetime import date, time


def test_longitude_to_decimal_deg():
    lon = Longitude(rashi=3, deg=15, min=30, sec=0)  # Gemini 15deg30'
    assert abs(lon.to_decimal_deg() - 15.5) < 1e-9


def test_longitude_absolute_deg():
    lon = Longitude(rashi=3, deg=15, min=30, sec=0)  # 2 full rashis (60deg) + 15.5
    assert abs(lon.absolute_deg() - 75.5) < 1e-9


def test_longitude_defaults_to_zero_dms():
    lon = Longitude(rashi=1)
    assert lon.deg == 0 and lon.min == 0 and lon.sec == 0


def test_angular_distance_shorter_arc():
    assert abs(angular_distance(10, 350) - 20) < 1e-9
    assert abs(angular_distance(0, 180) - 180) < 1e-9
    assert abs(angular_distance(90, 100) - 10) < 1e-9


def test_chart_requires_all_seven_grahas():
    planets = {g: PlanetPosition(longitude=Longitude(rashi=1)) for g in GRAHAS}
    chart = Chart(
        lagna=Longitude(rashi=1),
        planets=planets,
        nodes={},
        birth=BirthContext(
            birth_date=date(2000, 1, 1),
            birth_time=time(12, 0),
            sunrise=time(6, 0),
            sunset=time(18, 0),
        ),
    )
    assert set(chart.planets.keys()) == set(GRAHAS)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_models.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'shadbala.models'` (or similar import error) — `shadbala/shadbala/models.py` doesn't exist yet.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/models.py
"""
Core chart/result types for Shadbala. A Chart holds exact sign+D:M:S
longitude for the Lagna and all 7 grahas (unlike astakavarga.D1Chart,
which only tracks which Kalapurusha-fixed house a planet occupies) --
Shadbala's Uchcha/Dig/Ayana Bala all need precise longitude.
"""

import math
from dataclasses import dataclass, field
from datetime import date, time

GRAHAS = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]
NODES = ["Ra", "Ke"]


@dataclass
class Longitude:
    rashi: int          # 1=Aries .. 12=Pisces
    deg: int = 0         # 0-29, degrees within the rashi
    min: int = 0         # 0-59
    sec: int = 0         # 0-59

    def to_decimal_deg(self) -> float:
        """Position within the rashi, 0-30 degrees."""
        return self.deg + self.min / 60 + self.sec / 3600

    def absolute_deg(self) -> float:
        """Position in the full 360-degree zodiac, 0 = 0 Aries."""
        return (self.rashi - 1) * 30 + self.to_decimal_deg()


def angular_distance(a_deg: float, b_deg: float) -> float:
    """Shorter-arc circular distance between two zodiac positions, 0-180."""
    diff = abs(a_deg - b_deg) % 360
    return min(diff, 360 - diff)


@dataclass
class PlanetPosition:
    longitude: Longitude
    retrograde: bool = False
    daily_motion: Longitude | None = None   # None -> caller falls back to mean motion


@dataclass
class BirthContext:
    birth_date: date
    birth_time: time
    sunrise: time      # birth day's sunrise
    sunset: time        # birth day's sunset


@dataclass
class Chart:
    lagna: Longitude
    planets: dict[str, PlanetPosition]     # all 7 GRAHAS required
    nodes: dict[str, Longitude]              # optional Ra/Ke, display-only
    birth: BirthContext


@dataclass
class SubBalaResult:
    label: str            # e.g. "Uchcha Bala"
    inputs: dict            # raw inputs used, for report rendering
    rule: str               # plain-English rule applied
    virupas: float


@dataclass
class BalaResult:
    planet: str
    sub_results: list[SubBalaResult] = field(default_factory=list)
    total_virupas: float = 0.0
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_models.py -v`
Expected: PASS (5 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/__init__.py shadbala/shadbala/models.py shadbala/tests/__init__.py shadbala/tests/test_models.py
git commit -m "shadbala: add core chart/result models"
```

---

### Task 2: Constants module

**Files:**
- Create: `shadbala/shadbala/constants.py`
- Test: `shadbala/tests/test_constants.py`

**Interfaces:**
- Consumes: `GRAHAS` from `shadbala.models`.
- Produces: `RASHI_LORD`, `EXALTATION_POINT`, `MOOLATRIKONA`, `OWN_SIGNS`, `NATURAL_FRIENDSHIP`, `SAPTAVARGEJA_POINTS`, `DIG_BALA_STRONG_HOUSE`, `NAISARGIKA_BALA`, `TRIBHAGA_LORDS`, `WEEKDAY_LORDS`, `HORA_LORD_SEQUENCE`, `MEAN_DAILY_MOTION`, `MIN_REQUIRED_RUPAS`, `GRAHA_DRISHTI`, `NATURAL_BENEFICS`, `NATURAL_MALEFICS` — all module-level dicts/lists consumed by every later bala module.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_constants.py
from shadbala.constants import (
    RASHI_LORD, EXALTATION_POINT, NAISARGIKA_BALA, MIN_REQUIRED_RUPAS,
    GRAHA_DRISHTI, TRIBHAGA_LORDS, WEEKDAY_LORDS, HORA_LORD_SEQUENCE,
    SAPTAVARGEJA_POINTS, DIG_BALA_STRONG_HOUSE, NATURAL_FRIENDSHIP,
    MEAN_DAILY_MOTION,
)


def test_rashi_lord_covers_all_12_signs():
    assert RASHI_LORD[1] == "Ma"    # Aries
    assert RASHI_LORD[5] == "Su"    # Leo
    assert RASHI_LORD[12] == "Ju"   # Pisces
    assert len(RASHI_LORD) == 12


def test_naisargika_bala_fixed_table():
    assert NAISARGIKA_BALA["Su"] == 60.0
    assert NAISARGIKA_BALA["Sa"] == 8.57
    assert abs(sum(NAISARGIKA_BALA.values()) - 240.0) < 0.1


def test_min_required_rupas():
    assert MIN_REQUIRED_RUPAS["Me"] == 7.0
    assert MIN_REQUIRED_RUPAS["Ju"] == 6.5


def test_graha_drishti_special_aspects():
    assert set(GRAHA_DRISHTI["Su"]) == {7}
    assert set(GRAHA_DRISHTI["Ma"]) == {4, 7, 8}
    assert set(GRAHA_DRISHTI["Ju"]) == {5, 7, 9}
    assert set(GRAHA_DRISHTI["Sa"]) == {3, 7, 10}


def test_tribhaga_lords_have_no_jupiter():
    assert "Ju" not in TRIBHAGA_LORDS["day"]
    assert "Ju" not in TRIBHAGA_LORDS["night"]
    assert len(TRIBHAGA_LORDS["day"]) == 3
    assert len(TRIBHAGA_LORDS["night"]) == 3


def test_weekday_lords_sunday_first():
    assert WEEKDAY_LORDS[0] == "Su"
    assert WEEKDAY_LORDS[6] == "Sa"


def test_hora_lord_sequence_is_chaldean_order():
    assert HORA_LORD_SEQUENCE == ["Sa", "Ju", "Ma", "Su", "Ve", "Me", "Mo"]


def test_exaltation_points():
    assert EXALTATION_POINT["Su"] == (1, 10.0)
    assert EXALTATION_POINT["Sa"] == (7, 20.0)


def test_saptavargeja_points_descending():
    values = [SAPTAVARGEJA_POINTS[k] for k in
              ("moolatrikona", "own", "great_friend", "friend", "neutral", "enemy", "great_enemy")]
    assert values == sorted(values, reverse=True)


def test_dig_bala_strong_house():
    assert DIG_BALA_STRONG_HOUSE["Su"] == 10
    assert DIG_BALA_STRONG_HOUSE["Mo"] == 4
    assert DIG_BALA_STRONG_HOUSE["Me"] == 1
    assert DIG_BALA_STRONG_HOUSE["Sa"] == 7


def test_natural_friendship_is_defined_for_all_grahas():
    for g in ("Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"):
        assert g in NATURAL_FRIENDSHIP
        assert len(NATURAL_FRIENDSHIP[g]) == 6  # every other graha


def test_mean_daily_motion_only_for_five_chesta_planets():
    assert set(MEAN_DAILY_MOTION.keys()) == {"Ma", "Me", "Ju", "Ve", "Sa"}
    assert MEAN_DAILY_MOTION["Sa"] < MEAN_DAILY_MOTION["Mo"] if "Mo" in MEAN_DAILY_MOTION else True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_constants.py -v`
Expected: FAIL — `shadbala/shadbala/constants.py` doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/constants.py
"""
Classical Shadbala reference tables, transcribed from BPHS (Brihat Parashara
Hora Shastra) and standard secondary sources. As with astakavarga's
BAV_TABLES, transcription errors are a real risk -- verify against your
preferred source before relying on results for real chart readings. Several
entries also encode a documented convention where classical texts disagree
(noted inline); see the plan/spec's "Documented simplifications" list.
"""

# Sign lord (rashyadhipati) for each of the 12 rashis.
RASHI_LORD: dict[int, str] = {
    1: "Ma", 2: "Ve", 3: "Me", 4: "Mo", 5: "Su", 6: "Me",
    7: "Ve", 8: "Ma", 9: "Ju", 10: "Sa", 11: "Sa", 12: "Ju",
}

OWN_SIGNS: dict[str, tuple[int, ...]] = {
    "Su": (5,), "Mo": (4,), "Ma": (1, 8), "Me": (3, 6),
    "Ju": (9, 12), "Ve": (2, 7), "Sa": (10, 11),
}

# Deep-exaltation point: (rashi, degree-within-rashi). Debilitation is the
# opposite rashi (+6 mod 12) at the same degree.
EXALTATION_POINT: dict[str, tuple[int, float]] = {
    "Su": (1, 10.0), "Mo": (2, 3.0), "Ma": (10, 28.0), "Me": (6, 15.0),
    "Ju": (4, 5.0), "Ve": (12, 27.0), "Sa": (7, 20.0),
}

# Moolatrikona: (rashi, deg_start, deg_end) -- within this range of its
# moolatrikona rashi, a planet gets the moolatrikona dignity level instead
# of plain "own sign". Beyond this range but still in an OWN_SIGNS rashi,
# it's plain "own".
MOOLATRIKONA: dict[str, tuple[int, float, float]] = {
    "Su": (5, 0.0, 20.0), "Mo": (2, 4.0, 30.0), "Ma": (1, 0.0, 12.0),
    "Me": (6, 16.0, 20.0), "Ju": (9, 0.0, 10.0), "Ve": (7, 0.0, 15.0),
    "Sa": (11, 0.0, 20.0),
}

# Naisargika Maitri (natural/permanent friendship) -- fixed regardless of
# chart. "friend"/"neutral"/"enemy" from the row planet's point of view.
NATURAL_FRIENDSHIP: dict[str, dict[str, str]] = {
    "Su": {"Mo": "friend", "Ma": "friend", "Me": "neutral", "Ju": "friend", "Ve": "enemy", "Sa": "enemy"},
    "Mo": {"Su": "friend", "Ma": "neutral", "Me": "friend", "Ju": "neutral", "Ve": "neutral", "Sa": "neutral"},
    "Ma": {"Su": "friend", "Mo": "friend", "Me": "enemy", "Ju": "friend", "Ve": "neutral", "Sa": "neutral"},
    "Me": {"Su": "friend", "Mo": "enemy", "Ma": "neutral", "Ju": "neutral", "Ve": "friend", "Sa": "neutral"},
    "Ju": {"Su": "friend", "Mo": "friend", "Ma": "friend", "Me": "enemy", "Ve": "enemy", "Sa": "neutral"},
    "Ve": {"Su": "enemy", "Mo": "enemy", "Ma": "neutral", "Me": "friend", "Ju": "neutral", "Sa": "friend"},
    "Sa": {"Su": "enemy", "Mo": "enemy", "Ma": "neutral", "Me": "friend", "Ju": "neutral", "Ve": "friend"},
}

# Saptavargeja Bala: virupa value per compound (Panchadha Maitri) dignity
# level, applied identically across all 7 Saptavarga charts.
SAPTAVARGEJA_POINTS: dict[str, float] = {
    "moolatrikona": 45.0, "own": 30.0, "great_friend": 22.5, "friend": 15.0,
    "neutral": 7.5, "enemy": 3.75, "great_enemy": 1.875,
}

# Dig Bala: the house (whole-sign, counted from the actual Lagna) in which
# each graha reaches its maximum (60 virupa) directional strength. Minimum
# (0 virupa) is the opposite house.
DIG_BALA_STRONG_HOUSE: dict[str, int] = {
    "Su": 10, "Ma": 10, "Mo": 4, "Ve": 4, "Me": 1, "Ju": 1, "Sa": 7,
}

# Naisargika Bala: fixed constants, Su=60 down to Sa=60/7, in classical
# strength order Su > Mo > Ve > Ju > Me > Ma > Sa.
NAISARGIKA_BALA: dict[str, float] = {
    "Su": 60.0, "Mo": 51.43, "Ve": 42.86, "Ju": 34.29, "Me": 25.71, "Ma": 17.14, "Sa": 8.57,
}

# Tribhaga Bala: day is split into 3 equal parts, ruled in order by these
# 3 grahas; same for night. Jupiter is classically absent from both lists.
TRIBHAGA_LORDS: dict[str, list[str]] = {
    "day": ["Me", "Su", "Sa"],
    "night": ["Mo", "Ve", "Ma"],
}

# Weekday lord, Sunday-first (index 0 = Sunday).
WEEKDAY_LORDS: list[str] = ["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]

# Chaldean order used for Hora (planetary-hour) lords: the first hora of
# each day is ruled by that day's Vara lord; subsequent horas cycle through
# this fixed descending order.
HORA_LORD_SEQUENCE: list[str] = ["Sa", "Ju", "Ma", "Su", "Ve", "Me", "Mo"]

# Mean daily motion in degrees/day, for the 5 grahas that get Chesta Bala.
# Su/Mo are excluded -- they have no classical Chesta Bala (see chesta_bala.py).
MEAN_DAILY_MOTION: dict[str, float] = {
    "Ma": 0.5240, "Me": 1.3833, "Ju": 0.0831, "Ve": 1.2000, "Sa": 0.0335,
}

# Minimum required total Shadbala, in rupas, per classical convention.
MIN_REQUIRED_RUPAS: dict[str, float] = {
    "Su": 5.0, "Mo": 6.0, "Ma": 5.0, "Me": 7.0, "Ju": 6.5, "Ve": 5.5, "Sa": 5.0,
}

# Graha Drishti (full-aspect offsets, counted from the aspecting graha's
# own rashi). All 7 grahas cast a 7th-house (opposition) full aspect;
# Mars/Jupiter/Saturn cast additional full aspects.
GRAHA_DRISHTI: dict[str, tuple[int, ...]] = {
    "Su": (7,), "Mo": (7,), "Me": (7,), "Ve": (7,),
    "Ma": (4, 7, 8), "Ju": (5, 7, 9), "Sa": (3, 7, 10),
}

# For Drik Bala's benefic/malefic sign (whole-sign simplification -- see
# the plan's "Documented simplifications" list re: Mercury/Moon's
# conditional nature, treated here as fixed for simplicity).
NATURAL_BENEFICS: tuple[str, ...] = ("Mo", "Me", "Ju", "Ve")
NATURAL_MALEFICS: tuple[str, ...] = ("Su", "Ma", "Sa")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_constants.py -v`
Expected: PASS (12 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/constants.py shadbala/tests/test_constants.py
git commit -m "shadbala: add classical constant tables"
```

---

### Task 3: Vargas (divisional charts)

**Files:**
- Create: `shadbala/shadbala/vargas.py`
- Test: `shadbala/tests/test_vargas.py`

**Interfaces:**
- Consumes: `Longitude` from `shadbala.models`; `RASHI_LORD` from `shadbala.constants` (used later, not here).
- Produces: `VARGAS = ["D1","D2","D3","D7","D9","D12","D30"]`; `varga_rashi(longitude: Longitude, varga: str) -> int` (1-12); `build_varga_chart(chart, varga) -> dict[str, int]` (graha -> varga rashi, for all 7 GRAHAS plus any present nodes).

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_vargas.py
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.vargas import varga_rashi, build_varga_chart
from datetime import date, time


def test_d1_is_identity():
    lon = Longitude(rashi=5, deg=12)
    assert varga_rashi(lon, "D1") == 5


def test_d9_navamsa_movable_sign_starts_from_self():
    # Aries (movable) 0-3:20 -> navamsa 1 = Aries itself
    assert varga_rashi(Longitude(rashi=1, deg=1), "D9") == 1
    # Aries 2nd navamsa (3:20-6:40) -> Taurus
    assert varga_rashi(Longitude(rashi=1, deg=5), "D9") == 2
    # Aries 9th navamsa (26:40-30) -> back to Sagittarius (9th from Aries)
    assert varga_rashi(Longitude(rashi=1, deg=29), "D9") == 9


def test_d9_navamsa_fixed_sign_starts_from_ninth():
    # Taurus (fixed) navamsa 1 starts from the 9th sign from Taurus = Capricorn (10)
    assert varga_rashi(Longitude(rashi=2, deg=1), "D9") == 10


def test_d9_navamsa_dual_sign_starts_from_fifth():
    # Gemini (dual) navamsa 1 starts from the 5th sign from Gemini = Libra (7)
    assert varga_rashi(Longitude(rashi=3, deg=1), "D9") == 7


def test_d3_drekkana_thirds():
    assert varga_rashi(Longitude(rashi=1, deg=5), "D3") == 1    # 1st drekkana -> own rashi
    assert varga_rashi(Longitude(rashi=1, deg=15), "D3") == 5    # 2nd -> 5th from own
    assert varga_rashi(Longitude(rashi=1, deg=25), "D3") == 9    # 3rd -> 9th from own


def test_d12_dwadasamsa_counts_from_own_rashi():
    # Each dwadasamsa is 2.5deg; amsa index = floor(deg_in_sign/2.5); rashi = own + index (mod 12)
    assert varga_rashi(Longitude(rashi=1, deg=0), "D12") == 1
    assert varga_rashi(Longitude(rashi=1, deg=3), "D12") == 2
    assert varga_rashi(Longitude(rashi=1, deg=29), "D12") == 12


def test_d7_saptamsa_odd_even_start():
    # Odd rashi (Aries) starts from itself; even rashi (Taurus) starts from 7th-from
    assert varga_rashi(Longitude(rashi=1, deg=1), "D7") == 1
    assert varga_rashi(Longitude(rashi=2, deg=1), "D7") == 8   # 7th from Taurus = Scorpio(8)


def test_d2_hora_odd_even_split():
    # Odd rashi: 0-15deg -> Sun's hora (Leo=5); 15-30 -> Moon's hora (Cancer=4)
    assert varga_rashi(Longitude(rashi=1, deg=5), "D2") == 5
    assert varga_rashi(Longitude(rashi=1, deg=20), "D2") == 4
    # Even rashi: 0-15deg -> Moon's hora (Cancer=4); 15-30 -> Sun's hora (Leo=5)
    assert varga_rashi(Longitude(rashi=2, deg=5), "D2") == 4
    assert varga_rashi(Longitude(rashi=2, deg=20), "D2") == 5


def test_d30_trimsamsa_odd_rashi_lords():
    # Odd rashi spans (classical): Ma 0-5, Sa 5-10, Ju 10-18, Me 18-25, Ve 25-30
    # -> resulting rashi is that lord's OWN rashi that shares the parity rule;
    # implementation returns the lord's primary own rashi.
    from shadbala.constants import RASHI_LORD
    result_rashi = varga_rashi(Longitude(rashi=1, deg=2), "D30")   # falls in Mars span
    assert RASHI_LORD[result_rashi] == "Ma"


def test_build_varga_chart_covers_all_grahas():
    planets = {g: PlanetPosition(longitude=Longitude(rashi=((i % 12) + 1))) for i, g in enumerate(GRAHAS)}
    chart = Chart(
        lagna=Longitude(rashi=1), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(12, 0), time(6, 0), time(18, 0)),
    )
    result = build_varga_chart(chart, "D9")
    assert set(result.keys()) == set(GRAHAS)
    assert all(1 <= r <= 12 for r in result.values())
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_vargas.py -v`
Expected: FAIL — `shadbala/shadbala/vargas.py` doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/vargas.py
"""
Saptavarga (7 classical divisional charts) computation, per standard
Parashari formulas. Each function maps a D1 longitude to a varga rashi
(1-12); classical references (BPHS) are cited per-function. As with all
transcribed classical rules in this project, verify against your
preferred source before relying on results for real chart readings.
"""

from shadbala.models import Longitude

VARGAS = ["D1", "D2", "D3", "D7", "D9", "D12", "D30"]

MOVABLE = (1, 4, 7, 10)   # Aries, Cancer, Libra, Capricorn
FIXED = (2, 5, 8, 11)      # Taurus, Leo, Scorpio, Aquarius
DUAL = (3, 6, 9, 12)        # Gemini, Virgo, Sagittarius, Pisces


def _offset_rashi(start_rashi: int, offset: int) -> int:
    """offset=0 -> start_rashi itself, offset=1 -> next rashi, etc, wrapping 1-12."""
    return ((start_rashi - 1 + offset) % 12) + 1


def _d1(lon: Longitude) -> int:
    return lon.rashi


def _d2_hora(lon: Longitude) -> int:
    deg = lon.to_decimal_deg()
    odd = lon.rashi % 2 == 1
    first_half = deg < 15
    # Odd rashi: 1st half -> Sun's hora (Leo=5), 2nd half -> Moon's hora (Cancer=4).
    # Even rashi: reversed.
    if odd:
        return 5 if first_half else 4
    return 4 if first_half else 5


def _d3_drekkana(lon: Longitude) -> int:
    deg = lon.to_decimal_deg()
    third = int(deg // 10)  # 0, 1, or 2
    return _offset_rashi(lon.rashi, third * 4)  # 1st->own(+0), 2nd->5th-from(+4), 3rd->9th-from(+8)


def _d7_saptamsa(lon: Longitude) -> int:
    deg = lon.to_decimal_deg()
    amsa = int(deg // (30 / 7))  # 0-6
    start = lon.rashi if lon.rashi % 2 == 1 else _offset_rashi(lon.rashi, 6)
    return _offset_rashi(start, amsa)


def _d9_navamsa(lon: Longitude) -> int:
    deg = lon.to_decimal_deg()
    amsa = int(deg // (30 / 9))  # 0-8
    if lon.rashi in MOVABLE:
        start = lon.rashi
    elif lon.rashi in FIXED:
        start = _offset_rashi(lon.rashi, 8)   # 9th-from
    else:
        start = _offset_rashi(lon.rashi, 4)    # 5th-from
    return _offset_rashi(start, amsa)


def _d12_dwadasamsa(lon: Longitude) -> int:
    deg = lon.to_decimal_deg()
    amsa = int(deg // 2.5)   # 0-11
    return _offset_rashi(lon.rashi, amsa)


# D30 Trimsamsa: unequal spans per classical lord table, odd vs even rashi.
_D30_ODD_SPANS = [("Ma", 0, 5), ("Sa", 5, 10), ("Ju", 10, 18), ("Me", 18, 25), ("Ve", 25, 30)]
_D30_EVEN_SPANS = [("Ve", 0, 5), ("Me", 5, 12), ("Ju", 12, 20), ("Sa", 20, 25), ("Ma", 25, 30)]


def _d30_trimsamsa(lon: Longitude) -> int:
    from shadbala.constants import OWN_SIGNS
    deg = lon.to_decimal_deg()
    spans = _D30_ODD_SPANS if lon.rashi % 2 == 1 else _D30_EVEN_SPANS
    for lord, start, end in spans:
        if start <= deg < end or (end == 30 and deg == 30):
            return OWN_SIGNS[lord][0]
    return OWN_SIGNS[spans[-1][0]][0]


_VARGA_FUNCS = {
    "D1": _d1, "D2": _d2_hora, "D3": _d3_drekkana, "D7": _d7_saptamsa,
    "D9": _d9_navamsa, "D12": _d12_dwadasamsa, "D30": _d30_trimsamsa,
}


def varga_rashi(longitude: Longitude, varga: str) -> int:
    return _VARGA_FUNCS[varga](longitude)


def build_varga_chart(chart, varga: str) -> dict[str, int]:
    result = {g: varga_rashi(pos.longitude, varga) for g, pos in chart.planets.items()}
    for node, lon in chart.nodes.items():
        result[node] = varga_rashi(lon, varga)
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_vargas.py -v`
Expected: PASS (9 tests). If `test_d30_trimsamsa_odd_rashi_lords` fails, double check `_D30_ODD_SPANS` covers `deg=2` under the Mars span (0-5) -- it should.

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/vargas.py shadbala/tests/test_vargas.py
git commit -m "shadbala: add Saptavarga divisional chart computation"
```

---

### Task 4: Theme + South Indian diagram (shared visual components)

**Files:**
- Create: `shadbala/shadbala/theme.py`
- Create: `shadbala/shadbala/chart_diagram.py`
- Test: `shadbala/tests/test_chart_diagram.py`

**Interfaces:**
- Produces: `THEME_BASE` (CSS string), `VIEWPORT_META` (from `theme.py`); `HOUSE_GRID_POS`, `render_south_indian_diagram(rashi_occupants: dict[int, list[str]], lagna_rashi: int | None, title: str) -> str` (from `chart_diagram.py`).

`render_south_indian_diagram` generalizes astakavarga's diagram: the 12 diamond cells are always positioned by **rashi** (Pisces top-left, proceeding clockwise -- the classical South Indian fixed layout), independent of Lagna. When `lagna_rashi` is given (D1 only), the cell for that rashi additionally shows a "Lagna / House 1" badge and every other cell shows its whole-sign house number (`((rashi - lagna_rashi) % 12) + 1`). When `lagna_rashi` is `None` (D2-D30 vargas, which don't carry their own house-numbering in this tool), cells show only the rashi name.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_chart_diagram.py
from shadbala.chart_diagram import render_south_indian_diagram


def test_renders_all_12_rashi_cells():
    html = render_south_indian_diagram(rashi_occupants={1: ["Su"]}, lagna_rashi=1, title="D1")
    for rashi_name in ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
                       "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"):
        assert rashi_name in html


def test_shows_occupant_badge():
    html = render_south_indian_diagram(rashi_occupants={5: ["Su", "Ma"]}, lagna_rashi=1, title="D1")
    assert "Su" in html and "Ma" in html


def test_shows_house_numbers_when_lagna_given():
    html = render_south_indian_diagram(rashi_occupants={}, lagna_rashi=3, title="D1")
    assert "House 1" in html   # rashi 3 itself
    assert "House 12" in html  # rashi 2, one before lagna


def test_omits_house_numbers_when_lagna_is_none():
    html = render_south_indian_diagram(rashi_occupants={}, lagna_rashi=None, title="D9")
    assert "House" not in html
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_chart_diagram.py -v`
Expected: FAIL — `shadbala/shadbala/chart_diagram.py` doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/theme.py
"""
Shared visual theme for the Shadbala web pages. Adapted independently from
astakavarga's theme (same brass-on-indigo spirit, copied rather than
imported so each project directory stays self-contained) with an added
accordion interaction pattern for the multi-page bala breakdowns.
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
  background: radial-gradient(ellipse at top, rgba(198,161,91,0.07), transparent 55%), var(--ink);
  color: var(--parchment);
  font-family: var(--font-body);
  margin: 0;
  padding: 0 0 4rem;
  line-height: 1.5;
}}
.page {{ max-width: 960px; margin: 0 auto; padding: 0 1.5rem 2rem; }}
a {{ color: var(--brass); }}
::selection {{ background: var(--vermillion); color: var(--ink); }}
:focus-visible {{ outline: 2px solid var(--vermillion); outline-offset: 2px; border-radius: 2px; }}
.eyebrow {{
  font-family: var(--font-mono); font-size: 0.72rem; letter-spacing: 0.22em;
  text-transform: uppercase; color: var(--brass); margin: 0 0 0.6rem;
}}
h1 {{ font-family: var(--font-display); font-weight: 400; font-size: 2.2rem; margin: 0 0 0.75rem; color: var(--parchment); }}
h2 {{
  font-family: var(--font-display); font-weight: 400; font-size: 1.4rem; color: var(--parchment);
  margin: 2.5rem 0 0.9rem; padding-bottom: 0.5rem; border-bottom: 1px solid var(--brass-dim);
}}
p.hint {{ color: var(--muted); max-width: 68ch; margin: 0 0 2rem; font-size: 0.95rem; }}
.btn {{
  font-family: var(--font-body); font-weight: 600; font-size: 0.95rem; color: var(--ink);
  background: var(--vermillion); border: none; border-radius: 3px; padding: 0.65rem 1.4rem;
  cursor: pointer; transition: box-shadow 0.15s ease;
}}
.btn:hover {{ box-shadow: 0 0 0 3px rgba(214,87,46,0.25); }}
.btn-ghost {{
  display: inline-block; font-size: 0.85rem; color: var(--brass); text-decoration: none;
  border: 1px solid var(--brass-dim); border-radius: 3px; padding: 0.4rem 0.85rem;
  transition: border-color 0.15s ease, color 0.15s ease;
}}
.btn-ghost:hover {{ border-color: var(--brass); color: var(--parchment); }}
.error {{ color: var(--vermillion); font-weight: 600; }}
.table-scroll {{ overflow-x: auto; margin: 0 0 1.5rem; }}
table {{ border-collapse: collapse; margin: 0; background: var(--panel); font-family: var(--font-mono); font-size: 0.85rem; }}
th, td {{ border: 1px solid var(--brass-dim); padding: 0.4rem 0.65rem; text-align: center; color: var(--parchment); }}
th {{ background: var(--panel-2); color: var(--brass); font-weight: 600; font-size: 0.72rem; letter-spacing: 0.04em; }}
td.row-label {{ background: var(--panel-2); color: var(--brass); font-weight: 600; }}
td.total {{ font-weight: 700; color: var(--ink); background: var(--brass); }}
td.pass {{ color: #7bc27a; font-weight: 600; }}
td.fail {{ color: var(--vermillion); font-weight: 600; }}
@media (prefers-reduced-motion: reduce) {{ * {{ transition: none !important; animation: none !important; }} }}
"""
```

```python
# shadbala/shadbala/chart_diagram.py
"""
Read-only South Indian diamond diagram for a chart's rashi placements.
Unlike astakavarga's Kalapurusha-fixed diagram (house N always == rashi N),
Shadbala's D1 uses the actual Lagna, so this version separates the fixed
rashi-to-cell mapping (always the same diamond layout) from the optional
whole-sign house-number overlay computed from a real lagna_rashi.
"""

RASHI_NAMES = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

# Fixed South Indian diamond layout: rashi -> (row, col), same physical
# arrangement regardless of Lagna. Pisces top-left, proceeding clockwise.
HOUSE_GRID_POS = {
    12: (1, 1), 1: (1, 2), 2: (1, 3), 3: (1, 4),
    11: (2, 1), 4: (2, 4),
    10: (3, 1), 5: (3, 4),
    9: (4, 1), 8: (4, 2), 7: (4, 3), 6: (4, 4),
}

HOUSE_POSITION_CSS = "\n".join(
    f".r-{rashi} {{ grid-column: {col}; grid-row: {row}; }}"
    for rashi, (row, col) in HOUSE_GRID_POS.items()
)

CSS = f"""
.chart-diagram {{
  display: grid; grid-template-columns: repeat(4, 1fr); grid-template-rows: repeat(4, minmax(88px, auto));
  gap: 3px; background: var(--brass-dim); border: 1px solid var(--brass-dim); border-radius: 4px;
  padding: 3px; margin: 0 0 1.5rem;
}}
.chart-diagram .cell {{ background: var(--panel); padding: 0.45rem 0.5rem 0.55rem; min-width: 0; }}
{HOUSE_POSITION_CSS}
.chart-diagram .center-panel {{
  grid-column: 2 / 4; grid-row: 2 / 4; background: var(--panel-2);
  display: flex; align-items: center; justify-content: center;
}}
.chart-diagram .center-mark {{ font-family: var(--font-display); color: var(--brass); font-size: 1.4rem; letter-spacing: 0.3em; }}
.cell-label {{ font-family: var(--font-mono); font-size: 0.65rem; letter-spacing: 0.05em; color: var(--brass); margin: 0 0 0.3rem; }}
.cell-label .house-note {{ display: block; color: var(--muted); font-weight: 400; }}
.badges {{ display: flex; flex-wrap: wrap; gap: 0.2rem; }}
.badge {{
  font-family: var(--font-mono); font-size: 0.68rem; padding: 0.1rem 0.35rem; border-radius: 2px;
  border: 1px solid var(--brass-dim); color: var(--muted);
}}
.badge.filled {{ background: var(--vermillion); border-color: var(--vermillion); color: var(--ink); font-weight: 600; }}
@media (max-width: 640px) {{
  .chart-diagram {{ grid-template-columns: 1fr; grid-template-rows: none; }}
  .chart-diagram .cell {{ grid-column: auto; grid-row: auto; }}
  .chart-diagram .center-panel {{ order: -1; }}
}}
"""


def _cell_html(rashi: int, occupants: list[str], lagna_rashi: int | None) -> str:
    rashi_name = RASHI_NAMES[rashi - 1]
    house_note = ""
    if lagna_rashi is not None:
        house_number = ((rashi - lagna_rashi) % 12) + 1
        label = "Lagna / House 1" if house_number == 1 else f"House {house_number}"
        house_note = f'<span class="house-note">{label}</span>'
    badges = "".join(f'<span class="badge filled">{p}</span>' for p in occupants)
    if not badges:
        badges = '<span class="badge">&mdash;</span>'
    return (
        f'<div class="cell r-{rashi}">'
        f'<div class="cell-label">{rashi_name}{house_note}</div>'
        f'<div class="badges">{badges}</div>'
        f"</div>"
    )


def render_south_indian_diagram(
    rashi_occupants: dict[int, list[str]], lagna_rashi: int | None, title: str
) -> str:
    cells = "".join(
        _cell_html(rashi, rashi_occupants.get(rashi, []), lagna_rashi) for rashi in range(1, 13)
    )
    center = f'<div class="cell center-panel"><div class="center-mark">{title}</div></div>'
    return f'<div class="chart-diagram">{cells}{center}</div>'
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_chart_diagram.py -v`
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/theme.py shadbala/shadbala/chart_diagram.py shadbala/tests/test_chart_diagram.py
git commit -m "shadbala: add shared theme and South Indian diagram renderer"
```

---

### Task 5: Naisargika Bala

**Files:**
- Create: `shadbala/shadbala/naisargika_bala.py`
- Test: `shadbala/tests/test_naisargika_bala.py`

**Interfaces:**
- Consumes: `NAISARGIKA_BALA` from `shadbala.constants`; `GRAHAS`, `BalaResult`, `SubBalaResult` from `shadbala.models`.
- Produces: `compute_naisargika_bala() -> dict[str, BalaResult]`.

- [ ] **Step 1: Write the failing test**

```python
# shadbala/tests/test_naisargika_bala.py
from shadbala.naisargika_bala import compute_naisargika_bala
from shadbala.models import GRAHAS


def test_naisargika_bala_matches_fixed_constants():
    result = compute_naisargika_bala()
    assert set(result.keys()) == set(GRAHAS)
    assert result["Su"].total_virupas == 60.0
    assert result["Sa"].total_virupas == 8.57
    assert result["Su"].sub_results[0].label == "Naisargika Bala"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd shadbala && python3 -m pytest tests/test_naisargika_bala.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/naisargika_bala.py
"""Naisargika Bala: fixed classical constants, independent of any chart."""

from shadbala.constants import NAISARGIKA_BALA
from shadbala.models import GRAHAS, BalaResult, SubBalaResult


def compute_naisargika_bala() -> dict[str, BalaResult]:
    result = {}
    for graha in GRAHAS:
        value = NAISARGIKA_BALA[graha]
        sub = SubBalaResult(
            label="Naisargika Bala",
            inputs={"graha": graha},
            rule="Fixed classical constant, independent of the chart.",
            virupas=value,
        )
        result[graha] = BalaResult(planet=graha, sub_results=[sub], total_virupas=value)
    return result
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd shadbala && python3 -m pytest tests/test_naisargika_bala.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/naisargika_bala.py shadbala/tests/test_naisargika_bala.py
git commit -m "shadbala: add Naisargika Bala"
```

---

### Task 6: Sthana Bala (Uchcha, Saptavargeja, Ojayugma, Kendradi, Drekkana)

**Files:**
- Create: `shadbala/shadbala/sthana_bala.py`
- Test: `shadbala/tests/test_sthana_bala.py`

**Interfaces:**
- Consumes: `Longitude`, `Chart`, `angular_distance`, `BalaResult`, `SubBalaResult`, `GRAHAS` from `shadbala.models`; `EXALTATION_POINT`, `MOOLATRIKONA`, `OWN_SIGNS`, `RASHI_LORD`, `NATURAL_FRIENDSHIP`, `SAPTAVARGEJA_POINTS` from `shadbala.constants`; `VARGAS`, `varga_rashi` from `shadbala.vargas`.
- Produces: `compound_relationship(graha, other, chart) -> str` (Panchadha Maitri dignity level); `compute_sthana_bala(chart) -> dict[str, BalaResult]`.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_sthana_bala.py
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.sthana_bala import compound_relationship, compute_sthana_bala
from datetime import date, time


def _chart(planet_rashis: dict[str, int], lagna_rashi: int = 1) -> Chart:
    planets = {g: PlanetPosition(longitude=Longitude(rashi=planet_rashis.get(g, 1))) for g in GRAHAS}
    return Chart(
        lagna=Longitude(rashi=lagna_rashi), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(12, 0), time(6, 0), time(18, 0)),
    )


def test_uchcha_bala_max_at_exact_exaltation():
    chart = _chart({"Su": 1})  # Su exalted at Aries 10deg; put it exactly there below
    chart.planets["Su"].longitude = Longitude(rashi=1, deg=10)
    result = compute_sthana_bala(chart)
    uchcha = next(s for s in result["Su"].sub_results if s.label == "Uchcha Bala")
    assert abs(uchcha.virupas - 60.0) < 0.01


def test_uchcha_bala_zero_at_exact_debilitation():
    chart = _chart({"Su": 7})  # Su debilitated at Libra 10deg (exaltation rashi + 6)
    chart.planets["Su"].longitude = Longitude(rashi=7, deg=10)
    result = compute_sthana_bala(chart)
    uchcha = next(s for s in result["Su"].sub_results if s.label == "Uchcha Bala")
    assert abs(uchcha.virupas - 0.0) < 0.01


def test_kendradi_bala_kendra_house_gets_60():
    # Lagna rashi 1, Su in rashi 1 -> house 1 (kendra)
    chart = _chart({"Su": 1}, lagna_rashi=1)
    result = compute_sthana_bala(chart)
    kendradi = next(s for s in result["Su"].sub_results if s.label == "Kendradi Bala")
    assert kendradi.virupas == 60.0


def test_kendradi_bala_panapara_house_gets_30():
    # Lagna rashi 1, Su in rashi 2 -> house 2 (panapara)
    chart = _chart({"Su": 2}, lagna_rashi=1)
    result = compute_sthana_bala(chart)
    kendradi = next(s for s in result["Su"].sub_results if s.label == "Kendradi Bala")
    assert kendradi.virupas == 30.0


def test_drekkana_bala_male_graha_first_third():
    # Su (male) in its own rashi's 1st drekkana (0-10deg) -> 15 virupa
    chart = _chart({"Su": 5})
    chart.planets["Su"].longitude = Longitude(rashi=5, deg=5)
    result = compute_sthana_bala(chart)
    drekkana = next(s for s in result["Su"].sub_results if s.label == "Drekkana Bala")
    assert drekkana.virupas == 15.0


def test_drekkana_bala_male_graha_third_third_gets_zero():
    chart = _chart({"Su": 5})
    chart.planets["Su"].longitude = Longitude(rashi=5, deg=25)
    result = compute_sthana_bala(chart)
    drekkana = next(s for s in result["Su"].sub_results if s.label == "Drekkana Bala")
    assert drekkana.virupas == 0.0


def test_ojayugma_bala_male_graha_odd_rashi_full():
    # Su (male) in odd rashi (Aries=1) -> 15 for rasi part; navamsa also odd -> +15 = 30
    chart = _chart({"Su": 1})
    chart.planets["Su"].longitude = Longitude(rashi=1, deg=1)  # D9 navamsa 1 of Aries = Aries (odd)
    result = compute_sthana_bala(chart)
    oja = next(s for s in result["Su"].sub_results if s.label == "Ojayugma Bala")
    assert oja.virupas == 30.0


def test_compound_relationship_own_sign_is_not_a_friendship_category():
    chart = _chart({"Su": 5, "Ma": 1})  # Su in own sign Leo
    rel = compound_relationship("Su", "Ma", chart)
    assert rel in ("great_friend", "friend", "neutral", "enemy", "great_enemy")


def test_sthana_bala_totals_are_sum_of_subresults():
    chart = _chart({g: i + 1 for i, g in enumerate(GRAHAS)})
    result = compute_sthana_bala(chart)
    for graha in GRAHAS:
        assert abs(result[graha].total_virupas - sum(s.virupas for s in result[graha].sub_results)) < 1e-9
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_sthana_bala.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/sthana_bala.py
"""
Sthana Bala ("positional strength"): Uchcha + Saptavargeja + Ojayugmarasyamsa
+ Kendradi + Drekkana Bala. Formulas transcribed from BPHS Ch 27 -- verify
against your preferred source.

Documented simplification: Saptavargeja Bala's compound (Panchadha Maitri)
relationship is computed once from the D1 (rashi) chart's temporal
positions and then applied uniformly to every one of the 7 varga charts,
rather than recomputing temporal friendship separately per varga.
"""

from shadbala.constants import (
    EXALTATION_POINT, MOOLATRIKONA, OWN_SIGNS, RASHI_LORD, NATURAL_FRIENDSHIP,
    SAPTAVARGEJA_POINTS,
)
from shadbala.models import GRAHAS, BalaResult, SubBalaResult, angular_distance
from shadbala.vargas import VARGAS, varga_rashi

MALE = ("Su", "Ma", "Ju")
FEMALE = ("Mo", "Ve")
NEUTER = ("Me", "Sa")

_COMPOUND_TABLE = {
    ("friend", "friend"): "great_friend", ("friend", "neutral"): "friend", ("friend", "enemy"): "neutral",
    ("neutral", "friend"): "friend", ("neutral", "neutral"): "neutral", ("neutral", "enemy"): "enemy",
    ("enemy", "friend"): "neutral", ("enemy", "neutral"): "enemy", ("enemy", "enemy"): "great_enemy",
}


def _temporal_friendship(from_rashi: int, to_rashi: int) -> str:
    offset = ((to_rashi - from_rashi) % 12) + 1   # 1-12
    return "friend" if offset in (2, 3, 4, 10, 11, 12) else "enemy"


def compound_relationship(graha: str, other: str, chart) -> str:
    natural = NATURAL_FRIENDSHIP[graha][other]
    from_rashi = chart.planets[graha].longitude.rashi
    to_rashi = chart.planets[other].longitude.rashi
    temporal = _temporal_friendship(from_rashi, to_rashi)
    return _COMPOUND_TABLE[(natural, temporal)]


def _dignity_in_varga(graha: str, varga_rashi_num: int, chart, degree_in_d1: float | None) -> str:
    lord = RASHI_LORD[varga_rashi_num]
    if lord == graha:
        if degree_in_d1 is not None and graha in MOOLATRIKONA:
            mool_rashi, start, end = MOOLATRIKONA[graha]
            if varga_rashi_num == mool_rashi and start <= degree_in_d1 < end:
                return "moolatrikona"
        return "own"
    return compound_relationship(graha, lord, chart)


def _uchcha_bala(graha: str, longitude) -> SubBalaResult:
    exalt_rashi, exalt_deg = EXALTATION_POINT[graha]
    exalt_abs = (exalt_rashi - 1) * 30 + exalt_deg
    dist = angular_distance(longitude.absolute_deg(), exalt_abs)
    value = 60.0 * (1 - dist / 180)
    return SubBalaResult(
        label="Uchcha Bala",
        inputs={"longitude_deg": longitude.absolute_deg(), "exaltation_deg": exalt_abs},
        rule="60 * (1 - angular_distance_from_exact_exaltation / 180).",
        virupas=round(value, 4),
    )


def _saptavargeja_bala(graha: str, chart) -> SubBalaResult:
    total = 0.0
    breakdown = {}
    d1_deg = chart.planets[graha].longitude.to_decimal_deg()
    for varga in VARGAS:
        v_rashi = varga_rashi(chart.planets[graha].longitude, varga)
        degree_for_mool = d1_deg if varga == "D1" else None
        dignity = _dignity_in_varga(graha, v_rashi, chart, degree_for_mool)
        points = SAPTAVARGEJA_POINTS[dignity]
        breakdown[varga] = f"{dignity} ({points})"
        total += points
    return SubBalaResult(
        label="Saptavargeja Bala",
        inputs={"per_varga_dignity": breakdown},
        rule="Sum of dignity points (moolatrikona=45 .. great_enemy=1.875) across all 7 Saptavarga charts.",
        virupas=round(total, 4),
    )


def _ojayugma_bala(graha: str, chart) -> SubBalaResult:
    rashi = chart.planets[graha].longitude.rashi
    navamsa_rashi = varga_rashi(chart.planets[graha].longitude, "D9")
    rashi_odd = rashi % 2 == 1
    navamsa_odd = navamsa_rashi % 2 == 1
    if graha in NEUTER:
        value = 30.0
        rule = "Neuter graha (Me/Sa): always full 15+15 regardless of odd/even placement."
    elif graha in MALE:
        value = (15.0 if rashi_odd else 0.0) + (15.0 if navamsa_odd else 0.0)
        rule = "Male graha: +15 for odd rasi, +15 for odd navamsa."
    else:  # FEMALE
        value = (15.0 if not rashi_odd else 0.0) + (15.0 if not navamsa_odd else 0.0)
        rule = "Female graha: +15 for even rasi, +15 for even navamsa."
    return SubBalaResult(
        label="Ojayugma Bala",
        inputs={"rashi": rashi, "navamsa_rashi": navamsa_rashi},
        rule=rule,
        virupas=value,
    )


def _kendradi_bala(graha: str, chart) -> SubBalaResult:
    rashi = chart.planets[graha].longitude.rashi
    lagna_rashi = chart.lagna.rashi
    house = ((rashi - lagna_rashi) % 12) + 1
    if house in (1, 4, 7, 10):
        value, kind = 60.0, "Kendra"
    elif house in (2, 5, 8, 11):
        value, kind = 30.0, "Panapara"
    else:
        value, kind = 15.0, "Apoklima"
    return SubBalaResult(
        label="Kendradi Bala",
        inputs={"house_from_lagna": house},
        rule=f"House {house} is {kind}: Kendra=60, Panapara=30, Apoklima=15.",
        virupas=value,
    )


def _drekkana_bala(graha: str, longitude) -> SubBalaResult:
    deg = longitude.to_decimal_deg()
    third = int(deg // 10)   # 0, 1, 2
    if graha in MALE:
        value = 15.0 if third == 0 else 0.0
    elif graha in FEMALE:
        value = 15.0 if third == 1 else 0.0
    else:
        value = 15.0 if third == 2 else 0.0
    return SubBalaResult(
        label="Drekkana Bala",
        inputs={"degree_in_rashi": deg, "drekkana_third": third + 1},
        rule="Male gets 15 in 1st drekkana, female in 2nd, neuter in 3rd; else 0.",
        virupas=value,
    )


def compute_sthana_bala(chart) -> dict[str, BalaResult]:
    result = {}
    for graha in GRAHAS:
        longitude = chart.planets[graha].longitude
        subs = [
            _uchcha_bala(graha, longitude),
            _saptavargeja_bala(graha, chart),
            _ojayugma_bala(graha, chart),
            _kendradi_bala(graha, chart),
            _drekkana_bala(graha, longitude),
        ]
        result[graha] = BalaResult(planet=graha, sub_results=subs, total_virupas=round(sum(s.virupas for s in subs), 4))
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_sthana_bala.py -v`
Expected: PASS (9 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/sthana_bala.py shadbala/tests/test_sthana_bala.py
git commit -m "shadbala: add Sthana Bala (Uchcha/Saptavargeja/Ojayugma/Kendradi/Drekkana)"
```

---

### Task 7: Dig Bala

**Files:**
- Create: `shadbala/shadbala/dig_bala.py`
- Test: `shadbala/tests/test_dig_bala.py`

**Interfaces:**
- Consumes: `DIG_BALA_STRONG_HOUSE` from `shadbala.constants`; `GRAHAS`, `BalaResult`, `SubBalaResult`, `angular_distance` from `shadbala.models`.
- Produces: `compute_dig_bala(chart) -> dict[str, BalaResult]`.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_dig_bala.py
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.dig_bala import compute_dig_bala
from datetime import date, time


def _chart(su_rashi: int, lagna_rashi: int = 1) -> Chart:
    planets = {g: PlanetPosition(longitude=Longitude(rashi=1)) for g in GRAHAS}
    planets["Su"] = PlanetPosition(longitude=Longitude(rashi=su_rashi, deg=0))
    return Chart(
        lagna=Longitude(rashi=lagna_rashi, deg=0), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(12, 0), time(6, 0), time(18, 0)),
    )


def test_dig_bala_max_at_strong_house_cusp():
    # Su strong in 10th house from Lagna; lagna=1 -> 10th house cusp is rashi 10, deg 0
    chart = _chart(su_rashi=10, lagna_rashi=1)
    result = compute_dig_bala(chart)
    assert abs(result["Su"].total_virupas - 60.0) < 0.5


def test_dig_bala_min_at_opposite_house_cusp():
    # Opposite of 10th house is the 4th house -> rashi 4
    chart = _chart(su_rashi=4, lagna_rashi=1)
    result = compute_dig_bala(chart)
    assert abs(result["Su"].total_virupas - 0.0) < 0.5


def test_dig_bala_covers_all_grahas():
    chart = _chart(su_rashi=10, lagna_rashi=1)
    result = compute_dig_bala(chart)
    assert set(result.keys()) == set(GRAHAS)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_dig_bala.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/dig_bala.py
"""
Dig Bala ("directional strength"): each graha peaks at 60 virupa in its
classical strong house (whole-sign, counted from the actual Lagna) and
falls linearly to 0 at the opposite house. Su/Ma -> 10th, Mo/Ve -> 4th,
Me/Ju -> 1st, Sa -> 7th. Formula transcribed from BPHS -- verify against
your preferred source.
"""

from shadbala.constants import DIG_BALA_STRONG_HOUSE
from shadbala.models import GRAHAS, BalaResult, SubBalaResult, angular_distance


def compute_dig_bala(chart) -> dict[str, BalaResult]:
    lagna_abs = chart.lagna.absolute_deg()
    result = {}
    for graha in GRAHAS:
        strong_house = DIG_BALA_STRONG_HOUSE[graha]
        strong_point = (lagna_abs + (strong_house - 1) * 30) % 360
        planet_abs = chart.planets[graha].longitude.absolute_deg()
        dist = angular_distance(planet_abs, strong_point)
        value = round(60.0 * (1 - dist / 180), 4)
        sub = SubBalaResult(
            label="Dig Bala",
            inputs={"planet_deg": planet_abs, "strong_house": strong_house, "strong_point_deg": strong_point},
            rule=f"Peaks at 60 virupa in house {strong_house} (this graha's classical strong house), 0 at the opposite house.",
            virupas=value,
        )
        result[graha] = BalaResult(planet=graha, sub_results=[sub], total_virupas=value)
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_dig_bala.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/dig_bala.py shadbala/tests/test_dig_bala.py
git commit -m "shadbala: add Dig Bala"
```

---

### Task 8: Kala Bala (Nathonnatha, Paksha, Tribhaga, Abda/Masa/Vara/Hora, Ayana, Yuddha)

**Files:**
- Create: `shadbala/shadbala/kala_bala.py`
- Test: `shadbala/tests/test_kala_bala.py`

**Interfaces:**
- Consumes: `TRIBHAGA_LORDS`, `WEEKDAY_LORDS`, `HORA_LORD_SEQUENCE` from `shadbala.constants`; `GRAHAS`, `BalaResult`, `SubBalaResult` from `shadbala.models`.
- Produces: `compute_kala_bala(chart) -> dict[str, BalaResult]`. Internal helpers `_minutes(t: time) -> int`, `_day_night_strength(chart) -> tuple[float, float]` (day_strength, night_strength, both 0-60) are also used by Task 9's tests indirectly through `compute_kala_bala`.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_kala_bala.py
from datetime import date, time
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.kala_bala import compute_kala_bala


def _chart(birth_time, sunrise=time(6, 0), sunset=time(18, 0), su_rashi=1, mo_rashi=7, birth_date=date(2000, 1, 1)):
    planets = {g: PlanetPosition(longitude=Longitude(rashi=1)) for g in GRAHAS}
    planets["Su"] = PlanetPosition(longitude=Longitude(rashi=su_rashi))
    planets["Mo"] = PlanetPosition(longitude=Longitude(rashi=mo_rashi))
    return Chart(
        lagna=Longitude(rashi=1), planets=planets, nodes={},
        birth=BirthContext(birth_date, birth_time, sunrise, sunset),
    )


def test_mercury_nathonnatha_always_60():
    chart = _chart(birth_time=time(9, 0))
    result = compute_kala_bala(chart)
    nath = next(s for s in result["Me"].sub_results if s.label == "Nathonnatha Bala")
    assert nath.virupas == 60.0


def test_nathonnatha_day_night_complementary():
    chart = _chart(birth_time=time(12, 0))  # exact solar noon (sunrise 6, sunset 18)
    result = compute_kala_bala(chart)
    su_nath = next(s for s in result["Su"].sub_results if s.label == "Nathonnatha Bala")  # diurnal
    mo_nath = next(s for s in result["Mo"].sub_results if s.label == "Nathonnatha Bala")  # nocturnal
    assert abs(su_nath.virupas - 60.0) < 0.5   # exact noon -> max day strength
    assert abs(mo_nath.virupas - 0.0) < 0.5


def test_moon_paksha_bala_max_at_full_moon():
    # Full moon: Moon exactly opposite Sun (180deg apart)
    chart = _chart(birth_time=time(12, 0), su_rashi=1, mo_rashi=7)
    result = compute_kala_bala(chart)
    paksha = next(s for s in result["Mo"].sub_results if s.label == "Paksha Bala")
    assert abs(paksha.virupas - 120.0) < 1.0   # Moon's Paksha Bala is doubled, max 120


def test_moon_paksha_bala_zero_at_new_moon():
    chart = _chart(birth_time=time(12, 0), su_rashi=1, mo_rashi=1)  # conjunct Sun
    result = compute_kala_bala(chart)
    paksha = next(s for s in result["Mo"].sub_results if s.label == "Paksha Bala")
    assert abs(paksha.virupas - 0.0) < 1.0


def test_vara_bala_only_weekday_lord_gets_15():
    # 2000-01-01 is a Saturday -> Sa is Vara lord
    chart = _chart(birth_time=time(9, 0), birth_date=date(2000, 1, 1))
    result = compute_kala_bala(chart)
    sa_vara = next(s for s in result["Sa"].sub_results if s.label == "Vara Bala")
    su_vara = next(s for s in result["Su"].sub_results if s.label == "Vara Bala")
    assert sa_vara.virupas == 15.0
    assert su_vara.virupas == 0.0


def test_tribhaga_bala_exactly_one_graha_gets_60():
    chart = _chart(birth_time=time(7, 0))  # early morning -> 1st day tribhaga -> Mercury
    result = compute_kala_bala(chart)
    winners = [g for g in GRAHAS if next(s for s in result[g].sub_results if s.label == "Tribhaga Bala").virupas == 60.0]
    assert winners == ["Me"]


def test_kala_bala_totals_are_sum_of_subresults():
    chart = _chart(birth_time=time(9, 0))
    result = compute_kala_bala(chart)
    for graha in GRAHAS:
        assert abs(result[graha].total_virupas - sum(s.virupas for s in result[graha].sub_results)) < 1e-9
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_kala_bala.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/kala_bala.py
"""
Kala Bala ("temporal strength"): Nathonnatha + Paksha + Tribhaga +
Abda/Masa/Vara/Hora Bala + Ayana Bala + Yuddha Bala. Formulas transcribed
from BPHS -- verify against your preferred source.

Documented simplifications (surfaced in the report, not hidden):
- Next sunrise is approximated as this sunrise + 24h (day-length-constant
  assumption), used for night-time Nathonnatha/Tribhaga/Hora calculations.
- Abda (year) and Masa (month) lords use a deterministic calendar-cyclical
  approximation (Gregorian year/month index through the weekday-lord
  sequence), NOT the true luni-solar Varsha-Pravesha/month-start weekday --
  this tool has no ephemeris/panchanga data to compute those precisely.
- Ayana Bala's declination is computed directly from the entered (sidereal)
  longitude without an ayanamsa correction to tropical longitude.
- Yuddha Bala (planetary war) uses a fixed size-hierarchy (Sa > Ju > Ma >
  Ve > Me) as the winner tiebreak, since no planetary-latitude data is
  available to apply the classical latitude-based rule.
- Mercury is treated as always benefic for Paksha Bala purposes (its true
  classical nature depends on planetary association).
"""

import math
from datetime import date, datetime, time, timedelta

from shadbala.constants import TRIBHAGA_LORDS, WEEKDAY_LORDS, HORA_LORD_SEQUENCE
from shadbala.models import GRAHAS, BalaResult, SubBalaResult

DIURNAL = ("Su", "Ju", "Ve")     # day-strong
NOCTURNAL = ("Mo", "Ma", "Sa")    # night-strong
YUDDHA_PLANETS = ("Ma", "Me", "Ju", "Ve", "Sa")
YUDDHA_HIERARCHY = ["Sa", "Ju", "Ma", "Ve", "Me"]   # first listed wins


def _minutes(t: time) -> int:
    return t.hour * 60 + t.minute + t.second / 60


def _day_night_context(chart):
    """
    Returns (elapsed_minutes_from_ref, half_span_minutes, in_daytime: bool)
    where elapsed_minutes_from_ref is distance from local noon (daytime) or
    local midnight (nighttime), and half_span_minutes is half the day or
    night length.
    """
    birth = chart.birth
    sunrise_m = _minutes(birth.sunrise)
    sunset_m = _minutes(birth.sunset)
    birth_m = _minutes(birth.birth_time)
    if sunrise_m <= birth_m <= sunset_m:
        half_day = (sunset_m - sunrise_m) / 2
        noon = sunrise_m + half_day
        return abs(birth_m - noon), half_day, True
    # Night: birth_m is either before sunrise or after sunset. Normalize
    # into a single [sunset, sunset + 24h) window using next_sunrise = sunrise + 24h.
    next_sunrise_m = sunrise_m + 24 * 60
    adjusted_birth_m = birth_m if birth_m > sunset_m else birth_m + 24 * 60
    half_night = (next_sunrise_m - sunset_m) / 2
    midnight = sunset_m + half_night
    return abs(adjusted_birth_m - midnight), half_night, False


def _day_night_strength(chart) -> tuple[float, float]:
    elapsed, half_span, in_daytime = _day_night_context(chart)
    near_strength = 60.0 * (1 - min(elapsed, half_span) / half_span)
    if in_daytime:
        return near_strength, 60.0 - near_strength
    return 60.0 - near_strength, near_strength


def _nathonnatha_bala(graha: str, chart) -> SubBalaResult:
    day_strength, night_strength = _day_night_strength(chart)
    if graha == "Me":
        value, rule = 60.0, "Mercury always gets full Nathonnatha Bala."
    elif graha in DIURNAL:
        value, rule = day_strength, "Diurnal graha: strength peaks at local noon, 0 at sunrise/sunset."
    else:
        value, rule = night_strength, "Nocturnal graha: strength peaks at local midnight, 0 at sunrise/sunset."
    return SubBalaResult(label="Nathonnatha Bala", inputs={"day_strength": round(day_strength, 2), "night_strength": round(night_strength, 2)}, rule=rule, virupas=round(value, 4))


def _paksha_bala(graha: str, chart) -> SubBalaResult:
    su_deg = chart.planets["Su"].longitude.absolute_deg()
    mo_deg = chart.planets["Mo"].longitude.absolute_deg()
    elongation = (mo_deg - su_deg) % 360
    paksha_factor = elongation if elongation <= 180 else 360 - elongation   # 0 at new moon, 180 at full moon
    benefic_value = paksha_factor / 180 * 60.0
    if graha == "Mo":
        value = paksha_factor / 180 * 120.0
        rule = "Moon's Paksha Bala is doubled (max 120): scales with distance from new moon toward full moon."
    elif graha in ("Ju", "Ve", "Me"):
        value = benefic_value
        rule = "Benefic: strength scales toward full moon (Shukla paksha favors benefics)."
    else:   # Su, Ma, Sa
        value = 60.0 - benefic_value
        rule = "Malefic: strength scales toward new moon (Krishna paksha favors malefics)."
    return SubBalaResult(label="Paksha Bala", inputs={"elongation_deg": round(elongation, 2)}, rule=rule, virupas=round(value, 4))


def _tribhaga_index(chart) -> tuple[str, int]:
    elapsed, half_span, in_daytime = _day_night_context(chart)
    span = half_span * 2   # full day-length or night-length
    # elapsed is distance from midpoint; reconstruct position from the start of the day/night
    birth = chart.birth
    sunrise_m, sunset_m = _minutes(birth.sunrise), _minutes(birth.sunset)
    birth_m = _minutes(birth.birth_time)
    if in_daytime:
        position = birth_m - sunrise_m
        period = "day"
    else:
        adjusted_birth_m = birth_m if birth_m > sunset_m else birth_m + 24 * 60
        position = adjusted_birth_m - sunset_m
        period = "night"
    third = min(int(position // (span / 3)), 2)
    return period, third


def _tribhaga_bala(graha: str, chart) -> SubBalaResult:
    period, third = _tribhaga_index(chart)
    lord = TRIBHAGA_LORDS[period][third]
    value = 60.0 if graha == lord else 0.0
    return SubBalaResult(label="Tribhaga Bala", inputs={"period": period, "third": third + 1, "lord": lord}, rule="60 virupa to the lord of the 1/3-of-day-or-night the birth falls in; 0 to everyone else.", virupas=value)


def _weekday_lord(d: date) -> str:
    sunday_first = (d.weekday() + 1) % 7   # python: Monday=0 -> convert to Sunday=0
    return WEEKDAY_LORDS[sunday_first]


def _vara_bala(graha: str, chart) -> SubBalaResult:
    lord = _weekday_lord(chart.birth.birth_date)
    value = 15.0 if graha == lord else 0.0
    return SubBalaResult(label="Vara Bala", inputs={"weekday_lord": lord}, rule="15 virupa to the weekday's lord; 0 to everyone else.", virupas=value)


def _abda_bala(graha: str, chart) -> SubBalaResult:
    lord = WEEKDAY_LORDS[chart.birth.birth_date.year % 7]
    value = 15.0 if graha == lord else 0.0
    return SubBalaResult(label="Abda Bala", inputs={"abda_lord_approx": lord}, rule="Approximated: calendar-year index cycled through the weekday-lord sequence (not true Varsha-Pravesha).", virupas=value)


def _masa_bala(graha: str, chart) -> SubBalaResult:
    b = chart.birth.birth_date
    lord = WEEKDAY_LORDS[(b.year * 12 + b.month) % 7]
    value = 15.0 if graha == lord else 0.0
    return SubBalaResult(label="Masa Bala", inputs={"masa_lord_approx": lord}, rule="Approximated: calendar-month index cycled through the weekday-lord sequence (not the true lunar month lord).", virupas=value)


def _hora_index(chart) -> int:
    birth = chart.birth
    sunrise_m, sunset_m = _minutes(birth.sunrise), _minutes(birth.sunset)
    birth_m = _minutes(birth.birth_time)
    day_len = sunset_m - sunrise_m
    night_len = 24 * 60 - day_len
    if sunrise_m <= birth_m < sunset_m:
        return int((birth_m - sunrise_m) // (day_len / 12))   # 0-11
    adjusted = birth_m if birth_m >= sunset_m else birth_m + 24 * 60
    return 12 + int((adjusted - sunset_m) // (night_len / 12))   # 12-23


def _hora_bala(graha: str, chart) -> SubBalaResult:
    vara_lord = _weekday_lord(chart.birth.birth_date)
    start = HORA_LORD_SEQUENCE.index(vara_lord)
    hora_index = _hora_index(chart)
    lord = HORA_LORD_SEQUENCE[(start + hora_index) % 7]
    value = 15.0 if graha == lord else 0.0
    return SubBalaResult(label="Hora Bala", inputs={"hora_index": hora_index, "hora_lord": lord}, rule="15 virupa to the ruling planetary hour's lord (Chaldean order from the Vara lord); 0 to everyone else.", virupas=value)


def _declination(longitude_deg: float) -> float:
    obliquity = math.radians(23.45)
    return math.degrees(math.asin(math.sin(obliquity) * math.sin(math.radians(longitude_deg))))


def _ayana_bala(graha: str, chart) -> SubBalaResult:
    if graha == "Me":
        return SubBalaResult(label="Ayana Bala", inputs={}, rule="Mercury always gets full Ayana Bala.", virupas=60.0)
    deg = chart.planets[graha].longitude.absolute_deg()
    decl = _declination(deg)
    if graha in ("Su", "Ma", "Ju", "Ve"):
        value = 60.0 * (1 + math.sin(math.radians(decl))) / 2
        rule = "Gains strength with northern declination (one classical convention; others group grahas differently)."
    else:   # Mo, Sa
        value = 60.0 * (1 - math.sin(math.radians(decl))) / 2
        rule = "Gains strength with southern declination (one classical convention; others group grahas differently)."
    return SubBalaResult(label="Ayana Bala", inputs={"declination_deg": round(decl, 2)}, rule=rule, virupas=round(value, 4))


def _yuddha_bonuses(chart) -> dict[str, float]:
    bonuses = {g: 0.0 for g in YUDDHA_PLANETS}
    for i, a in enumerate(YUDDHA_PLANETS):
        for b in YUDDHA_PLANETS[i + 1:]:
            deg_a = chart.planets[a].longitude.absolute_deg()
            deg_b = chart.planets[b].longitude.absolute_deg()
            diff = abs(deg_a - deg_b) % 360
            diff = min(diff, 360 - diff)
            if diff < 1.0:
                winner = a if YUDDHA_HIERARCHY.index(a) < YUDDHA_HIERARCHY.index(b) else b
                loser = b if winner == a else a
                bonus = (1.0 - diff) * 60.0
                bonuses[winner] += bonus
                bonuses[loser] -= bonus
    return bonuses


def _yuddha_bala(graha: str, bonuses: dict[str, float]) -> SubBalaResult:
    value = bonuses.get(graha, 0.0)
    return SubBalaResult(label="Yuddha Bala", inputs={"in_war": value != 0.0}, rule="Planetary war (within 1deg of another of Ma/Me/Ju/Ve/Sa): winner (by fixed size hierarchy Sa>Ju>Ma>Ve>Me) gains what the loser loses.", virupas=round(value, 4))


def compute_kala_bala(chart) -> dict[str, BalaResult]:
    bonuses = _yuddha_bonuses(chart)
    result = {}
    for graha in GRAHAS:
        subs = [
            _nathonnatha_bala(graha, chart),
            _paksha_bala(graha, chart),
            _tribhaga_bala(graha, chart),
            _abda_bala(graha, chart),
            _masa_bala(graha, chart),
            _vara_bala(graha, chart),
            _hora_bala(graha, chart),
            _ayana_bala(graha, chart),
            _yuddha_bala(graha, bonuses),
        ]
        result[graha] = BalaResult(planet=graha, sub_results=subs, total_virupas=round(sum(s.virupas for s in subs), 4))
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_kala_bala.py -v`
Expected: PASS (7 tests). If `test_vara_bala_only_weekday_lord_gets_15` fails on the weekday assumption, verify with `python3 -c "from datetime import date; print(date(2000,1,1).weekday())"` (expect `5`, i.e. Saturday under Python's Monday=0 scheme) before adjusting the test.

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/kala_bala.py shadbala/tests/test_kala_bala.py
git commit -m "shadbala: add Kala Bala"
```

---

### Task 9: Chesta Bala

**Files:**
- Create: `shadbala/shadbala/chesta_bala.py`
- Test: `shadbala/tests/test_chesta_bala.py`

**Interfaces:**
- Consumes: `MEAN_DAILY_MOTION` from `shadbala.constants`; `GRAHAS`, `BalaResult`, `SubBalaResult` from `shadbala.models`.
- Produces: `compute_chesta_bala(chart) -> dict[str, BalaResult]` — for Su/Mo, returns a `BalaResult` whose single `SubBalaResult` has `virupas=0.0` and a rule string explaining Chesta Bala doesn't classically apply to them (never silently omitted).

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_chesta_bala.py
from datetime import date, time
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.chesta_bala import compute_chesta_bala


def _chart(ma_retrograde=False, ma_motion=None):
    planets = {g: PlanetPosition(longitude=Longitude(rashi=1)) for g in GRAHAS}
    planets["Ma"] = PlanetPosition(longitude=Longitude(rashi=1), retrograde=ma_retrograde, daily_motion=ma_motion)
    return Chart(
        lagna=Longitude(rashi=1), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(12, 0), time(6, 0), time(18, 0)),
    )


def test_retrograde_gets_max_chesta_bala():
    chart = _chart(ma_retrograde=True)
    result = compute_chesta_bala(chart)
    assert result["Ma"].total_virupas == 60.0


def test_direct_at_mean_speed_gets_minimum():
    # daily_motion=None -> falls back to exactly the mean speed -> speed_ratio=1 -> Chesta=0
    chart = _chart(ma_retrograde=False, ma_motion=None)
    result = compute_chesta_bala(chart)
    assert abs(result["Ma"].total_virupas - 0.0) < 1e-6


def test_sun_and_moon_have_no_chesta_bala():
    chart = _chart()
    result = compute_chesta_bala(chart)
    assert result["Su"].total_virupas == 0.0
    assert "not" in result["Su"].sub_results[0].rule.lower() or "no classical" in result["Su"].sub_results[0].rule.lower()
    assert result["Mo"].total_virupas == 0.0


def test_blank_daily_motion_falls_back_to_mean_and_is_shown():
    chart = _chart(ma_motion=None)
    result = compute_chesta_bala(chart)
    sub = result["Ma"].sub_results[0]
    assert "mean" in sub.rule.lower() or sub.inputs.get("used_mean_motion") is True
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_chesta_bala.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/chesta_bala.py
"""
Chesta Bala ("motional strength"): applies only to Ma/Me/Ju/Ve/Sa. Su/Mo
classically have no Chesta Bala (BPHS) -- reported explicitly as "not
applicable", not silently zeroed without explanation.

Documented simplification: the classical named-state table (Vakra, Sama,
Sheeghra, etc, each with its own fixed Chesta-Kendra degree) is replaced
with a smoothed continuous curve: retrograde = always 60 (max, treated as
an exalted-equivalent state); direct motion = 60 * |speed_ratio - 1|,
capped at 60, so both slow-approaching-stationary and unusually fast
direct motion score higher than exactly-mean-speed direct motion.
"""

from shadbala.constants import MEAN_DAILY_MOTION
from shadbala.models import GRAHAS, BalaResult, SubBalaResult

CHESTA_GRAHAS = ("Ma", "Me", "Ju", "Ve", "Sa")


def compute_chesta_bala(chart) -> dict[str, BalaResult]:
    result = {}
    for graha in GRAHAS:
        if graha not in CHESTA_GRAHAS:
            sub = SubBalaResult(
                label="Chesta Bala",
                inputs={},
                rule="Not applicable: Su/Mo have no classical Chesta Bala (BPHS); see Ishta/Kashta Phala for how Ayana Bala substitutes here.",
                virupas=0.0,
            )
            result[graha] = BalaResult(planet=graha, sub_results=[sub], total_virupas=0.0)
            continue

        pos = chart.planets[graha]
        mean_speed = MEAN_DAILY_MOTION[graha]
        used_mean = pos.daily_motion is None
        actual_speed = mean_speed if used_mean else pos.daily_motion.to_decimal_deg()

        if pos.retrograde:
            value = 60.0
            rule = "Retrograde: treated as maximum (exalted-equivalent) Chesta Bala."
        else:
            speed_ratio = actual_speed / mean_speed if mean_speed else 1.0
            value = min(60.0, 60.0 * abs(speed_ratio - 1))
            rule = "Direct: 60 * |actual_speed/mean_speed - 1| (both slow-near-stationary and unusually fast motion score higher than average speed)."

        sub = SubBalaResult(
            label="Chesta Bala",
            inputs={"retrograde": pos.retrograde, "actual_speed_deg_per_day": round(actual_speed, 4), "mean_speed_deg_per_day": mean_speed, "used_mean_motion": used_mean},
            rule=rule,
            virupas=round(value, 4),
        )
        result[graha] = BalaResult(planet=graha, sub_results=[sub], total_virupas=round(value, 4))
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_chesta_bala.py -v`
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/chesta_bala.py shadbala/tests/test_chesta_bala.py
git commit -m "shadbala: add Chesta Bala"
```

---

### Task 10: Drik Bala

**Files:**
- Create: `shadbala/shadbala/drik_bala.py`
- Test: `shadbala/tests/test_drik_bala.py`

**Interfaces:**
- Consumes: `GRAHA_DRISHTI`, `NATURAL_BENEFICS`, `NATURAL_MALEFICS` from `shadbala.constants`; `GRAHAS`, `BalaResult`, `SubBalaResult` from `shadbala.models`.
- Produces: `compute_drik_bala(chart) -> dict[str, BalaResult]`.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_drik_bala.py
from datetime import date, time
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.drik_bala import compute_drik_bala


def _chart(rashis: dict[str, int]):
    planets = {g: PlanetPosition(longitude=Longitude(rashi=rashis.get(g, 1))) for g in GRAHAS}
    return Chart(
        lagna=Longitude(rashi=1), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(12, 0), time(6, 0), time(18, 0)),
    )


def test_benefic_opposition_gives_positive_drik_bala():
    # Ju (benefic) in rashi 1, Sa in rashi 7 (7th from Ju) -> Ju aspects Sa positively
    chart = _chart({"Ju": 1, "Sa": 7})
    result = compute_drik_bala(chart)
    assert result["Sa"].total_virupas > 0


def test_malefic_opposition_gives_negative_drik_bala():
    chart = _chart({"Ma": 1, "Ju": 7})   # Ma (malefic) aspects Ju's rashi via 7th
    result = compute_drik_bala(chart)
    assert result["Ju"].total_virupas < 0


def test_mars_special_aspect_4th_and_8th():
    chart = _chart({"Ma": 1, "Ve": 5})   # 5th from Ma=1 is rashi5; offset = 5, not a Mars special aspect (4,7,8)
    result_no_aspect = compute_drik_bala(chart)
    chart2 = _chart({"Ma": 1, "Ve": 4})   # offset 4 -> Mars special aspect
    result_with_aspect = compute_drik_bala(chart2)
    assert result_with_aspect["Ve"].total_virupas != result_no_aspect["Ve"].total_virupas


def test_drik_bala_covers_all_grahas():
    chart = _chart({"Ju": 1, "Sa": 7})
    result = compute_drik_bala(chart)
    assert set(result.keys()) == set(GRAHAS)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_drik_bala.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/drik_bala.py
"""
Drik Bala ("aspectual strength"): net virupa a graha receives from every
other graha's classical (whole-sign) Graha Drishti. Benefic aspects add,
malefic aspects subtract, each worth 60 virupa (full aspect) or 0 (no
aspect) -- see the plan's "Documented simplifications" re: this whole-sign
version vs. BPHS's more granular within-sign continuous-degree variant,
and re: Mercury/Moon treated as fixed-benefic here.
"""

from shadbala.constants import GRAHA_DRISHTI, NATURAL_BENEFICS
from shadbala.models import GRAHAS, BalaResult, SubBalaResult


def _casts_aspect(from_graha: str, from_rashi: int, to_rashi: int) -> bool:
    offset = ((to_rashi - from_rashi) % 12) + 1   # 1-12
    return offset in GRAHA_DRISHTI[from_graha]


def compute_drik_bala(chart) -> dict[str, BalaResult]:
    result = {}
    for target in GRAHAS:
        target_rashi = chart.planets[target].longitude.rashi
        received = []
        total = 0.0
        for source in GRAHAS:
            if source == target:
                continue
            source_rashi = chart.planets[source].longitude.rashi
            if _casts_aspect(source, source_rashi, target_rashi):
                sign = 1 if source in NATURAL_BENEFICS else -1
                total += sign * 60.0
                received.append(f"{source} ({'benefic +60' if sign > 0 else 'malefic -60'})")
        sub = SubBalaResult(
            label="Drik Bala",
            inputs={"aspects_received": received},
            rule="Net of +60 per benefic full aspect received, -60 per malefic full aspect received (whole-sign Graha Drishti).",
            virupas=round(total, 4),
        )
        result[target] = BalaResult(planet=target, sub_results=[sub], total_virupas=round(total, 4))
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_drik_bala.py -v`
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/drik_bala.py shadbala/tests/test_drik_bala.py
git commit -m "shadbala: add Drik Bala"
```

---

### Task 11: Total Shadbala aggregation

**Files:**
- Create: `shadbala/shadbala/total_shadbala.py`
- Test: `shadbala/tests/test_total_shadbala.py`

**Interfaces:**
- Consumes: `compute_sthana_bala`, `compute_dig_bala`, `compute_kala_bala`, `compute_chesta_bala`, `compute_naisargika_bala`, `compute_drik_bala`; `MIN_REQUIRED_RUPAS` from `shadbala.constants`.
- Produces: `@dataclass TotalBalaResult(planet, bala_totals: dict[str, float], total_virupas, total_rupas, min_required_rupas, passes_minimum: bool)`; `compute_total_shadbala(chart) -> dict[str, TotalBalaResult]`.

- [ ] **Step 1: Write the failing test**

```python
# shadbala/tests/test_total_shadbala.py
from datetime import date, time
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.total_shadbala import compute_total_shadbala


def _chart():
    planets = {g: PlanetPosition(longitude=Longitude(rashi=i + 1)) for i, g in enumerate(GRAHAS)}
    return Chart(
        lagna=Longitude(rashi=1), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(9, 0), time(6, 0), time(18, 0)),
    )


def test_total_is_sum_of_six_balas():
    chart = _chart()
    result = compute_total_shadbala(chart)
    for graha in GRAHAS:
        r = result[graha]
        assert abs(r.total_virupas - sum(r.bala_totals.values())) < 1e-6
        assert abs(r.total_rupas - r.total_virupas / 60) < 1e-9
        assert set(r.bala_totals.keys()) == {"Sthana Bala", "Dig Bala", "Kala Bala", "Chesta Bala", "Naisargika Bala", "Drik Bala"}


def test_passes_minimum_flag_matches_comparison():
    chart = _chart()
    result = compute_total_shadbala(chart)
    for graha in GRAHAS:
        r = result[graha]
        assert r.passes_minimum == (r.total_rupas >= r.min_required_rupas)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd shadbala && python3 -m pytest tests/test_total_shadbala.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/total_shadbala.py
"""Aggregates the six independent balas into Total Shadbala, in virupas and rupas."""

from dataclasses import dataclass, field

from shadbala.chesta_bala import compute_chesta_bala
from shadbala.constants import MIN_REQUIRED_RUPAS
from shadbala.dig_bala import compute_dig_bala
from shadbala.drik_bala import compute_drik_bala
from shadbala.kala_bala import compute_kala_bala
from shadbala.models import GRAHAS
from shadbala.naisargika_bala import compute_naisargika_bala
from shadbala.sthana_bala import compute_sthana_bala


@dataclass
class TotalBalaResult:
    planet: str
    bala_totals: dict[str, float] = field(default_factory=dict)
    total_virupas: float = 0.0
    total_rupas: float = 0.0
    min_required_rupas: float = 0.0
    passes_minimum: bool = False


def compute_total_shadbala(chart) -> dict[str, TotalBalaResult]:
    sthana = compute_sthana_bala(chart)
    dig = compute_dig_bala(chart)
    kala = compute_kala_bala(chart)
    chesta = compute_chesta_bala(chart)
    naisargika = compute_naisargika_bala()
    drik = compute_drik_bala(chart)

    result = {}
    for graha in GRAHAS:
        bala_totals = {
            "Sthana Bala": sthana[graha].total_virupas,
            "Dig Bala": dig[graha].total_virupas,
            "Kala Bala": kala[graha].total_virupas,
            "Chesta Bala": chesta[graha].total_virupas,
            "Naisargika Bala": naisargika[graha].total_virupas,
            "Drik Bala": drik[graha].total_virupas,
        }
        total_virupas = sum(bala_totals.values())
        total_rupas = total_virupas / 60
        min_rupas = MIN_REQUIRED_RUPAS[graha]
        result[graha] = TotalBalaResult(
            planet=graha,
            bala_totals=bala_totals,
            total_virupas=round(total_virupas, 4),
            total_rupas=round(total_rupas, 4),
            min_required_rupas=min_rupas,
            passes_minimum=total_rupas >= min_rupas,
        )
    return result
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd shadbala && python3 -m pytest tests/test_total_shadbala.py -v`
Expected: PASS (2 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/total_shadbala.py shadbala/tests/test_total_shadbala.py
git commit -m "shadbala: add Total Shadbala aggregation"
```

---

### Task 12: Bhava Bala

**Files:**
- Create: `shadbala/shadbala/bhava_bala.py`
- Test: `shadbala/tests/test_bhava_bala.py`

**Interfaces:**
- Consumes: `RASHI_LORD` from `shadbala.constants`; `compute_total_shadbala` from `shadbala.total_shadbala`; `compute_drik_bala`'s aspect logic pattern (reimplemented for house cusps) from `shadbala.drik_bala`; `angular_distance` from `shadbala.models`.
- Produces: `compute_bhava_bala(chart) -> dict[int, BalaResult]` (houses 1-12; reuses `BalaResult`/`SubBalaResult` with `planet` field repurposed to hold `"House N"`).

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_bhava_bala.py
from datetime import date, time
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.bhava_bala import compute_bhava_bala


def _chart():
    planets = {g: PlanetPosition(longitude=Longitude(rashi=i + 1)) for i, g in enumerate(GRAHAS)}
    return Chart(
        lagna=Longitude(rashi=1), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(12, 0), time(6, 0), time(18, 0)),
    )


def test_covers_all_12_houses():
    chart = _chart()
    result = compute_bhava_bala(chart)
    assert set(result.keys()) == set(range(1, 13))


def test_bhavadhipati_uses_house_lords_total_shadbala():
    chart = _chart()
    result = compute_bhava_bala(chart)
    house_1 = result[1]
    bhavadhipati = next(s for s in house_1.sub_results if s.label == "Bhavadhipati Bala")
    assert bhavadhipati.virupas >= 0


def test_house_total_is_sum_of_subresults():
    chart = _chart()
    result = compute_bhava_bala(chart)
    for house in range(1, 13):
        r = result[house]
        assert abs(r.total_virupas - sum(s.virupas for s in r.sub_results)) < 1e-6
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_bhava_bala.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/bhava_bala.py
"""
Bhava Bala ("house strength"), for houses 1-12: Bhavadhipati Bala (the
house lord's own Total Shadbala) + Bhava Dig Bala (Sun-relative
illumination) + Bhava Drishti Bala (aspects landing on the house).

Documented simplification: uses equal-house Bhava madhya (house N spans
exactly 30deg starting at Lagna + (N-1)*30deg), not Placidus/Sripati.
"""

from shadbala.constants import GRAHA_DRISHTI, RASHI_LORD, NATURAL_BENEFICS
from shadbala.models import BalaResult, SubBalaResult, angular_distance
from shadbala.total_shadbala import compute_total_shadbala


def _bhavadhipati_bala(house: int, chart, totals) -> SubBalaResult:
    house_rashi = ((chart.lagna.rashi - 1 + house - 1) % 12) + 1
    lord = RASHI_LORD[house_rashi]
    value = totals[lord].total_virupas
    return SubBalaResult(
        label="Bhavadhipati Bala",
        inputs={"house_rashi": house_rashi, "lord": lord},
        rule="Equals the house lord's own Total Shadbala (in virupas).",
        virupas=round(value, 4),
    )


def _bhava_dig_bala(house: int, chart) -> SubBalaResult:
    # Illumination peaks when the Sun is exactly on the house cusp (10th-house-style
    # logic, reused from Dig Bala's linear falloff over 180deg).
    cusp_deg = (chart.lagna.absolute_deg() + (house - 1) * 30) % 360
    sun_deg = chart.planets["Su"].longitude.absolute_deg()
    dist = angular_distance(cusp_deg, sun_deg)
    value = 60.0 * (1 - dist / 180)
    return SubBalaResult(
        label="Bhava Dig Bala",
        inputs={"cusp_deg": round(cusp_deg, 2), "sun_deg": round(sun_deg, 2)},
        rule="60 * (1 - angular_distance(house cusp, Sun) / 180): peaks when the Sun sits on the cusp.",
        virupas=round(value, 4),
    )


def _bhava_drishti_bala(house: int, chart) -> SubBalaResult:
    house_rashi = ((chart.lagna.rashi - 1 + house - 1) % 12) + 1
    total = 0.0
    received = []
    for graha, pos in chart.planets.items():
        offset = ((house_rashi - pos.longitude.rashi) % 12) + 1
        if offset in GRAHA_DRISHTI[graha]:
            sign = 1 if graha in NATURAL_BENEFICS else -1
            total += sign * 60.0
            received.append(f"{graha} ({'benefic +60' if sign > 0 else 'malefic -60'})")
    return SubBalaResult(
        label="Bhava Drishti Bala",
        inputs={"aspects_received": received},
        rule="Net of +60 per benefic full aspect on the house cusp's rashi, -60 per malefic full aspect.",
        virupas=round(total, 4),
    )


def compute_bhava_bala(chart) -> dict[int, BalaResult]:
    totals = compute_total_shadbala(chart)
    result = {}
    for house in range(1, 13):
        subs = [
            _bhavadhipati_bala(house, chart, totals),
            _bhava_dig_bala(house, chart),
            _bhava_drishti_bala(house, chart),
        ]
        result[house] = BalaResult(planet=f"House {house}", sub_results=subs, total_virupas=round(sum(s.virupas for s in subs), 4))
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_bhava_bala.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/bhava_bala.py shadbala/tests/test_bhava_bala.py
git commit -m "shadbala: add Bhava Bala"
```

---

### Task 13: Ishta/Kashta Phala

**Files:**
- Create: `shadbala/shadbala/ishta_kashta.py`
- Test: `shadbala/tests/test_ishta_kashta.py`

**Interfaces:**
- Consumes: `compute_sthana_bala`, `compute_chesta_bala`, `compute_kala_bala` (for Ayana Bala sub-result) from their respective modules; `GRAHAS` from `shadbala.models`.
- Produces: `@dataclass IshtaKashtaResult(planet, ishta_phala, kashta_phala, uchcha_component, chesta_or_ayana_component)`; `compute_ishta_kashta(chart) -> dict[str, IshtaKashtaResult]`.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_ishta_kashta.py
import math
from datetime import date, time
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.ishta_kashta import compute_ishta_kashta


def _chart():
    planets = {g: PlanetPosition(longitude=Longitude(rashi=i + 1)) for i, g in enumerate(GRAHAS)}
    return Chart(
        lagna=Longitude(rashi=1), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(12, 0), time(6, 0), time(18, 0)),
    )


def test_ishta_plus_kashta_equals_60_for_chesta_planets():
    chart = _chart()
    result = compute_ishta_kashta(chart)
    for graha in ("Ma", "Me", "Ju", "Ve", "Sa"):
        r = result[graha]
        assert abs((r.ishta_phala + r.kashta_phala) - 60.0) < 1e-6


def test_sun_and_moon_use_ayana_bala_substitute():
    chart = _chart()
    result = compute_ishta_kashta(chart)
    for graha in ("Su", "Mo"):
        r = result[graha]
        assert abs((r.ishta_phala + r.kashta_phala) - 60.0) < 1e-6
        assert r.chesta_or_ayana_component >= 0


def test_ishta_phala_is_geometric_mean_of_uchcha_and_motion_component():
    chart = _chart()
    result = compute_ishta_kashta(chart)
    r = result["Ma"]
    expected = math.sqrt(r.uchcha_component * r.chesta_or_ayana_component)
    assert abs(r.ishta_phala - expected) < 1e-6
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_ishta_kashta.py -v`
Expected: FAIL — module doesn't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/ishta_kashta.py
"""
Ishta Phala (auspicious result) / Kashta Phala (inauspicious result), per
graha: Ishta = sqrt(Uchcha_Bala_virupa * Chesta_or_Ayana_virupa), Kashta =
60 - Ishta.

Documented simplification / classical convention: Su/Mo have no Chesta
Bala (see chesta_bala.py), so their Ayana Bala substitutes for the Chesta
term in this formula specifically -- a widely cited convention, though
some texts handle Su/Mo's Ishta/Kashta differently.
"""

import math
from dataclasses import dataclass

from shadbala.chesta_bala import compute_chesta_bala
from shadbala.kala_bala import compute_kala_bala
from shadbala.models import GRAHAS
from shadbala.sthana_bala import compute_sthana_bala


@dataclass
class IshtaKashtaResult:
    planet: str
    uchcha_component: float
    chesta_or_ayana_component: float
    ishta_phala: float
    kashta_phala: float


def compute_ishta_kashta(chart) -> dict[str, IshtaKashtaResult]:
    sthana = compute_sthana_bala(chart)
    chesta = compute_chesta_bala(chart)
    kala = compute_kala_bala(chart)

    result = {}
    for graha in GRAHAS:
        uchcha = next(s.virupas for s in sthana[graha].sub_results if s.label == "Uchcha Bala")
        if graha in ("Su", "Mo"):
            motion_component = next(s.virupas for s in kala[graha].sub_results if s.label == "Ayana Bala")
        else:
            motion_component = chesta[graha].total_virupas
        ishta = math.sqrt(max(uchcha, 0) * max(motion_component, 0))
        kashta = 60.0 - ishta
        result[graha] = IshtaKashtaResult(
            planet=graha,
            uchcha_component=round(uchcha, 4),
            chesta_or_ayana_component=round(motion_component, 4),
            ishta_phala=round(ishta, 4),
            kashta_phala=round(kashta, 4),
        )
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_ishta_kashta.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/ishta_kashta.py shadbala/tests/test_ishta_kashta.py
git commit -m "shadbala: add Ishta/Kashta Phala"
```

---

### Task 14: Report shared components (nav + accordion)

**Files:**
- Create: `shadbala/shadbala/report/__init__.py` (empty)
- Create: `shadbala/shadbala/report/nav.py`
- Create: `shadbala/shadbala/report/accordion.py`
- Test: `shadbala/tests/test_report_shared.py`

**Interfaces:**
- Produces: `NAV_LINKS = [(href, label), ...]` and `render_nav(active_href: str) -> str` (from `nav.py`); `ACCORDION_CSS`, `ACCORDION_JS`, `render_accordion(panel_id: str, summary_html: str, detail_html: str) -> str` (from `accordion.py`, pure CSS+`<details>`-free minimal JS toggle so it degrades to plain expand/collapse without JS too — implemented with the native `<details>`/`<summary>` HTML elements, which need zero JS).

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_report_shared.py
from shadbala.report.nav import render_nav, NAV_LINKS
from shadbala.report.accordion import render_accordion


def test_nav_links_include_all_pages():
    hrefs = {href for href, _ in NAV_LINKS}
    assert hrefs == {
        "index.html", "sthana_bala.html", "dig_bala.html", "kala_bala.html",
        "chesta_bala.html", "naisargika_bala.html", "drik_bala.html",
        "bhava_bala.html", "ishta_kashta.html",
    }


def test_render_nav_marks_active_link():
    html = render_nav(active_href="dig_bala.html")
    assert 'class="nav-link active"' in html
    assert html.count('href="dig_bala.html"') == 1


def test_render_accordion_uses_native_details_element():
    html = render_accordion("panel-su", "<span>Su - 42.3</span>", "<p>breakdown</p>")
    assert "<details" in html and "<summary" in html
    assert "Su - 42.3" in html and "breakdown" in html
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_report_shared.py -v`
Expected: FAIL — modules don't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/report/nav.py
"""Shared top navigation, identical on every Shadbala report page."""

NAV_LINKS = [
    ("index.html", "Overview"),
    ("sthana_bala.html", "Sthana Bala"),
    ("dig_bala.html", "Dig Bala"),
    ("kala_bala.html", "Kala Bala"),
    ("chesta_bala.html", "Chesta Bala"),
    ("naisargika_bala.html", "Naisargika Bala"),
    ("drik_bala.html", "Drik Bala"),
    ("bhava_bala.html", "Bhava Bala"),
    ("ishta_kashta.html", "Ishta/Kashta Phala"),
]

NAV_CSS = """
.top-nav {
  display: flex; flex-wrap: wrap; gap: 0.3rem;
  padding: 1rem 1.5rem; margin: 0 0 1.5rem; border-bottom: 1px solid var(--brass-dim);
  background: var(--panel);
}
.nav-link {
  font-family: var(--font-mono); font-size: 0.72rem; letter-spacing: 0.04em;
  color: var(--muted); text-decoration: none; padding: 0.3rem 0.6rem; border-radius: 3px;
  transition: color 0.12s ease, background 0.12s ease;
}
.nav-link:hover { color: var(--parchment); background: var(--panel-2); }
.nav-link.active { color: var(--ink); background: var(--brass); font-weight: 600; }
"""


def render_nav(active_href: str) -> str:
    links = "".join(
        f'<a class="nav-link{" active" if href == active_href else ""}" href="{href}">{label}</a>'
        for href, label in NAV_LINKS
    )
    return f'<nav class="top-nav">{links}</nav>'
```

```python
# shadbala/shadbala/report/accordion.py
"""
Generic collapsible panel, built on native <details>/<summary> so it works
with zero JavaScript (keyboard-accessible and screen-reader-friendly by
default). No JS file is needed.
"""

ACCORDION_CSS = """
.accordion-panel {
  background: var(--panel); border: 1px solid var(--brass-dim); border-radius: 4px;
  margin: 0 0 0.6rem; overflow: hidden;
}
.accordion-panel summary {
  cursor: pointer; padding: 0.7rem 1rem; font-family: var(--font-body); font-weight: 600;
  color: var(--parchment); list-style: none; display: flex; justify-content: space-between; align-items: center;
}
.accordion-panel summary::-webkit-details-marker { display: none; }
.accordion-panel summary::after { content: "+"; color: var(--brass); font-family: var(--font-mono); }
.accordion-panel[open] summary::after { content: "\\2212"; }
.accordion-panel summary:hover { background: var(--panel-2); }
.accordion-detail { padding: 0 1rem 1rem; border-top: 1px solid var(--brass-dim); }
"""


def render_accordion(panel_id: str, summary_html: str, detail_html: str) -> str:
    return (
        f'<details class="accordion-panel" id="{panel_id}">'
        f"<summary>{summary_html}</summary>"
        f'<div class="accordion-detail">{detail_html}</div>'
        f"</details>"
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_report_shared.py -v`
Expected: PASS (3 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/report/__init__.py shadbala/shadbala/report/nav.py shadbala/shadbala/report/accordion.py shadbala/tests/test_report_shared.py
git commit -m "shadbala: add shared nav and accordion report components"
```

---

### Task 15: Report pages (index, per-bala, Bhava Bala, Ishta/Kashta)

**Files:**
- Create: `shadbala/shadbala/report/page_shell.py`
- Create: `shadbala/shadbala/report/index_page.py`
- Create: `shadbala/shadbala/report/bala_page.py`
- Create: `shadbala/shadbala/report/bhava_bala_page.py`
- Create: `shadbala/shadbala/report/ishta_kashta_page.py`
- Test: `shadbala/tests/test_report_pages.py`

**Interfaces:**
- Consumes: `render_nav` from `report.nav`; `render_accordion`, `ACCORDION_CSS` from `report.accordion`; `THEME_BASE`, `VIEWPORT_META` from `shadbala.theme`; `render_south_indian_diagram`, `CSS as CHART_DIAGRAM_CSS` from `shadbala.chart_diagram`; `build_varga_chart`, `VARGAS` from `shadbala.vargas`; `compute_total_shadbala` from `shadbala.total_shadbala`; each bala's `compute_*` function; `compute_bhava_bala`; `compute_ishta_kashta`.
- Produces: `page_shell(title, active_href, body_html) -> str` (from `page_shell.py`); `render_index_page(chart) -> str`; `render_bala_page(chart, bala_name: str, compute_fn, href: str) -> str` (one function reused for all 6 balas); `render_bhava_bala_page(chart) -> str`; `render_ishta_kashta_page(chart) -> str`.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_report_pages.py
from datetime import date, time
from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.sthana_bala import compute_sthana_bala
from shadbala.report.index_page import render_index_page
from shadbala.report.bala_page import render_bala_page
from shadbala.report.bhava_bala_page import render_bhava_bala_page
from shadbala.report.ishta_kashta_page import render_ishta_kashta_page


def _chart():
    planets = {g: PlanetPosition(longitude=Longitude(rashi=i + 1)) for i, g in enumerate(GRAHAS)}
    return Chart(
        lagna=Longitude(rashi=1), planets=planets, nodes={},
        birth=BirthContext(date(2000, 1, 1), time(9, 0), time(6, 0), time(18, 0)),
    )


def test_index_page_lists_all_grahas_and_links_to_bala_pages():
    html = render_index_page(_chart())
    for g in GRAHAS:
        assert g in html
    assert 'href="sthana_bala.html"' in html
    assert "D9" in html  # navamsa varga diagram shown


def test_bala_page_renders_accordion_per_planet():
    html = render_bala_page(_chart(), bala_name="Sthana Bala", compute_fn=compute_sthana_bala, href="sthana_bala.html")
    assert "<details" in html
    for g in GRAHAS:
        assert g in html
    assert "Uchcha Bala" in html   # sub-component label shown


def test_bhava_bala_page_covers_12_houses():
    html = render_bhava_bala_page(_chart())
    for house in range(1, 13):
        assert f"House {house}" in html


def test_ishta_kashta_page_shows_all_grahas():
    html = render_ishta_kashta_page(_chart())
    for g in GRAHAS:
        assert g in html
    assert "Ishta" in html and "Kashta" in html
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_report_pages.py -v`
Expected: FAIL — modules don't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/report/page_shell.py
"""Shared HTML page skeleton: doctype/head/nav wrapper for every report page."""

from shadbala.report.accordion import ACCORDION_CSS
from shadbala.report.nav import NAV_CSS, render_nav
from shadbala.theme import THEME_BASE, VIEWPORT_META


def page_shell(title: str, active_href: str, body_html: str) -> str:
    css = f"{THEME_BASE}\n{NAV_CSS}\n{ACCORDION_CSS}"
    nav = render_nav(active_href)
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n<title>{title}</title>\n<style>{css}</style>\n</head>\n"
        f"<body>\n{nav}\n<div class=\"page\">\n<h1>{title}</h1>\n{body_html}\n</div>\n</body>\n</html>\n"
    )
```

```python
# shadbala/shadbala/report/index_page.py
"""Overview page: chart diagram, all 7 varga diagrams, and the Shadbala summary dashboard."""

from shadbala.chart_diagram import CSS as CHART_DIAGRAM_CSS, render_south_indian_diagram
from shadbala.models import GRAHAS
from shadbala.report.page_shell import page_shell
from shadbala.total_shadbala import compute_total_shadbala
from shadbala.vargas import VARGAS, build_varga_chart

BALA_LINKS = [
    ("Sthana Bala", "sthana_bala.html"), ("Dig Bala", "dig_bala.html"), ("Kala Bala", "kala_bala.html"),
    ("Chesta Bala", "chesta_bala.html"), ("Naisargika Bala", "naisargika_bala.html"), ("Drik Bala", "drik_bala.html"),
]


def _rashi_occupants(rashi_map: dict[str, int]) -> dict[int, list[str]]:
    occupants: dict[int, list[str]] = {}
    for graha, rashi in rashi_map.items():
        occupants.setdefault(rashi, []).append(graha)
    return occupants


def _varga_section(chart) -> str:
    diagrams = []
    for varga in VARGAS:
        rashi_map = build_varga_chart(chart, varga)
        occupants = _rashi_occupants(rashi_map)
        lagna_rashi = chart.lagna.rashi if varga == "D1" else None
        diagram = render_south_indian_diagram(occupants, lagna_rashi, varga)
        diagrams.append(f"<div><h3>{varga}</h3>{diagram}</div>")
    return f'<style>{CHART_DIAGRAM_CSS}</style><div class="varga-grid">{"".join(diagrams)}</div>'


def _dashboard_table(chart) -> str:
    totals = compute_total_shadbala(chart)
    header = "<tr><th>Graha</th>" + "".join(f'<th><a href="{href}">{name}</a></th>' for name, href in BALA_LINKS) + "<th>Total (rupas)</th><th>Min. req.</th><th>Status</th></tr>"
    rows = []
    for g in GRAHAS:
        r = totals[g]
        cells = "".join(f"<td>{r.bala_totals[name]:.2f}</td>" for name, _ in BALA_LINKS)
        status_cls = "pass" if r.passes_minimum else "fail"
        status_text = "Sufficient" if r.passes_minimum else "Below minimum"
        rows.append(
            f"<tr><td class=\"row-label\">{g}</td>{cells}"
            f"<td class=\"total\">{r.total_rupas:.2f}</td><td>{r.min_required_rupas:.1f}</td>"
            f'<td class="{status_cls}">{status_text}</td></tr>'
        )
    return f'<div class="table-scroll"><table>{header}{"".join(rows)}</table></div>'


def render_index_page(chart) -> str:
    body = (
        '<div class="eyebrow">Shadbala &middot; Chart Overview</div>'
        "<h2>Your Chart &amp; Divisional Charts (Saptavarga)</h2>"
        f"{_varga_section(chart)}"
        "<h2>Shadbala Summary</h2>"
        '<p class="hint">Click any bala name to see its full sub-component breakdown per graha.</p>'
        f"{_dashboard_table(chart)}"
        '<h2>More</h2>'
        '<p><a class="btn-ghost" href="bhava_bala.html">Bhava Bala (houses 1-12)</a> '
        '<a class="btn-ghost" href="ishta_kashta.html">Ishta/Kashta Phala</a></p>'
    )
    return page_shell("Shadbala Report", "index.html", body)
```

```python
# shadbala/shadbala/report/bala_page.py
"""One templated page-builder reused for all 6 bala pages."""

from shadbala.report.accordion import render_accordion
from shadbala.report.page_shell import page_shell


def _sub_result_html(sub) -> str:
    inputs_html = "".join(f"<li><strong>{k}:</strong> {v}</li>" for k, v in sub.inputs.items())
    return (
        f"<div class=\"sub-bala\"><h4>{sub.label}: {sub.virupas:.2f} virupa</h4>"
        f"<p class=\"rule\">{sub.rule}</p>"
        f"<ul class=\"inputs\">{inputs_html}</ul></div>"
    )


def render_bala_page(chart, bala_name: str, compute_fn, href: str) -> str:
    results = compute_fn(chart)
    panels = []
    for planet, result in results.items():
        summary = f'<span>{planet}</span><span class="subtotal">{result.total_virupas:.2f} virupa</span>'
        detail = "".join(_sub_result_html(s) for s in result.sub_results)
        panels.append(render_accordion(f"panel-{href.split('.')[0]}-{planet}", summary, detail))
    body = (
        f'<div class="eyebrow">Shadbala &middot; {bala_name}</div>'
        f'<p class="hint">Expand a graha to see how its {bala_name} was computed.</p>'
        f'<style>.sub-bala {{ margin: 0 0 0.9rem; }} .sub-bala h4 {{ margin: 0 0 0.2rem; color: var(--brass); font-size: 0.85rem; }} '
        f'.rule {{ color: var(--muted); font-size: 0.85rem; margin: 0 0 0.3rem; }} .inputs {{ font-family: var(--font-mono); font-size: 0.78rem; color: var(--parchment); margin: 0; padding-left: 1.1rem; }} '
        f'.subtotal {{ font-family: var(--font-mono); color: var(--brass); }}</style>'
        f'{"".join(panels)}'
    )
    return page_shell(f"Shadbala &middot; {bala_name}", href, body)
```

```python
# shadbala/shadbala/report/bhava_bala_page.py
from shadbala.bhava_bala import compute_bhava_bala
from shadbala.report.bala_page import _sub_result_html
from shadbala.report.accordion import render_accordion
from shadbala.report.page_shell import page_shell


def render_bhava_bala_page(chart) -> str:
    results = compute_bhava_bala(chart)
    panels = []
    for house in range(1, 13):
        result = results[house]
        summary = f'<span>House {house}</span><span class="subtotal">{result.total_virupas:.2f} virupa</span>'
        detail = "".join(_sub_result_html(s) for s in result.sub_results)
        panels.append(render_accordion(f"panel-bhava-{house}", summary, detail))
    body = (
        '<div class="eyebrow">Shadbala &middot; Bhava Bala</div>'
        '<p class="hint">Equal-house Bhava madhya from the Lagna degree (not Placidus/Sripati). Expand a house to see its breakdown.</p>'
        f'{"".join(panels)}'
    )
    return page_shell("Shadbala &middot; Bhava Bala", "bhava_bala.html", body)
```

```python
# shadbala/shadbala/report/ishta_kashta_page.py
from shadbala.ishta_kashta import compute_ishta_kashta
from shadbala.models import GRAHAS
from shadbala.report.page_shell import page_shell


def render_ishta_kashta_page(chart) -> str:
    results = compute_ishta_kashta(chart)
    header = "<tr><th>Graha</th><th>Uchcha component</th><th>Chesta/Ayana component</th><th>Ishta Phala</th><th>Kashta Phala</th></tr>"
    rows = "".join(
        f"<tr><td class=\"row-label\">{g}</td><td>{r.uchcha_component:.2f}</td><td>{r.chesta_or_ayana_component:.2f}</td>"
        f"<td class=\"total\">{r.ishta_phala:.2f}</td><td>{r.kashta_phala:.2f}</td></tr>"
        for g, r in ((g, results[g]) for g in GRAHAS)
    )
    body = (
        '<div class="eyebrow">Shadbala &middot; Ishta/Kashta Phala</div>'
        '<p class="hint">Ishta (auspicious result) = sqrt(Uchcha Bala &times; Chesta Bala); Kashta (inauspicious) = 60 - Ishta. '
        "Su/Mo use Ayana Bala in place of Chesta Bala (they have no classical Chesta Bala).</p>"
        f'<div class="table-scroll"><table>{header}{rows}</table></div>'
    )
    return page_shell("Shadbala &middot; Ishta/Kashta Phala", "ishta_kashta.html", body)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_report_pages.py -v`
Expected: PASS (4 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/report/page_shell.py shadbala/shadbala/report/index_page.py shadbala/shadbala/report/bala_page.py shadbala/shadbala/report/bhava_bala_page.py shadbala/shadbala/report/ishta_kashta_page.py shadbala/tests/test_report_pages.py
git commit -m "shadbala: add report pages (index, per-bala, Bhava Bala, Ishta/Kashta)"
```

---

### Task 16: Chart-input form + web server

**Files:**
- Create: `shadbala/shadbala/form.py`
- Create: `shadbala/shadbala/server.py`
- Test: `shadbala/tests/test_form.py`
- Test: `shadbala/tests/test_server.py`

**Interfaces:**
- Produces: `generate_form_html() -> str` (from `form.py`, planet-picker chart input + birth-context fields); `parse_chart(fields: dict[str, list[str]]) -> Chart` and `ShadbalaRequestHandler(BaseHTTPRequestHandler)` + `run(port=8000)` (from `server.py`).

Form design: a South Indian diamond where each of the 12 rashi cells is a `<select>`-free static label (rashi is fixed per cell, unlike astakavarga's house-driven grid), and below the diagram, one fieldset per graha (+ Lagna) with sign dropdown, D/M/S number inputs (default 0), and for Ma/Me/Ju/Ve/Sa a retrograde checkbox + optional daily-motion D/M/S. A final fieldset collects birth date/time/sunrise/sunset.

- [ ] **Step 1: Write the failing tests**

```python
# shadbala/tests/test_form.py
from shadbala.form import generate_form_html


def test_form_has_a_field_for_every_graha_and_lagna():
    html = generate_form_html()
    for g in ("Lagna", "Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"):
        assert f'name="{g}_rashi"' in html


def test_form_has_retrograde_and_motion_fields_for_five_planets():
    html = generate_form_html()
    for g in ("Ma", "Me", "Ju", "Ve", "Sa"):
        assert f'name="{g}_retrograde"' in html
        assert f'name="{g}_motion_deg"' in html


def test_form_has_birth_context_fields():
    html = generate_form_html()
    for field_name in ("birth_date", "birth_time", "sunrise", "sunset"):
        assert f'name="{field_name}"' in html
```

```python
# shadbala/tests/test_server.py
from urllib.parse import parse_qs
from shadbala.server import parse_chart
from shadbala.models import GRAHAS


def _base_fields() -> dict[str, list[str]]:
    fields = {
        "Lagna_rashi": ["1"], "Lagna_deg": ["0"], "Lagna_min": ["0"], "Lagna_sec": ["0"],
        "birth_date": ["2000-01-01"], "birth_time": ["09:00"], "sunrise": ["06:00"], "sunset": ["18:00"],
    }
    for i, g in enumerate(GRAHAS):
        fields[f"{g}_rashi"] = [str(i + 1)]
        fields[f"{g}_deg"] = ["0"]
        fields[f"{g}_min"] = ["0"]
        fields[f"{g}_sec"] = ["0"]
    for g in ("Ma", "Me", "Ju", "Ve", "Sa"):
        fields[f"{g}_retrograde"] = []
        fields[f"{g}_motion_deg"] = [""]
        fields[f"{g}_motion_min"] = [""]
        fields[f"{g}_motion_sec"] = [""]
    return fields


def test_parse_chart_builds_all_seven_planets():
    chart = parse_chart(_base_fields())
    assert set(chart.planets.keys()) == set(GRAHAS)
    assert chart.lagna.rashi == 1


def test_parse_chart_blank_motion_becomes_none():
    fields = _base_fields()
    chart = parse_chart(fields)
    assert chart.planets["Ma"].daily_motion is None


def test_parse_chart_reads_retrograde_checkbox():
    fields = _base_fields()
    fields["Ma_retrograde"] = ["on"]
    chart = parse_chart(fields)
    assert chart.planets["Ma"].retrograde is True
    assert chart.planets["Me"].retrograde is False
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd shadbala && python3 -m pytest tests/test_form.py tests/test_server.py -v`
Expected: FAIL — modules don't exist.

- [ ] **Step 3: Write the implementation**

```python
# shadbala/shadbala/form.py
"""Chart-input form: sign/D:M:S per graha (+ Lagna), retrograde/motion for the 5 Chesta grahas, and birth context."""

from shadbala.chart_diagram import RASHI_NAMES
from shadbala.theme import THEME_BASE, VIEWPORT_META

CHESTA_GRAHAS = ("Ma", "Me", "Ju", "Ve", "Sa")
ALL_POINTS = ("Lagna", "Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa")

CSS = f"""
{THEME_BASE}
fieldset {{ border: 1px solid var(--brass-dim); border-radius: 4px; padding: 0.9rem 1rem; margin: 0 0 1rem; }}
legend {{ font-family: var(--font-mono); font-size: 0.75rem; letter-spacing: 0.08em; color: var(--brass); padding: 0 0.4rem; }}
.dms {{ display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; margin-top: 0.4rem; }}
.dms label {{ font-size: 0.78rem; color: var(--muted); display: flex; flex-direction: column; gap: 0.2rem; }}
.dms input, .dms select {{
  background: var(--panel); color: var(--parchment); border: 1px solid var(--brass-dim); border-radius: 3px; padding: 0.3rem 0.4rem; width: 5.5rem;
}}
"""


def _dms_fields(prefix: str) -> str:
    return (
        '<div class="dms">'
        f'<label>Deg <input type="number" min="0" max="29" value="0" name="{prefix}_deg"></label>'
        f'<label>Min <input type="number" min="0" max="59" value="0" name="{prefix}_min"></label>'
        f'<label>Sec <input type="number" min="0" max="59" value="0" name="{prefix}_sec"></label>'
        "</div>"
    )


def _rashi_select(prefix: str) -> str:
    options = "".join(f'<option value="{i + 1}">{name}</option>' for i, name in enumerate(RASHI_NAMES))
    return f'<select name="{prefix}_rashi">{options}</select>'


def _point_fieldset(point: str) -> str:
    extra = ""
    if point in CHESTA_GRAHAS:
        extra = (
            f'<label><input type="checkbox" name="{point}_retrograde"> Retrograde</label>'
            '<div class="dms">'
            f'<label>Motion deg <input type="number" min="0" max="29" name="{point}_motion_deg"></label>'
            f'<label>Motion min <input type="number" min="0" max="59" name="{point}_motion_min"></label>'
            f'<label>Motion sec <input type="number" min="0" max="59" name="{point}_motion_sec"></label>'
            "</div>"
            '<p class="hint" style="margin:0.3rem 0 0">Leave motion blank to use the classical mean daily motion.</p>'
        )
    return (
        f'<fieldset><legend>{point}</legend>{_rashi_select(point)}{_dms_fields(point)}{extra}</fieldset>'
    )


def generate_form_html() -> str:
    point_fields = "".join(_point_fieldset(p) for p in ALL_POINTS)
    birth_fields = (
        '<fieldset><legend>Birth context (for Kala Bala)</legend>'
        '<label>Birth date <input type="date" name="birth_date"></label> '
        '<label>Birth time <input type="time" name="birth_time"></label> '
        '<label>Sunrise <input type="time" name="sunrise"></label> '
        '<label>Sunset <input type="time" name="sunset"></label>'
        "</fieldset>"
    )
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n<title>Shadbala Chart Input</title>\n<style>{CSS}</style>\n</head>\n"
        '<body>\n<div class="page">\n'
        '<div class="eyebrow">Shadbala &middot; Chart Input</div>\n<h1>Cast the Chart</h1>\n'
        '<p class="hint">Sign defaults to Aries and D/M/S default to 0 if left unchanged. Retrograde/motion only apply to Ma/Me/Ju/Ve/Sa.</p>\n'
        '<form method="post" action="/compute">\n'
        f"{point_fields}{birth_fields}\n"
        '<button type="submit" class="btn">Compute Shadbala</button>\n'
        "</form>\n</div>\n</body>\n</html>\n"
    )
```

```python
# shadbala/shadbala/server.py
from datetime import date, time as dtime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from shadbala.form import generate_form_html
from shadbala.models import GRAHAS, BirthContext, Chart, Longitude, PlanetPosition
from shadbala.report.bala_page import render_bala_page
from shadbala.report.bhava_bala_page import render_bhava_bala_page
from shadbala.report.index_page import render_index_page
from shadbala.report.ishta_kashta_page import render_ishta_kashta_page
from shadbala.sthana_bala import compute_sthana_bala
from shadbala.dig_bala import compute_dig_bala
from shadbala.kala_bala import compute_kala_bala
from shadbala.chesta_bala import compute_chesta_bala
from shadbala.naisargika_bala import compute_naisargika_bala
from shadbala.drik_bala import compute_drik_bala
from shadbala.theme import THEME_BASE, VIEWPORT_META

BALA_PAGES = {
    "/bala/sthana": ("Sthana Bala", compute_sthana_bala, "sthana_bala.html"),
    "/bala/dig": ("Dig Bala", compute_dig_bala, "dig_bala.html"),
    "/bala/kala": ("Kala Bala", compute_kala_bala, "kala_bala.html"),
    "/bala/chesta": ("Chesta Bala", compute_chesta_bala, "chesta_bala.html"),
    "/bala/naisargika": ("Naisargika Bala", compute_naisargika_bala, "naisargika_bala.html"),
    "/bala/drik": ("Drik Bala", compute_drik_bala, "drik_bala.html"),
}


def _int_field(fields: dict, key: str, default: int = 0) -> int:
    values = fields.get(key)
    if not values or values[0] == "":
        return default
    return int(values[0])


def _longitude_from_fields(fields: dict, prefix: str) -> Longitude:
    return Longitude(
        rashi=_int_field(fields, f"{prefix}_rashi", default=1),
        deg=_int_field(fields, f"{prefix}_deg"),
        min=_int_field(fields, f"{prefix}_min"),
        sec=_int_field(fields, f"{prefix}_sec"),
    )


def parse_chart(fields: dict[str, list[str]]) -> Chart:
    lagna = _longitude_from_fields(fields, "Lagna")
    planets = {}
    for g in GRAHAS:
        longitude = _longitude_from_fields(fields, g)
        retrograde = bool(fields.get(f"{g}_retrograde"))
        motion = None
        if fields.get(f"{g}_motion_deg", [""])[0] not in ("", None):
            motion = Longitude(
                rashi=1,
                deg=_int_field(fields, f"{g}_motion_deg"),
                min=_int_field(fields, f"{g}_motion_min"),
                sec=_int_field(fields, f"{g}_motion_sec"),
            )
        planets[g] = PlanetPosition(longitude=longitude, retrograde=retrograde, daily_motion=motion)

    b_date = date.fromisoformat(fields["birth_date"][0])
    b_time = dtime.fromisoformat(fields["birth_time"][0])
    sunrise = dtime.fromisoformat(fields["sunrise"][0])
    sunset = dtime.fromisoformat(fields["sunset"][0])
    birth = BirthContext(birth_date=b_date, birth_time=b_time, sunrise=sunrise, sunset=sunset)
    return Chart(lagna=lagna, planets=planets, nodes={}, birth=birth)


class ShadbalaRequestHandler(BaseHTTPRequestHandler):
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
            return
        chart = getattr(self.server, "last_chart", None)
        if chart is None:
            self._send_html(generate_form_html())
            return
        if self.path == "/report" or self.path == "/report/index.html":
            self._send_html(render_index_page(chart))
        elif self.path in BALA_PAGES:
            name, compute_fn, href = BALA_PAGES[self.path]
            self._send_html(render_bala_page(chart, name, compute_fn, href))
        elif self.path == "/bhava":
            self._send_html(render_bhava_bala_page(chart))
        elif self.path == "/ishta-kashta":
            self._send_html(render_ishta_kashta_page(chart))
        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

    def do_POST(self) -> None:
        if self.path != "/compute":
            self._send_html("<h1>404 Not Found</h1>", status=404)
            return
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length).decode("utf-8")
        fields = parse_qs(raw_body)
        chart = parse_chart(fields)
        self.server.last_chart = chart
        self._send_html(render_index_page(chart))

    def log_message(self, format: str, *args) -> None:
        pass


def run(port: int = 8000) -> None:
    server = HTTPServer(("127.0.0.1", port), ShadbalaRequestHandler)
    server.last_chart = None
    print(f"Shadbala form running at http://127.0.0.1:{port}/")
    server.serve_forever()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd shadbala && python3 -m pytest tests/test_form.py tests/test_server.py -v`
Expected: PASS (6 tests)

- [ ] **Step 5: Commit**

```bash
git add shadbala/shadbala/form.py shadbala/shadbala/server.py shadbala/tests/test_form.py shadbala/tests/test_server.py
git commit -m "shadbala: add chart-input form and web server"
```

---

### Task 17: Entry points, README, and end-to-end smoke test

**Files:**
- Create: `shadbala/webapp.py`
- Create: `shadbala/html_report.py`
- Create: `shadbala/example.py`
- Create: `shadbala/README.md`
- Test: `shadbala/tests/test_end_to_end.py`

**Interfaces:**
- Consumes everything built in Tasks 1-16.
- Produces a runnable `shadbala/` project matching `astakavarga/`'s three entry points.

- [ ] **Step 1: Write the failing test**

```python
# shadbala/tests/test_end_to_end.py
"""
Full pipeline smoke test: build one example chart and confirm every stage
runs without error and produces sane output -- not a claim that the
numbers match a published classical chart (see the plan's "Documented
simplifications" and each module's docstring for known approximations).
"""

from datetime import date, time

from shadbala.models import Longitude, Chart, PlanetPosition, BirthContext, GRAHAS
from shadbala.total_shadbala import compute_total_shadbala
from shadbala.bhava_bala import compute_bhava_bala
from shadbala.ishta_kashta import compute_ishta_kashta
from shadbala.report.index_page import render_index_page
from shadbala.report.bala_page import render_bala_page
from shadbala.report.bhava_bala_page import render_bhava_bala_page
from shadbala.report.ishta_kashta_page import render_ishta_kashta_page
from shadbala.sthana_bala import compute_sthana_bala


def example_chart() -> Chart:
    planets = {
        "Su": PlanetPosition(longitude=Longitude(rashi=9, deg=15)),
        "Mo": PlanetPosition(longitude=Longitude(rashi=2, deg=3)),
        "Ma": PlanetPosition(longitude=Longitude(rashi=1, deg=12), retrograde=False),
        "Me": PlanetPosition(longitude=Longitude(rashi=10, deg=8), retrograde=True),
        "Ju": PlanetPosition(longitude=Longitude(rashi=4, deg=20)),
        "Ve": PlanetPosition(longitude=Longitude(rashi=8, deg=2)),
        "Sa": PlanetPosition(longitude=Longitude(rashi=11, deg=25)),
    }
    birth = BirthContext(date(2000, 6, 15), time(14, 30), time(5, 55), time(19, 10))
    return Chart(lagna=Longitude(rashi=5, deg=10), planets=planets, nodes={}, birth=birth)


def test_full_pipeline_runs_without_error():
    chart = example_chart()
    totals = compute_total_shadbala(chart)
    bhava = compute_bhava_bala(chart)
    ishta_kashta = compute_ishta_kashta(chart)
    assert len(totals) == 7
    assert len(bhava) == 12
    assert len(ishta_kashta) == 7


def test_report_pages_all_render():
    chart = example_chart()
    index_html = render_index_page(chart)
    sthana_html = render_bala_page(chart, "Sthana Bala", compute_sthana_bala, "sthana_bala.html")
    bhava_html = render_bhava_bala_page(chart)
    ishta_html = render_ishta_kashta_page(chart)
    for html in (index_html, sthana_html, bhava_html, ishta_html):
        assert "<html>" in html and "</html>" in html
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd shadbala && python3 -m pytest tests/test_end_to_end.py -v`
Expected: FAIL initially only if any wiring bug surfaces (all underlying modules already exist from Tasks 1-16, so this should mostly just confirm integration -- if it fails, debug the specific AttributeError/KeyError before moving on).

- [ ] **Step 3: Write the entry points**

```python
# shadbala/webapp.py
from shadbala.server import run

if __name__ == "__main__":
    run()
```

```python
# shadbala/html_report.py
"""
Computes Shadbala for a fixed demo chart and writes a shadbala_report/
directory of linked HTML pages. Edit `example_chart()` in
shadbala/shadbala's test fixtures style below to use your own chart.
"""

import os
from datetime import date, time

from shadbala.models import BirthContext, Chart, Longitude, PlanetPosition
from shadbala.bhava_bala import compute_bhava_bala
from shadbala.chesta_bala import compute_chesta_bala
from shadbala.dig_bala import compute_dig_bala
from shadbala.drik_bala import compute_drik_bala
from shadbala.kala_bala import compute_kala_bala
from shadbala.naisargika_bala import compute_naisargika_bala
from shadbala.report.bala_page import render_bala_page
from shadbala.report.bhava_bala_page import render_bhava_bala_page
from shadbala.report.index_page import render_index_page
from shadbala.report.ishta_kashta_page import render_ishta_kashta_page
from shadbala.sthana_bala import compute_sthana_bala

BALA_PAGES = [
    ("Sthana Bala", compute_sthana_bala, "sthana_bala.html"),
    ("Dig Bala", compute_dig_bala, "dig_bala.html"),
    ("Kala Bala", compute_kala_bala, "kala_bala.html"),
    ("Chesta Bala", compute_chesta_bala, "chesta_bala.html"),
    ("Naisargika Bala", compute_naisargika_bala, "naisargika_bala.html"),
    ("Drik Bala", compute_drik_bala, "drik_bala.html"),
]


def example_chart() -> Chart:
    planets = {
        "Su": PlanetPosition(longitude=Longitude(rashi=9, deg=15)),
        "Mo": PlanetPosition(longitude=Longitude(rashi=2, deg=3)),
        "Ma": PlanetPosition(longitude=Longitude(rashi=1, deg=12)),
        "Me": PlanetPosition(longitude=Longitude(rashi=10, deg=8), retrograde=True),
        "Ju": PlanetPosition(longitude=Longitude(rashi=4, deg=20)),
        "Ve": PlanetPosition(longitude=Longitude(rashi=8, deg=2)),
        "Sa": PlanetPosition(longitude=Longitude(rashi=11, deg=25)),
    }
    birth = BirthContext(date(2000, 6, 15), time(14, 30), time(5, 55), time(19, 10))
    return Chart(lagna=Longitude(rashi=5, deg=10), planets=planets, nodes={}, birth=birth)


def main() -> None:
    chart = example_chart()
    out_dir = "shadbala_report"
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "index.html"), "w") as f:
        f.write(render_index_page(chart))
    for name, compute_fn, href in BALA_PAGES:
        with open(os.path.join(out_dir, href), "w") as f:
            f.write(render_bala_page(chart, name, compute_fn, href))
    with open(os.path.join(out_dir, "bhava_bala.html"), "w") as f:
        f.write(render_bhava_bala_page(chart))
    with open(os.path.join(out_dir, "ishta_kashta.html"), "w") as f:
        f.write(render_ishta_kashta_page(chart))

    print(f"Wrote {out_dir}/ (index.html + 8 linked pages)")


if __name__ == "__main__":
    main()
```

```python
# shadbala/example.py
"""Prints a plain-text Shadbala summary for a fixed demo chart -- no HTML or server needed."""

from html_report import example_chart
from shadbala.total_shadbala import compute_total_shadbala


def main() -> None:
    chart = example_chart()
    totals = compute_total_shadbala(chart)
    print(f"{'Graha':<5} {'Sthana':>8} {'Dig':>8} {'Kala':>8} {'Chesta':>8} {'Naisargika':>11} {'Drik':>8} {'Total(v)':>9} {'Total(r)':>9} {'Min(r)':>7} Status")
    for graha, r in totals.items():
        status = "OK" if r.passes_minimum else "LOW"
        print(
            f"{graha:<5} {r.bala_totals['Sthana Bala']:>8.2f} {r.bala_totals['Dig Bala']:>8.2f} "
            f"{r.bala_totals['Kala Bala']:>8.2f} {r.bala_totals['Chesta Bala']:>8.2f} "
            f"{r.bala_totals['Naisargika Bala']:>11.2f} {r.bala_totals['Drik Bala']:>8.2f} "
            f"{r.total_virupas:>9.2f} {r.total_rupas:>9.2f} {r.min_required_rupas:>7.1f} {status}"
        )


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run all Shadbala tests to verify everything passes**

Run: `cd shadbala && python3 -m pytest -v`
Expected: PASS (all tests across every module, ~55+ tests)

- [ ] **Step 5: Smoke-test all three entry points**

Run:
```bash
cd shadbala
python3 html_report.py
python3 example.py
```
Expected: `html_report.py` prints `Wrote shadbala_report/ (index.html + 8 linked pages)` and the directory contains 9 files; `example.py` prints a 7-row table. (`webapp.py` is checked by starting it manually and visiting `http://127.0.0.1:8000/` -- not part of the automated smoke test since it blocks the terminal.)

- [ ] **Step 6: Write the README**

```markdown
# Shadbala

Computes Shadbala (six-fold planetary strength) for the 7 classical grahas
-- Su, Mo, Ma, Me, Ju, Ve, Sa -- from a chart you enter (sign + exact
degree/minute/second for the Lagna and each graha), plus Bhava Bala
(house strength, houses 1-12) and Ishta/Kashta Phala (auspicious/
inauspicious result per graha). Also computes and displays the Saptavarga
(7 classical divisional charts: D1, D2, D3, D7, D9, D12, D30).

Requires Python 3.11+ and [pytest](https://pytest.org) (stdlib only
otherwise, no other dependencies).

Every classical constant and formula is transcribed from BPHS and standard
secondary sources -- as with `astakavarga/`, verify against your preferred
source before relying on results for real chart readings. Several
sub-components use documented simplifications where classical texts
disagree or where this tool has no ephemeris/panchanga data available;
these are called out both in the code (module docstrings) and in the
report itself (never silently applied). See
`docs/superpowers/specs/2026-07-25-shadbala-design.md` in the repo root
for the full list.

## Run it as a web form

    python3 webapp.py

Then open `http://127.0.0.1:8000/` in a browser. Enter each graha's sign
and D:M:S (defaults to sign=Aries, 0d0m0s), retrograde/daily-motion for
Ma/Me/Ju/Ve/Sa, and the birth date/time/sunrise/sunset, then submit to see
the multi-page Shadbala report.

## Generate an HTML report

    python3 html_report.py

Computes a fixed demo chart (edit `example_chart()` in
[html_report.py](html_report.py) to use your own) and writes a
`shadbala_report/` directory of linked pages. Open
`shadbala_report/index.html` in a browser.

## Run the console example directly

    python3 example.py

Prints a plain-text summary table (six bala totals + grand total per
graha) to the terminal -- no file or server needed.

## Run the tests

    python3 -m pytest
```

- [ ] **Step 7: Commit**

```bash
git add shadbala/webapp.py shadbala/html_report.py shadbala/example.py shadbala/README.md shadbala/tests/test_end_to_end.py
git commit -m "shadbala: add entry points, README, and end-to-end smoke test"
```

---

## Post-implementation checklist

- [ ] Run `cd shadbala && python3 -m pytest -v` one final time -- all tests pass.
- [ ] Run `cd astakavarga && python3 -m pytest -v` to confirm the earlier restructuring (separate PR/commit) is still unaffected.
- [ ] Open `shadbala_report/index.html` (generated by `html_report.py`) in a real browser and click through every nav link and a few accordion panels to visually confirm the report reads well, matching the frontend-design bar set by `astakavarga`'s existing pages.
- [ ] Update the root `README.md` if the Shadbala README's run instructions changed during implementation.
