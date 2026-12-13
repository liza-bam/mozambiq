# Report 7: radar hail (Stage R of the hail and wind plan v2)

Date: 2026-12-13 · branches `hail/stage-r` and `hail/stage-r2` (Stage R2, §13; worktree `wt-radar`) · plan `docs/implementation-plan-hail-wind-v2.md` steps R.1–R.7 · requirements R1–R12 of `docs/requirements-hail-wind-v2.md` · awaiting review. Every number below is read from `docs/reports/7-radar-hail.data.json`, written by `just radar-r` (for §13 also `7-radar-hail.stage-r1.data.json`, the build before Yuri's decisions of 2026-12-13) (`python -m crc_lab.radar.stage_r`, built 2026-12-13T15:11:34+00:00, crc-framework 1.2.0, crc-sdk 1.2.0).

Scope: the focus box 32–34.5°N, 96–101°W and its 50 plants ($8.36 B). Results are regional screening: a radar pixel is about 1 km², a pairing unit about 36 km².

## In short

- **Loss.** The transposed radar event set gives the 50 plants an expected annual loss of $205.1 M with `pv_plant_hail_v0`, against $25.4 M from reports as reported, $104.2 M bias-corrected (local) and $95.9 M bias-corrected (regional). Plants rank almost alike on every basis (Spearman ≥ 0.92, §8); the level differs.
- **What drives the level** is the conversion's spread, not the radar frequency: drawing the conversion at its median gives 0.30× the main loss, at its 90th percentile 3.83×. The domain moves it by 0.88–1.15×; MYRORSS, the environmental weight, the era map and the perturbation by a few per cent.
- **Conversion skill** in populated units (daytime, held-out years): for 1-inch hail the best MESH threshold (32 mm) reaches CSI 0.25, HSS 0.40, FAR 0.65, close to Kopp et al.'s Swiss MESHS (CSI 0.25, HSS 0.4 at 2 cm, checked #3). Skill falls for larger classes.
- **Lightning (R3)** is applied to the calibration pairs since Stage R2: a daytime MESH pixel counts only with an NLDN cloud-to-ground flash within 40 km in the hour of its maximum (Wendt & Jirak). It keeps 29,994 of 30,444 masked MESH pixels ≥ 19 mm; before and after in §13.
- **Era map**: bridged through GridRad-Severe (decision of 2026-12-13); the climatological map is the sensitivity.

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

Pairs: 205 active days × 291 units = 59,655 unit-days. Reports in the mask: 1166 (all hours), 983 daytime, 183 at night (left out of the pairs, decision R-e). Lightning applied (§13).

Pair counts by size class (daytime, mask, resolution 6, 200 km²):

| Class (≥) | Unit-days with a report ≥ class | MESH ≥ class | Both ≥ class | Report ≥ class with MESH ≥ 19 mm |
| --- | --- | --- | --- | --- |
| 19 mm | 612 | 2307 | 438 | 438 |
| 25.4 mm | 508 | 1197 | 306 | 392 |
| 38.1 mm | 235 | 357 | 106 | 200 |
| 50.8 mm | 106 | 120 | 31 | 95 |
| 63.5 mm | 57 | 44 | 9 | 52 |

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
| 19–25 | 1057 | 102 | 0.097 | 25.4 | 25.9 | 44.5 | 45.4 |
| 25–32 | 582 | 88 | 0.151 | 25.4 | 29.8 | 50.8 | 51.1 |
| 32–38 | 306 | 85 | 0.278 | 38.1 | 33.3 | 50.8 | 56.1 |
| 38–45 | 175 | 70 | 0.400 | 41.3 | 36.3 | 76.2 | 60.2 |
| 45–51 | 67 | 25 | 0.373 | 31.8 | 39.5 | 50.8 | 64.8 |
| 51–64 | 77 | 41 | 0.532 | 44.5 | 43.0 | 69.8 | 69.6 |
| 64–76 | 25 | 15 | 0.600 | 50.8 | 47.2 | 76.2 | 75.3 |
| 76–127 | 18 | 12 | 0.667 | 50.8 | 51.6 | 76.2 | 81.2 |

Reading: the median reported size falls from 1.13 of MESH at 25 mm to 0.51 at 127 mm; above about 30 mm MESH overstates the typical reported stone, consistent with MESH being an upper-quantile index (R1); below it the 1-inch floor of the reports holds the median up. The fit's lower quantiles sit at 25.4 mm because reports below 1 inch are rare (the severe criterion since 2010), so the conversion never gives hail below ~20 mm: small-hail days are biased up, which matters little for PV damage.

Skill, leave-one-year-out (each year scored with a fit on the other five), all active unit-days:

| Class (≥) | Rule | Hits | Misses | False alarms | CSI | HSS | FAR | POD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 25.4 mm | converted median ≥ class | 381 | 127 | 1738 | 0.170 | 0.280 | 0.820 | 0.750 |
| 25.4 mm | raw MESH ≥ class | 306 | 202 | 891 | 0.219 | 0.351 | 0.744 | 0.602 |
| 25.4 mm | MESH ≥ CSI-best threshold of training years (32, 32, 32, 31, 32, 32 mm) | 239 | 269 | 446 | 0.251 | 0.395 | 0.651 | 0.470 |
| 38.1 mm | converted median ≥ class | 59 | 176 | 120 | 0.166 | 0.283 | 0.670 | 0.251 |
| 38.1 mm | raw MESH ≥ class | 106 | 129 | 251 | 0.218 | 0.355 | 0.703 | 0.451 |
| 38.1 mm | MESH ≥ CSI-best threshold of training years (38, 38, 38, 39, 38, 39 mm) | 101 | 134 | 241 | 0.212 | 0.347 | 0.705 | 0.430 |
| 50.8 mm | converted median ≥ class | 3 | 103 | 8 | 0.026 | 0.051 | 0.727 | 0.028 |
| 50.8 mm | raw MESH ≥ class | 31 | 75 | 89 | 0.159 | 0.273 | 0.742 | 0.292 |
| 50.8 mm | MESH ≥ CSI-best threshold of training years (44, 40, 44, 44, 40, 44 mm) | 48 | 58 | 200 | 0.157 | 0.269 | 0.806 | 0.453 |
| 63.5 mm | converted median ≥ class | 0 | 57 | 0 | 0.000 | 0.000 | n/a | 0.000 |
| 63.5 mm | raw MESH ≥ class | 9 | 48 | 35 | 0.098 | 0.178 | 0.795 | 0.158 |
| 63.5 mm | MESH ≥ CSI-best threshold of training years (56, 56, 56, 56, 56, 56 mm) | 19 | 38 | 68 | 0.152 | 0.263 | 0.782 | 0.333 |

The converted median is not a yes/no forecast: it says where the middle of the reported sizes lies, so it under-calls the larger classes by design (at 2.5 in it never reaches the class). The event set does not use the median; it draws the whole conditional distribution (one u per event).

Sensitivities of the pairing (raw MESH and CSI-best rules, held-out years):

| Variant | Class | Rule | CSI | HSS | FAR |
| --- | --- | --- | --- | --- | --- |
| mask minimum area 50 km² | 25.4 mm | raw | 0.219 | 0.352 | 0.745 |
| mask minimum area 50 km² | 25.4 mm | best | 0.248 | 0.393 | 0.653 |
| mask minimum area 50 km² | 50.8 mm | raw | 0.155 | 0.267 | 0.752 |
| mask minimum area 50 km² | 50.8 mm | best | 0.155 | 0.267 | 0.808 |
| unit H3 resolution 7 (5.2 km²) | 25.4 mm | raw | 0.083 | 0.151 | 0.910 |
| unit H3 resolution 7 (5.2 km²) | 25.4 mm | best | 0.100 | 0.181 | 0.874 |
| unit H3 resolution 7 (5.2 km²) | 50.8 mm | raw | 0.074 | 0.137 | 0.904 |
| unit H3 resolution 7 (5.2 km²) | 50.8 mm | best | 0.082 | 0.151 | 0.879 |

At resolution 7 the best 1-inch CSI is 0.100 against 0.251: below the hail-drift scale many pairs miss by a unit; resolution 6 stays the default [P].

## 4. Swath catalogue and eras (R.4, R6, R7, R11)

Swaths centred in D1 (focus box + 1°), MESH ≥ 19 mm, ≥ 4 pixels [P]:

| Era | Days read | Swaths | Swaths / yr | Area ≥19 mm km²/yr | Median area km² | p90 area | Max MESH median / p90 | Pixel MESH p50 / p90 / p99 | Orientation median (°, 0 = W–E, 45 = SW–NE) | Share SW–NE (22.5–67.5°) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| myrorss | 4985 | 46146 | 3381.1 | 226,203 | 10.5 | 93.5 | 26.4 / 43.6 | 25.8 / 42.5 / 69.7 | 76.8 | 0.29 |
| mrms_isu | 363 | 3328 | 3348.6 | 232,083 | 12.4 | 112.7 | 26.9 / 49.6 | 25.3 / 39.9 / 62.9 | 83.0 | 0.267 |
| mrms_aws | 1903 | 15126 | 2903.2 | 241,348 | 13.5 | 139.7 | 26.0 / 43.6 | 25.2 / 40.5 / 63.3 | 64.2 | 0.332 |

Climatological era map (the sensitivity since 2026-12-13): MYRORSS pixel MESH mapped to MRMS by quantiles on D1 swaths, assuming the same hail climate in 1998–2011 and 2019–2025 [P]:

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

Both archives show more area at 25 and 50 mm than GridRad (whose Witt MESH comes from 1/48° SHI with its own processing). Relative to that common reference MYRORSS has 0.80× MRMS's area at 25 mm and 0.97× at 50 mm. The bridged quantile map (MYRORSS → GridRad 2010–11 → GridRad 2020–23 → MRMS) maps the MYRORSS quantiles 0.5: 26.2 → 26.2 mm, 0.9: 43.6 → 43.0 mm, 0.99: 95.1 → 64.2 mm. It is the main map since Yuri's decision of 2026-12-13; the climatological map instead changes the portfolio loss by 0.975× (§6).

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
| Main (D1, all eras, weights, random u, perturbation) | 9.4025 | 64,600 | $205.1 M | 1 | — |
| D0 (focus box only) | 10.0457 | 26,503 | $236.4 M | 1.152 | 1.103 / 1.167 / 1.209 |
| D2 (focus box + 2 degrees) | 8.9144 | 118,132 | $181.4 M | 0.884 | 0.845 / 0.894 / 0.937 |
| MRMS swaths only (no MYRORSS) | 8.1425 | 18,454 | $200.4 M | 0.977 | 0.938 / 0.978 / 1.015 |
| No environmental weight | 10.4303 | 64,600 | $201.4 M | 0.982 | 0.94 / 0.986 / 1.027 |
| Conversion at the median (u = 0.5) | 9.4025 | 64,600 | $61.2 M | 0.298 | 0.04 / 0.302 / 0.317 |
| Conversion at u = 0.9 | 9.4025 | 64,600 | $785.2 M | 3.828 | 3.682 / 3.853 / 5.146 |
| Another seed | 9.4025 | 64,600 | $205.5 M | 1.002 | 0.962 / 1.007 / 1.059 |
| No within-swath perturbation | 9.4025 | 64,600 | $198.9 M | 0.97 | 0.919 / 0.968 / 0.976 |
| Era map climatological (quantiles, same climate) | 9.4025 | 64,600 | $200.0 M | 0.975 | 0.959 / 0.975 / 0.98 |

## 7. Validation R10 (R.7)

**(a) MRMS-only empirical rates at the 50 plants** (6.204 years of MRMS, 2019-09-28 to 2025): events per year with MESH ≥ threshold over a plant's pixels, summed over plants.

| MESH ≥ | MRMS days (all plants) | MRMS rate, sum | Event-set rate, sum | Plants with no MRMS day | Rank correlation across plants |
| --- | --- | --- | --- | --- | --- |
| 25 mm | 144 | 23.211 | 26.6 | 4 | 0.329 |
| 38 mm | 38 | 6.125 | 8.39 | 22 | 0.274 |
| 51 mm | 10 | 1.612 | 2.566 | 40 | 0.088 |

Limits: the event set is built from these same years, so this checks the transposition, not the climate. The MRMS counts are small (10 plant-days at 51 mm), so per-plant ranks are mostly noise; the event set is higher by the perturbation (convex at a threshold), the MYRORSS shapes and the domain's mix. A day can hold two swaths over one plant (one MRMS day, two events).

**(b) Das & Allen (2024)**, npj Natural Hazards 1:47, doi:10.1038/s44304-024-00052-5 (read 2026-12-13 by a research agent; Results, "Spatial analysis of population exposure"): "the highest return rates are found for Dallas and Oklahoma City which both have ≥127 mm (≥5 inch) hail return levels at 50-year return periods" (Bayesian GEV on report annual maxima, 0.25° cell, 1979–2021, smoothed). The event set's annual maximum converted size in the 0.25° cell 32.75–33.0°N, 96.75–97.0°W:

| Return period | 10 yr | 25 yr | 50 yr | 100 yr |
| --- | --- | --- | --- | --- |
| Event set (mm) | 72.5 | 78.0 | 81.8 | 86.3 |

Event-set rate of ≥ 2 in hail in the cell: 1.407 a year; raw MRMS days with MESH ≥ 2 in: 0.806 a year. Limits: Das & Allen fit a heavy-tailed GEV to report annual maxima; our sizes cannot exceed the conversion's 90th percentile at the 127 mm MESH cap (99 mm), so the event set cannot reach 127 mm by construction. The gap is a statement about the tails, not a calibration target. Their Fig. 7 map values for the box were read only as colour bins and are not used.

**(c) Reports in populated cells**: 30 masked units (H3 resolution 6) drawn at random; events per year per unit.

| Size ≥ | Event set, median (range) | Raw MRMS MESH ≥ size, median | Reports 1996–2025, median / mean | Reports 2019-09 to 2025, mean |
| --- | --- | --- | --- | --- |
| 25.4 mm | 1.479 (1.438–1.557) | 1.128 | 0.167 / 0.202 | 0.314 |
| 50.8 mm | 0.256 (0.244–0.267) | 0.161 | 0.033 / 0.044 | 0.08 |

Limits: even in the mask, Storm Events reports undercount (Wendt & Jirak 2021: MESH severe-hail hours 2–4× Storm Data in plains areas of relatively high population, checked #2); the event-set unit rate is the same everywhere by construction (uniform placement), so only the level is compared, not the pattern. The ratio event set / recent reports is about 4.7× at 1 in and 3.2× at 2 in: larger than Wendt & Jirak's 2–4× for MESH hours; part of it is the unit (36 km²) against reports at a point.

## 8. Loss per plant: radar against reports

- Radar ÷ reports as reported: plant ratio p10 1.95, median 7.19, p90 13.28; Spearman 0.939.
- Radar ÷ reports bias-corrected, local: plant ratio p10 0.80, median 2.58, p90 5.57; Spearman 0.922.
- Radar ÷ reports bias-corrected, regional: plant ratio p10 1.37, median 2.56, p90 5.67; Spearman 0.964.
- Radar expected annual damage ratio: median 2.63%, range 0.46–7.28%.

Placement is uniform, so radar differences between plants come from plant size and from glass class and mounting in `pv_plant_hail_v0`. The report bases vary with local report density, which the radar basis does not see by design.

| Plant | Value | Pixels | Radar EAL | Radar 1-in-100 | Reports | Corrected | Regional |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hecate Energy Longhorn Solar LLC | $845.4 M | 14 | $22.2 M | $228.2 M | $2.0 M | $8.7 M | $9.1 M |
| Sequoia 1 | $522.0 M | 9 | $14.2 M | $140.1 M | $1.4 M | $5.9 M | $8.6 M |
| Millers Branch Solar | $494.2 M | 7 | $14.0 M | $139.8 M | $1.4 M | $6.4 M | $6.4 M |
| Fagus Solar Park | $431.3 M | 7 | $11.6 M | $115.3 M | $1.5 M | $6.6 M | $10.6 M |
| Lumina II Solar Project | $424.8 M | 8 | $11.0 M | $115.2 M | $0.7 M | $4.8 M | $6.7 M |
| Lumina Solar Project | $424.8 M | 8 | $10.9 M | $107.4 M | $1.0 M | $4.0 M | $5.9 M |
| Noble Solar | $357.7 M | 5 | $9.6 M | $99.9 M | $2.0 M | $4.4 M | $3.7 M |
| Texas Solar Nova 1 | $327.7 M | 6 | $8.7 M | $89.4 M | $0.8 M | $8.0 M | $5.2 M |
| Roaring Springs, LLC | $325.1 M | 4 | $8.5 M | $88.8 M | $1.8 M | $12.8 M | $5.2 M |
| Porter Solar, LLC (TX) | $318.6 M | 4 | $8.4 M | $88.3 M | $1.5 M | $3.4 M | $3.3 M |
| Misae Solar | $312.1 M | 5 | $1.4 M | $21.3 M | $0.4 M | $1.8 M | $2.4 M |
| Fence Post Solar Hybrid Project, LLC | $306.9 M | 5 | $8.2 M | $86.2 M | $0.6 M | $1.3 M | $2.2 M |
| Azure Sky Solar | $292.6 M | 2 | $7.8 M | $83.6 M | $1.8 M | $13.8 M | $4.8 M |
| Holstein 1 Solar Farm | $260.1 M | 5 | $1.3 M | $20.4 M | $0.2 M | $0.9 M | $1.2 M |
| ANSON Solar Center, LLC | $260.1 M | 6 | $6.9 M | $70.9 M | $1.1 M | $3.9 M | $4.1 M |
| Kaufman Solar | $260.1 M | 4 | $7.0 M | $72.9 M | $0.3 M | $0.7 M | $1.2 M |
| BPL Files Solar | $204.8 M | 2 | $5.6 M | $57.9 M | $0.6 M | $1.3 M | $1.5 M |
| Gaia Hybrid | $198.6 M | 3 | $5.4 M | $54.9 M | $0.4 M | $1.1 M | $0.9 M |
| Compadre Solar | $195.1 M | 4 | $5.2 M | $52.9 M | $0.5 M | $1.6 M | $2.0 M |
| Lily Solar Hybrid | $190.8 M | 3 | $5.1 M | $52.1 M | $0.4 M | $0.6 M | $0.9 M |
| Elm Branch Solar 1 | $175.2 M | 2 | $4.8 M | $48.6 M | $0.6 M | $1.4 M | $1.3 M |
| Briar Creek Solar 1 | $165.2 M | 4 | $4.4 M | $45.0 M | $0.4 M | $1.0 M | $1.2 M |
| Coniglio Solar | $160.7 M | 4 | $4.2 M | $45.9 M | $0.2 M | $0.6 M | $1.6 M |
| Three W Solar | $144.2 M | 2 | $4.1 M | $41.4 M | $0.7 M | $1.6 M | $1.0 M |
| OCI Alamo 7 LLC | $130.1 M | 6 | $0.6 M | $9.6 M | $0.4 M | $2.7 M | $0.7 M |
| Midpoint Solar, LLC | $126.8 M | 2 | $3.4 M | $35.8 M | $0.4 M | $1.5 M | $0.9 M |
| G.S.E. One LLC | $107.9 M | 2 | $2.8 M | $29.4 M | $0.2 M | $0.5 M | $1.1 M |
| Ellis Solar LLC | $104.0 M | 1 | $2.8 M | $28.4 M | $0.6 M | $0.6 M | $0.8 M |
| BT Cooke Solar, LLC | $76.7 M | 1 | $0.4 M | $5.5 M | $0.3 M | $0.9 M | $0.3 M |
| BT Signal Ranch | $65.0 M | 1 | $1.7 M | $18.6 M | $0.2 M | $0.3 M | $0.3 M |
| Leon Solar | $13.0 M | 1 | $0.1 M | $1.0 M | $0.0 M | $0.0 M | $0.0 M |
| Malakoff Solar Project | $13.0 M | 1 | $0.3 M | $3.7 M | $0.0 M | $0.1 M | $0.1 M |
| Whitewright Solar | $13.0 M | 1 | $0.1 M | $0.9 M | $0.0 M | $0.0 M | $0.0 M |
| Sterling Solar (TX) | $13.0 M | 1 | $0.2 M | $4.1 M | $0.0 M | $0.0 M | $0.0 M |
| TPE Erath Solar, LLC | $12.9 M | 1 | $0.3 M | $3.7 M | $0.1 M | $0.1 M | $0.1 M |
| TPE Whitney Solar, LLC | $12.9 M | 1 | $0.1 M | $1.0 M | $0.0 M | $0.0 M | $0.0 M |
| Toyota HQ Plan | $10.0 M | 1 | $0.2 M | $3.4 M | $0.1 M | $0.1 M | $0.1 M |
| Highway 56 Solar | $6.9 M | 1 | $0.1 M | $2.1 M | $0.0 M | $0.0 M | $0.1 M |
| North Gainesville Solar | $6.8 M | 1 | $0.1 M | $2.2 M | $0.1 M | $0.2 M | $0.1 M |
| West Moore Solar II | $6.5 M | 1 | $0.1 M | $2.0 M | $0.0 M | $0.0 M | $0.0 M |
| Whitesboro Solar II | $6.5 M | 1 | $0.1 M | $2.0 M | $0.0 M | $0.0 M | $0.0 M |
| Whitesboro Solar | $6.5 M | 1 | $0.1 M | $2.0 M | $0.0 M | $0.0 M | $0.0 M |
| Walnut Springs Solar | $6.5 M | 1 | $0.1 M | $2.0 M | $0.0 M | $0.0 M | $0.0 M |
| TX Fort Worth 5200 Gold Spike Drive | $5.2 M | 1 | $0.4 M | $3.1 M | $0.3 M | $0.3 M | $0.1 M |
| Verizon Hidden Ridge Solar Project | $3.8 M | 1 | $0.3 M | $2.2 M | $0.1 M | $0.1 M | $0.1 M |
| BKV-BPP Ponder Solar | $3.3 M | 1 | $0.1 M | $0.9 M | $0.0 M | $0.1 M | $0.0 M |
| TX Sunnyvale 367 Long Creek Road Solar | $2.6 M | 1 | $0.2 M | $1.5 M | $0.0 M | $0.0 M | $0.1 M |
| CoServ Community Solar Station | $2.6 M | 1 | $0.0 M | $0.8 M | $0.0 M | $0.0 M | $0.0 M |
| IKEA Grand Prairie Rooftop PV System | $1.6 M | 1 | $0.0 M | $0.5 M | $0.0 M | $0.0 M | $0.0 M |
| Lone Wolfe Phase One | $1.4 M | 1 | $0.0 M | $0.4 M | $0.0 M | $0.0 M | $0.0 M |

Loss settings are those of Phase 5: `pv_plant_hail_v0` per plant as in report 5, value spread equally over the plant's pixels [P], yearly damage capped at the plant's value. The 1-in-100 is the 99th percentile of the annual loss over the synthetic years.

## 9. Timings

Pulls as in §1 (MYRORSS 2 h 08 min; GridRad-Severe 1 h 50 min over six years; daytime MRMS about 1.5 h; NARR 200–300 s a year; run in parallel). Build (`just radar-r`): pairs 16.1 s, conversion and skill 1.0 s, catalogue 43.8 s, environment 2.4 s, simulation of 10,000 years 43.1 s, loss 2.1 s; the 9 sensitivity runs 3366 s together.

## 10. Placeholders [P] and other choices

- Mask minimum area 200 km² (Kopp's Swiss value); a unit is masked when half its resolution-8 children are.
- Pairing unit H3 resolution 6 (36 km²) for Kopp's 4 × 4 km; resolution 7 as a sensitivity.
- Daytime window 12:00–03:00 UTC for radar and 12:00–03:15 UTC for reports (Kopp's local hours moved to Texas).
- Active days (correct negatives counted only on days with a signal in the mask).
- Conversion form: log-linear quantile regression, levels 0.1–0.9, flat outside.
- Swath: ≥ 4 pixels at MESH ≥ 19 mm, 8-connected, on the daily maximum.
- Era map: quantile map bridged through GridRad-Severe (decided); the climatological map as the sensitivity.
- Night check: a fit needs at least 30 night pairs.
- Lightning: the 12 trailing 5-min NLDN fields :05 to :00 stand for the hour ending at the MESH file's valid time; distance on a local flat grid at 33.25 N.
- Environment: NARR at 21 UTC, nearest point to the centroid; shear as |V500 − V10m|; weight = p / mean p over MRMS swaths.
- Event set: D1, 10,000 years, uniform placement on whole pixels, one u per event, perturbation σ 0.1 (swath) and 0.1 (pixel).
- Plant as the pixels in a disc of its array area, centred on its location; value spread equally over them.
- Research radars KCRI and KOUN left out of the site list.
- The Dallas 0.25° cell edges (quarter degrees) for comparison (b).

Changes outside `radar/`: `tests/test_projects.py` now lets `crc_lab` import `crc_event_loss` (the event set must use the flood lab's machinery); AGENTS.md says so.

## 11. Open questions for Yuri

- **Conversion conditional on a report.** p_report runs from 0.10 to 0.67 across the MESH bins; the conversion ignores unit-days without a report. Keep this (frequency from radar, size from reports), or model hail-free MESH as a mass at zero?
- **Lightning in the main fit.** Stage R2 makes the lightning rule part of the main calibration (R3); the table without it stays as a comparison (§13). Keep it main?
- **MYRORSS MESH = Witt?** No source read states the formula MYRORSS used (run 3 #55); the era map would absorb a monotone difference but not a different shape across storms. Proposed test: on the 2010–2011 GridRad-Severe days, compare MYRORSS daily MESH with GridRad's Witt MESH (2.54 SHI^0.5) pixel by pixel for a few matched storms; a ratio that drifts with size, not a constant, would point to another formula. Or ask NSSL (the OSF wiki owners).
- **Night.** See §13: if the night conversion differs, should the hazard use a night conversion for MESH whose maximum fell at night?

## 12. Rebuilding

```sh
just radar-r-pull        # hours the first time, resumable; needs the radar extra
just radar-r-lightning   # NLDN for the pair hours (§13)
just radar-r-pull-texas  # statewide re-pulls, at night (§13)
just radar-r        # 58 minutes here; writes data/assets/radar_r/, this report's data file and the data cards
```

Code: `src/crc_lab/radar/` (`popmask`, `daytime`, `pairs`, `convert`, `myrorss`, `mrms_isu`, `gridrad`, `swaths`, `envfilter`, `events`, `lightning`, `stage_r`, `cards`, `report7`); tests `tests/test_radar_stage_r.py`; algorithms 41–48 in `docs/algorithms.md`; cards in `docs/data-cards/radar/`.
## 13. Stage R2: Yuri's decisions of 2026-12-13, before and after

Decisions (rows in `docs/implementation-plan-hail-wind-v2.md`, "Decisions taken"): keep one uniform u per event as the main case and show the range; keep D1; make the GridRad-bridged era map the main one; prepare the statewide re-pulls for the night; build lightning (R-d); add a night check (R13, from the run 3 check); keep the Oklahoma strip out and the eight undecodable MYRORSS days as gaps (listed in the MYRORSS card).

### 13.1 Lightning (R3)

Source: MRMS NLDN cloud-to-ground density, `noaa-mrms-pds` `CONUS/NLDN_CG_005min_AvgDensity_00.00` (card `nldn-lightning.md`; the real-time NLDN ingest, not Vaisala's QC archive; NOAA open data). Window convention measured: the 5-min field at t is the mean of the 1-min fields t−4 … t (correlation 0.996 against 0.61 for a centred window, 2024-05-16 22:00 UTC, whole CONUS); the file itself says only "instant". The 12 files :05 … :00 cover the hour ending at the MESH file's valid time.

Pull: one heavy day measured first (2023-06-24, 14 hours, 168 files: 0.94 MB over the network, 71.5 s in one thread, 28 KB kept). A first full pull requested names ending in :00 seconds and missed 7,024 of 23,832 files (some names carry other seconds, e.g. 20:07:01); the pull now lists each date folder and takes the file stamped within the wanted minute. Second pull: 502 days, 2000 hours, 23,811 files read, 189 missing on the server, 83 MB over the network, 24 min with 8 threads; kept 2.8 MB.

Rule effect on the main pairs (resolution 6, 200 km²): masked daytime MESH pixels ≥ 19 mm 30,444 → 29,994 (1.5% removed); pixels kept for lack of data before the NLDN start: 0; days without a lightning file: 0. Unit-days and their reports stay; a unit whose pixels all fail drops below 19 mm.

| Class (≥) | MESH ≥ class: without → with | Both ≥ class: without → with | Reports ≥ class |
| --- | --- | --- | --- |
| 19 mm | 2425 → 2307 | 438 → 438 | 612 |
| 25.4 mm | 1273 → 1197 | 306 → 306 | 508 |
| 38.1 mm | 393 → 357 | 106 → 106 | 235 |
| 50.8 mm | 136 → 120 | 31 → 31 | 106 |
| 63.5 mm | 52 → 44 | 9 → 9 | 57 |

Skill on held-out years, without → with lightning:

| Class | Rule | CSI | HSS | FAR |
| --- | --- | --- | --- | --- |
| 25.4 mm | raw | 0.207 → 0.219 | 0.336 → 0.351 | 0.760 → 0.744 |
| 25.4 mm | best | 0.238 → 0.251 | 0.378 → 0.395 | 0.677 → 0.651 |
| 38.1 mm | raw | 0.203 → 0.218 | 0.334 → 0.355 | 0.730 → 0.703 |
| 38.1 mm | best | 0.180 → 0.212 | 0.303 → 0.347 | 0.740 → 0.705 |
| 50.8 mm | raw | 0.147 → 0.159 | 0.255 → 0.273 | 0.772 → 0.742 |
| 50.8 mm | best | 0.143 → 0.157 | 0.249 → 0.269 | 0.827 → 0.806 |
| 63.5 mm | raw | 0.090 → 0.098 | 0.164 → 0.178 | 0.827 → 0.795 |
| 63.5 mm | best | 0.138 → 0.152 | 0.241 → 0.263 | 0.810 → 0.782 |

Conversion (pairs used 438 → 438), reported size in mm, without → with lightning:

| MESH | q10 | q50 | q90 |
| --- | --- | --- | --- |
| 25 mm | 20.2 → 20.2 | 28.2 → 28.2 | 48.7 → 48.7 |
| 51 mm | 24.6 → 24.6 | 40.8 → 40.8 | 66.5 → 66.5 |
| 76 mm | 25.4 → 25.4 | 50.1 → 50.1 | 79.2 → 79.2 |
| 127 mm | 25.4 → 25.4 | 65.4 → 65.4 | 99.1 → 99.1 |

### 13.2 Before and after, main numbers

Before = the Stage R build of 2026-12-13 (climatological era map, no lightning); after = this build (bridged era map, lightning in the calibration). Lightning removed no MESH pixel in a unit-day that has a report (the "both" counts in §13.1 are unchanged), so the conversion is the same and the loss moves only through the era map.

| Quantity | Before | After |
| --- | --- | --- |
| Radar EAL, 50 plants | $200.0 M | $205.1 M |
| Radar ÷ corrected reports, plant median | 2.51 | 2.58 |
| Conversion q50 at MESH 51 / 127 mm | 40.8 / 65.4 | 40.8 / 65.4 |
| 1-in CSI, best threshold | 0.238 | 0.251 |
| Loss × at u = 0.5 / u = 0.9 | 0.299 / 3.845 | 0.298 / 3.828 |
| Loss × D0 / D2 | 1.155 / 0.885 | 1.152 / 0.884 |
| Validation (a), event-set rate sum ≥ 25 / 51 mm | 25.906 / 2.383 | 26.6 / 2.566 |
| Validation (b), Dallas 50-yr / 100-yr (mm) | 86.7 / 92.0 | 81.8 / 86.3 |
| Validation (c), unit median ≥ 1 in / ≥ 2 in | 1.475 / 0.246 | 1.479 / 0.256 |

Size conversion u (decision R2-u): the main case keeps one uniform draw per event; the loss spans 0.30× (u = 0.5) to 3.83× (u = 0.9) of it. No code change.

### 13.3 Night check (R13)

Wendt & Jirak: about 40% of significant MESH falls at night against about 30% of reports (run 3 #33); the Fort Bend hail fell at 07:30–08:30 UTC (#103), outside the fit window. Night pairs: unit-days whose MESH maximum fell outside 12:00–03:00 UTC (the 24-hour MESH exceeds the daytime MESH at that pixel; a lower bound on the night maximum) with a report at 03:15–12:00 UTC; same mask, units, cap and period; no lightning rule (no night lightning was fetched).

Counts: 914 unit-days with night MESH ≥ 19 mm, 139 with a night report, 95 with both; 44 night-report unit-days have no night MESH ≥ 19 mm.

| MESH | Day q10 / q50 / q90 | Night q10 / q50 / q90 |
| --- | --- | --- |
| 25 mm | 20.2 / 28.2 / 48.7 | 20.4 / 26.0 / 50.8 |
| 51 mm | 24.6 / 40.8 / 66.5 | 25.4 / 32.3 / 50.8 |
| 76 mm | 25.4 / 50.1 / 79.2 | 25.4 / 36.5 / 54.1 |

Median report ÷ MESH on night pairs: 0.924. With 95 pairs the night fit is a check, not a replacement; the hazard keeps the daytime conversion for all hours (decision R-e).

### 13.4 Statewide re-pulls (tonight, decision R2-pulls)

MYRORSS, the Iowa State year and the AWS daily MRMS are already cut to the Texas box (25.5–37°N, 107–93°W), and NARR to 24.5–38°N, 108–92°W; they need no re-pull. Two pulls take the Texas extent:

```sh
cd /Users/yuri/work/crc/crc-lab   # or a worktree whose data/cache links there
caffeinate -i just radar-r-pull-texas
# = uv run --extra radar python -m crc_lab.radar.daytime --box texas --workers 4
#   uv run python -m crc_lab.radar.gridrad --box texas      (cache data/cache/gridrad-severe-texas/)
```

| Pull | What | Expected network | Expected time | Expected on disk |
| --- | --- | --- | --- | --- |
| Daytime MRMS | 1403 days with MESH ≥ 19 mm in Texas, of which 824 new (focus box had 579); 15 files a day | 0.6–1.5 GB [I] | ~2.1 h [I] | ~13 MB in all [I] |
| GridRad-Severe | the same six yearly tars (2010, 2011, 2020, 2021, 2022, 2023), cut to Texas | 18.7 GB decoded, as before | ~1.8 h [I] | ~15 MB [I] |

Bases: hourly `MESH_Max_60min` files are 45–122 KB (S3 listing of a winter and a storm day, 2026-12-13); the focus-box daytime pull took about 1.5 h for 579 days; the GridRad times are those of the focus pull (the whole tar is streamed whatever the cut); kept size scales with the window area (× 1.86). Disk: about 7 GB free; the pulls add tens of MB. Lightning is fetched for the focus box only (the pairs stay there until the statewide build).

### 13.5 Other items from the run 3 check

- **MYRORSS MESH = Witt** is an assumption without a source (run 3 #55); `myrorss.py` and the MYRORSS card now say so, and a test is proposed in §11. The Witt formula itself now has a primary source (Murillo & Homeyer 2019 eq. 6, run 3 #4; `gridrad.py`).
- **Iowa State retention**: IEM announced a scale-back of its MRMS archive (2026-08-09, run 3 #65). The card says so; the cached daily cuts and manifest under `data/cache/mrms-isu/` are kept.
- **Statewide domains (design only, R2-domain)**: 3–5 bands of similar MRMS severe-hail frequency (swaths or pixels ≥ 29 mm per km² per year, smoothed), each with a buffer of about one degree; each plant's swaths are transposed within its own band and the band's own MRMS area rate. To build after the statewide pulls.

