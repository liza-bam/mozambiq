# Hail project and explorer ported to crc-sdk 1.2.0 and crc-framework 1.2.0

Date: 2026-12-12 · crc-sdk 0.11.2 to 1.2.0, crc-framework 0.6.0 to 1.2.0 for `src/crc_lab/` and
`src/crc_data_explorer/` · awaiting review

Stage P of the plan of 2026-12-12 (port and speedups). Since the move to crc-sdk 1.0.0 (2026-11-24,
`docs/reports/u3-crc-1.0.0.md`) the hail project and the explorer were frozen: their data under
`site/data/` was the 0.11.2 build, their tests parked, their recipes stopped. They now run on the pins
(1.2.0 since 2026-12-10, `docs/reports/u5-crc-1.2.0.md`). Branch `port/crc-1.2.0-hail`, on top of main
637006a. Not merged, not pushed, nothing sent upstream.

## What was ported

| Commit | Group | 0.11 names removed | 1.2.0 replacement |
| --- | --- | --- | --- |
| d61f9f5 | H3 cells | `crc_sdk.geometry.vector.polyfill_wkb` | `lab_common.h3cells` over `h3` 4.5, the same rules (polygon in overlap mode, lines by sampled points) |
| b4f528a | Curves | `CDFCurveFitPolicy`, `HazardDataset.from_table`, `TemporalWindow`, `SourceProvenance` | Knots built in `crc_lab.curves.fit`, `Dataset.from_quantiles(QuantileColumns(...))`, `.fit(HurdleQuantileFit / QuantileFit)`, `FitFailure.KEEP_EVIDENCE`; `SourceIdentity`, `ResourceIdentity` |
| ce9a849 | Impacts | `crc_sdk.impacts.ImpactExpression` | `crc_framework.Impact.tabulated` per curve; the solar plant cases (glass class, mounting, stow) in one `crc_sdk.ContextualImpact` |
| 69e1ca3 | Explorer and horizons | `CRCCatalog`, `CRCOpenPlan`, `IBTrACSPlan`, `NOAAExtremeWaterLevelPlan`, `BlockExtremaPolicy`, `HazardDataset`, `read_hazard_*`, `curve_quantiles` | `CRCOpen`, `NOAAWaterLevels`, `GHCNh`, ERA5, `JRC`, `IBTrACS`; `Dataset`, `decode_curves`, `Dataset.evaluate` |
| 2045253, d48e7e8 | Recipes, pages, wording | the "stop until the port" lines of the justfile | hail and explorer build steps back in the pages workflow |
| 360a8fd | Rebuild | | `site/data/` explorer hazards, catalog, manifest; plant assets and loss; reports 3 and 5 |

Every test of the hail project and the explorer runs again: `PARKED_TESTS` is empty and `PARKED_FILES`
no longer names any of their files. It still names three files of the validation project, and
`just upstream-surface` still finds 31 removed names, all in those three projects' modules (see "Checks"):

| Kept on 0.11 | Why |
| --- | --- |
| `data_source_check/adapters/crc/jrc_flood_011.py` and its test | The 0.11 JRC assessment, kept as the previous version (planned) |
| `data_source_check/adapters/crc/era5.py` and its test | Draft assessment (V6) not yet ported; outside the plan's Stage P table |
| `data_source_check/adapters/crc/noaa_water_levels.py` and its test | The same |

The plan's "done" test asked for the last two to be gone as well. Porting them restates what crc-sdk does
in two draft assessments of the validation project, so it was left for Yuri to schedule.

### Source layers of the explorer

The builders in `crc_data_explorer/sources.py` are ported (CO-OPS through `NOAAWaterLevels`, GHCNh
through `SampleFit`, ERA5 on the 0.25° ARCO store, JRC depths) but were not run: `just sources` needs the
network and large downloads, and the pages workflow does not run it. `site/data/sources/` is unchanged,
still the 0.11.2 build of 2026-11-24. IBTrACS tracks cannot be rebuilt on 1.2.0: `IBTrACS(agency=...)`
returns maximum wind and minimum pressure per point, not `NAME`, `SEASON`, `NATURE`, `USA_SSHS`, the
wind radii, `USA_RMW` or `USA_ROCI` that the storm layer (and the tour's storm player) is built from, so `build_tracks`
stops with that message and the committed `ibtracs.json` is kept.

## How the two builds were compared

- **Frozen build**: `data/` of the main checkout (`/Users/yuri/work/crc/crc-lab`, files of 2026-11-10,
  built with crc-sdk 0.11.1/0.11.2 and crc-framework 0.6.0) and `site/data/` at main 637006a (the public
  build of 2026-11-24, commit a18dd3f).
- **New build**: `data/` and `site/data/` of this worktree at 360a8fd.
- Both local builds start from the same NOAA Storm Events files (the cache holds the 2026-11-10
  download), so the hail comparison is like for like. The committed Storm Events layer
  (`site/data/storm-events/`) and the hail and gust curve files (`site/data/hazards/hail_size/2025.json`,
  `site/data/hazards/thunderstorm_gust/2025.json`) are not rebuilt by this branch: they stay at the
  2026-11-24 snapshot, and the pages workflow rebuilds them from a fresh download on deploy.
- Tolerance for the hail and gust curves: relative 1e-6 on every parameter and return level, set by the
  probe of step P1 (`probe_fit.py` in the handoff folder, 200 cells, max relative difference 5e-8).
- Return levels of a hurdle curve are computed from its parameters with one formula for both builds:
  0 when the annual non-exceedance probability p = 1 - 1/T is at or below the atom, else the Gumbel
  quantile of (p - atom) / (1 - atom). Tabulated curves are read by linear interpolation of their knots.

The comparison scripts are not part of the repository; every number below was printed by them.

## Cells

| Check | Frozen | New | Result |
| --- | --- | --- | --- |
| Storm events with cells | 166,214 | 166,214 | Every event's cell list equal |
| Cells touched by a hail report | 2,534 | 2,534 | Same set |
| Cells touched by a thunderstorm wind report | 2,488 | 2,488 | Same set |
| Curve cells, hail and gust (Texas at r5) | 2,566 | 2,566 | Same set |
| Hail cells with a hurdle (Gumbel) curve | 2,531 | 2,552 | The 2,531 are all among the 2,552; 21 more (next section) |
| Gust cells with a hurdle (Gumbel) curve | 2,515 | 2,537 | The 2,515 are all among the 2,537; 22 more |
| Point-mass cells (no report in the pooled ring), hail / gust | 14 / 29 | 14 / 29 | Same cells, value 0 |

## Hail and gust curves

The new build follows 0.11's method on 1.2.0 (`src/crc_lab/curves/fit.py`): each cell's pooled samples
(the cell and its six neighbours, 1996–2025) are sorted, clipped at 0 and resampled to 1,001 knots on
`linspace(0, 1)`; the 999 interior knots go to `Dataset.from_quantiles(QuantileColumns(cell, probabilities))`
and are fitted with `HurdleQuantileFit(GUMBEL_RIGHT)`, the atom at 0 taking the zero plateau's largest
probability; a cell whose fit fails keeps its knots (`FitFailure.KEEP_EVIDENCE`).

**Cells fitted in both builds** (2,531 hail, 2,515 gust):

| Quantity | Hail, max relative difference | Gust, max relative difference |
| --- | --- | --- |
| Atom probability | 0 (absolute) | 0 (absolute) |
| Location and scale | 9.1e-8 | 6.2e-8 |
| 1 in 2 years | 6.4e-7 | 4.1e-9 |
| 1 in 5 | 9.0e-8 | 5.1e-9 |
| 1 in 10 | 4.9e-8 | 5.6e-9 |
| 1 in 20 | 8.3e-8 | 5.5e-9 |
| 1 in 50 | 6.6e-8 | 7.0e-9 |
| 1 in 100 | 3.1e-8 | 1.2e-8 |

All within 1e-6. The 1-in-2-year hail value has the largest relative gap because it sits just above the
atom in a few cells, where the level is small.

**Cells tabulated in the frozen build, fitted now** (21 hail, 22 gust): above the tolerance. In 0.11.2 the
Gumbel fit of these cells failed and the knots were kept as a tabulated curve
(`treatment = tabulated_fallback` in the frozen diagnostics). Re-running crc-framework 0.6.0's
`fit_hurdle_quantiles` on the same knots gives, for all 43, "gumbel_r fitting did not converge after
349–391 iterations". crc-framework 1.2 solves location and scale exactly (u5), so all 43 converge
(normalised RMSE 0.021–0.050 hail, 0.022–0.040 gust, like the other cells). They are cells with few
non-zero years (atom 0.82–0.97 hail, 0.77–0.98 gust): hail mostly in the far west (13 of 21 west of
103°W), gust spread over the state. A tabulated curve is a step function of 30 years of pooled reports; the
fit smooths it:

| Return period | Hail: cells changed, largest change (old to new, mm) | Gust: cells changed, largest change (old to new, m/s) |
| --- | --- | --- |
| 1 in 2 | 0 | 0 |
| 1 in 5 | 0 | 1, 25.7 to 24.6 |
| 1 in 10 | 6, 1.9 to 28.1 | 3, 25.7 to 24.1 |
| 1 in 20 | 14, 44.5 to 36.1 | 14, 14.2 to 24.4 |
| 1 in 50 | 21, 63.5 to 51.9 | 21, 26.8 to 22.8 |
| 1 in 100 | 21, 44.5 to 55.2 | 22, 36.0 to 31.5 |

At 1 in 100 years the change is −6 % to +24 % for hail (median +7 %) and −16 % to +7 % for gust (median
+1 %). The large 1-in-10 change is a cell whose 0.9 quantile falls on the edge of the zero plateau: the
step curve reads 1.9 mm there, the fitted curve 28.1 mm. This is an upstream improvement, not a change of
method; whether to keep it is for Yuri (below). The same happens in the sensitivity variants
(`docs/reports/3-curves-sensitivity.md`, curve kinds): their tabulated rows fall from 21–24 to 0–2 (hail)
and from 10–26 to 0–5 (gust); the city values printed there are unchanged.

None of the 250 plants lies in one of the 43 cells: the hail return levels on the plant panel
(`site/data/assets/solar_tx.geojson`) differ by at most 5.0e-8 relative, the gust return levels not at all.

## 1-in-100-year hail size at ten city centres

The cell containing each city centre (`crc_lab.curves.sensitivity.CITIES`); all are hurdle cells in both
builds.

| City | Hail, frozen (mm) | Hail, new (mm) | Relative difference | Gust, frozen (m/s) | Gust, new (m/s) |
| --- | --- | --- | --- | --- | --- |
| Houston | 61.720 | 61.720 | 2.5e-9 | 37.711 | 37.711 |
| Dallas | 106.167 | 106.167 | 2.9e-10 | 41.783 | 41.783 |
| San Antonio | 94.145 | 94.145 | 5.3e-9 | 41.137 | 41.137 |
| Austin | 82.070 | 82.070 | 1.8e-9 | 38.652 | 38.652 |
| Fort Worth | 85.083 | 85.083 | 1.9e-9 | 40.358 | 40.358 |
| El Paso | 51.367 | 51.367 | 2.7e-9 | 34.926 | 34.926 |
| Amarillo | 93.788 | 93.788 | 1.6e-9 | 43.448 | 43.448 |
| Lubbock | 107.672 | 107.672 | 2.8e-10 | 44.541 | 44.541 |
| Corpus Christi | 46.291 | 46.291 | 1.2e-9 | 39.073 | 39.073 |
| Midland | 86.492 | 86.492 | 5.6e-10 | 43.654 | 43.654 |

Gust differences are at most 4.0e-9 relative.

## Plant loss

`data/assets/solar_tx_hail_loss.parquet`, 250 plants, frozen and new:

| Total a year | Frozen | New |
| --- | --- | --- |
| Reports as they are | $82.43 million | $82.43 million |
| Bias-corrected per cell | $321.84 million | $321.84 million |
| Bias-corrected per region | $311.62 million | $311.62 million |

Every numeric column is equal to the last bit: loss is computed from the events at each plant and the v0
curves, not from the fitted hazard curves, and the ported impacts give the same damage ratios (their
tables agree with the callables to 1.7e-16, report 5). The only changed column is the text
`assumption_notes`. `solar_tx.parquet`, `reporting_bias.parquet` and `radar_plants.parquet` are equal, and
`site/data/assets/plants.json` differs only in `built_at`.

## Explorer: the eight CRC Open hazards

The explorer now reads the CRC Open release `ssp585-global-2026-11-30-dataset2-v1` (frozen:
`ssp585-global-2026-10-20-v1`). crc-sdk's release notes for 1.2.0 describe the new release: future periods
are ten-year climatologies around each horizon (2050 is 2046–2055; `manifest.json` now records each
horizon's period and the rule), each curve takes the family with the least error over its quantiles
(generalized Pareto, Weibull and left Gumbel beside GEV and Gumbel), counts of days that barely vary are
stored as `discrete` curves. So values change by design. Cell sets are equal for every hazard and horizon
(2,566 cells at r5; 16,892 at r7 for river flood). Changes, cell by cell, over all cells:

| Hazard | Unit | Families, frozen → new (three horizons) | 1 in 2: median change | 1 in 100: median change (median abs. relative; 95th pct.) | Direction at 1 in 100 |
| --- | --- | --- | --- | --- | --- |
| tx_max | K | Gumbel → GEV 6,374, Weibull max 616, Weibull min 507, GPD 201 | +0.01 to +0.25 | +0.05 to +0.62 (0.06–0.19 %; ≤0.6 %) | Up in 57–98 % of cells |
| tn_min | K | Gumbel → Weibull min 4,361, GEV 1,340, Weibull max 1,329, left Gumbel 668 | +0.59 to +0.89 | −2.3 to −2.9 (0.8–1.1 %; ≤1.8 %) | Down in over 99.5 % of cells |
| rx1day | mm (was "mm/day") | Gumbel → GEV 4,724, GPD 1,658, Weibull min 1,316 | −0.6 to −2.2 | +13.8 to +17.3 (11–13 %; ≤42 %) | Up in 76–92 % of cells |
| wind_max_daily_max | m/s | Gumbel → GEV 2,928, Weibull max 2,757, Weibull min 1,896, GPD 117 | −0.003 to +0.10 | −0.13 to −0.58 (2.3–3.7 %; ≤6.7 %) | Down in 61–91 % of cells |
| fwi | 1 (was "dimensionless") | Gumbel → Weibull min 4,894, GPD 2,761, GEV 23, Weibull max 20 | +1.9 to +4.9 | −7.8 to −15.7 (7–12 %; ≤17 %) | Down in 86 to over 99.5 % of cells |
| spei | 1 | Gumbel → Weibull min 5,559, Weibull max 1,271, left Gumbel 464, GEV 233, GPD 171 | 0 (many cells at the atom) | −0.79 to −0.86 (28–29 %; ≤38 %) | Down in over 99.5 % of cells |
| hot_days | count (was "days") | Gumbel → GPD 4,299, Weibull max 2,276, GEV 1,123; hurdle 7,505 → 4,661 | +0.8 (2030), −0.06 (2050), +5.3 (2080) | +3.0, −1.8, +7.4 days (4–9 %; ≤29 %) | Up in 94 % of cells (2030) and 79 % (2080), down in 75 % (2050) |
| rflood | m | GEV, unchanged | 0 | 0 | Equal |

Ranges are over the horizons 2030, 2050 and 2080. No Texas cell has a `discrete` curve in these eight
hazards (the kind is listed in each file for the page).

Reading:

- **The seven climate hazards** change in every cell. The new release's values differ for three reasons
  at once: a ten-year climatology instead of the previous release's horizons, a family chosen by least
  error instead of Gumbel everywhere, and the release's other input changes (noisy inputs left out). This report does not separate them;
  the release notes say results computed from the previous release will differ. Which family causes which move
  was not examined. At 1 in 100, 95 % of cells move by at most 0.6 % for tx_max
  and 1.8 % for tn_min; the largest single change is 3.0 K for tx_max and 5.5 K for tn_min.
- **River flood** is the same release data (WRI depths, single years). Every fitted and point-mass cell is
  identical; 82 to 138 tabulated cells per horizon differ at 1 in 500 years by at most 3.3e-16 m
  (0.0 then, 8e-17 now: rounding in crc-framework 1.2's interpolation). The file now states the
  probability semantics (`annual_value_distribution`) and the release's longer description.
- **Labels**: units follow the release (`mm/day` to `mm`, `days` to `count`, `dimensionless` to `1`),
  `value_semantics` is the release's text (for most variables now the variable name), the attribution
  reads "RiskThinking". `catalog.json` now lists variable ids and each hazard's periods instead of row,
  byte and partition counts.

## Speed

Baseline on crc-sdk 1.2.0 before Stage S (the speedups), one run each on this machine, the day of the
port (wall seconds, peak resident memory in MB):

| Step | Command | Wall (s) | Peak (MB) |
| --- | --- | --- | --- |
| storm-events | `python -m crc_lab.storm_events.build --mode offline` | 38.5 | 2,175 |
| curves | `python -m crc_lab.curves.build --verify` | 41.7 | 931 |
| curves-sensitivity | `python -m crc_lab.curves.build --sensitivity` | 148.2 | 1,091 |
| assets | `python -m crc_lab.assets.build` | 5.18 | 552 |
| reporting-bias | `python -m crc_lab.assets.reporting_bias` | 18.01 | 365 |
| radar: swdi (all 31 years cached) | `python -m crc_lab.radar.swdi` | 0.09 | 39 |
| radar: build | `python -m crc_lab.radar.build` | 67.95 | 234 |
| radar: compare_cells | `python -m crc_lab.radar.compare_cells` | 5.38 | 273 |
| impacts | `python -m crc_lab.impacts.build` | 20.64 | 219 |
| impacts: risk_layer | `python -m crc_lab.risk_layer` | 4.64 | 233 |
| data (explorer build, verify) | `python -m crc_data_explorer.build --verify` | 98.03 | 913 |
| site-hail | `python -m crc_lab.check_site` | 0.08 | 24 |
| site-explorer | `python -m crc_data_explorer.check_site` | 0.03 | 24 |

No 0.11.2 timings were recorded for the same steps, so there is no before-and-after for the port itself.

### Stage S: after the speedups

Each step was profiled first (`cProfile`), and only what the profile showed was changed. The hail fits
themselves were not the cost: crc-framework's quantile fits take about 1.4 s of the 42 s curves build, so
`Runtime(workers=...)` and the larger fit tables of the plan had nothing to gain there. The costs were
in our own loops and in how often a file was read or evaluated.

Wall seconds and peak resident memory (MB) from `/usr/bin/time -l`, one run each on this machine on
2026-12-12, same inputs before and after. "Before" is the baseline above; where it was measured again
in the Stage S session, that figure follows in brackets (the machine was shared with another build, so
single runs vary by a few seconds).

| Step | Before (s) | After (s) | Peak before (MB) | Peak after (MB) | What did it (technique) | Commit |
| --- | --- | --- | --- | --- | --- | --- |
| curves-sensitivity | 148.2 | 62.4 | 1,091 | 1,101 (parent; 3,443 summed over parent and workers) | the ten variant-hazard fits in an ordered process pool (S-a); each written curve file read once (S-c, decode once) | 932ac55, 6577a8e |
| data (explorer, verify) | 98.0 [76.2] | 36.7 | 913 [975] | 1,105 | each CRC Open file read and evaluated once for its three horizons, not once per horizon (S-e, fewer round trips); the release inspected once, not once per hazard (S-e) | cdefb12, dbfaab6 |
| radar: build | 68.0 | 15.4 | 234 | 225 | swath areas summed over the hit cells only, labels on their bounding box, not the whole grid (S-b, whole-array work on what matters) | 5f3ddf7 |
| curves (verify) | 41.7 [42.0] | 28.3 | 931 [957] | 1,293 | each written curve file read once and its table reused for the diagnostics and kinds (S-c) | 6577a8e |
| storm-events | 38.5 | 11.8 | 2,175 | 1,471 | cells of each distinct county or zone polygon computed once, not once per event (S-f, short-cut the repeated case) | fc7470b |
| impacts | 20.6 | 6.4 | 219 | 359 | the annual-loss convolutions in a process pool, collected per plant (S-a) | 7074e9e |
| reporting-bias | 18.0 | 8.4 | 365 | 372 | the 200 bootstrap refits in an ordered process pool; resamples still drawn in order in the parent (S-a) | ba149ba |
| assets | 5.2 | 4.8 | 552 | 578 | unchanged | |
| radar: compare_cells | 5.4 | 3.2 | 273 | 336 | unchanged code (run-to-run variation) | |
| impacts: risk_layer | 4.6 | 4.1 | 233 | 258 | unchanged | |

Peak memory is that of the main process; the pools add workers of a few hundred MB each (8 CPUs). The
summed figure was sampled with `ps` every 0.5 s for the sensitivity run only.

**Identical outputs.** Every rebuilt output was compared with the same step's output before the change,
on the same inputs:

- byte for byte: all curve files, diagnostics and sensitivity files, `results.json` and the sensitivity
  note, the hail and gust site files, the eight explorer hazard files, the explorer layer of Storm Events
  (`events.bin`), `radar_plants.parquet`, `reporting_bias.parquet`, the CRC expressions, the site files under
  `site/data/assets/` and the reports;
- equal as tables (`pyarrow.Table.equals`), with only `built_at` or the snapshot's `retrieved_at` in
  their embedded cards differing: `events.parquet`, `solar_tx_hail_loss.parquet`; cards and manifests
  differ in `built_at` (and, for the explorer manifest, the timing fields) only.

No fitted value moved, so the 1e-6 tolerance for curve floats was not needed.

**Equivalence tests** (`tests/test_speed_equivalence.py`; the old paths are copied there as they were):
swath areas against the full-grid `ndimage.sum` on 40 synthetic days (exact); polyfill of distinct WKB
against the row-by-row fill (rows and flattened, three resolutions); horizon files against the
per-horizon loop on curve parts and on two CRC Open files with three horizons (the latter from the local
cache, skipped without it); the sensitivity run in workers against the serial loop (results and every
file); the remembered curve table against a fresh read, with and without it, and after a rewrite; the
bootstrap with 1 and 3 workers against the old loop; pooled against direct `annual_loss`.

**Left in crc-sdk** (seen in the profiles, not changed here, nothing sent upstream): reading a local
Dataset 2.0 file validates every row and decodes every fit record again (about 3 s for 2,566 curves);
for river flood at r7 the row-identity check (`_identity.add`) takes about 20 s of the explorer build,
and the release inspection about 6 s. `just flood-f6` was not profiled in this stage.

## Checks

| Check | Result |
| --- | --- |
| `tests/conftest.py` | `PARKED_TESTS` empty; `PARKED_FILES` names only the three validation-project files above |
| `just upstream-surface` | 143 names checked, 31 missing, all in `jrc_flood_011.py` (28 uses), `era5.py` (25), `noaa_water_levels.py` (4) and the two draft tests; none in `crc_lab`, `crc_data_explorer` or `lab_common` |
| `node tools/smoke.mjs` (hail page, explorer, landing, old addresses) | 244 checks, all pass, no console messages or script errors. One check expected the About tab to name `HazardDataset` and "crc-sdk 0.x"; it now expects `Samples` and any crc-sdk version, after the catalogue below was revised |
| `bash tools/ci.sh` (with `set -o pipefail`) | All pass: offline tests 1,626 passed, 5 skipped (3 parked files not run), ruff, the four site checks |

`site/sources.json`, the hand-written catalogue on the explorer's About tab ("Everything crc-sdk reaches",
"for the pinned version"), still listed 0.11.2 entry points (`HazardDataset.era5`, `IBTrACSPlan`, ...). Its
entry points and "returns" texts were revised from the provider table of crc-sdk 1.2.0's
`docs/sources.md`; coverage and licences were kept (the ERA5 1.5° store, gone in 1.x, was dropped).

## For Yuri

- **The 43 formerly tabulated cells** (21 hail, 22 gust). crc-framework 1.2 fits them where 0.6.0 did
  not converge, so the new build gives them Gumbel hurdle curves. Their 1-in-100 values move by −16 % to
  +24 %; no plant and no city centre is affected. Keep the fitted curves (the default of the port), or keep
  the knots for these cells to match the frozen build exactly. The public curve files change only when the
  pages workflow rebuilds them.
- **The explorer's eight hazards** are on the new CRC Open release. `site/sources.json` (hand-written catalogue of the other crc-sdk sources) still says
  it describes crc-sdk 0.11.2; it was not revised in this stage.
- **The ERA5 and NOAA water-level draft assessments** still use 0.11 names (above); the plan's "done" test
  counted them. Port them now, as their own stage, or leave them parked.
- **IBTrACS tracks**: crc-sdk 1.2.0 does not return the columns the storm layer needs; the committed
  0.11.2 file stays. A candidate for an upstream issue, if you want one (nothing drafted or sent).
- **Source layers** (`site/data/sources/`) were not rebuilt on 1.2.0; `just sources --only ...` with the
  network would do it, except IBTrACS.
- **Explorer About tab wording**: it says layers tagged *crc-sdk output* are read through crc-sdk 1.2.0
  (from the manifest), but the source layers are still the 0.11.2 build, and the river flood row of
  `site/layers.json` still says crc-sdk fits a Gumbel curve to each pixel (1.x returns JRC's depths without
  a fit). Not changed here.
- Acceptance of this report and the merge are yours.
