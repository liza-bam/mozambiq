# Report 9: hail and convective wind together, and the stow conflict (Stage J)

Branch `hail/next` · draft for review, 2026-12-15. Every number is read from `docs/reports/9-joint-hail-wind.data.json`, written by `python -m crc_lab.joint.build` from the statewide wind build (`data/wind/`, built 2026-12-15T10:49:20+00:00) and the study-area Stage R swath catalogue (`data/assets/radar_r_north`). Nothing was fetched. Tags: [S] sourced, [L] from the literature review, [P] a proposal of this stage, [I] inferred.

## In short

- A **joint event** is a gust station and a convective day on which a radar hail swath (MESH ≥ 19 mm) comes within 20 km of the station (J1). The study area holds 84 gust stations; 14,956 joint events over 1998-2025, 4,606 of them in the MRMS era.
- MRMS era: of 3,801 joint events with a known gust, 44.9% reached 16.7 m/s (37.3 mph, a wind-stow trigger), 2.5% reached 30 m/s (67 mph, VDE's hail-stow design check) and 0.1% reached 40 m/s.
- All eras: 39.9%, 1.9% and 0.1% of 9,352.
- J4 check (MESH 55-65 mm against 67 mph): MRMS era 7 of 174 events; all eras 15 of 526.
- At a point in the study area (2021-2025, 348 station-years): hail-stow weather (MESH ≥ 19 mm within 20 km) 9.1 times a year; with a gust of 37.3 mph or more 4.0 times; with 67 mph or more 0.23 times a year (about once in 4 years).
- Reading [I]: under **hail first**, the gust that comes with the hail reaches VDE's 67 mph in 2.5% of hail-stow events (MRMS era; 4.4% of the timed events with a gust peak); under **wind first**, a 37.3 mph trigger takes the tracker out of hail stow in 44.9% of them. Which rule a plant runs moves far more events than the tracker's strength in hail stow does. Point gusts miss downbursts between stations, so these shares are lower bounds for the gust a plant sees.

## 1. How events are matched (J1)

- Radius 20 km and window ±30 min [L] review §A6. The swaths are daily (12 to 12 UTC), so matching is by convective day; the station's largest thunderstorm peak of that day is the event's gust (3-s gust at 10 m, open terrain, from the wind build).
- Gust states: peak 5,717, not_measured 5,604, below_floor 3,635. `below_floor`: the station wrote peak-wind remarks that year but none that day, taken as under 13.2 m/s [P]; `not_measured` (a year without peak-wind remarks, W-e) is left out.
- Timing (MRMS from 2020-10-14, daytime hours 12-03 UTC only): the pixel with the largest daytime MESH within the radius gives the hour of its maximum; the event is *coincident* when the gust falls from 90 min before to 30 min after the end of that hour [P]. States: no_gust_peak 1,771, coincident 1,024, gust_outside_daytime 694, apart 328, no_daytime_mesh 36. Gust time minus the end of the MESH hour: median -26.0 min (10th to 90th percentile -85.0 to 59.0; n = 1352).
- MYRORSS MESH (1998-2011) is used as recorded here, without the era map of Stage R, so its classes are not directly comparable with MRMS [P]; the MRMS sample is the main one.

## 2. Gust given hail (MRMS era, main)

| MESH (mm) | Events | With a peak | Median gust (m/s) | 90th pct | Max | ≥ 13.4 m/s | ≥ 16.7 m/s | ≥ 30 m/s | ≥ 40 m/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 19-29 | 1,661 | 1,054 | 18.5 | 25.7 | 41.7 | 61.3% (1018) | 41.7% (692) | 1.9% (31) | 0.1% (1) |
| 29-45 | 1,464 | 970 | 19.0 | 26.8 | 40.1 | 65.0% (951) | 46.8% (685) | 2.7% (40) | 0.1% (1) |
| 45-55 | 322 | 231 | 19.0 | 26.8 | 40.1 | 69.9% (225) | 50.6% (163) | 3.1% (10) | 0.3% (1) |
| 55-65 | 174 | 117 | 19.1 | 27.4 | 35.0 | 64.9% (113) | 46.0% (80) | 4.0% (7) | 0.0% (0) |
| 65+ | 180 | 107 | 20.1 | 27.3 | 40.1 | 57.8% (104) | 47.8% (86) | 3.9% (7) | 0.6% (1) |
| all | 3,801 | 2,479 | 18.5 | 26.4 | 41.7 | 63.4% (2411) | 44.9% (1706) | 2.5% (95) | 0.1% (4) |

Thresholds: 13.4 m/s = 30 mph: sensor wind-stow trigger, low end (Sandia) [S] run 2 #16; 16.7 m/s = 37.3 mph: sensor wind-stow trigger, high end (Sandia) [S] run 2 #16; 30 m/s = 67 mph: VDE's design check in hail stow [S] run 2 #47; 40 m/s = 40 m/s: Rohr et al., galloping when stowed flat (upper bound) [S] run 2 #1.

## 3. All eras and the timed events

All eras (1998-2025):

| MESH (mm) | Events | With a peak | Median gust (m/s) | 90th pct | Max | ≥ 13.4 m/s | ≥ 16.7 m/s | ≥ 30 m/s | ≥ 40 m/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 19-29 | 3,819 | 2,227 | 18.0 | 24.7 | 43.6 | 56.8% (2168) | 35.7% (1363) | 1.4% (52) | 0.1% (2) |
| 29-45 | 3,629 | 2,246 | 18.5 | 26.0 | 52.4 | 60.6% (2200) | 40.6% (1475) | 1.9% (68) | 0.1% (4) |
| 45-55 | 887 | 582 | 19.1 | 26.5 | 50.9 | 64.5% (572) | 46.7% (414) | 2.5% (22) | 0.2% (2) |
| 55-65 | 526 | 356 | 19.1 | 26.5 | 37.1 | 66.7% (351) | 46.8% (246) | 2.9% (15) | 0.0% (0) |
| 65+ | 491 | 306 | 19.5 | 27.2 | 40.1 | 61.7% (303) | 47.4% (233) | 3.9% (19) | 0.2% (1) |
| all | 9,352 | 5,717 | 18.4 | 25.7 | 52.4 | 59.8% (5594) | 39.9% (3731) | 1.9% (176) | 0.1% (9) |

Timed and coincident (MRMS, daytime). Only days with a gust peak can be timed, so this sample has no `below_floor` days and its shares are conditional on a peak of 25 kt or more; compare its medians and upper shares with §2, not its lower ones:

| MESH (mm) | Events | With a peak | Median gust (m/s) | 90th pct | Max | ≥ 13.4 m/s | ≥ 16.7 m/s | ≥ 30 m/s | ≥ 40 m/s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 19-29 | 402 | 402 | 18.5 | 25.7 | 36.5 | 97.8% (393) | 64.9% (261) | 3.5% (14) | 0.0% (0) |
| 29-45 | 420 | 420 | 18.9 | 26.9 | 39.1 | 97.9% (411) | 70.5% (296) | 4.5% (19) | 0.0% (0) |
| 45-55 | 100 | 100 | 19.3 | 26.8 | 40.1 | 98.0% (98) | 73.0% (73) | 3.0% (3) | 1.0% (1) |
| 55-65 | 47 | 47 | 20.1 | 28.3 | 35.0 | 97.9% (46) | 68.1% (32) | 8.5% (4) | 0.0% (0) |
| 65+ | 55 | 55 | 21.6 | 28.8 | 40.1 | 96.4% (53) | 87.3% (48) | 9.1% (5) | 1.8% (1) |
| all | 1,024 | 1,024 | 19.0 | 26.8 | 40.1 | 97.8% (1001) | 69.3% (710) | 4.4% (45) | 0.2% (2) |

## 4. Stow cases (J2)

| Sample | Hail-stow events | Hail first: gust ≥ 67 mph | Hail first: gust ≥ 40 m/s | Wind first: leaves hail stow at 30 mph | at 37.3 mph | at 37.3 mph with MESH ≥ 45 mm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MRMS era | 3,801 | 2.5% | 0.1% | 63.4% | 44.9% | 8.7% |
| All eras | 9,352 | 1.9% | 0.1% | 59.8% | 39.9% | 9.6% |
| MYRORSS (raw MESH) | 5,551 | 1.5% | 0.1% | 57.3% | 36.5% | 10.2% |
| Timed, coincident | 1,024 | 4.4% | 0.2% | 97.8% | 69.3% | 14.9% |

- **Hail first** (VDE: hail stow over wind stow where the maker allows [S]; one Arkansas operator's rule [S]): the tracker holds its hail-stow tilt; the conflict is a gust above what it can hold there. No critical speed at a stowed tilt is published [I]; 67 mph is VDE's design check, 40 m/s Rohr's flat-stow bound at panel height [S].
- **Wind first**: the tracker leaves hail stow when the gust reaches its wind-stow trigger (30 to 37.3 mph in Sandia's modelled sensor strategies [S]) and the hail falls on modules near flat.
- The two shares are not exclusive outcomes of one plant; they are the same events read under two rules.

## 5. J4 check

VDE's Fort Bend example: a tracker in hail stow must hold 67 mph, after a safety factor, to resist 55-65 mm hail [S]. The example's sizes are observed hail; MESH overstates most observed sizes, so MESH 55-65 mm is a stronger storm class than the example's [I].

| Sample | Events, MESH 55-65 mm | Gust ≥ 67 mph | Largest gust (m/s) |
| --- | ---: | ---: | ---: |
| MRMS era | 174 | 7 | 35.0 |
| All eras | 526 | 15 | 37.1 |

## 6. Largest gusts in joint events

The largest peaks come through the wind build's checks (corroboration, review rule); the MYRORSS-era ones are untimed and may come from another storm the same day.

| Station | Day | Era | MESH (mm) | Gust (m/s) | Peak (kt) | Timing |
| --- | --- | --- | ---: | ---: | ---: | --- |
| OKLAHOMA CITY TINKER AFB (USW00013919) | 2004-08-11 | myrorss | 34.8 | 52.4 | 91 | untimed_era |
| AMARILLO (USW00023047) | 2008-07-29 | myrorss | 51.2 | 50.9 | 99 | untimed_era |
| ROBERT GRAY AAF (USW00003902) | 2002-03-20 | myrorss | 41.4 | 50.9 | 89 | untimed_era |
| CHILDRESS MUNI AP (USW00023007) | 2009-07-30 | myrorss | 31.1 | 47.2 | 89 | untimed_era |
| ALTUS AFB (USW00013902) | 2009-07-21 | myrorss | 23.1 | 43.6 | 74 | untimed_era |
| ENID VANCE AFB (USW00013909) | 2023-07-21 | mrms_aws | 26.1 | 41.7 | 73 | gust_outside_daytime |
| DAL-FTW WSCMO AP (USW00003927) | 2025-08-04 | mrms_aws | 37.9 | 40.1 | 78 | gust_outside_daytime |
| ALTUS AFB (USW00013902) | 2023-06-14 | mrms_aws | 47.8 | 40.1 | 68 | coincident |
| ALTUS AFB (USW00013902) | 2021-10-11 | mrms_aws | 80.1 | 40.1 | 68 | coincident |
| FT WORTH MEACHAM FLD (USW00013961) | 2004-06-02 | myrorss | 85.5 | 39.7 | 75 | untimed_era |
| FT SILL POST FLD AF (USW00013945) | 2022-04-24 | mrms_aws | 35.9 | 39.1 | 67 | coincident |
| CORSICANA CAMPBELL FLD (USW00053912) | 2010-04-24 | myrorss | 36.7 | 39.1 | 76 | untimed_era |

## 7. How often at a point

Full AWS years 2021-2025, study-area stations, years with peak-wind remarks only (348 station-years). A station's 20-km disc is about 1,257 km², far larger than a plant, so these are rates of storms near a point, not of hail on an array [I].

| Per station and year | Events |
| --- | ---: |
| Hail-stow weather (MESH ≥ 19 mm within the radius) | 9.12 |
| … with MESH ≥ 45 mm | 1.56 |
| … with a gust ≥ 13.4 m/s (30 mph) | 5.741 |
| … with a gust ≥ 16.7 m/s (37.3 mph) | 4.037 |
| … with a gust ≥ 30 m/s (67 mph) | 0.23 |
| … with a gust ≥ 40 m/s (40 m/s) | 0.011 |

## 8. For V.1: gust given MESH

`conditional_gust_given_mesh_mrms` in the data file gives, per MESH class, the share of events below the reporting floor and quantiles of the peaks: V.1 draws the gust of a transposed swath from it (with the impact angle from the gust and the stow face, V3).

| MESH (mm) | Events | Below floor | q50 | q90 | q99 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 19-29 | 1661 | 36.5% | 18.49 | 25.72 | 32.92 |
| 29-45 | 1464 | 33.7% | 19.03 | 26.75 | 33.44 |
| 45-55 | 322 | 28.3% | 18.99 | 26.75 | 34.41 |
| 55-65 | 174 | 32.8% | 19.08 | 27.37 | 34.89 |
| 65+ | 180 | 40.6% | 20.06 | 27.27 | 37.55 |

## 9. Limits

- Point gusts: a station records the gust where it stands; a downburst a few km away is missed, so the gust a plant under the swath sees can be larger [I]. Shares above thresholds are lower bounds in that sense.
- Day-level matching outside the timed sample: the gust can come from another storm the same day.
- Gust and thresholds are taken as the same quantity (3-s, 10 m) [P]; VDE does not state its reference, Rohr's is at panel height, Sandia's peak is the 5-min maximum of 3-s samples.
- Regional screening: results are pooled over the study area's stations; they are not plant-specific.

## 10. Decisions (Yuri, 2026-12-15)

- J-b, agreed: the MRMS-era conditional gust table (§8) is V.1's input, with all eras as the sensitivity.
- J-c, agreed: hail first and wind first are two cases in V.1 and the measures (M), not a probability, until an operator's rule is sourced for a given plant.

## 11. Rebuild

`just joint` (after `just wind` and `just radar-r-north`); offline, under a minute.
