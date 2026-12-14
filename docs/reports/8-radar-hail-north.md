# Report 8: radar hail in the northern-Texas study area (Stage R, study area)

Date: 2026-12-14 · branch `hail/radar-north` · awaiting review. Every number below is read from `docs/reports/8-radar-hail-north.data.json`, written by `just radar-r-north` (`CRC_RADAR_AREA=north python -m crc_lab.radar.stage_r`, built 2026-12-14T13:25:25+00:00, crc-framework 1.2.0, crc-sdk 1.2.0); the pilot figures from `docs/reports/7-radar-hail.data.json`. Method, data and choices are those of report 7 (pilot box) unless said here; only the area changed.

Scope: the study area 31–36.5°N, 93.5–103.1°W (decision R-c revised, 2026-12-13) and its 146 plants ($30.26 B). Results are regional screening: a radar pixel is about 1 km², a pairing unit about 36 km².

## In short

- **Loss (one domain, R9 as written).** The transposed radar event set gives the 146 plants an expected annual loss of $599.0 M (1.98% of value) with `pv_plant_hail_v0`, against $68.8 M from reports as reported, $271.6 M bias-corrected (local) and $263.7 M bias-corrected (regional).
- **The study area is not homogeneous in radar severe hail** (R9 asks for a homogeneous domain): MRMS pixels ≥ 29 mm per km² per year run from 0.093 to 0.284 by 1° of longitude, highest in the west and centre and about half that east of 96°W (§3). One domain gives every plant the area's average swath rate.
- **Bands (sensitivity, [P] edges).** Transposing each plant's swaths within its own band of longitude (+1° buffer) gives $621.5 M in all, 1.04× the one-domain loss; by band B1 1.20×, B2 1.03×, B3 0.65× (§5). Which to use is Yuri's decision (§9).
- **Lightning, two sources.** NLDN and GOES GLM agree on 99.96% of the 48,085 masked MESH pixels (§2b); fitting the conversion with GLM instead of NLDN gives 1.001× the main loss.
- **Pilot plants.** For the 50 plants of the pilot box the study-area run gives $177.4 M against $205.1 M in report 7 (0.86×; §6): a new domain, new calibration pairs and a new environmental filter.

## 1. What changed from report 7

| Item | Pilot box (report 7) | Study area (this report) |
| --- | --- | --- |
| Core box D0 | 32–34.5°N, 96–101°W | 31–36.5°N, 93.5–103.1°W |
| D1 | core + 1° | 30–37°N, 93–104.1°W (core + 1°, cut at 93°W and 37°N where the radar caches end) |
| D2 | core + 2° | 29–37°N, 93–105.1°W (core + 2°, cut at 93°W and 37°N where the radar caches end) |
| Population mask (≥ 200 km² areas) | 10,385 km², 291 units | 16,021 km², 446 units |
| Plants | 50 ($8.36 B) | 146 ($30.26 B) |
| Lightning (NLDN) pull | pilot box + 0.6° | study area + 0.6°: 902 days, 59850 files, 486 missing, 9.0 MB kept, 35 min |
| Radar archives | Texas box (MYRORSS, MRMS, Iowa State) | the same caches; daytime MRMS for the calibration pairs now pulled for every day with MESH ≥ 19 mm in the Texas box (2026-12-13 night) |

## 2. Calibration pairs and conversion (R1–R3)

149,410 unit-day pairs on 335 active days in 446 populated units; 1316 daytime reports in the mask. The lightning rule keeps 47,371 of 48,085 masked MESH pixels ≥ 19 mm; 0 days have no lightning file.

Hail size (mm) at a MESH value, conversion quantiles (10, 25, 50, 75, 90%):

| MESH (mm) | Study area | Pilot box |
| --- | --- | --- |
| 25 | 21.9, 25.4, 28.3, 37.7, 48.9 | 20.2, 25.4, 28.2, 37, 48.7 |
| 38 | 23.6, 25.4, 35.1, 47.3, 59.1 | 22.7, 25.4, 35, 47, 58.5 |
| 51 | 24.8, 25.4, 40.8, 55.5, 67.5 | 24.6, 25.4, 40.8, 55.6, 66.5 |
| 64 | 25.4, 25.8, 45.9, 62.7, 74.9 | 25.4, 26.1, 45.8, 63.3, 73.4 |
| 76 | 25.4, 26.6, 50.1, 68.9, 81 | 25.4, 27.4, 50.1, 69.9, 79.2 |
| 102 | 25.4, 28, 58.3, 80.8, 92.5 | 25.4, 29.7, 58.4, 82.7, 90 |
| 127 | 25.4, 29.1, 65.3, 91, 102.2 | 25.4, 31.5, 65.4, 93.8, 99.1 |

Skill for 1-inch hail at the best threshold (held-out years): CSI 0.24, HSS 0.39, FAR 0.68.

### 2b. Lightning: NLDN (MRMS) against GOES GLM

Why a second source: the NLDN density comes from Vaisala's network, whose raw data are restricted to NOAA; GLM is a NOAA instrument under the open NODD terms (`docs/data-sources-licences.md`). Same rule for both: a flash within 40 km in the hour of the pixel's daytime maximum. GLM sees total lightning from orbit; NLDN sees cloud-to-ground strokes from the ground.

GLM pull: 324 days, 778 hours (only the hours of masked pairing units), 139,772 files, 74.2 GB streamed, satellites goes16, goes19, 0 hours without files, 0 days with errors, 51 min.

| Masked MESH pixels ≥ 19 mm | Pixels | Share |
| --- | --- | --- |
| confirmed by both | 47,371 | 98.5% |
| by NLDN only | 0 | 0.0% |
| by GLM only | 21 | 0.0% |
| by neither | 693 | 1.4% |
| all | 48,085 | agreement 99.96% |

By year (pixels kept by each rule):

| Year | Pixels | NLDN | GLM |
| --- | --- | --- | --- |
| 2020 | 48 | 31 | 31 |
| 2021 | 6,562 | 6,349 | 6,351 |
| 2022 | 6,149 | 5,728 | 5,728 |
| 2023 | 14,230 | 14,208 | 14,208 |
| 2024 | 13,998 | 13,978 | 13,978 |
| 2025 | 7,098 | 7,077 | 7,096 |

Conversion (hail size at MESH, quantiles 10, 25, 50, 75, 90%) by lightning rule:

| MESH (mm) | NLDN (main) | GLM | No rule |
| --- | --- | --- | --- |
| 25 | 21.9, 25.4, 28.3, 37.7, 48.9 | 21.9, 25.4, 28.3, 37.7, 48.9 | 21.9, 25.4, 28.3, 37.7, 48.9 |
| 38 | 23.6, 25.4, 35.1, 47.3, 59.1 | 23.6, 25.4, 35.1, 47.3, 59.1 | 23.6, 25.4, 35.1, 47.3, 59.1 |
| 51 | 24.8, 25.4, 40.8, 55.5, 67.5 | 24.8, 25.4, 40.9, 55.5, 67.5 | 24.8, 25.4, 40.9, 55.5, 67.5 |
| 64 | 25.4, 25.8, 45.9, 62.7, 74.9 | 25.4, 25.8, 45.9, 62.7, 74.9 | 25.4, 25.8, 45.9, 62.7, 74.9 |
| 76 | 25.4, 26.6, 50.1, 68.9, 81 | 25.4, 26.6, 50.1, 68.9, 81 | 25.4, 26.6, 50.1, 68.9, 81 |
| 102 | 25.4, 28, 58.3, 80.8, 92.5 | 25.4, 28, 58.3, 80.8, 92.5 | 25.4, 28, 58.3, 80.8, 92.5 |
| 127 | 25.4, 29.1, 65.3, 91, 102.2 | 25.4, 29.1, 65.2, 91, 102.2 | 25.4, 29.1, 65.2, 91, 102.2 |

Loss: conversion without the lightning rule $599.4 M (1.001× the main); conversion with goes glm lightning $599.4 M (1.001× the main).

## 3. Is one domain homogeneous? (R9)

MRMS pixels with daily MESH >= 29 mm (<= 127 mm) per km² per year, MRMS eras, 6.204 MRMS years, core latitudes:

| Longitude | 104–103°W | 103–102°W | 102–101°W | 101–100°W | 100–99°W | 99–98°W | 98–97°W | 97–96°W | 96–95°W | 95–94°W | 94–93°W |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rate | 0.231 | 0.246 | 0.272 | 0.282 | 0.284 | 0.240 | 0.241 | 0.192 | 0.110 | 0.104 | 0.093 |

By half degree of latitude, core longitudes:

| Latitude | 31–31.5°N | 31.5–32°N | 32–32.5°N | 32.5–33°N | 33–33.5°N | 33.5–34°N | 34–34.5°N | 34.5–35°N | 35–35.5°N | 35.5–36°N | 36–36.5°N |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rate | 0.209 | 0.225 | 0.196 | 0.225 | 0.260 | 0.248 | 0.221 | 0.205 | 0.171 | 0.185 | 0.194 |

Domains and rings (MRMS swaths ≥ 19 mm, 4+ pixels):

| Domain | Box | Area km² | Swaths per 1000 km² per year | Pixels ≥ 29 mm per km² per year | Ring: swaths | Ring: pixels |
| --- | --- | --- | --- | --- | --- | --- |
| D0 | 31–36.5°N, 93.5–103.1°W | 540,369 | 9.013 | 0.2137 | — | — |
| D1 | 30–37°N, 93–104.1°W | 797,514 | 8.688 | 0.2024 | 8.003 | 0.1785 |
| D2 | 29–37°N, 93–105.1°W | 999,257 | 8.011 | 0.1838 | 5.333 | 0.1105 |

The gradient runs west to east, not north to south: latitude changes the rate far less than longitude. The rings of D1 and D2 hold fewer swaths per km² than the core, as in the pilot box.

## 4. Event set (one domain, D1)

| Item | Value |
| --- | --- |
| synthetic years | 10,000 |
| library swaths | 158,686 |
| rho per 1000km2 year | 8.818 |
| placements per year | 7851.4 |
| events reaching a target | 1,199,905 |
| events reaching a plant | 780,133 |
| plant pixels | 563 |
| mrms years | 6.204 |
| library by era | myrorss 115,701, mrms_aws 35,869, mrms_isu 7,116 |
| era map | bridged through GridRad-Severe (decision of 2026-12-13) |

## 5. Bands of longitude (sensitivity)

Edges 103.1°W, 99°W, 96°W, 93.5°W; [P] edges from hail_profile (MRMS pixels >= 29 mm per km² per year by 1 degree of longitude); each band's domain is the band + 1° (cut at the radar caches' edge); each plant takes the swaths of its own band at the band's own MRMS rate.

| Band | Core | Domain | Plants | Value | Swaths per 1000 km² per year | EAL in band | EAL one domain | Ratio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | 31–36.5°N, 99–103.1°W | 30–37°N, 98–104.1°W | 59 | $15.11 B | 9.245 | $323.1 M | $269.4 M | 1.20 |
| B2 | 31–36.5°N, 96–99°W | 30–37°N, 95–100°W | 66 | $9.67 B | 8.843 | $226.4 M | $219.2 M | 1.03 |
| B3 | 31–36.5°N, 93.5–96°W | 30–37°N, 93–97°W | 21 | $5.48 B | 7.861 | $72.0 M | $110.3 M | 0.65 |
| All | | | 146 | $30.26 B | 8.818 (D1) | $621.5 M | $599.0 M | 1.04 |

## 6. Loss per plant

Radar EAL as a share of value: median 2.25%, 10th–90th percentile 0.42%–2.37%. Rank correlation with the report-based loss (Spearman): as reported 0.90, corrected (local) 0.91, corrected (regional) 0.93.

Ten largest radar EALs:

| Plant | Value | Radar EAL (one domain) | Radar EAL (bands) | Reports EAL (corrected, regional) |
| --- | --- | --- | --- | --- |
| Hecate Energy Longhorn Solar LLC | $845.4 M | $19.9 M | $19.6 M | $9.1 M |
| Hornet Solar (TX) | $780.3 M | $18.1 M | $20.9 M | $10.6 M |
| Hecate Energy Frye Solar LLC | $650.3 M | $14.6 M | $17.6 M | $10.3 M |
| Mockingbird Solar Center | $612.6 M | $13.5 M | $8.8 M | $4.1 M |
| 2W Permian Solar Project Hybrid | $546.2 M | $12.6 M | $15.5 M | $5.3 M |
| Waco Solar | $520.2 M | $12.5 M | $12.5 M | $2.3 M |
| Ash Creek Solar | $531.8 M | $12.4 M | $12.8 M | $3.8 M |
| Sequoia 1 | $522.0 M | $12.1 M | $13.7 M | $8.6 M |
| Millers Branch Solar | $494.2 M | $11.3 M | $13.2 M | $6.4 M |
| Five Wells Solar Center - Hybrid | $462.2 M | $10.7 M | $11.0 M | $2.1 M |

The 50 pilot plants: $177.4 M here, $205.1 M in report 7; per plant the ratio has median 0.86 (10th–90th percentile 0.82–0.90).

## 7. Validation (R10)

| MESH ≥ (mm) | MRMS days at plants, rate sum | Event set, rate sum | Plants with no MRMS day | Rank correlation |
| --- | --- | --- | --- | --- |
| 25 | 75.113 | 70.669 | 13 | 0.405 |
| 38 | 19.826 | 21.956 | 68 | 0.268 |
| 51 | 6.125 | 6.892 | 114 | 0.053 |

Dallas cell: hail size at 10/25/50/100 years 73.1, 79.6, 83.5, 87.4 mm; days per year ≥ 50.8 mm: MRMS 0.806, event set 1.306.

30 populated units, days per year with hail ≥ T (median):

| T (mm) | Event set | MRMS raw | Reports 1996–2025 | Reports 2019–2025 (mean) |
| --- | --- | --- | --- | --- |
| 25.4 | 1.31 | 0.967 | 0.217 | 0.373 |
| 50.8 | 0.223 | 0.081 | 0.033 | 0.091 |

## 8. Sensitivity

| Case | Swaths per 1000 km² per year | Radar EAL | Ratio to main | Plant ratio p10, p50, p90 |
| --- | --- | --- | --- | --- |
| D0 (core box only) | 9.1068 | $642.4 M | 1.072 | 1.021, 1.072, 1.123 |
| D2 (core box + 2 degrees) | 8.1545 | $543.1 M | 0.907 | 0.861, 0.904, 0.952 |
| MRMS swaths only (no MYRORSS) | 7.6622 | $592.7 M | 0.99 | 0.936, 0.984, 1.037 |
| No environmental weight | 9.9702 | $593.1 M | 0.99 | 0.947, 0.988, 1.044 |
| Conversion at the median (u = 0.5) | 8.818 | $175.3 M | 0.293 | 0.043, 0.294, 0.314 |
| Conversion at u = 0.9 | 8.818 | $2,319.1 M | 3.872 | 3.681, 3.879, 5.067 |
| Another seed | 8.818 | $598.5 M | 0.999 | 0.951, 1.007, 1.051 |
| No within-swath perturbation | 8.818 | $580.7 M | 0.97 | 0.911, 0.968, 0.976 |
| Conversion without the lightning rule | 8.818 | $599.4 M | 1.001 | 1, 1.001, 1.001 |
| Conversion with GOES GLM lightning | 8.818 | $599.4 M | 1.001 | 1, 1.001, 1.001 |
| Era map climatological (quantiles, same climate) | 8.818 | $590.8 M | 0.986 | 0.983, 0.986, 0.994 |

## 9. For Yuri

1. **One domain or bands.** R9 as revised on 2026-12-13 says D1 = study area + 1°, and also that the domain must be homogeneous in MRMS severe-MESH frequency. §3 shows it is not. Options: (a) keep one domain (as built, main figures); (b) the three bands of §5 as main; (c) bands by smoothed frequency (the statewide design R2-domain), not by straight longitude edges. My proposal: (b) now, (c) when the statewide work starts.
2. **Band edges** are mine ([P]): 99°W and 96°W, read off the 1° profile. A different cut moves plants near an edge.
3. **Site.** Radar results are not on the site (report 7 is not either). A per-plant radar EAL layer would follow the choice in question 1.

4. **Lightning source.** NLDN and GLM disagree on 21 of 48,085 pixels; the rule itself removes 714 (1.5%) and moves the loss by 0.1%. Options: keep NLDN as main (as built); make GLM main (open NODD terms, `docs/data-sources-licences.md`); or drop the rule. My proposal: GLM as main for anything that may become commercial, NLDN kept as the check while it is available.

## 10. Rebuild

```sh
just radar-r-pull-texas        # daytime MRMS and GridRad for the Texas box (done 2026-12-13)
just radar-r-lightning-north   # NLDN for the study area's calibration hours
just radar-r-north            # 210 minutes here; data/assets/radar_r_north/, this report, docs/data-cards/radar-north/
```

