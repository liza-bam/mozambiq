# Report B2b: sensitivity, two tiers and the open B2a questions

Date: 2026-12-12 · branch `flood/validation-b2b` · release flood-nyc-v0.1 (commit 092007bd) · awaiting review

This is stage B2b of the [validation plan](../../validation/plan-validation-tier.md) (§5.3 to §5.5). It
also answers the B2a decisions (B2a report §7).

- **Record:** `site/flood/tests/records/v-sensitivity.json`.
- **Building lists:** `data/cache/flood/validation/b2b/` (git-ignored).
- **Rebuild:** `just flood-validate-b2b --release <folder> --maps-cache <cache>/flood`.

Unlike B2a, this stage runs the release's own engine with one assumption changed at a time. Before
changing anything it reproduces the release:

- rain loss per year, the fill measure and storm-tide loss per year: largest difference 0.0;
- the depth classes at 10 m: 0 mismatches;
- Canarsie's median fill break-even: $8,040.78, shown as $8,041.

## 1. The heaviest assumption: the 10 m search radius

A building is a point. It takes the deepest flood class mapped within 10 m of that point (rule M-2 in
`page_mine`; the plan called it M-1). Changing only that radius:

| Radius | City rain loss per year, low | high | Change | Buildings wet in the Extreme map | Rank agreement of neighbourhood totals |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 m (release) | $331,978,885 | $506,683,117 | | 177,090 | 1 |
| 5 m | $121,487,490 | $184,755,148 | -63% | 79,553 | 0.91 |
| 0 m (the point itself) | $8,266,153 | $12,919,073 | -97% | 2,025 | 0.56 |

- **What it means:** almost all of the city's rain loss comes from flooding mapped *next to* a
  building, not under its point.
- **Likely cause** (not verified): the City's maps leave building footprints unflooded and flood the
  streets and yards around them. Then 0 m measures the map's treatment of footprints, not the
  building's risk, and some radius is needed.
- **Why it matters:** the size of the radius sets the size of the result. 10 m is a [P] placeholder,
  and no other assumption moves the total by more than a quarter.
- Radii above 10 m were not run: they would wet buildings that have no page record.

## 2. Other assumptions, one at a time

| Assumption | Low | High | Rank agreement (low / high) |
| --- | ---: | ---: | ---: |
| Class 2 cut at 3 ft instead of 2 ft | unchanged | +24.9% | 1.00 / 0.998 |
| Atlas 14 frequencies instead of the City's | -31.2% | -31.3% | 0.996 / 0.997 |
| Zero-damage anchor at AEP 1/3 instead of 0.5 | -6.5% | -6.4% | 0.999 / 0.999 |
| Zero-damage anchor at AEP 1.0 | +19.4% | +19.2% | 0.994 / 0.996 |
| City subgrade flag read as "no basement" outside 1-3 family homes (17,381 buildings) | -3.3% | -2.9% | 0.997 / 0.999 |

These move the city total but hardly the ranking of neighbourhoods; the radius moves both.

The plan's basement assumption as worded (the PLUTO basement code outside 1-3 family homes) touches no
building: rule A-5 uses that code only for single-building lots of 1-3 family homes. The variant in the
last row is the agent's reading of the intent, not the plan's wording.

## 3. Basement fill above the first floor (B2a §2.1)

Today a filled basement takes no damage below the first floor and the basement curve (B) from the
floor up, so fill avoids nothing once water tops the floor. The alternative tested ("fill-N") gives a
filled basement the same class's no-basement curve (N), on the reading that a filled basement makes it
a building without one.

| Rule | End | Avoided per year, city | Avoided 0 | Avoided below 0 | Median break-even |
| --- | --- | ---: | ---: | ---: | ---: |
| Current | low | $88,754,427 | 105,975 | 0 | $7,553 |
| Current | high | $115,090,047 | 101,508 | 0 | $9,856 |
| Fill-N | low | $88,028,119 | 99,093 | 5,190 | $7,678 |
| Fill-N | high | $113,601,291 | 89,352 | 8,567 | $10,186 |

- **Zero at the high end:** fill-N removes these cases (5,274 to 0) but creates negative ones. In
  8,567 buildings, filling the basement would *raise* the loss.
- **All in RES3:** every negative case is a RES3 apartment building (curves 204 N and 205 B).
- **The cause, read in `curves.json`:** above the first floor the Hazus N curve is *higher* than the B
  curve (0.15 against 0.12 at the floor, 0.25 against 0.20 at 0.61 m). A Hazus ratio is a share of
  the building's value, and the two curves describe different buildings.
- **Example:** BIN 3251923 (RES3F) loses $106,293 a year more with fill-N at the high end.
- **Neither rule is right above the floor:**
  - the current one says fill does nothing there;
  - fill-N says it does harm, an artefact of comparing two curves of different buildings.
- **The headline barely moves.** Canarsie's median break-even:

| Rule | Low | High |
| --- | ---: | ---: |
| Current (shown in the demo) | $8,041 (1,509 homes) | $8,484 (1,426) |
| Fill-N | $8,334 (1,588) | $9,145 (1,559) |

**Proposal:** keep the current rule and show the low end as the figure. State on the page that fill is
counted only for water below the first floor, so the break-even is a lower bound where water can top
the floor. A better rule (B curve less its basement share, needing Hazus's split of the curve) is a
research item, not a fix.

## 4. Storm tide: the 6,448 buildings (B2a §2)

**All 6,448 confirmed.** Their first damage lies between 500 and 1,000 years in every one.

- None lies beyond 1,000 years, and no other case occurs.
- The median onset is 667 years (5th percentile 512, 95th percentile 953).
- The loss per year counts these rare storms; the 1-in-10, 100 and 500 columns do not reach them.
- Beyond 1,000 years the depth is held, not grown: CRC's completion holds the 1,000-year depth (read in
  the code).

**Not a defect.** The data card could say that the per-year storm-tide figure counts storms up to
1,000 years.

## 5. Two tiers on one building

16,228 buildings carry both the screening figure and Brooklyn's detailed one. They are different
models:

- **Detailed:** 150 catalogue storms through a 2D model, with depths at the walls.
- **Screening:** the City's depth classes at three frequencies.

| | Against screening high |
| --- | ---: |
| Both 0 | 10,288 |
| Detailed only above 0 | 4,516 |
| Screening only above 0 | 387 |
| Both above 0 | 807 |
| Median ratio detailed / screening (both finite) | 0.13 |
| Rank agreement, all / both above 0 | 0.20 / 0.52 |

- **Where they disagree most:** $71.25M of detailed loss per year lies in buildings that the screening
  tier gives no loss at all. In total, $82.42M detailed against $31.76M screening high.
- **The two tiers see different buildings as wet.** Where both see a loss they agree moderately
  (0.52). The likely cause links to §1: the 2D model floods at the wall, and the screening tier reads
  a map within 10 m of a point.
- **Buildings outside a factor of 10** (363 in all):
  - 350 have the detailed figure lower; 192 of them are wet only in the Extreme 2080 map, which
    points to the conservative 1% tail (D-14);
  - 13 have it higher, likely through value (median value ratio 15).

## 6. Neighbourhood outliers on wet buildings only

Screening only the wet buildings, as B2a proposed:

| | Rain (high end) | Storm tide |
| --- | ---: | ---: |
| Wet buildings | 110,045 in 202 neighbourhoods | 74,343 in 107 neighbourhoods |
| Not screened (fewer than 10 wet) | 10 neighbourhoods, 38 buildings | 22 neighbourhoods, 78 buildings |
| Flagged (robust z above 4) | 10,577 | 10,764 |

Every neighbourhood now has a spread above 0. The flagged lists are in the cache folder for review.

## 7. Builder changes in this branch (B2a decisions)

These take effect when the release is rebuilt, at Yuri's go.

- An avoided ratio below zero by less than 1e-12 is written as 0; a larger negative is kept for the
  checks to flag.
- The data card states that the per-storm columns keep the mapped classes and only the per-year
  figure carries them.

## 8. For Yuri

1. **Radius:** 10 m sets the size of the result. Keep it as [P] and say so prominently? Or study it
   first: test against the Ida marks and 311, or in B4?
2. **Fill:** keep the current rule, show the low end, and state that fill counts only water below the
   first floor?
3. **Two tiers:** they disagree on which buildings are wet. Should B4's comparison with claims and 311
   be the referee?
4. **Storm tide:** add the 1,000-year sentence to the data card?

Models:

- An Opus 5.5 agent built the analysis, its 15 tests and the run (181,719 tokens, 53 tool calls,
  15 min 52 s).
- Opus 5.5 in the main session did the builder changes, the curve check and this report (tokens not
  available).
