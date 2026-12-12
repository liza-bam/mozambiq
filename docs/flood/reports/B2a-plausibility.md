# Report B2a: plausibility of the citywide release flood-nyc-v0.1

Date: 2026-12-12 · branch `flood/validation-b2a` · release flood-nyc-v0.1 (commit 092007bd) · reviewed by Yuri 2026-12-12

This is stage B2a of the [validation plan](../../validation/plan-validation-tier.md) (§5.1 to §5.3).

- **Record:** `site/flood/tests/records/v-plausibility.json`. All numbers below come from it.
- **Flagged rows:** `data/cache/flood/validation/b2a/v_plausibility_flagged.csv` (git-ignored, 109,159 rows).
- **Rebuild:** `just flood-validate-b2a --release <release folder>`.

The checks read the release table and its `meta.json` as a user would; they import none of the code that
built the release. An invariant must flag nothing; a screen lists what deserves a look. No check says
"valid". The judgement per output is Yuri's (plan §7).

## 1. What holds

Eight invariants flag nothing:

| Check | Examined | Flagged |
| --- | ---: | ---: |
| Rain loss where no rain map floods the building | 249,900 | 0 |
| Storm-tide loss outside the coastal area | 249,900 | 0 |
| Value without occupancy | 2,280 | 0 |
| A figure missing with no reason given | 23,361 | 0 |
| Depth classes in order, after the carry of D-20 (`rain_class_carried` true in exactly the 935 buildings whose raw classes are out of order) | 249,900 | 0 |
| Rain loss per year recomputed from the storm ratios with the stated frequencies, trapezoid plus tail, and the D-20 carry (largest difference 2.78e-17) | 246,544 | 0 |
| Dollars = ratio × value; break-even = avoided loss × the annuity factor in `meta.json` | 227,764 | 0 |
| Value per square foot within the Hazus 7 unit costs (Tables 6-2/6-3, brought to 2026 by CWCCIS), read from the PDF independently of the builder | 227,821 | 0 |

So no building has a rain loss without a mapped flood or a storm-tide loss outside the coastal area, and
the headline figures can be recomputed from the table.

## 2. What is flagged, with the likely cause

The causes below are read in the code or the rules; none is confirmed building by building.

| Check | Flagged | Likely cause | Defect? |
| --- | ---: | --- | --- |
| Ratio outside [0, 1] | 1,100 | All in the dry-floodproofing measure columns, between -1.3e-18 and 0: float rounding of "before less after" | No; rounding. Clip at 0 in the next release |
| Negative dollar amounts | 1,100 | The same rows; most negative -9.70e-11 | As above |
| Damage falls as storms get rarer | 490 | The per-storm columns keep the mapped classes; the D-20 carry applies only to the loss per year | No; by rule D-20. Say so in the data card |
| Storm-tide loss per year with zero damage at 1-in-10, 100 and 500 years | 6,448 | The loss per year integrates the still-water curve to 1,000 years and beyond; damage that starts between 500 and 1,000 years counts in the year's figure only. Largest such ratio 5.76e-4 | Probably not; to confirm |
| High end below low end | 5,794 | All in the measure columns, none in the rain or storm-tide figures. See 2.1 | **Question for Yuri** |

### 2.1 Basement fill avoids nothing at the high end in 5,271 buildings

In 5,560 buildings, the fill measure's avoided loss at the high end is below the low end; in 5,271 of
them it is exactly 0. Example: BIN 3251923, three-family home (RES3F) with a basement, first floor
0.56 m above ground, class 2 in every storm.

| End | Depth used | Rain loss ratio per year | Avoided by fill |
| --- | --- | ---: | ---: |
| Low | 0.3048 m, below the first floor | 0.030184 | 0.030184, all of it |
| High | 0.6096 m, above the first floor | 0.043638 | 0 |

- **Break-even (the most worth spending on fill):** $4,231,762 at the low end, $0 at the high end.
- **Why the high end is 0:** the fill curve has no damage below the first floor (D-20). At the high end
  the water is above the floor, and the fill curve then gives the same damage as the basement curve, so
  filling the basement avoids nothing.
- **Why that looks wrong:** a filled basement still cannot be damaged, so the avoided loss would
  normally be at least the basement's share.
- **What to decide:** whether the fill curve is right above the first floor, or whether "high" should
  be read as a scenario rather than an upper bound for avoided amounts. The fill break-even appears on
  the citywide page and in the Canarsie slide (median $8,041), so this matters for what is shown.

## 3. Screens (for review, no pass mark)

| Screen | Listed | Examined | Note |
| --- | ---: | ---: | --- |
| Largest 0.1% of rain cost | 228 | 227,184 | From $227,310 up; the largest is BIN 1045212, $2,934,846 a year (RES3F, first floor 0.22 m) |
| Outliers in their neighbourhood, rain (robust z above 4) | 13,644 | 227,158 | 89 of 214 neighbourhoods have a median absolute deviation of 0 (most buildings dry), so the z-score cannot screen 31,744 buildings there |
| Outliers in their neighbourhood, storm tide | 11,666 | 80,101 | 16 neighbourhoods with deviation 0 |
| Lone wet buildings (none of the buildings within 50 m wet) | 465 | 177,090 | A further 2,258 wet buildings have no building within 50 m at all |
| Storm tide over 10 times rain | 54,632 | 80,123 | 53,726 of them have no rain loss at all; without a shoreline layer the 1 km condition was not applied, so this screen says little |

The neighbourhood z-score is the wrong tool where most buildings are dry. B2b should screen on the wet
buildings only.

## 4. Not checked

| Check | Why |
| --- | --- |
| Storm-tide loss above the water | The table carries no ground elevation and no still-water level |
| Damage below the curve's start | The table names the curve but not its ordinates; a basement curve starts below the floor, so depth below the floor is not a defect by itself |
| Annual loss at most the peak times the total probability | Implied wherever the recomputation of §1 matches; not run on its own |
| Neighbourhood totals map | A map for review, left for B2b |

## 5. Checks of the checks

- **Fault tests:** 31 offline tests in `tests/flood/test_v_plausibility.py`. Each invariant has a test
  that plants its defect and must flag it, and one clean case.
- **Lint:** clean.
- **Release record:** the record's verdict is "fail", because invariants flag rows. That is what the
  record should say until the flags are fixed or a rule is changed. It shows on the flood project's
  tests page.

## 6. For Yuri

1. **The fill question (2.1):** is the fill curve above the first floor right, and how should the high
   end be shown?
2. **Rounding:** clip the tiny negatives at 0 in the next release?
3. **Data card:** state that per-storm columns keep the mapped classes and only the per-year figure
   carries them (490 buildings)?
4. **Storm tide:** confirm the 1,000-year cause of the 6,448 buildings, building by building, in B2b?

Models: the checks and the run were built by an Opus 5.5 agent (175,805 tokens, 40 tool calls, 9 min 10 s).
The spot checks and this report were written by Opus 5.5 in the main session (tokens not available).

## 7. Decisions (Yuri, 12 December 2026)

1. Fill: look into the fill curve above the first floor, and how the high end is shown, in B2b.
2. Rounding: clip the tiny negatives at 0 in the next release.
3. Data card: state that the per-storm columns keep the mapped classes and only the per-year figure
   carries them.
4. Storm tide: confirm the 1,000-year cause of the 6,448 buildings building by building, in B2b.

No new release is built without his go; B2b changes the code, and the release is rebuilt when he says.
