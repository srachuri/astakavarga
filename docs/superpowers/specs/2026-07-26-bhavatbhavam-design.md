# Bhavat Bhavam Decipherer — Design

Date: 2026-07-26

## Purpose

Compute and present **Bhavat Bhavam** ("house from house") for a real input
chart: treating any house H as a temporary Lagna and counting N positions
from it yields a derived house, which carries a secondary layer of meaning
(e.g. the 11th-from-5th shows gains from children; the 12th-from-7th shows
a partner's losses; the 7th-from-7th collapses back to the 1st). This is a
relabeling lens applied on top of an ordinary whole-sign chart, not a new
strength/calculation system — the output is structural (derived house,
sign, occupying planets, house lord, lord's placement, and a templated
interpretation), not a hand-curated prediction library.

This is a new sibling project, following the repo's directory-per-project
convention (`astakavarga/`, `shadbala/`, and now `bhavatbhavam/`), each
self-contained with its own package, entry-point scripts, tests, and
README. Unlike Ashtakavarga's Kalapurusha-fixed houses (house 1 is always
Aries), Bhavat Bhavam needs a **real Lagna**: houses are numbered from the
actual Ascendant sign, since house lordship (which planet rules a given
house) is central to the technique. `theme.py` and the South-Indian
diamond chart-diagram approach are copied and adapted from
`astakavarga/astakavarga/chart_diagram.py` (independent copy, not a
cross-project import, so each project stays independently runnable),
generalized to number houses from the real Lagna sign rather than
Kalapurusha-fixed.

## Data model

```python
# bhavatbhavam/models.py

Graha = Literal["Su", "Mo", "Ma", "Me", "Ju", "Ve", "Sa"]
NODE = Literal["Ra", "Ke"]

@dataclass
class Chart:
    lagna_rashi: int                       # 1=Aries .. 12=Pisces
    planets: dict[Graha, int]              # graha -> rashi, all 7 required
    nodes: dict[NODE, int] = field(default_factory=dict)  # optional, display-only

    def house_of_rashi(self, rashi: int) -> int:
        """House number (1-12) counted from lagna_rashi. House 1 = lagna_rashi's sign."""

    def rashi_of_house(self, house: int) -> int:
        """Inverse of house_of_rashi: which sign occupies a given house number."""
```

Whole-sign houses only: no cusp/degree system, no D°M'S° fields — this
matches how Bhavat Bhavam is classically applied (sign-based house
counting) and keeps chart input to sign pickers only. Rahu/Ketu are
optional and display-only: they have no sign lordship, so they can never
be a `lord` and are excluded from lordship logic, but do appear in
`planets_present` when they happen to occupy a derived house.

## Constants

```python
# bhavatbhavam/constants.py

SIGN_LORDS: dict[int, Graha]
# 1:Ma (Aries), 2:Ve (Taurus), 3:Me (Gemini), 4:Mo (Cancer), 5:Su (Leo),
# 6:Me (Virgo), 7:Ve (Libra), 8:Ma (Scorpio), 9:Ju (Sagittarius),
# 10:Sa (Capricorn), 11:Sa (Aquarius), 12:Ju (Pisces)

HOUSE_SIGNIFICATIONS: dict[int, str]
# Noun-phrase per house used as the "subject" when a house is the base (H).
# e.g. 1:"self & identity", 2:"wealth & family", 3:"effort & siblings",
# 4:"home & mother", 5:"children & creativity", 6:"obstacles & service",
# 7:"partnership & marriage", 8:"transformation & longevity",
# 9:"fortune & dharma", 10:"career & status", 11:"gains & aspirations",
# 12:"loss & liberation"

POSITIONAL_MEANING: dict[int, str]
# Template phrase per offset N, used to describe "the Nth thing relative to
# a subject". e.g. 2:"the resources/support of", 3:"the effort behind",
# 6:"obstacles/debts to", 7:"the counterpart/opposition to",
# 11:"the gains from", 12:"the loss/expenditure of"

MARQUEE_OFFSETS: tuple[int, ...] = (2, 6, 11, 12)
# Flagged for every base house — the four most commonly invoked counts
# (wealth/obstacle/gain/loss) regardless of which house is the base.

MARQUEE_NAMED: dict[tuple[int, int], str]
# Specific (base_house, offset) pairs with a classical name/note, e.g.
# (7,7): "7th-from-7th collapses back to the 1st — partner's partner is self",
# (10,10): "10th-from-10th — career as seen through career (public standing)",
# (8,8): "8th-from-8th — longevity/crisis compounded",
# (12,12): "12th-from-12th — loss of loss (recovery/hidden gain)"
```

Both `HOUSE_SIGNIFICATIONS` and `POSITIONAL_MEANING` carry a "these are
generation templates, not a hand-curated prediction library — verify
against your preferred classical source" disclaimer, matching the
disclaimer style already used for `BAV_TABLES` in `astakavarga/constants.py`.

## Engine

```python
# bhavatbhavam/engine.py

@dataclass
class BhavatBhavamResult:
    base_house: int                # H
    offset: int                    # N (1-12)
    derived_house: int             # ((H - 1) + (N - 1)) % 12 + 1
    derived_rashi: int             # chart.rashi_of_house(derived_house)
    planets_present: list[str]     # grahas (+ "Ra"/"Ke") occupying derived_house
    lord: Graha                    # SIGN_LORDS[derived_rashi]
    lord_house: int                # chart.house_of_rashi(chart.planets[lord])
    interpretation: str            # templated, see below
    is_marquee: bool
    marquee_note: str | None       # populated only for MARQUEE_NAMED pairs

def compute_bhavat_bhavam(chart: Chart, base_house: int) -> list[BhavatBhavamResult]:
    """12 results (offset 1..12) for one base house."""

def compute_full_matrix(chart: Chart) -> dict[int, list[BhavatBhavamResult]]:
    """All 12 base houses -> their 12 results each (144 total)."""
```

`interpretation` is generated as: `f"The {ordinal(N)} house from the
{ordinal(H)} ({HOUSE_SIGNIFICATIONS[H]}) is house {derived_house}: {POSITIONAL_MEANING[N]} {HOUSE_SIGNIFICATIONS[H]}."`
— purely structural, no invented predictive claims. Chart-specific facts
(`planets_present`, `lord`, `lord_house`) are reported as separate data
fields alongside the sentence, not woven into it.

`is_marquee` is `True` when `offset in MARQUEE_OFFSETS` or `(base_house,
offset) in MARQUEE_NAMED`; it drives report highlighting only, not any
different calculation.

## Report & web app

Single static HTML page (no multi-page nav needed — the content per base
house is structurally identical, so tabs beat separate files):

```python
# bhavatbhavam/report.py
def render_report(chart: Chart) -> str:
    """
    Chart diagram (South-Indian diamond, houses numbered from real Lagna)
    at the top, followed by 12 tab buttons (Base House 1..12). Each tab's
    panel holds a 12-row table: Offset N | Derived House | Sign | Planets |
    Lord | Lord's House | Interpretation. Marquee rows get a highlighted
    background + a tooltip/inline note from marquee_note when present.
    Tab switching is vanilla JS (show/hide panels by data attribute) - no
    server round-trip, so the same generated HTML works standalone or
    served by webapp.py.
    """
```

- `bhavatbhavam/html_report.py` (entry point): hardcoded example chart ->
  writes `bhavatbhavam_report.html` in the project root, mirroring
  `astakavarga/html_report.py`.
- `bhavatbhavam/bhavatbhavam/server.py` + `bhavatbhavam/webapp.py`: GET
  `/` serves the chart-input form (Lagna sign picker + 7 planet sign
  pickers + optional Ra/Ke), POST `/compute` builds the `Chart` and
  renders the same report page.
- `bhavatbhavam/example.py` (entry point): prints one base house's 12-row
  table as plain text to the terminal, no HTML — mirrors
  `astakavarga/example.py`'s role.

## Testing strategy

Mirrors the two-layer approach already used in this repo:

1. **Model tests** (`tests/test_models.py`) — `house_of_rashi`/
   `rashi_of_house` round-trip correctly for several Lagna signs.
2. **Constants spot-checks** (`tests/test_constants.py`) — assert a
   handful of well-known values (e.g. `SIGN_LORDS[1] == "Ma"`,
   `SIGN_LORDS[7] == "Ve"`) as a tripwire against transcription errors.
3. **Engine tests** (`tests/test_engine.py`) — a hand-computed fixture
   chart with known expected `derived_house`/`lord`/`interpretation`/
   `is_marquee` for a representative set of (H, N) pairs, including the
   4 named marquee combos.
4. **Report smoke test** (`tests/test_report.py`) — generated page
   contains all 12 tab buttons, all 12 panels, and at least one
   highlighted marquee row.

## Module layout

```
bhavatbhavam/
  bhavatbhavam/               # importable package
    __init__.py
    models.py
    constants.py
    engine.py
    theme.py            # copied/adapted from astakavarga, independent copy
    chart_diagram.py    # copied/adapted South-Indian diamond, real-Lagna houses
    report.py
    server.py
    form.py
  tests/
    test_models.py
    test_constants.py
    test_engine.py
    test_report.py
  webapp.py
  html_report.py
  example.py
  README.md
  bhavatbhavam_report.html   # generated

README.md   # root index gains a third bullet linking bhavatbhavam/README.md
```

Independently runnable exactly like the sibling projects: `cd
bhavatbhavam && python3 webapp.py` / `python3 html_report.py` / `python3
example.py` / `python3 -m pytest`.

## Documented simplifications (surfaced in the report, not hidden)

- Whole-sign houses only — no cusp/degree system, consistent with
  classical Bhavat Bhavam usage.
- Rahu/Ketu are display-only: no sign lordship, excluded from `lord`/
  `lord_house` logic, shown only when occupying a derived house.
- Interpretation sentences are templated (`POSITIONAL_MEANING` ×
  `HOUSE_SIGNIFICATIONS`), not a hand-curated per-combo prediction
  library — called out in the report itself, same disclaimer spirit as
  `BAV_TABLES`.
- No dasha/transit overlay and no strength-weighting of the derived
  house's lord — output is purely positional/structural.

## Out of scope for this pass

- Divisional charts (D9, D10, etc.) — Bhavat Bhavam applied only to the D1.
- Aspect (drishti) analysis on derived houses.
- Any planetary-strength judgment (e.g. whether the derived house's lord
  is exalted/debilitated) — that's Shadbala's domain, not this project's.
