# Report B3: plausibility of Brooklyn's own outputs, F6 to F9

Date: 2026-12-12 · branch `validation/stage-b3` · awaiting review. Decisions of 2026-12-13 (V12
decision 6) applied as check version 2: see §7. Sections 1 to 6 describe version 1 as first run.

This is stage B3 of the [validation plan](../../validation/plan-validation-tier.md) (§3, §5; decision 2
of §7: Brooklyn's own outputs get their own checks).

- **Record:** `site/flood/tests/records/v-brooklyn.json`. Every number below comes from it.
- **Flagged items:** `data/cache/flood/validation/b3/v_brooklyn_flagged.csv` (git-ignored, 6,670 rows,
  all from the screens).
- **Rebuild:** `just flood-validate-b3` (add `--no-event-losses` to read the committed files only).
- **Code and tests:** `src/flood_lab/checks/v_brooklyn.py`, `tests/flood/test_v_brooklyn.py`.

The checks read what F6 to F9 published, as a user would: the committed files under
`site/flood/data/f6` to `f9`, and the asset coordinates in `assets_oed.csv`. One further input is
F6's full building event-loss table (`data/cache/flood/f6/event_losses_buildings_main.parquet`,
238,833 rows). F6 left it in the cache, not committed. The record lists it among its inputs, with its
checksum. No code that built these outputs is imported. Each rule recomputed here is taken from
`docs/algorithms.md` §15–§34 and `docs/flood/loss-rules.md`.

An invariant must flag nothing; a screen lists what deserves a look. No check says "valid". The
judgement for each output is Yuri's (plan §7).

## 1. What holds

All 24 invariants that could be run flag nothing:

| Stage | Check | Examined | Flagged |
| --- | --- | ---: | ---: |
| F6 | Loss on a building in the sums with no wet run (`runs_read` 0) | 16,827 | 0 |
| F6 | Loss on a building with no row in the event table (dry in every storm) | 16,827 | 0 |
| F6 | Event row with a loss while the wall depth (intensity + first-floor height) is under 0.05 m, or a −4 ft read without a basement | 238,833 | 0 |
| F6 | Loss at 1 in 10/100/500 with depth there under 0.05 m (buildings and substations) | 50,529 | 0 |
| F6 | Substation rows: depth used = raw depth from 0.05 m up, else 0; no loss below 0.05 m | 2,400 | 0 |
| F6 | Ratios in [0, 1]; building EAL and loss at 1 in T between 0 and the value | 308,589 | 0 |
| F6 | Loss = ratio × mid value, every event row | 241,233 | 0 |
| F6 | Ratio does not fall as depth on the curve rises, per asset (and family) | 241,233 | 0 |
| F6 | Depth, ratio and loss at 1 in 10 ≤ 100 ≤ 500, per asset | 67,404 | 0 |
| F6 | Event losses add to `main__buildings`; buildings + substations add to `main__<family>` | 750 | 0 |
| F6 | Per building: runs add to 150; `runs_read` = its rows; EAL = Σ loss × mass | 33,654 | 0 |
| F6 | mass = weight / 1,000, masses sum to 1; every published EAL = the mean of the year-loss table | 191 | 0 |
| F6 | Exceedance curve: loss rising, probabilities falling, equal to the year table's | 251 | 0 |
| F6 | CRC's VaR and the tools' 1 in T recomputed from the year table | 72 | 0 |
| F7 | Avoided loss ≥ 0 (beyond 1e-12 of the baseline) | 199,137 | 0 |
| F7 | Avoided ≤ baseline; measure EAL = baseline − avoided; avoided per value | 185,817 | 0 |
| F7 | Break-even = avoided × A(r, L), with the stated rates and lives; FM8 per metre; annuity factors | 1,716 | 0 |
| F7 | FM8 portfolio = sums over buildings; F7 baseline = F6 year by year; Σ avoided × mass = avoided EAL | 290 | 0 |
| F7 | Avoided does not fall as H rises; "hold" ≤ "zero"; FM1 0.3 m ≤ 0.9 m | 218,847 | 0 |
| F8 | Trigger levels (attachment, exhaustion, share of positive years) from each set's years table | 156 | 0 |
| F8 | Payment frequency, pure premium and basis-risk figures recomputed per year | 348 | 0 |
| F8 | Storm panels: paid exactly when the value meets the attachment; share of the limit | 16 | 0 |
| F8 | Day scores against the fused label (counts, precision, recall, PR-AUC); two-of-N vote | 269 | 0 |
| F9 | CSI from its hit/miss/false-alarm counts; ECE from its reliability bins | 15 | 0 |
| F9 | Each set's EAL = the mean of its year table; exceedance curves; solver years = F6 | 2,208 | 0 |

So the published losses, measures, triggers and the emulator's extended table can be recomputed from
what is published, and they agree. Some details:

- **No loss without water.** The shallowest wall depth of a row read on the curve is 0.0500002 m, just
  above the dry threshold of 0.05 m (BD-6). All 93,384 rows read at the −4 ft clamp are on buildings
  with basement Y (BD-3). Of 2,400 substation rows, 2,012 were set dry.
- **Payments only where the trigger is met.** No payment occurs in a year whose index is below the
  attachment: the payouts recomputed year by year give the published frequency and pure premium in
  every set.
- **F7 rounding.** 3,353 avoided values lie below 0 within rounding. The most negative is −$1.86e-9,
  in one year of `annual_avoided.csv`. This is the same kind of rounding as citywide (B2a §2), smaller
  by far than the 1e-12 tolerance.

## 2. Flagged by the invariants

Nothing. Three findings came up while the checks were built. Each was traced to how a file is
printed, not to the outputs themselves:

- **Exceedance curve.** The year tables print losses to 12 significant digits, so an exact match of
  the curve's points against them fails. The check now matches within 1e-9 relative + $0.01 [P].
- **Index (c) at 10 years.** The published `level_attach` is the raw level (0); the attachment is the
  smallest positive value, as §31 states. The check now compares each with its own definition.
- **One day lies on the trigger's edge.** On 2025-08-13 one of 12 sensors recorded a peak:
  `day_indices.csv` prints 0.0833333, and the 10-year attachment for (c) is 0.08333333333. Read
  literally from the published day table, this day does not pay. F8 counts it as paid, which gives
  6 paid days and precision 0.33 in the 1-of-12 sensitivity; read literally it would be 5 and 0.40.
  - Likely cause: F8 compares the unrounded share 1/12. The day table prints 6 significant digits.
  - The check now accepts a meet within 1e-5 relative [P] and lists that day
    (`paid_only_within_print_rounding`).
  - The main 2-of-12 scores are not affected.

## 3. Screens (for review, no pass mark)

| Screen | Listed | Examined | Note |
| --- | ---: | ---: | --- |
| FM8 avoids nothing at its highest height (0.9 m, "zero"): the citywide fill question | 2,413 | 5,840 buildings with a loss | Baseline EAL of the 2,413: $9,328,929. "Hold" reading: 2,419 |
| Largest 0.1% of building EAL | 17 | 16,827 | From $580,842 up; these 17 carry 23.9% of the buildings' EAL |
| Robust z above 4, wet buildings only (one study area) | 4,179 | 10,639 | Median $66.14, scaled MAD $98.07, so z = 4 at $458; 4,799 wet buildings have EAL 0 |
| Lone wet buildings (none of the buildings within 50 m wet) | 61 | 10,639 | 288 more wet buildings have no building within 50 m |

### 3.1 The fill question in Brooklyn

The citywide B2a §2.1 question asked about FM8 dry floodproofing. Of the 5,840 buildings with a
loss, 2,413 avoid nothing at H = 0.9 m.

- **2,409 have every loss below the first floor.** In every storm with a loss the depth on the curve
  is below 0. This was checked row by row in the event table. FM8 leaves the curve below the floor
  unchanged (algorithms.md §20), so it cannot avoid anything there.
  - 1,278 of the 2,413 have a basement.
  - Buildings without one are on curves such as hazus_struct_204 (no basement) that carry damage below the
    floor, likely Hazus's own ordinates (not checked against `curves.yaml` here).
- **4 have every loss above the floor lying above 0.9 m**, so the barrier is overtopped in each storm
  (for example B-3060024: its loss rows lie 3.0 to 3.8 m above the floor).
- **Largest example:** B-3059901, RES3A with a basement, first floor 0.282 m, curve
  hazus_struct_205. Baseline EAL $395,642; avoided at 0.9 m $1.2e-11.
- **For Yuri:** the citywide fill question had its own cause (B2b §3). This one is the stated FM8 rule
  (below-floor damage unchanged), applied as written. Whether a dry-floodproofed building should
  still take its below-floor damage is the same kind of question.

### 3.2 Largest losses and outliers

- **Largest:** B-3424451, RES3F, EAL $5,808,962 a year.
  - Value $388,653,932, a Hazus substitute (A-8).
  - First floor 0.002 m, no basement, curve hazus_struct_204, wet in 42 runs; loss at 1 in 100
    $109,017,059.
  - Likely driver: the substitute value of a large footprint, together with a floor at grade.
- **Next:** B-3398150 ($1,563,085, NSI value $135,978,538, floor 0.031 m) and B-3396741 ($1,538,800,
  floor 0.011 m). Both are RES3F on curve 204.
- **The z-score screen says little here.**
  - About half of the wet buildings have an EAL of 0, so the median is $66 and the cut is $458.
  - 4,179 buildings lie beyond it. The robust z-score is not a useful screen on a distribution this
    skewed.
- **Lone wet buildings.** These 61 may be points that a single pixel of the wall band wets (D-1).
  Example: B-3391186, wet in 39 runs, EAL $718,566, depth 0.359 m at 1 in 100, with 3 buildings
  within 50 m, all dry in every run. This is a screen; no cause was checked.

## 4. Not checked

| Check | Why |
| --- | --- |
| F9 scores recomputed from the held-out predictions | The predictions are not published (cache `data/cache/flood/f9/predict/eval/`, one grid per year, not committed). Only the scores and their counts are in `f9/scores.json`; §1 recomputes the scores from those counts, which checks consistency, not the predictions |
| F9 per-storm median CSI and the asset scores | Not recomputable from the published lists (the per-storm lists hold only some of the storms; the asset scores publish no counts) |
| F8 basis-risk figures of the 6,000-year set | Its year losses are published without labels, so they cannot be matched to `years_more_years.csv`; frequency and pure premium are checked |
| F8 scores with Groundsource read as negative | The score names no index column |
| F8 1-of-12 frequency block (`c_one_of_12`) | Its attachment and exhaustion are not stated beside it |
| Without the cache table | The two building event-table invariants become "not checked", and five others check substations and the published sums only (`--no-event-losses`) |

## 5. Checks of the checks

- **Fault tests:** `tests/flood/test_v_brooklyn.py` builds a small toy of F6–F9's published files,
  worked by hand.
  - Every invariant has a clean case on it and at least one planted defect it must flag: 25 clean
    cases, 38 planted defects.
  - A test checks that no invariant is left without a fault test. Other tests cover the screens, the
    "not checked" paths and the payout rule.
- **Results:** 88 passed with `tests/test_projects.py`; lint clean.
- **Record verdict:** "not judged". No invariant fails; the screens and one "not checked" have no
  verdict.

## 6. For Yuri

1. **FM8 below the floor (§3.1):** 2,409 of 5,840 buildings with a loss gain nothing from FM8, by its
   rule. Keep the rule, or treat a sealed building's below-floor damage as avoided too?
2. **Print precision (§2):** print F8's day indices with more digits, so the published table decides
   2025-08-13 by itself?
3. **Event-loss table:** commit F6's building event table (4.8 MB) so that these checks run from the
   repository alone, or keep it in the cache?
4. **Robust z:** drop it for Brooklyn, or screen the loss ratio (EAL / value) instead of dollars? Either
   would be a new version of the check.

## 7. Decisions of 2026-12-13 (check version 2)

Yuri agreed with each proposal of §6 (V12 decision 6). The record now carries `check_version` 2.

1. **FM8 below the floor:** a dry-floodproofed building now takes no damage below its first floor
   either (main reading "zero"; CH-41, `docs/algorithms.md` §20). F7 was rerun (F6 is not needed:
   F7 reads F4's depths). Brooklyn at H = 0.9 m, all buildings:

   | | Before | After |
   | --- | ---: | ---: |
   | Avoided EAL | $55,223,432 | $77,690,938 |
   | EAL with the measure (baseline $88,779,473) | $33,556,041 | $11,088,535 |
   | Avoided EAL, non-residential only | $9,559,389 | $10,134,224 |
   | Buildings with a benefit (all; non-residential) | 3,776; 823 | 5,836; 1,042 |
   | Break-even at 7%, 20 y (all) | $585.0 M | $823.1 M |
   | Break-even per metre of perimeter at 7%, 20 y (all; non-residential) | $569; $457 | $801; $484 |
   | Screen §3.1: buildings with a loss that avoid nothing | 2,413 | 4 |

   The 2,409 buildings whose every loss lay below the floor now avoid all of it ($9,256,741 of
   baseline EAL). The 4 left are those overtopped in every storm with a loss (B-3000203,
   B-3060024, B-3061080, B-3393659). At 0.3 m the avoided EAL goes from $35.40 M to $57.87 M.
   The sensitivity "hold" is unchanged ($14.35 M at 0.9 m): it keeps the below-floor damage by its
   definition (CH-34).
2. **Print precision:** F8 writes `day_indices.csv` with round-trip digits. 2025-08-13 now reads
   0.08333333333333333, which meets the 1-of-12 attachment as printed. The check's allowance of
   1e-5 for six printed digits is gone (1e-9 only), and no day relies on print rounding. Every other
   F8 output is unchanged.
3. **Event table:** F6's building event table is committed as
   `site/flood/data/f6/event_losses_buildings_main.parquet` (4.8 MB, the same file B3 read,
   sha256 `7c0b6a09…`). `risk.metrics` writes this copy beside the cache's, and B3 reads it from
   the repository.
4. **Robust z:** dropped for Brooklyn. 82 items are now listed by the screens (6,670 before; 4,179
   of those were the robust z).

Every invariant still flags nothing.

Models: the checks, the run and this report were written by an Opus 5.5 agent (tokens not visible to
the agent).
