# Plan: the validation tier (SR 26-2), for source values and flood losses

Status: reviewed by Yuri, 12 December 2026 (stage B0); decisions in §7. Stage B2a started the same day.

## 1. Why now

The method has three tiers ([method.md](method.md) §2):

- exploration: what is there;
- verification: does crc-sdk deliver what the publisher published;
- validation: are the values fit for a stated use.

Since 11 November the work has built the first two for four sources. Their re-runs are now regression
tests (V10). Validation has never started: §5 says its criteria are "written per kind of source when
that tier starts".

Meanwhile crc-lab publishes numbers that people read. The citywide release flood-nyc-v0.1 gives a cost
per building for 249,900 buildings, and Brooklyn gives losses and break-evens. For those numbers the
open questions are no longer about fidelity:

- Do the numbers make sense?
- Are there unusual spikes?
- Are there losses where no hazard should be?

The plan follows SR 26-2 as the method already does (§3, [references/sr-26-2/](references/sr-26-2/README.md)).
It has two parts:

- **Part 1, source values:** tier 3 of the source project, for the four assessed sources.
- **Part 2, flood losses:** the flood model. This is the first piece of crc-lab that is a "model" in
  SR 26-2's sense (p. 3), because it combines a hazard, a damage curve and a value into a loss estimate.

## 2. How SR 26-2 maps onto the work

| SR 26-2 (attachment page) | Part 1: source values | Part 2: flood losses |
| --- | --- | --- |
| Statement of purpose (p. 6) | `purpose` of each source TOML, plus the use crc-lab makes of it | One line per output: screening cost per building, not a quote (the release data card's opening caution) |
| Materiality (p. 4) | Tier 1 first: a source that feeds a published crc-lab number | The citywide release first (public, 249,900 rows), then Brooklyn |
| Conceptual soundness (pp. 7-8) | Whether what crc-sdk returns can stand for what the user asks (a JRC depth map as a flood hazard at a point; NEX daily values as local weather) | Each rule has a source tag; each [P] assumption has a sensitivity (§5.4) |
| Outcomes analysis (pp. 9-10) | Plausibility checks (§4); agreement with independent data where it exists (V8.3's FEMA zones, USGS peaks, Harvey marks) | Invariants, spikes, two-tier agreement (§5.1-5.3); comparison with what was observed (§5.5) |
| Ongoing monitoring (pp. 9-10) | The checks run inside each regression re-run | The checks run on every release build and in CI |
| Use beyond the intended purpose (p. 7) | Each record names uses it does not support | The data card's "not a quote" line, carried onto the page |
| Effective challenge (p. 5) | Yuri signs; the checks are code that does not share the framework's | Yuri signs; checks read the release table, not the code that built it |
| Third-party products (pp. 11-12) | The publisher's data, through crc-sdk | Hazus curves and unit costs, NYC maps, PLUTO |

## 3. What a validation check is

- **Deterministic code decides the counts.** A check returns how many items it looked at, how many it
  flags, and the list of flagged items, each with its reason and the values that caused it.
- **Two kinds of check:**
  - An **invariant** must flag nothing; one flagged item is a defect to fix or explain.
  - A **screen** lists what deserves a look (spikes, outliers); it has no pass mark.
- **Thresholds are written down before the first run.** Each is tagged [S] (taken from a cited source)
  or [P] (a placeholder, chosen by us). A threshold is not moved to make a result look better. A
  change is a new version of the check, with the reason recorded.
- **Every check has a fault test.** A defect injected into a copy of the data (a dry building given a
  loss, a pixel given a 50 m depth) must be flagged. A check that cannot fail proves nothing (method §2).
- **The judgement is Yuri's.** A check never says "valid". The report puts the counts and flagged
  lists beside the stated purpose, and Yuri writes the judgement: fit for that use, within stated
  limits. Agents may draft checks, thresholds and reports; they do not decide outcomes (method §7).
- **Records.**
  - Part 1 checks are records of the source project, `tier = "validation"`, with C3S categories
    (extremes, consistency, completeness, validation).
  - Part 2 checks are `flood_lab` records (`records.py`).
  - Pages and reports are generated from the records; no number is typed.

## 4. Part 1: source values (tier 3)

These checks use the same reads as the regression runs: the four small JRC boxes, the forty GHCNh
stations, the NEX cells and IBTrACS whole. No new download is needed. Range, step and neighbour tests
follow common practice for climate station data (WMO guidance on quality control), as §5 of the
method says.

| Source | Check | Kind | Threshold |
| --- | --- | --- | --- |
| JRC flood maps | Depth does not decrease from one return period to the next at a pixel | invariant, shown as a count (crc-sdk sets such pixels apart in their own diagnostic, CRC-023-JRC) | none |
| | Depth above a ceiling | screen | [P] 15 m |
| | A wet pixel much deeper than all 8 neighbours (an isolated spike) | screen | [P] more than 3 m above the neighbours' maximum |
| | A wet pixel far from any mapped stream or high above it | screen | [P] distance and height to be set with a stream layer |
| | Agreement with FEMA's 1% zone where both exist (V8.3 gathered the numbers) | outcomes | the share of overlap is reported; no pass mark |
| NEX-GDDP-CMIP6 | `tasmax` at or above `tasmin` on each day and cell | invariant | none |
| | Values outside physical ranges | invariant | [S] to be sourced per variable (WMO extreme records) |
| | `pr` at or above 0 | invariant | none |
| | Daily `pr` above an extreme | screen | [P] 500 mm/day |
| | Jump in `tasmax` from one day to the next | screen | [P] 25 °C |
| | One model far from the others at a cell and year (robust z-score of the annual maximum) | screen | [P] above 4 |
| GHCNh | Values outside range | invariant | [S] WMO practice per element |
| | Step from one report to the next | screen | [P] per element: 10 °C (temperature, dew point), 10 hPa (sea-level pressure) between reports at most 3 h apart; set before the first run, reviewed and accepted as a start on 2026-12-13 |
| | A stuck sensor: the same value repeated for many hours | screen | [P] 24 hours, temperature |
| | A station's annual maximum far above its neighbours' in the same year | screen | [P] robust z-score above 4 among stations within 100 km |
| IBTrACS | Movement between two fixes implying an impossible speed | screen | [P] 120 km/h |
| | Wind against pressure, far from the published wind-pressure relation | screen | [S] relation to be cited |
| | Two agencies' positions for one storm and time far apart | screen | [P] 200 km |

The numbers in the threshold column are proposals for review, not results.

## 5. Part 2: flood losses

A new module, `src/flood_lab/checks/v_plausibility.py`, reads `flood_nyc_buildings.parquet` (and,
later, Brooklyn's results). It writes a record, a CSV of flagged buildings and a short report. It reads
the release as a user would, without importing the code that built it.

### 5.1 Losses without a hazard (invariants)

| Check | Rule |
| --- | --- |
| Rain loss without rain | `rain_eal_ratio_*` above 0 while every `rain_*_class` is 0 |
| Storm-tide loss away from the coast | `coast_eal_ratio` above 0 while `coast_area` is 0 |
| Storm-tide loss above the water | `coast_eal_ratio` above 0 while the 0.2% still-water level is below the ground at the building |
| Damage below the curve's start | A storm's ratio above 0 while depth less first-floor height is at or below the depth where the curve starts |
| Value without occupancy | `value_usd` present while `occupancy_group` is `unknown` |
| A figure without a reason | No figure, and an empty `*_why` |

### 5.2 Order and bounds (invariants)

- Every ratio lies between 0 and 1, and every `*_high` is at least its `*_low`.
- Depth class is ordered: limited ≤ moderate ≤ extreme (`rain_*_class`).
- Damage does not fall as storms get rarer: limited ≤ moderate ≤ extreme, per building.
- The annual ratio is at most the largest storm ratio times the total exceedance probability the
  frequencies give.
- Value per square foot lies within the Hazus unit-cost range of its class.

### 5.3 Spikes and outliers (screens)

- The 0.1% of buildings with the largest rain cost in dollars, each listed with its drivers: value,
  curve, first-floor height, basement, depth class.
- Within each neighbourhood, buildings whose cost per building is far from the neighbourhood's
  (robust z-score above [P] 4).
- Lone wet buildings: wet while every building within [P] 50 m is dry. This catches a point that took
  a class from a map pixel at its edge (rule M-1).
- Storm tide far above rain at inland points ([P] more than 10 times, more than [P] 1 km from the
  shoreline). Storm tide is an upper bound (MC-3), so this lists where that bound is loosest.
- Neighbourhood totals far from what their building count and value predict, as a map for review.

### 5.4 Conceptual soundness: assumptions and their weight

Change one assumption at a time and record how the city total and the neighbourhood ranking move:

- class-2 depth at 0.9144 m (already carried in the release);
- the anchor's annual exceedance probability, 0.5 [P];
- Atlas 14 against the City's storm frequencies (both carried);
- the basement code outside 1-3 family homes ("unverified" in the data card);
- the 10 m search radius of rule M-1.

An assumption that moves the ranking a lot is named on the page beside the result.

### 5.5 Two tiers on one building

16,228 buildings carry both the screening figure and Brooklyn's detailed one. The check gives the
distribution of the ratio between the two and lists the buildings whose ratio lies outside [P] a
factor of 10, with both figures' drivers.

### 5.6 Outcomes analysis

This step compares the model's ranking with what was observed, without retuning anything. The rule is
stated in advance: a disagreement is reported and explained, never fitted away.

- **Rain against claims and complaints.**
  - Rank agreement (Spearman) between modelled rain cost per block group or neighbourhood and NFIP
    claims. `src/flood_lab/sources/nfip.py` already reads Kings County claims by block group; the
    other boroughs use the same reader.
  - The same against 311 flooding complaints and FloodNet events (both read in F5).
  - Maps of hits and misses.
- **Storm tide against Sandy.** The buildings with a storm-tide figure against Sandy's mapped
  inundation extent: the share inside, and the share of inundated buildings without a figure.
  - In Brooklyn the C2 check already compares the Sandy replay with the high-water marks and the MOTF
    depth grid.
  - A citywide extent (the City's Sandy inundation zone) is a new source: its facts and licence are
    read first.
- **Limits of the comparison, stated beside it.**
  - Claims count insured buildings only.
  - 311 reflects who calls.
  - Sandy is one storm, not a frequency.

## 6. Stages

Each stage ends with a report and a stop for review.

| Stage | Content | Size | Needs |
| --- | --- | --- | --- |
| B0 | This plan; the method points to it | done when reviewed | |
| B2a | Part 2 invariants (5.1, 5.2) and screens (5.3) on flood-nyc-v0.1, with fault tests; report | 1 day | the release in `wt-citywide` |
| B2b | Two tiers (5.5) and the sensitivity table (5.4) | 1 day | B2a |
| B1a | Part 1 for JRC and NEX | 1 day | the regression runs' reads |
| B1b | Part 1 for GHCNh and IBTrACS | 1 day | the same |
| B3 | Brooklyn's own outputs (F6 to F9): the same kinds of check on its losses, break-evens and triggers | 1-2 days | B2a |
| B4 | Outcomes analysis (5.6) | 1-2 days | NFIP claims for all five counties; licences read first |

The order puts the flood losses first: they are the numbers shown to people outside CRC, and the
cheapest to check, because the table is already on disk.

## 7. Decisions (Yuri, 12 December 2026)

1. **Thresholds.** The [P] thresholds of §4 and §5 are accepted as a start. They stay [P]; a change is
   a new version of the check, with its reason.
2. **Brooklyn.** Brooklyn's own outputs (F6 to F9) get their own checks, not only where they meet the
   citywide table (5.5). They form a stage of their own after B2b.
3. **Not answered; the default until Yuri decides:**
   - If an invariant flags buildings in v0.1, the list is published in the B2a report beside v0.1,
     and no new release is built without his go.
   - The judgement "fit for use" is written per output.

### Decisions of 13 December 2026 (V12 decisions 4 and 5)

4. **Outcome word.** `reported`, added by B1, is accepted into the record vocabulary for the
   validation tier's screens and comparisons only (`method.md` §2, `core/records.py` `OUTCOMES`).
5. **GHCNh step thresholds.** Set by B1 before its first run, reviewed and accepted as a start. They
   stay [P] (§4 table, `validation_tier/checks.py`).

### The questions as asked


1. **Thresholds.** The [P] thresholds in §4 and §5 are proposals. Accept them as a start, or set others?
2. **First invariants.** If a §5.1 invariant flags buildings in v0.1, fix them in a v0.2 release, or
   publish the list beside v0.1 first?
3. **Fit for use.** Should the judgement be written per output (rain cost, storm-tide bound, fill
   break-even), or once for the release?
4. **Brooklyn.** Should Brooklyn's own outputs (F6 to F9) get the same checks, or only where they
   meet the citywide table (5.5)?
