# Bhinnashtakavarga Calculation — Design

Date: 2026-07-18

## Purpose

Compute Bhinnashtakavarga (individual-planet Ashtakavarga tables) from a D1
(rasi) chart, for the 7 classical grahas plus Lagna — Su, Mo, Ma, Me, Ju, Ve,
Sa, As. Rahu and Ketu are excluded, per classical Parashari Ashtakavarga.

Sarvashtakavarga (the summed total across all planets) and any
display/CLI/reporting layer are explicitly out of scope for this pass.

## Data model

```python
# models.py
Planet = Literal["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa", "As"]

@dataclass
class House:
    number: int          # 1-12
    rashi: int            # 1=Aries ... 12=Pisces
    planets: list[str]    # planet codes placed here, e.g. ["Su", "Me"]

@dataclass
class D1Chart:
    lagna_rashi: int              # 1-12
    houses: list[House]           # 12 houses; house[0].number == 1 has rashi == lagna_rashi

    def planet_rashi(self, planet: str) -> int:
        """Look up a planet's rashi by scanning houses."""
```

A chart is constructed via a builder:

```python
def build_chart(lagna_rashi: int, planet_houses: dict[str, int]) -> D1Chart:
    """
    planet_houses: e.g. {"Su": 3, "Mo": 7, "Ma": 1, ...} — house number (1-12)
    each planet occupies. Houses' rashis are auto-filled from lagna_rashi
    using equal-house counting:
        rashi_of_house(n) = ((lagna_rashi - 1 + n - 1) % 12) + 1
    (house 1 == lagna_rashi, house 2 == next rashi, etc.) Ashtakavarga is
    purely rashi-based, so the house system used elsewhere doesn't affect
    AV results — only each point's rashi matters.
    """
```

Rahu/Ketu may be present in `planet_houses` for chart completeness, but the
Ashtakavarga engine only ever reads Su, Mo, Ma, Me, Ju, Ve, Sa, As.

## Constants — the Ashtakavarga point tables

```python
# constants.py
# BAV_TABLES[target_planet][contributor] = tuple of offsets (1-12),
# counted inclusively from the contributor's own rashi, that are
# benefic ("bindu") points for target_planet.
BAV_TABLES: dict[str, dict[str, tuple[int, ...]]] = {
    "Su": {
        "Su": (1,2,4,7,8,9,10,11), "Mo": (3,6,10,11), "Ma": (1,2,4,7,8,9,10,11),
        "Me": (3,5,6,9,10,11,12), "Ju": (5,6,9,11), "Ve": (6,7,12),
        "Sa": (1,2,4,7,8,9,10,11), "As": (3,4,6,10,11,12),
    },
    "Mo": { ... },
    "Ma": { ... },
    "Me": { ... },
    "Ju": { ... },
    "Ve": { ... },
    "Sa": { ... },
    "As": { ... },   # Lagnashtakavarga — less universally standardized across sources
}
```

8 target-planet tables × 8 contributor rows = the "8×8" structure. Each cell
holds a variable-length offset tuple rather than a fixed-size array, since
the number of benefic points varies per cell.

**Risk / caveat:** this encodes roughly 350 individual numbers transcribed
from classical texts (BPHS). Transcription errors are a real risk at this
volume, and the Lagna (As) table has more source-to-source variation than
the 7 planet tables. The constants file is laid out as one clearly-labeled
block per planet to make visual diffing against a printed reference
straightforward. A verification pass against the user's preferred source is
recommended before using results for real chart readings.

## Engine

```python
# engine.py
def build_prastharaka(chart: D1Chart, target_planet: str) -> dict[str, list[int]]:
    """
    Returns {contributor: [0/1 x 12]} — 8 rows (Su..Sa, As), 12 columns
    (rashi 1..12). 1 = bindu (benefic point), 0 = rekha.
    """
    offsets_by_contributor = BAV_TABLES[target_planet]
    matrix = {}
    for contributor, offsets in offsets_by_contributor.items():
        contributor_rashi = chart.planet_rashi(contributor)
        row = [0] * 12
        for offset in offsets:
            target_rashi = (contributor_rashi - 1 + offset - 1) % 12 + 1
            row[target_rashi - 1] = 1
        matrix[contributor] = row
    return matrix

def bhinnashtakavarga(matrix: dict[str, list[int]]) -> list[int]:
    """Column-sums the 8x12 matrix -> 12 values (0-8), one per rashi."""
    return [sum(matrix[c][i] for c in matrix) for i in range(12)]

def compute_all_bhinnashtakavarga(chart: D1Chart) -> dict[str, dict]:
    """
    Runs build_prastharaka + bhinnashtakavarga for all 8 target planets
    (Su, Mo, Ma, Me, Ju, Ve, Sa, As). Returns, per planet:
      {"matrix": <8x12 prastharaka>, "totals": <12-value bhinnashtakavarga>}
    """
```

## Testing strategy

Two independent layers, matching the two independent failure modes:

1. **Engine logic tests** (`tests/test_engine.py`) — use small hand-crafted
   fake `BAV_TABLES` entries (not the real classical ones) with known
   charts, to verify offset/wraparound math and column-summing independent
   of whether the real constants are transcribed correctly.
2. **Constants spot-checks** (`tests/test_constants.py`) — a few unit tests
   asserting specific well-known cells (e.g.
   `BAV_TABLES["Su"]["Su"] == (1,2,4,7,8,9,10,11)`) match a reference text,
   as a tripwire against accidental edits.

## Module layout

```
astakavarga/
  __init__.py
  models.py       # Planet, House, D1Chart, build_chart()
  constants.py    # BAV_TABLES
  engine.py       # build_prastharaka, bhinnashtakavarga, compute_all_bhinnashtakavarga
tests/
  test_engine.py
  test_constants.py
```

## Out of scope for this pass

- Sarvashtakavarga (summed total across all 7 planets)
- Any CLI, pretty-print, or display/reporting layer
- Trikona/ekadhipatya/other AV reduction (samsodhana) rules
