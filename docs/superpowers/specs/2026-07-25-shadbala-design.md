# Shadbala Calculation — Design

Date: 2026-07-25

## Purpose

Compute Shadbala ("six strengths") for the 7 classical grahas — Su, Mo, Ma,
Me, Ju, Ve, Sa — from a full chart (Lagna + 7 planets, each with sign and
exact degree/minute/second), plus birth-context data needed for the
time-based components. Also compute Bhava Bala (house strength, houses
1–12) and Ishta/Kashta Phala (auspicious/inauspicious result per planet),
since both are derived directly from Shadbala's sub-components. Rahu/Ketu
may be placed in the chart for display but are excluded from all bala math
— classical Shadbala has no formula for the nodes.

This is a new sibling project, not an extension of Ashtakavarga:
Ashtakavarga's `D1Chart` only tracks which house a planet occupies
(Kalapurusha-fixed houses), but Shadbala needs exact longitude (sign +
D°M'S") for Uchcha Bala, Dig Bala, Ayana Bala, etc. The two systems live in
separate, self-contained top-level project directories —
`astakavarga/` and `shadbala/` — each with its own package, entry-point
scripts, tests, and README, per the repo's directory-per-project
convention. The Shadbala project reuses `astakavarga/astakavarga/theme.py`
and the South-Indian diamond-diagram approach from
`astakavarga/astakavarga/chart_diagram.py` (copied and generalized, not
imported cross-project, so each project stays independently runnable) for
visual consistency, but the chart model, constants, and engine are new.

## Data model

```python
# shadbala/models.py

Graha = Literal["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]
NODE = Literal["Ra", "Ke"]

@dataclass
class Longitude:
    rashi: int      # 1=Aries .. 12=Pisces
    deg: int = 0    # 0-29, degrees within the rashi
    min: int = 0    # 0-59
    sec: int = 0    # 0-59

    def to_arcsec(self) -> int:
        """Total arcseconds from 0 Aries: ((rashi-1)*30 + deg)*3600 + min*60 + sec."""

@dataclass
class PlanetPosition:
    longitude: Longitude
    retrograde: bool = False
    daily_motion: Longitude | None = None   # None -> use mean motion for that graha

@dataclass
class BirthContext:
    birth_date: date
    birth_time: time
    sunrise: time     # birth day's sunrise
    sunset: time      # birth day's sunset
    # next day's sunrise is approximated as this sunrise + 24h (day length
    # assumed constant across one day/night — documented simplification)

@dataclass
class Chart:
    lagna: Longitude
    planets: dict[Graha, PlanetPosition]   # all 7 required
    nodes: dict[NODE, Longitude]           # optional, display-only
    birth: BirthContext
```

`daily_motion` defaults to `MEAN_DAILY_MOTION[graha]` (a constant, see
below) when left `None` by the form — the report always shows which value
(user-supplied or mean) was actually used, so the assumption is never
silent.

## Divisional charts (vargas)

```python
# shadbala/vargas.py

VARGAS = ["D1", "D2", "D3", "D7", "D9", "D12", "D30"]

def varga_rashi(longitude: Longitude, varga: str) -> int:
    """
    Standard Parashari varga formulas, e.g.:
    - D1: longitude.rashi itself.
    - D9 (Navamsa): 9 amsas of 3°20' per rashi; movable/fixed/dual signs
      start their amsa count from themselves/9th-from/5th-from respectively.
    - D3 (Drekkana): 3 amsas of 10°; 1st->own rashi, 2nd->5th-from, 3rd->9th-from.
    - D7 (Saptamsa): 7 amsas of ~4.29°; odd rashi starts from itself, even
      rashi starts from the 7th-from.
    - D2 (Hora): 2 amsas of 15°; Sun's/Moon's hora per odd/even rashi rule.
    - D12 (Dwadasamsa): 12 amsas of 2.5°, counted from own rashi.
    - D30 (Trimsamsa): unequal amsas per classical lord table (Mars/Saturn/
      Jupiter/Mercury/Venus spans), odd vs even rashi.
    Each rule is implemented as its own small function with the classical
    reference cited in a comment, in the same spirit as astakavarga's
    BAV_TABLES disclaimer.
    """

def build_varga_chart(chart: Chart, varga: str) -> dict[Graha, int]:
    """Returns {graha: varga_rashi} for all 7 planets (+ Ra/Ke if present, display-only)."""
```

Each varga chart reuses `astakavarga/chart_diagram.py`'s South-Indian
diamond layout, generalized to accept an arbitrary `{house_or_rashi:
[occupants]}` mapping instead of only Kalapurusha D1 houses (D1 is
Kalapurusha-fixed like Ashtakavarga's; D2–D30 are rashi-based sign
placements only, no "house" concept).

## Constants

```python
# shadbala/constants.py

MEAN_DAILY_MOTION: dict[Graha, Longitude]   # classical mean daily motions, Ma..Sa
EXALTATION_POINT: dict[Graha, Longitude]    # deep-exaltation degree, all 7
MOOLATRIKONA: dict[Graha, tuple[int, int, int]]   # rashi, start_deg, end_deg
OWN_SIGNS: dict[Graha, tuple[int, ...]]
FRIENDSHIP: dict[Graha, dict[Graha, Literal["great_friend","friend","neutral","enemy","great_enemy"]]]
SAPTAVARGEJA_POINTS: dict[str, int]  # dignity -> virupa value (moolatrikona=45, own=30, great_friend=22.5, ...)
OJAYUGMA_RULE: ...     # odd/even sign+navamsa affinity per graha (Su/Ma/Ju odd, Mo/Ve even, Me/Sa special)
DIG_BALA_STRONG_HOUSE: dict[Graha, int]     # Su/Ma:10, Mo/Ve:4, Me/Ju:1, Sa:7
NAISARGIKA_BALA: dict[Graha, float]         # Su 60, Mo 51.43, Ve 42.86, Ju 34.29, Me 25.71, Ma 17.14, Sa 8.57
TRIBHAGA_LORDS: ...    # day 1/2/3, night 1/2/3 -> graha
HORA_LORD_SEQUENCE: list[Graha]             # Chaldean order for planetary hours
MIN_REQUIRED_RUPAS: dict[Graha, float]      # Su 5, Mo 6, Ma 5, Me 7, Ju 6.5, Ve 5.5, Sa 5
GRAHA_DRISHTI: dict[Graha, tuple[int, ...]] # full-aspect offsets per graha (all: 7th; Ma: +4,8; Ju: +5,9; Sa: +3,10)
```

Every table carries a "transcribed from classical texts (BPHS) — verify
against your preferred source" comment, matching the disclaimer style
already used in `astakavarga/constants.py`.

## Engine — one module per bala

Each module exposes a `compute_<name>(chart, vargas) -> dict[Graha,
BalaResult]`, where `BalaResult` carries both the final virupa value and a
breakdown of sub-components (each sub-component's inputs, the rule
applied, and its virupa contribution) — the breakdown is what the report's
accordions render.

```python
# shadbala/sthana_bala.py
def uchcha_bala(pos) -> SubResult          # 60 * (1 - angular_distance_from_exact_exaltation/180)
def saptavargeja_bala(chart, vargas) -> SubResult   # sum of dignity points across 7 vargas
def ojayugma_bala(pos, navamsa_rashi) -> SubResult  # rasi + navamsa odd/even affinity
def kendradi_bala(pos, lagna) -> SubResult  # kendra=60, panapara=30, apoklima=15 (whole-sign house from Lagna)
def drekkana_bala(pos) -> SubResult         # male/female/neuter thirds, 15 virupa
def compute_sthana_bala(chart, vargas) -> dict[Graha, BalaResult]

# shadbala/dig_bala.py
def compute_dig_bala(chart) -> dict[Graha, BalaResult]
# strength = 60 * (1 - angular_distance_from_strong_house_cusp / 180), whole-sign house from Lagna

# shadbala/kala_bala.py
def nathonnatha_bala(chart) -> SubResult    # day/night proximity to midday/midnight; Me constant 60
def paksha_bala(chart) -> SubResult         # Sun-Moon angular distance / lunar phase
def tribhaga_bala(chart) -> SubResult       # 1/3-of-day-or-night lord gets 60
def abda_masa_vara_hora_bala(chart) -> SubResult  # 15 virupa each if planet is that period's lord
def ayana_bala(pos, chart) -> SubResult     # declination from tropical longitude + standard obliquity (23.45deg)
def yuddha_bala(chart) -> SubResult         # planetary war: two grahas within 1 deg -> winner +, loser -
def compute_kala_bala(chart) -> dict[Graha, BalaResult]

# shadbala/chesta_bala.py
def compute_chesta_bala(chart) -> dict[Graha, BalaResult]
# Ma/Me/Ju/Ve/Sa only, from retrograde + daily_motion vs. MEAN_DAILY_MOTION.
# Su/Mo explicitly return a BalaResult with value=None and a note explaining
# why (report renders "not applicable" rather than 0), per classical BPHS.

# shadbala/naisargika_bala.py
def compute_naisargika_bala() -> dict[Graha, BalaResult]   # fixed constants, no chart input

# shadbala/drik_bala.py
def compute_drik_bala(chart) -> dict[Graha, BalaResult]
# net = sum(benefic aspects received) - sum(malefic aspects received), via GRAHA_DRISHTI

# shadbala/total_shadbala.py
def compute_total_shadbala(chart, vargas) -> dict[Graha, TotalBalaResult]
# sums the 6 balas per graha (Chesta Bala counted as 0 for Su/Mo in the
# sum, per the "not applicable" note above), in virupas and rupas (/60),
# plus pass/fail vs MIN_REQUIRED_RUPAS.

# shadbala/bhava_bala.py
def compute_bhava_bala(chart, shadbala_totals) -> dict[int, BalaResult]  # houses 1-12
# Bhavadhipati (house lord's total Shadbala) + Bhava Dig Bala (Sun-relative
# illumination) + Bhava Drishti Bala (aspects on the house cusp).
# Equal-house Bhava madhya from Lagna degree (documented simplification,
# not Placidus/Sripati).

# shadbala/ishta_kashta.py
def compute_ishta_kashta(chart, sthana_results, chesta_results, ayana_results) -> dict[Graha, IshtaKashtaResult]
# Ishta = sqrt(uchcha_virupa * chesta_or_ayana_virupa), Kashta = 60 - Ishta.
# For Su/Mo, ayana_bala substitutes for chesta_bala in this formula only
# (documented classical convention, cited in the report).
```

## Report & web app

Multi-page, accordion-based (per prior discussion), generated by a small
`shadbala/report/` package so the static-file writer and the live web app
share the exact same page-generation functions:

```
shadbala/report/
  nav.py              # shared top nav bar HTML, same links on every page
  accordion.py        # generic collapsible-panel component (pure CSS + minimal JS)
  index_page.py        # chart + 7 varga diagrams + summary dashboard table (links to bala pages)
  bala_page.py          # one templated page-builder used for all 6 bala pages, driven by a
                        # per-bala config (title, per-planet sub-component labels/explanations)
  bhava_bala_page.py
  ishta_kashta_page.py
```

- `shadbala/html_report.py` (entry point, run from inside the `shadbala/`
  project directory) computes everything from a hardcoded example chart
  and writes a `shadbala_report/` directory (inside `shadbala/`):
  `index.html`, `sthana_bala.html`, `dig_bala.html`, `kala_bala.html`,
  `chesta_bala.html`, `naisargika_bala.html`, `drik_bala.html`,
  `bhava_bala.html`, `ishta_kashta.html`.
- `shadbala/shadbala/server.py` + `shadbala/webapp.py` serve the same
  pages as HTTP routes (`/`, `/bala/sthana`, `/bala/dig`, `/bala/kala`,
  `/bala/chesta`, `/bala/naisargika`, `/bala/drik`, `/bhava`,
  `/ishta-kashta`), plus `/` GET serving the chart-input form (planet
  picker + sign/D°M'S°/retrograde/motion fields + birth-context fields) and
  `/compute` POST building the `Chart` and redirecting into the report
  pages.
- `shadbala/example.py` (entry point) prints a plain-text summary (six
  bala totals + grand total per planet) to the terminal, no HTML — mirrors
  `astakavarga/example.py`'s role for Ashtakavarga.

Each bala page's accordion panel shows, per planet: the sub-component
name, the raw inputs used, the rule/formula applied (in a plain-English
line, not just a number), and its virupa contribution, ending in that
bala's subtotal — collapsed by default to just planet + subtotal.

## Testing strategy

Mirrors Ashtakavarga's two-layer approach, per module:

1. **Constants spot-checks** (`tests/test_shadbala_constants.py`) — assert
   a handful of well-known values (e.g. `NAISARGIKA_BALA["Su"] == 60`,
   `MIN_REQUIRED_RUPAS["Me"] == 7`) as a tripwire against transcription
   errors.
2. **Per-bala engine tests** (`tests/test_sthana_bala.py`,
   `test_dig_bala.py`, `test_kala_bala.py`, `test_chesta_bala.py`,
   `test_naisargika_bala.py`, `test_drik_bala.py`, `test_bhava_bala.py`,
   `test_ishta_kashta.py`) — hand-computed fixture charts with known
   expected virupa values per sub-component, verified against a classical
   worked example.
3. **Varga tests** (`tests/test_vargas.py`) — known sign+degree ->
   varga-rashi mappings for each of the 7 vargas, from a classical
   reference table.
4. **Page smoke tests** (`tests/test_shadbala_report.py`) — each generated
   page renders without error and contains the expected planet/house
   labels and accordion markup.

## Module layout

Repo root now holds two independent, self-contained project directories
(Ashtakavarga already restructured to match this shape):

```
astakavarga/
  astakavarga/          # existing package, unchanged internals
  tests/
  webapp.py
  html_report.py
  example.py
  README.md
  astakavarga_report.html   # generated

shadbala/
  shadbala/                  # the importable package
    __init__.py
    models.py
    constants.py
    vargas.py
    sthana_bala.py
    dig_bala.py
    kala_bala.py
    chesta_bala.py
    naisargika_bala.py
    drik_bala.py
    total_shadbala.py
    bhava_bala.py
    ishta_kashta.py
    server.py
    form.py               # chart-input HTML + JS (planet picker, D/M/S fields, birth context)
    theme.py              # copied/adapted from astakavarga's theme, independent copy
    chart_diagram.py      # copied/adapted, generalized for varga (rashi-based) charts
    report/
      __init__.py
      nav.py
      accordion.py
      index_page.py
      bala_page.py
      bhava_bala_page.py
      ishta_kashta_page.py
  tests/
    test_shadbala_constants.py
    test_vargas.py
    test_sthana_bala.py
    test_dig_bala.py
    test_kala_bala.py
    test_chesta_bala.py
    test_naisargika_bala.py
    test_drik_bala.py
    test_bhava_bala.py
    test_ishta_kashta.py
    test_shadbala_report.py
  webapp.py
  html_report.py
  example.py
  README.md

README.md               # short root index linking astakavarga/README.md and shadbala/README.md
```

Each project directory is independently runnable: `cd shadbala && python3
webapp.py` / `python3 html_report.py` / `python3 example.py` / `python3 -m
pytest`, exactly mirroring how `astakavarga/` now works.

## Documented simplifications (surfaced in the report, not hidden)

- Sunrise/sunset entered directly; next sunrise approximated as this
  sunrise + 24h (day-length-constant assumption).
- Chesta Bala/mean-motion fallback shown explicitly when a user leaves
  daily motion blank.
- Su/Mo have no Chesta Bala (BPHS); Ayana Bala substitutes for them in the
  Ishta/Kashta formula only.
- Yuddha Bala grouped under Kala Bala (a documented point of variation
  across classical sources).
- Bhava madhya uses equal-house from the Lagna degree, not
  Placidus/Sripati.
- Ayana Bala's declination is approximated from tropical longitude +
  standard obliquity (23.45°), not a true ephemeris.

## Out of scope for this pass

- Rahu/Ketu Shadbala (no classical formula exists)
- Any bala beyond the six + Bhava Bala + Ishta/Kashta Phala (e.g. Sudasa,
  Vimshopaka Bala, Shadvarga/Dasavarga beyond the Saptavarga)
- True ephemeris-based sunrise/sunset or planetary longitude computation —
  all positions and times are user-supplied
