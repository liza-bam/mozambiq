# Report 7: radar hail (Stage R of the hail and wind plan v2)

Date: 2026-12-13 · branch `hail/stage-r` (worktree `wt-radar`) · plan `docs/implementation-plan-hail-wind-v2.md` steps R.1–R.7 · requirements R1–R12 of `docs/requirements-hail-wind-v2.md` · awaiting review. Every number below is read from `docs/reports/7-radar-hail.data.json`, written by `just radar-r` (`python -m crc_lab.radar.stage_r`, built 2026-12-13T13:38:22+00:00, crc-framework 1.2.0, crc-sdk 1.2.0).

Scope: the focus box 32–34.5°N, 96–101°W and its 50 plants ($8.36 B). Results are regional screening: a radar pixel is about 1 km², a pairing unit about 36 km².

## In short

- **Loss.** The transposed radar event set gives the 50 plants an expected annual loss of $200.0 M with `pv_plant_hail_v0`, against $25.4 M from reports as reported, $104.2 M bias-corrected (local) and $95.9 M bias-corrected (regional). Plants rank almost alike on every basis (Spearman ≥ 0.92, §8); the level differs.
- **What drives the level** is the conversion's spread, not the radar frequency: drawing the conversion at its median gives 0.30× the main loss, at its 90th percentile 3.85×. The domain moves it by 0.89–1.16×; MYRORSS, the environmental weight, the era map and the perturbation by a few per cent.
- **Conversion skill** in populated units (daytime, held-out years): for 1-inch hail the best MESH threshold (32 mm) reaches CSI 0.24, HSS 0.38, FAR 0.68, close to Kopp et al.'s Swiss MESHS (CSI 0.25, HSS 0.4 at 2 cm, checked #3). Skill falls for larger classes.
- **Lightning (R3, decision R-d)** is not in this stage: `crc_lab.radar.pairs.lightning_ok(pairs, lightning)` takes an optional set of (day, unit) pairs with lightning within 40 km and 1 hour and keeps every pair when it is `None`; `pairs.build(..., lightning=...)` passes it through. Plug a processed source in there.

## 1. Data pulled (stream and cut)

| Archive | Period | What was kept | Network | On disk | Wall time | Card |
| --- | --- | --- | --- | --- | --- | --- |
| MYRORSS MESH (AWS `noaa-oar-myrorss-pds`) | folders 1998-01-01 to 2011-12-31 | daily maximum ≥ 19 mm in the Texas box, hour of maximum; 4985 days with data (1998-04-23 to 2012-01-01), 120 empty folders, 8 folders failed (some files fail to decode, repeatably; left out) | 20.3 GB | 39 MB | 2 h 08 min (three lanes, 64 GETs each) | `docs/data-cards/radar/myrorss-mesh.md` |
| MRMS `MESH_Max_1440min`, Iowa State | 2019-09-28 to 2020-10-13 | 363 of 382 days (file within 60 min of 12 UTC; 19 missing on the server, mostly November 2019) | not measured | 2.6 MB | a few minutes | `mrms-isu-mesh-max-1440min.md` |
| MRMS `MESH_Max_60min` (daytime) | 2020-10-15 to 2025-12-31 | 579 days with MESH ≥ 19 mm in the box (15 hourly files each) | not measured | 6.4 MB | about 1.5 h (one stall on connection resets; restarted with retries) | `mrms-daytime-mesh.md` |
| GridRad-Severe (Zenodo 13887225) | 2010, 2011, 2020–2023 | Witt MESH from daily max SHI, and MESH75, ≥ 19 mm; 635 event days | 14.3 GB (tars streamed, never stored) | 9 MB | 1 h 50 min | in `myrorss-mesh.md` and §3 |
| NARR (PSL OPeNDAP) | 1997–2011, 2019–2025 | PW, 10 m and 500 hPa wind at 21 UTC, box cut on the server | not measured | 127 MB | 200–300 s per year, three years at a time | `narr-environment.md` |
| GHS-POP R2023A 2020, 1 km | tiles R5_C9, R5_C10, R6_C9, R6_C10 | as published | 4 zips, see SHA-256 below | 22 MB (zips and rasters) | — | `ghs-pop-2020.md` |
| WSR-88D list (NCEI HOMR) | current | 161 radars | one small text file | — | — | `nexrad-sites.md` |

Pulls ran in parallel (MYRORSS, GridRad, NARR and the daytime files at once), each file streamed, cut to the box and deleted. A guard script would have paused the pulls below 3 GB free; it never had to (free space dipped to 3.3 GB once, from other work on the machine, and stayed near 7 GB otherwise). GHS-POP zip SHA-256: R5_C9 `4850515f3358e9e75649300680d99038b7708ac348f8fa4c7495b9e294313512`, R5_C10 `39979bf7927ad01594ec5b551b3cbb0e538a7c0a251e6101c636426cdce98959`, R6_C9 `1fdf95b36d182879dfeb1e6c52f6e0aca96d5ee701d99dcbc66a1ddbe4dc190d`, R6_C10 `e53f44e2678ffbdafb8e3752e5ae8c348e0cc59029e053e607905d1376cbcc33`.

Two facts found on the way: MYRORSS's `pixel_x` is the **latitude** index, and a day folder holds the files from 12 UTC to 12 UTC next day (a convective day, labelled by its second date). Iowa State keeps no `MESH_Max_60min`, so the Iowa State year enters the hazard but not the pairs.

## 2. Population mask and pairs (R.1, R.2)

Mask (R2): 10,385 km² of the 98,319 km² of Texas inside the box (10.6%), 291 pairing units (H3 resolution 6). With a 50 km² minimum area [P] instead of 200: 11,743 km², 324 units.

Pairs: 205 active days × 291 units = 59,655 unit-days. Reports in the mask: 1166 (all hours), 983 daytime, 183 at night (left out of the pairs, decision R-e). Lightning: not applied.

Pair counts by size class (daytime, mask, resolution 6, 200 km²):

| Class (≥) | Unit-days with a report ≥ class | MESH ≥ class | Both ≥ class | Report ≥ class with MESH ≥ 19 mm |
| --- | --- | --- | --- | --- |
| 19 mm | 612 | 2425 | 438 | 438 |
| 25.4 mm | 508 | 1273 | 306 | 392 |
| 38.1 mm | 235 | 393 | 106 | 200 |
| 50.8 mm | 106 | 136 | 31 | 95 |
| 63.5 mm | 57 | 52 | 9 | 52 |

The conversion is fitted on the 438 unit-days with MESH ≥ 19 mm and a report. Storm Events sizes are coins and balls: 25.4 mm (1 in) dominates the lower quantiles.

## 3. Conversion MESH → observed size, and skill (R.3)

Fitted quantiles of reported size (mm) given MESH, log-linear quantile regression [P form]:

| MESH (mm) | q10 | q25 | q50 | q75 | q90 |
| --- | --- | --- | --- | --- | --- |
| 25 | 20.2 | 25.4 | 28.2 | 37 | 48.7 |
| 38 | 22.7 | 25.4 | 35 | 47 | 58.5 |
| 51 | 24.6 | 25.4 | 40.8 | 55.6 | 66.5 |
| 64 | 25.4 | 26.1 | 45.8 | 63.3 | 73.4 |
| 76 | 25.4 | 27.4 | 50.1 | 69.9 | 79.2 |
| 102 | 25.4 | 29.7 | 58.4 | 82.7 | 90 |
| 127 | 25.4 | 31.5 | 65.4 | 93.8 | 99.1 |

Check against binned data (empirical report quantiles among unit-days with a report; p_report = share of unit-days in the bin with any report):

| MESH bin | unit-days | with report | p_report | obs q50 | fit q50 | obs q90 | fit q90 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 19–25 | 1098 | 102 | 0.093 | 25.4 | 26.0 | 44.5 | 45.5 |
| 25–32 | 602 | 87 | 0.144 | 25.4 | 29.7 | 50.8 | 51.0 |
| 32–38 | 327 | 86 | 0.263 | 38.1 | 33.3 | 50.8 | 56.1 |
| 38–45 | 193 | 70 | 0.363 | 41.3 | 36.3 | 76.2 | 60.2 |
| 45–51 | 69 | 25 | 0.362 | 31.8 | 39.5 | 50.8 | 64.8 |
| 51–64 | 85 | 41 | 0.482 | 44.5 | 43.0 | 69.8 | 69.6 |
| 64–76 | 27 | 15 | 0.556 | 50.8 | 47.2 | 76.2 | 75.3 |
| 76–127 | 24 | 12 | 0.500 | 50.8 | 52.2 | 76.2 | 81.9 |

Reading: the median reported size falls from 1.13 of MESH at 25 mm to 0.51 at 127 mm; above about 30 mm MESH overstates the typical reported stone, consistent with MESH being an upper-quantile index (R1); below it the 1-inch floor of the reports holds the median up. The fit's lower quantiles sit at 25.4 mm because reports below 1 inch are rare (the severe criterion since 2010), so the conversion never gives hail below ~20 mm: small-hail days are biased up, which matters little for PV damage.

Skill, leave-one-year-out (each year scored with a fit on the other five), all active unit-days:

| Class (≥) | Rule | Hits | Misses | False alarms | CSI | HSS | FAR | POD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 25.4 mm | converted median ≥ class | 381 | 127 | 1855 | 0.161 | 0.268 | 0.830 | 0.750 |
| 25.4 mm | raw MESH ≥ class | 306 | 202 | 967 | 0.207 | 0.336 | 0.760 | 0.602 |
| 25.4 mm | MESH ≥ CSI-best threshold of training years (32, 32, 32, 31, 32, 32 mm) | 240 | 268 | 502 | 0.238 | 0.378 | 0.677 | 0.472 |
| 38.1 mm | converted median ≥ class | 59 | 176 | 137 | 0.159 | 0.271 | 0.699 | 0.251 |
| 38.1 mm | raw MESH ≥ class | 106 | 129 | 287 | 0.203 | 0.334 | 0.730 | 0.451 |
| 38.1 mm | MESH ≥ CSI-best threshold of training years (38, 38, 38, 44, 38, 39 mm) | 87 | 148 | 247 | 0.180 | 0.303 | 0.740 | 0.370 |
| 50.8 mm | converted median ≥ class | 3 | 103 | 14 | 0.025 | 0.048 | 0.824 | 0.028 |
| 50.8 mm | raw MESH ≥ class | 31 | 75 | 105 | 0.147 | 0.255 | 0.772 | 0.292 |
| 50.8 mm | MESH ≥ CSI-best threshold of training years (44, 40, 44, 44, 40, 40 mm) | 48 | 58 | 229 | 0.143 | 0.249 | 0.827 | 0.453 |
| 63.5 mm | converted median ≥ class | 0 | 57 | 0 | 0.000 | 0.000 | n/a | 0.000 |
| 63.5 mm | raw MESH ≥ class | 9 | 48 | 43 | 0.090 | 0.164 | 0.827 | 0.158 |
| 63.5 mm | MESH ≥ CSI-best threshold of training years (56, 56, 56, 56, 56, 56 mm) | 19 | 38 | 81 | 0.138 | 0.241 | 0.810 | 0.333 |

The converted median is not a yes/no forecast: it says where the middle of the reported sizes lies, so it under-calls the larger classes by design (at 2.5 in it never reaches the class). The event set does not use the median; it draws the whole conditional distribution (one u per event).

Sensitivities of the pairing (raw MESH and CSI-best rules, held-out years):

| Variant | Class | Rule | CSI | HSS | FAR |
| --- | --- | --- | --- | --- | --- |
| mask minimum area 50 km² | 25.4 mm | raw | 0.208 | 0.338 | 0.759 |
| mask minimum area 50 km² | 25.4 mm | best | 0.236 | 0.377 | 0.677 |
| mask minimum area 50 km² | 50.8 mm | raw | 0.144 | 0.251 | 0.779 |
| mask minimum area 50 km² | 50.8 mm | best | 0.144 | 0.250 | 0.824 |
| unit H3 resolution 7 (5.2 km²) | 25.4 mm | raw | 0.080 | 0.146 | 0.913 |
| unit H3 resolution 7 (5.2 km²) | 25.4 mm | best | 0.098 | 0.176 | 0.879 |
| unit H3 resolution 7 (5.2 km²) | 50.8 mm | raw | 0.070 | 0.130 | 0.910 |
| unit H3 resolution 7 (5.2 km²) | 50.8 mm | best | 0.078 | 0.144 | 0.888 |

At resolution 7 the best 1-inch CSI is 0.098 against 0.238: below the hail-drift scale many pairs miss by a unit; resolution 6 stays the default [P].

## 4. Swath catalogue and eras (R.4, R6, R7, R11)

Swaths centred in D1 (focus box + 1°), MESH ≥ 19 mm, ≥ 4 pixels [P]:

| Era | Days read | Swaths | Swaths / yr | Area ≥19 mm km²/yr | Median area km² | p90 area | Max MESH median / p90 | Pixel MESH p50 / p90 / p99 | Orientation median (°, 0 = W–E, 45 = SW–NE) | Share SW–NE (22.5–67.5°) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| myrorss | 4985 | 46146 | 3381.1 | 226,203 | 10.5 | 93.5 | 26.4 / 43.6 | 25.8 / 42.5 / 69.7 | 76.8 | 0.29 |
| mrms_isu | 363 | 3328 | 3348.6 | 232,083 | 12.4 | 112.7 | 26.9 / 49.6 | 25.3 / 39.9 / 62.9 | 83.0 | 0.267 |
| mrms_aws | 1903 | 15126 | 2903.2 | 241,348 | 13.5 | 139.7 | 26.0 / 43.6 | 25.2 / 40.5 / 63.3 | 64.2 | 0.332 |

Era map (climatological, used): MYRORSS pixel MESH mapped to MRMS by quantiles on D1 swaths, assuming the same hail climate in 1998–2011 and 2019–2025 [P]:

| Quantile | MYRORSS mm | MRMS mm |
| --- | --- | --- |
| 0.25 | 21.8 | 21.6 |
| 0.5 | 25.8 | 25.2 |
| 0.75 | 32.8 | 31.7 |
| 0.9 | 42.5 | 40.4 |
| 0.99 | 69.7 | 63.2 |

Era offsets through GridRad-Severe (R7), D1 box, on the days both archives hold (MYRORSS 171 days in 2010–2011, MRMS 243 days in 2020–2023), areas where each archive's Witt MESH reaches the threshold, within GridRad's domain of the day:

| Threshold | MYRORSS / GridRad area (2010–11) | MRMS / GridRad area (2020–23) | Offset MYRORSS vs MRMS |
| --- | --- | --- | --- |
| 25.0 mm | 1.25 | 1.56 | 0.80 |
| 50.0 mm | 1.84 | 1.90 | 0.97 |

Both archives show more area at 25 and 50 mm than GridRad (whose Witt MESH comes from 1/48° SHI with its own processing). Relative to that common reference MYRORSS has 0.80× MRMS's area at 25 mm and 0.97× at 50 mm. The bridged quantile map (MYRORSS → GridRad 2010–11 → GridRad 2020–23 → MRMS) maps the MYRORSS quantiles 0.5: 26.2 → 26.2 mm, 0.9: 43.6 → 43.0 mm, 0.99: 95.1 → 64.2 mm; using it instead of the climatological map changes the portfolio loss by 1.026× (§6).

R11: every swath pixel (7,658,724) carries the range to the nearest of 161 WSR-88D and the 0.5° beam height (columns `range_km`, `beam_m` in `swath_pixels.npz`; per swath `range_km_mean`, `beam_m_max`): range median 89.7 km, 90th percentile 146.5 km; beam height median 1257 m, 90th percentile 2543 m. Today's network is applied to every era.

## 5. Environmental filter (R.5, R8)

Source: NARR from NOAA PSL (one model for both eras; ERA5 needs a Copernicus key that this machine does not have, ARCO-ERA5 is one global field per hour, HRRR starts in 2014, and mixing HRRR/RAP with ERA5 would put a model change exactly at the era boundary). Fields at 21 UTC of the convective day's first date, nearest NARR point to the swath centroid [P]; shear approximated as |V500 − V10m| [P].

Fit on 848 MRMS swaths that touch the mask, 212 confirmed by a report (25%). Held-out years: AUC 0.629, Brier 0.1817 against 0.1931 for the climatological rate, Brier skill score 0.059. Coefficients (logit): intercept -1.39, +0.69 per 10 m/s shear, -0.08 per 10 mm PW. Shear carries the signal; precipitable water adds almost nothing.

| Era | Weight p10 | p50 | p90 |
| --- | --- | --- | --- |
| myrorss | 0.48 | 0.844 | 1.534 |
| mrms_isu | 0.471 | 0.827 | 1.561 |
| mrms_aws | 0.485 | 0.9 | 1.571 |

The filter is weak (AUC 0.629) and moves the loss by +1.8% (§6); it is kept as a weight, as decided, and not over-read.

## 6. Transposed event set and domain sensitivity (R.6, R9)

Domain D1 (focus box + 1°), 10,000 synthetic years [P], library 64,600 swaths (myrorss 46,146, mrms_aws 15,126, mrms_isu 3,328), rate 9.4025 swaths per 1,000 km² per year (scaled so that the MRMS hail area per km² per year is kept), 3,049 placements a year over the target region (box + 1°), 30,482,383 in all; 737,072 reach a target pixel, 330,760 reach a plant (the `EventSet`), 1,144,744 loss rows. Plants: 156 pixels.

Domain homogeneity (MRMS, swaths centred in each domain, and in the ring added to the smaller one):

| Domain | Area km² | Swaths / 1,000 km² / yr | Pixels ≥ 29 mm / km² / yr | Ring: swaths | Ring: pixels ≥ 29 mm |
| --- | --- | --- | --- | --- | --- |
| D0 | 128,669 | 9.596 | 0.2828 | — | — |
| D1 | 324,247 | 9.174 | 0.2407 | 8.896 | 0.213 |
| D2 | 602,173 | 8.791 | 0.2155 | 8.345 | 0.1861 |

Swath frequency and pixels ≥ 29 mm per km² fall from D0 to D2 (0.2828 → 0.2155): the domain is not homogeneous, which is why the loss moves with it.

Sensitivity of the portfolio loss (same seed unless stated):

| Case | Rate / 1,000 km² / yr | Library | Loss | × main | Plant ratio p10 / p50 / p90 |
| --- | --- | --- | --- | --- | --- |
| Main (D1, all eras, weights, random u, perturbation) | 9.4025 | 64,600 | $200.0 M | 1 | — |
| D0 (focus box only) | 10.0457 | 26,503 | $231.0 M | 1.155 | 1.106 / 1.169 / 1.219 |
| D2 (focus box + 2 degrees) | 8.9144 | 118,132 | $176.9 M | 0.885 | 0.841 / 0.895 / 0.94 |
| MRMS swaths only (no MYRORSS) | 8.1425 | 18,454 | $200.4 M | 1.002 | 0.969 / 1.004 / 1.042 |
| No environmental weight | 10.4303 | 64,600 | $196.4 M | 0.982 | 0.94 / 0.99 / 1.027 |
| Conversion at the median (u = 0.5) | 9.4025 | 64,600 | $59.9 M | 0.299 | 0.06 / 0.302 / 0.317 |
| Conversion at u = 0.9 | 9.4025 | 64,600 | $768.9 M | 3.845 | 3.701 / 3.873 / 5.134 |
| Another seed | 9.4025 | 64,600 | $200.4 M | 1.002 | 0.967 / 1.011 / 1.059 |
| No within-swath perturbation | 9.4025 | 64,600 | $193.9 M | 0.969 | 0.917 / 0.967 / 0.976 |
| Era map bridged through GridRad-Severe | 9.4025 | 64,600 | $205.1 M | 1.026 | 1.021 / 1.026 / 1.043 |

## 7. Validation R10 (R.7)

**(a) MRMS-only empirical rates at the 50 plants** (6.204 years of MRMS, 2019-09-28 to 2025): events per year with MESH ≥ threshold over a plant's pixels, summed over plants.

| MESH ≥ | MRMS days (all plants) | MRMS rate, sum | Event-set rate, sum | Plants with no MRMS day | Rank correlation across plants |
| --- | --- | --- | --- | --- | --- |
| 25 mm | 144 | 23.211 | 25.906 | 4 | 0.327 |
| 38 mm | 38 | 6.125 | 7.716 | 22 | 0.265 |
| 51 mm | 10 | 1.612 | 2.383 | 40 | 0.085 |

Limits: the event set is built from these same years, so this checks the transposition, not the climate. The MRMS counts are small (10 plant-days at 51 mm), so per-plant ranks are mostly noise; the event set is higher by the perturbation (convex at a threshold), the MYRORSS shapes and the domain's mix. A day can hold two swaths over one plant (one MRMS day, two events).

**(b) Das & Allen (2024)**, npj Natural Hazards 1:47, doi:10.1038/s44304-024-00052-5 (read 2026-12-13 by a research agent; Results, "Spatial analysis of population exposure"): "the highest return rates are found for Dallas and Oklahoma City which both have ≥127 mm (≥5 inch) hail return levels at 50-year return periods" (Bayesian GEV on report annual maxima, 0.25° cell, 1979–2021, smoothed). The event set's annual maximum converted size in the 0.25° cell 32.75–33.0°N, 96.75–97.0°W:

| Return period | 10 yr | 25 yr | 50 yr | 100 yr |
| --- | --- | --- | --- | --- |
| Event set (mm) | 73.3 | 81.0 | 86.7 | 92.0 |

Event-set rate of ≥ 2 in hail in the cell: 1.359 a year; raw MRMS days with MESH ≥ 2 in: 0.806 a year. Limits: Das & Allen fit a heavy-tailed GEV to report annual maxima; our sizes cannot exceed the conversion's 90th percentile at the 127 mm MESH cap (99 mm), so the event set cannot reach 127 mm by construction. The gap is a statement about the tails, not a calibration target. Their Fig. 7 map values for the box were read only as colour bins and are not used.

**(c) Reports in populated cells**: 30 masked units (H3 resolution 6) drawn at random; events per year per unit.

| Size ≥ | Event set, median (range) | Raw MRMS MESH ≥ size, median | Reports 1996–2025, median / mean | Reports 2019-09 to 2025, mean |
| --- | --- | --- | --- | --- |
| 25.4 mm | 1.475 (1.435–1.553) | 1.128 | 0.167 / 0.202 | 0.314 |
| 50.8 mm | 0.246 (0.235–0.257) | 0.161 | 0.033 / 0.044 | 0.08 |

Limits: even in the mask, Storm Events reports undercount (Wendt & Jirak 2021: MESH severe-hail hours 2–4× Storm Data in plains areas of relatively high population, checked #2); the event-set unit rate is the same everywhere by construction (uniform placement), so only the level is compared, not the pattern. The ratio event set / recent reports is about 4.7× at 1 in and 3.1× at 2 in: larger than Wendt & Jirak's 2–4× for MESH hours; part of it is the unit (36 km²) against reports at a point.

## 8. Loss per plant: radar against reports

- Radar ÷ reports as reported: plant ratio p10 1.90, median 7.00, p90 12.98; Spearman 0.939.
- Radar ÷ reports bias-corrected, local: plant ratio p10 0.78, median 2.51, p90 5.43; Spearman 0.922.
- Radar ÷ reports bias-corrected, regional: plant ratio p10 1.34, median 2.48, p90 5.53; Spearman 0.964.
- Radar expected annual damage ratio: median 2.56%, range 0.45–7.13%.

Placement is uniform, so radar differences between plants come from plant size and from glass class and mounting in `pv_plant_hail_v0`. The report bases vary with local report density, which the radar basis does not see by design.

| Plant | Value | Pixels | Radar EAL | Radar 1-in-100 | Reports | Corrected | Regional |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hecate Energy Longhorn Solar LLC | $845.4 M | 14 | $21.6 M | $227.1 M | $2.0 M | $8.7 M | $9.1 M |
| Sequoia 1 | $522.0 M | 9 | $13.8 M | $139.2 M | $1.4 M | $5.9 M | $8.6 M |
| Millers Branch Solar | $494.2 M | 7 | $13.7 M | $137.9 M | $1.4 M | $6.4 M | $6.4 M |
| Fagus Solar Park | $431.3 M | 7 | $11.3 M | $115.3 M | $1.5 M | $6.6 M | $10.6 M |
| Lumina II Solar Project | $424.8 M | 8 | $10.7 M | $113.3 M | $0.7 M | $4.8 M | $6.7 M |
| Lumina Solar Project | $424.8 M | 8 | $10.6 M | $105.6 M | $1.0 M | $4.0 M | $5.9 M |
| Noble Solar | $357.7 M | 5 | $9.4 M | $99.8 M | $2.0 M | $4.4 M | $3.7 M |
| Texas Solar Nova 1 | $327.7 M | 6 | $8.5 M | $87.9 M | $0.8 M | $8.0 M | $5.2 M |
| Roaring Springs, LLC | $325.1 M | 4 | $8.3 M | $88.2 M | $1.8 M | $12.8 M | $5.2 M |
| Porter Solar, LLC (TX) | $318.6 M | 4 | $8.2 M | $88.1 M | $1.5 M | $3.4 M | $3.3 M |
| Misae Solar | $312.1 M | 5 | $1.4 M | $20.9 M | $0.4 M | $1.8 M | $2.4 M |
| Fence Post Solar Hybrid Project, LLC | $306.9 M | 5 | $8.0 M | $86.0 M | $0.6 M | $1.3 M | $2.2 M |
| Azure Sky Solar | $292.6 M | 2 | $7.6 M | $81.7 M | $1.8 M | $13.8 M | $4.8 M |
| Holstein 1 Solar Farm | $260.1 M | 5 | $1.3 M | $21.0 M | $0.2 M | $0.9 M | $1.2 M |
| ANSON Solar Center, LLC | $260.1 M | 6 | $6.7 M | $69.9 M | $1.1 M | $3.9 M | $4.1 M |
| Kaufman Solar | $260.1 M | 4 | $6.8 M | $74.5 M | $0.3 M | $0.7 M | $1.2 M |
| BPL Files Solar | $204.8 M | 2 | $5.4 M | $57.0 M | $0.6 M | $1.3 M | $1.5 M |
| Gaia Hybrid | $198.6 M | 3 | $5.2 M | $53.6 M | $0.4 M | $1.1 M | $0.9 M |
| Compadre Solar | $195.1 M | 4 | $5.1 M | $52.3 M | $0.5 M | $1.6 M | $2.0 M |
| Lily Solar Hybrid | $190.8 M | 3 | $5.0 M | $51.3 M | $0.4 M | $0.6 M | $0.9 M |
| Elm Branch Solar 1 | $175.2 M | 2 | $4.6 M | $48.0 M | $0.6 M | $1.4 M | $1.3 M |
| Briar Creek Solar 1 | $165.2 M | 4 | $4.3 M | $44.2 M | $0.4 M | $1.0 M | $1.2 M |
| Coniglio Solar | $160.7 M | 4 | $4.1 M | $45.3 M | $0.2 M | $0.6 M | $1.6 M |
| Three W Solar | $144.2 M | 2 | $4.0 M | $41.9 M | $0.7 M | $1.6 M | $1.0 M |
| OCI Alamo 7 LLC | $130.1 M | 6 | $0.6 M | $9.6 M | $0.4 M | $2.7 M | $0.7 M |
| Midpoint Solar, LLC | $126.8 M | 2 | $3.3 M | $35.5 M | $0.4 M | $1.5 M | $0.9 M |
| G.S.E. One LLC | $107.9 M | 2 | $2.8 M | $29.1 M | $0.2 M | $0.5 M | $1.1 M |
| Ellis Solar LLC | $104.0 M | 1 | $2.7 M | $28.2 M | $0.6 M | $0.6 M | $0.8 M |
| BT Cooke Solar, LLC | $76.7 M | 1 | $0.3 M | $5.4 M | $0.3 M | $0.9 M | $0.3 M |
| BT Signal Ranch | $65.0 M | 1 | $1.7 M | $18.4 M | $0.2 M | $0.3 M | $0.3 M |
| Leon Solar | $13.0 M | 1 | $0.1 M | $1.0 M | $0.0 M | $0.0 M | $0.0 M |
| Malakoff Solar Project | $13.0 M | 1 | $0.3 M | $3.6 M | $0.0 M | $0.1 M | $0.1 M |
| Whitewright Solar | $13.0 M | 1 | $0.1 M | $0.9 M | $0.0 M | $0.0 M | $0.0 M |
| Sterling Solar (TX) | $13.0 M | 1 | $0.2 M | $4.0 M | $0.0 M | $0.0 M | $0.0 M |
| TPE Erath Solar, LLC | $12.9 M | 1 | $0.3 M | $3.6 M | $0.1 M | $0.1 M | $0.1 M |
| TPE Whitney Solar, LLC | $12.9 M | 1 | $0.1 M | $1.0 M | $0.0 M | $0.0 M | $0.0 M |
| Toyota HQ Plan | $10.0 M | 1 | $0.2 M | $3.4 M | $0.1 M | $0.1 M | $0.1 M |
| Highway 56 Solar | $6.9 M | 1 | $0.1 M | $2.1 M | $0.0 M | $0.0 M | $0.1 M |
| North Gainesville Solar | $6.8 M | 1 | $0.1 M | $2.2 M | $0.1 M | $0.2 M | $0.1 M |
| West Moore Solar II | $6.5 M | 1 | $0.1 M | $1.9 M | $0.0 M | $0.0 M | $0.0 M |
| Whitesboro Solar II | $6.5 M | 1 | $0.1 M | $2.0 M | $0.0 M | $0.0 M | $0.0 M |
| Whitesboro Solar | $6.5 M | 1 | $0.1 M | $2.0 M | $0.0 M | $0.0 M | $0.0 M |
| Walnut Springs Solar | $6.5 M | 1 | $0.1 M | $2.0 M | $0.0 M | $0.0 M | $0.0 M |
| TX Fort Worth 5200 Gold Spike Drive | $5.2 M | 1 | $0.4 M | $3.0 M | $0.3 M | $0.3 M | $0.1 M |
| Verizon Hidden Ridge Solar Project | $3.8 M | 1 | $0.3 M | $2.1 M | $0.1 M | $0.1 M | $0.1 M |
| BKV-BPP Ponder Solar | $3.3 M | 1 | $0.1 M | $0.9 M | $0.0 M | $0.1 M | $0.0 M |
| TX Sunnyvale 367 Long Creek Road Solar | $2.6 M | 1 | $0.2 M | $1.5 M | $0.0 M | $0.0 M | $0.1 M |
| CoServ Community Solar Station | $2.6 M | 1 | $0.0 M | $0.8 M | $0.0 M | $0.0 M | $0.0 M |
| IKEA Grand Prairie Rooftop PV System | $1.6 M | 1 | $0.0 M | $0.5 M | $0.0 M | $0.0 M | $0.0 M |
| Lone Wolfe Phase One | $1.4 M | 1 | $0.0 M | $0.4 M | $0.0 M | $0.0 M | $0.0 M |

Loss settings are those of Phase 5: `pv_plant_hail_v0` per plant as in report 5, value spread equally over the plant's pixels [P], yearly damage capped at the plant's value. The 1-in-100 is the 99th percentile of the annual loss over the synthetic years.

## 9. Timings

Pulls as in §1 (MYRORSS 2 h 08 min; GridRad-Severe 1 h 50 min over six years; daytime MRMS about 1.5 h; NARR 200–300 s a year; run in parallel). Build (`just radar-r`): pairs 7.0 s, conversion and skill 1.0 s, catalogue 44.2 s, environment 2.5 s, simulation of 10,000 years 47.3 s, loss 2.3 s; the 9 sensitivity runs 465 s together.

## 10. Placeholders [P] and other choices

- Mask minimum area 200 km² (Kopp's Swiss value); a unit is masked when half its resolution-8 children are.
- Pairing unit H3 resolution 6 (36 km²) for Kopp's 4 × 4 km; resolution 7 as a sensitivity.
- Daytime window 12:00–03:00 UTC for radar and 12:00–03:15 UTC for reports (Kopp's local hours moved to Texas).
- Active days (correct negatives counted only on days with a signal in the mask).
- Conversion form: log-linear quantile regression, levels 0.1–0.9, flat outside.
- Swath: ≥ 4 pixels at MESH ≥ 19 mm, 8-connected, on the daily maximum.
- Era map: climatological quantile mapping (same climate assumed); GridRad bridge as a check.
- Environment: NARR at 21 UTC, nearest point to the centroid; shear as |V500 − V10m|; weight = p / mean p over MRMS swaths.
- Event set: D1, 10,000 years, uniform placement on whole pixels, one u per event, perturbation σ 0.1 (swath) and 0.1 (pixel).
- Plant as the pixels in a disc of its array area, centred on its location; value spread equally over them.
- Research radars KCRI and KOUN left out of the site list.
- The Dallas 0.25° cell edges (quarter degrees) for comparison (b).

Changes outside `radar/`: `tests/test_projects.py` now lets `crc_lab` import `crc_event_loss` (the event set must use the flood lab's machinery); AGENTS.md says so.

## 11. Open questions for Yuri

- **Which u?** The loss is 0.30× at the median conversion and 3.85× at its 90th percentile; the main case draws u uniformly. Is a reported-size quantile the right target for a damage curve calibrated on lab ice-ball diameters, or should v1 take a different quantile (Witt's 75% says MESH ≈ q75)?
- **Domain.** Severe MESH falls off outward from the box; D0 gives 1.16×, D2 0.89×. Keep D1, or move to a domain chosen by MESH frequency (for example, iso-frequency contours) when going statewide?
- **Conversion conditional on a report.** p_report runs from 0.09 to 0.56 across the MESH bins; the conversion ignores unit-days without a report. Keep this (frequency from radar, size from reports), or model hail-free MESH as a mass at zero?
- **Lightning hook.** `pairs.lightning_ok` waits for the processed lightning source; once it exists, re-run `just radar-r` (pairs and skill change; the event set does not use lightning).
- **GridRad bridge.** Against GridRad, MYRORSS has 0.80× MRMS's 25 mm area; the bridged map changes the loss by 1.026×. Adopt it as the main map?
- **Statewide.** MYRORSS, the Iowa State year and the daytime MRMS files are kept on the whole Texas cache grid, but daytime files were fetched only on days with hail in the focus box; GridRad-Severe and NARR cover only a window around the box. Going statewide needs those re-pulled, plus the mask and domains per region.
- **Texas only.** The mask and pairs cover the Texas part of the box, because reports outside Texas are not in the event table with times. Add the Oklahoma strip's reports?
- **Eight MYRORSS days** fail repeatably on decode (2003-05-10, 2004-06-07, 2006-07-06, 2007-06-04, 2007-06-10, 2007-10-19, 2008-07-27, 2009-10-13) and are gaps in the library. Chase them, or accept?

## 12. Rebuilding

```sh
just radar-r-pull   # hours the first time, resumable; needs the radar extra
just radar-r        # 9 minutes here; writes data/assets/radar_r/, this report's data file and the data cards
```

Code: `src/crc_lab/radar/` (`popmask`, `daytime`, `pairs`, `convert`, `myrorss`, `mrms_isu`, `gridrad`, `swaths`, `envfilter`, `events`, `stage_r`, `cards`); tests `tests/test_radar_stage_r.py`; algorithms 37–43 in `docs/algorithms.md`; cards in `docs/data-cards/radar/`.
