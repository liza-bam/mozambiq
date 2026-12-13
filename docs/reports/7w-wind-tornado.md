# Report 7w: convective wind (Stage W) and tornado (Stage T)

Date: 2026-12-13 · branch `hail/stage-wt` (worktree `wt-wind`, from main 0df000d) · plan
`docs/implementation-plan-hail-wind-v2.md` · requirements W1–W5, T1–T3 of `docs/requirements-hail-wind-v2.md`
· awaiting review. Focus box 32–34.5°N, 96–101°W (50 plants). Tags: [S] read at source, [L] lead, [I]
inferred, [P] placeholder, [D] Yuri's decision.

Rebuild: `just wind` (GHCNh download on first run, ~350 MB cache; then ~4 min offline), `just tornado`,
`just wind-indicative`. Outputs under `data/wind/` and `data/tornado/` (git-ignored), each with a data card.
Methods: `docs/algorithms.md` §37–40. Sources: `docs/data-sources.md`.

## 1. What was read, and through what

- **crc-sdk 1.2.0 cannot read gusts.** Its `GHCNh` provider offers two indicators, annual maximum daily
  maximum and annual minimum daily minimum temperature; no wind, gust, present weather or remarks. So
  `src/crc_lab/wind/ghcnh.py` reads NOAA's per-station, per-year Parquet files directly, as the validation
  project's reference reader does. Each file is downloaded, the needed columns kept, the file deleted; URL,
  size, ETag and SHA-256 sit in a per-station manifest. *Candidate upstream finding (listed, not sent):
  a GHCNh indicator for annual maximum gust, ideally split by thunderstorm flag.*
- **The NOAA by-year Parquet files start in 2000** for these stations (1996–1999 answer 404), so the record
  is 2000–2025.
- **The NIST database is larger than report 7a found.** 7a read the older page (three Texas stations). The
  page `final_qc_data.htm` lists about 1,180 station files with standardized peaks, thunderstorm flags,
  annual maxima, ASOS and sonic-anemometer dates and anemometer heights, mostly to 2010. 25 of our
  stations have one, 19 of the 22 that qualify. W5 is therefore a real check, and the files also give the
  sonic dates the standardisation needs.

## 2. W.1 Stations, separation, standardisation

| Step | Count |
| --- | --- |
| Hourly-reporting US stations (USW, USI, USA, USM) within 50 km of the box | 87 |
| with GHCNh files 2000–2025 | 72 |
| with peak-wind remarks (`PK WND`) | 32 (the rest are mostly AWOS, which do not report them) |
| qualifying: 15+ complete years with peak-wind remarks [P] | **22** (17 inside the box), 17–26 years each, **531 station-years** |

Rules (NIST database page [S] unless tagged): peaks are the `PK WND` remarks (5-s peak since the last
routine report, from 25 kt; Lombardo et al. 2009 [S]); a peak is a **thunderstorm** peak when a TS/VCTS
report or a TSB/TSE time lies within **1.5 h**; independent peaks are 0.5 day apart (T) or 4 days (NT);
speeds above 110 kt dropped; above 50 kt kept only when a sustained wind of at least 0.4 of the peak is
reported within 1 h [P] (stands in for NIST's manual check: it removed bogus calm-sky peaks such as
Abilene's 75–78 kt in 2009–2011); a year is complete with ≥90% of days reported, mostly automated, and
at least one peak remark [P]; VCTS counts as thunder [P].

Counts over the 22 qualifying stations: 328,310 peaks (31,886 thunderstorm, 296,424 non-thunderstorm);
**12,269 independent thunderstorm and 14,014 independent non-thunderstorm peaks**; 190 dropped above
110 kt; 314 dropped as uncorroborated (60 of them in thunderstorm reports); 146 kept above 60 kt and listed
with their METAR in `data/wind/summary.json` for checking; 2 station-years without any thunderstorm peak
entered at the 25-kt floor. Every peak is kept with its timestamp, class, independence flag and factor in
`data/wind/peaks.parquet` (for J1).

**Standardisation** to a 3-s gust at 10 m, open terrain [D W-a]: ×1.03 (Durst, open terrain [S]) before the
station's sonic-anemometer date and ×1.0 after, with NIST eq. 1 for anemometer height `(10/h)^(1/9.5)` [S],
where a NIST file gives the dates and heights (19 qualifying stations; 16 of the files state a sonic date,
2006-02-21 to 2009-05-28, and 3 state none, so those take ×1.03 every year). The 3 stations without a
NIST file (Dyess AFB, Fort Worth Meacham, Childress) take ×1.03 every year and 10 m [P]. Exposure is open everywhere [P].

## 3. W.2 Fits (crc-framework 1.2.0, maximum likelihood, both families)

Annual maximum thunderstorm 3-s gust, m/s. `xi` is the climatological GEV shape (crc-framework's `shape`
is scipy's `c`, `xi = -shape`; negative means a bounded tail).

| Station | Name | km to box | Years (AM) | Peaks | T peaks | Indep. T / NT | NIST file | GEV xi | GEV 50 / 100 | Gumbel 50 / 100 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| USW00003927 | Dal-Ftw Wscmo Ap | 0 | 26 (2000–2025) | 18,523 | 1,870 | 700 / 664 | yes | +0.14 | 42.1 / 45.9 | 39.2 / 41.4 |
| USW00003950 | Lawton Muni Ap | 6 | 26 (2000–2025) | 17,672 | 1,671 | 535 / 686 | yes | -0.42 | 31.6 / 32.0 | 37.0 / 39.3 |
| USW00003971 | Dallas Redbird Ap | 0 | 26 (2000–2025) | 12,578 | 1,049 | 452 / 653 | yes | -0.49 | 31.4 / 31.8 | 40.2 / 43.6 |
| USW00003981 | Altus Afb | 0 | 20 (2000–2025) | 20,163 | 2,177 | 665 / 618 | yes | +0.19 | 39.8 / 43.5 | 36.5 / 38.4 |
| USW00003991 | Denton Municpal Ap | 0 | 26 (2000–2025) | 13,893 | 1,424 | 585 / 660 | yes | -0.09 | 39.0 / 40.9 | 40.7 / 43.4 |
| USW00013902 | Altus Afb | 17 | 19 (2007–2025) | 17,947 | 1,622 | 566 / 626 | yes | -0.12 | 44.5 / 45.6 | 46.1 / 47.9 |
| USW00013910 | Abilene Dyess Afb | 0 | 18 (2008–2025) | 17,813 | 1,222 | 513 / 627 | no | -0.12 | 39.0 / 40.3 | 40.8 / 42.8 |
| USW00013911 | Ft Worth Nas | 0 | 19 (2007–2025) | 13,354 | 1,342 | 535 / 616 | yes | -0.22 | 41.5 / 43.0 | 46.6 / 50.0 |
| USW00013945 | Ft Sill Post Fld Af | 17 | 17 (2008–2024) | 11,502 | 912 | 372 / 612 | yes | -0.07 | 38.7 / 40.4 | 40.0 / 42.3 |
| USW00013959 | Waco Rgnl Ap | 42 | 26 (2000–2025) | 11,512 | 1,329 | 542 / 693 | yes | -0.25 | 34.2 / 35.1 | 38.5 / 41.0 |
| USW00013960 | Dallas Faa Ap | 0 | 26 (2000–2025) | 13,078 | 1,362 | 588 / 646 | yes | +0.27 | 42.4 / 48.3 | 36.4 / 38.5 |
| USW00013961 | Ft Worth Meacham Fld | 0 | 26 (2000–2025) | 16,373 | 1,291 | 475 / 654 | no | -0.11 | 38.7 / 40.7 | 41.1 / 44.1 |
| USW00013962 | Abilene Rgnl Ap | 0 | 26 (2000–2025) | 22,869 | 1,427 | 477 / 601 | yes | -0.23 | 31.7 / 32.4 | 35.1 / 37.1 |
| USW00013966 | Wichita Falls Muni Ap | 0 | 26 (2000–2025) | 20,152 | 2,338 | 756 / 643 | yes | +0.07 | 42.5 / 45.5 | 41.0 / 43.2 |
| USW00023007 | Childress Muni Ap | 0 | 26 (2000–2025) | 20,879 | 1,997 | 671 / 606 | no | -0.24 | 43.6 / 45.1 | 53.0 / 57.6 |
| USW00053907 | Arlington Muni Ap | 0 | 25 (2000–2025) | 14,280 | 1,340 | 568 / 644 | yes | -0.11 | 33.3 / 34.7 | 35.2 / 37.4 |
| USW00053909 | Ft Worth Alliance Ap | 0 | 26 (2000–2025) | 14,045 | 1,370 | 563 / 652 | yes | -0.12 | 31.8 / 33.0 | 33.8 / 35.8 |
| USW00053911 | Terrell Muni Ap | 0 | 25 (2000–2025) | 8,759 | 1,257 | 547 / 598 | yes | +0.03 | 31.7 / 33.3 | 31.4 / 32.8 |
| USW00053912 | Corsicana Campbell Fld | 0 | 25 (2000–2025) | 10,110 | 1,338 | 578 / 635 | yes | +0.24 | 39.9 / 44.7 | 35.2 / 37.2 |
| USW00053914 | Mckinney Muni Ap | 0 | 26 (2000–2025) | 12,001 | 1,214 | 526 / 649 | yes | +0.04 | 34.4 / 36.6 | 33.8 / 35.6 |
| USW00093950 | Mcalester Rgnl Ap | 47 | 26 (2000–2025) | 10,465 | 1,119 | 525 / 602 | yes | -0.31 | 32.5 / 33.3 | 37.4 / 40.0 |
| USW00093985 | Mineral Wells Ap | 0 | 25 (2001–2025) | 10,342 | 1,215 | 530 / 629 | yes | -0.05 | 37.4 / 39.5 | 38.3 / 40.7 |

**Regional pooled curve** (531 station-years): GEV xi **−0.117** (15 of 22 stations negative, median
−0.11, agreeing with the review's "about −0.1" [L]); 50 / 100-year **39.0 / 40.9 m/s** (GEV) and
**42.1 / 45.1 m/s** (Gumbel); KS p-values 0.36 and 0.30. So Gumbel is the conservative family, by about
3 m/s at 50 years and 4 m/s at 100.

**At the 50 plants** (inverse-distance-squared mean of the 3 nearest qualifying stations [P]):

| Return level | GEV median (range) | Gumbel median (range) |
| --- | --- | --- |
| 50-year | 36.5 (32.5–43.5) m/s | 37.7 (32.5–52.6) m/s |
| 100-year | 38.4 (34.3–45.7) m/s | 39.9 (34.2–57.1) m/s |

Single stations are noisy: with 17–26 years the GEV shape swings from −0.49 to +0.27 and the 50-year level
from 31 to 46 m/s between airports 30 km apart. The high plant values (Misae, Fagus, Roaring Springs: Gumbel 50-year 50–53 m/s) come from
Childress, whose Gumbel is pulled up by one 89-kt squall peak (2009-07-30, `SQ`, `+RA`, sustained 46 kt;
kept as real). For loss work the **regional pooled curve is the better default** and the station values a
spread around it; Yuri to choose (open question 1).

**NIST check (W5).** For the same station and year (2000–2010, 19 stations), our annual maxima against
NIST's: thunderstorm 165 station-years, median ratio **1.0015**, 61% within 2%, correlation 0.84;
non-thunderstorm 167, median ratio 1.0009, correlation 0.55; all 167, median 0.9997. The pipeline reproduces
NIST's separation and standardisation; the differences are single storms classed differently. Fitting NIST's
own post-ASOS thunderstorm maxima (10–17 years to 2010) gives Gumbel 50-year values of 32.8–41.2 m/s, within
a few m/s of ours at the same stations (table in `data/wind/summary.json`, `stations[].nist`).

## 4. W.3 Storm Events: measured against estimated

Thunderstorm wind reports with a point in the box, 2006–2025: **MG 1,416, EG 3,084, MS 19, ES 47** (EG
67.6% of the four, below the national 89.9% of Edwards et al. [S]).

| Kind | n | median | p90 | p99 | max (m/s) | share ≥ 50 kt |
| --- | --- | --- | --- | --- | --- | --- |
| MG | 1,416 | 28.3 | 33.4 | 41.2 | 48.9 | 0.88 |
| EG | 3,084 | 28.3 | 33.4 | 42.7 | 53.5 | 0.80 |
| EG ÷ 1.25 | 3,084 | 22.6 | 26.8 | 34.2 | 42.8 | 0.17 |

Station thunderstorm peaks of 50 kt or more (independent, 22 stations, 2006 on): **470**. Within 25 km and
1 h: any report 287 (61%), an MG 276 (59%), an MG within 5 kt 268 (57%), an EG 150 (32%). **Most MG reports
in the box are the same airport anemometers**, so MG is not an independent check of the station curves;
its spatial value is the part away from the airports. 39% of station severe peaks have no report at all.
Cell layer (363 H3 r5 cells, MG and EG per year, largest MG): `data/wind/storm_events_gusts_layer.json`,
with its card. It is not yet on the site (open item).

## 5. T.1 Tornadoes

SPC 1950–2025 file (every row a whole track). Start point in the box: **2007–2025: 719** (EF0 371, EF1 164,
EF2 49, EF3 24, EF4 6, EFU 105), **1995–2006: 518** (F0 390, F1 97, F2 23, F3 8), as in report 7a. EFU counted
as EF0 [P]. EF3+ pooled over the box grown by 2° (30–36.5°N, 94–103°W, 604,573 km²) [P]: 102 tracks.

| Class | Region | Tracks | Rate per 10⁴ km² per year | Width Weibull scale / shape, mean (m) | Length Weibull scale / shape, mean (km) |
| --- | --- | --- | --- | --- | --- |
| EF0 (+EFU) | box | 476 | 1.947 | 74.7 / 1.08, 73 | 1.79 / 0.78, 2.07 |
| EF1 | box | 164 | 0.671 | 202 / 1.14, 193 | 6.34 / 1.09, 6.15 |
| EF2 | box | 49 | 0.200 | 378 / 1.37, 345 | 10.8 / 1.44, 9.79 |
| EF3+ | box +2° | 102 (EF3 83%, EF4 15%, EF5 2%) | 0.089 | 999 / 1.39, 912 | 26.1 / 1.14, 24.9 |
| EF3+ (box only, sensitivity) | box | 30 | 0.123 | 817 / 1.73, 729 | 27.2 / 1.31, 25.1 |

KS p-values are 0.6–0.96 except EF0 and EF1 widths (≤0.013): widths are rounded to SPC's favourite values
(25, 50, 100 yd), which a continuous law cannot match. EF sub-swaths across the width: equal zones, the
central (m − k + 1)/(m + 1) of an EF-m path at EF k or more [P]. Footprint: a disc of the plant's area [P]
(36 USPVDB polygons, 14 estimated from capacity).

**Yearly probability that a path crosses a plant's footprint (50 plants):**

| At least | Median | Range | Box-only EF3+ (median) | 1995–2006 tracks | Empirical tracks | Full width at max rating |
| --- | --- | --- | --- | --- | --- | --- |
| EF0 | 3.1e-3 (1 in 323 yr) | 5.7e-4 – 1.03e-2 | 3.3e-3 | 2.4e-3 | 3.2e-3 | 3.1e-3 |
| EF1 | 1.8e-3 | 3.7e-4 – 5.4e-3 | 2.0e-3 | 1.4e-3 | 1.9e-3 | 2.0e-3 |
| EF2 | 8.9e-4 | 1.9e-4 – 2.4e-3 | 1.0e-3 | 6.6e-4 | 9.3e-4 | 1.0e-3 |
| EF3 | 4.4e-4 | 8.9e-5 – 1.2e-3 | 6.0e-4 | 3.7e-4 | 4.8e-4 | 6.0e-4 |
| EF4 | 7.2e-5 | 1.3e-5 – 1.9e-4 | 1.2e-4 | 6.3e-5 | 1.3e-4 | 1.0e-4 |

The largest plant (Hecate Longhorn, 15.0 km²) has P(≥EF0) 1.0e-2 and P(≥EF3) 1.2e-3. Probability scales
with footprint size and is uniform in position (rate density over the box [P]). The F era gives lower
values because its EF0 tracks are shorter and narrower (widths rose at the F→EF switch [S]); the
sub-swath rule matters most at EF3 (+35% if the full width carried the maximum rating). Per plant:
`data/tornado/plant_crossing.parquet`.

## 6. W.4 Wind damage spec v0

`docs/requirements-wind-impact-v0.md`, `impacts/wind_curves.py`, `wind_v0.json`, 16 tests on the vectors.

- `pv_tracker_wind_v0`: lognormal fragility by stow state and tracker type, mixed by `p_stow` 0.8 [P]: 1P
  `theta` stowed 55 m/s (45–70), unstowed/flat 40 (30–50); 2P 50 (40–65) and 36 (28–45); `beta` 0.15;
  consequence share 0.55 (modules 0.40 + structure 0.15). All [P], leads [L] from review §A6.
- `pv_fixed_wind_v0`: `theta` 60 m/s (50–70), same `beta` and share [P].
- `pv_plant_tornado_v0`: 0.02, 0.15, 0.40, 0.80, 1.0, 1.0 for EF0–EF5 × footprint share [P]; EF gust ranges
  from SPC [S]; the wind curves averaged over each EF band are given beside them [I] as a cross-check.

Indicative only (`just wind-indicative`, regional curve, one event a year): yearly damage ratio from
thunderstorm gusts **0.53% (GEV) / 0.80% (Gumbel)** of value for a 1P tracker plant, 1.3% / 1.7% for 2P,
**0.05% / 0.20% if every tracker stows**, 0.01% / 0.08% fixed tilt. The unstowed share (`p_stow`) and the
flat-stow critical speed drive it. Tornado upper bound (share 1): median 0.07%, range 0.01–0.20%.
These rest on placeholders and are not results; they show where the evidence is needed first.

## 7. What is [P]

Station side: VCTS as thunder; the 50-kt corroboration rule (0.4 × peak within 1 h); complete-year rule;
×1.03 and 10 m at the 3 stations without a NIST file; open exposure; 15-year minimum; 3-nearest IDW at
plants; censored years at the 25-kt floor. Tornado side: EFU as EF0; EF3+ region (box + 2°, which reaches
into central Oklahoma); equal-width sub-swaths; rating constant along the path; disc footprint; uniform rate
over the box; length and width independent. Damage side: every fragility and ratio in the spec.

## 8. Open items

1. Plant gust: regional pooled curve or station IDW as the default? (proposed: regional, IDW as spread)
2. EF3+ pooling region: box + 2° includes central Oklahoma (two EF5s). A Texas-only "North Texas" polygon is
   the alternative; the box-only variant raises P(≥EF3) by about a third.
3. **ASOS gust definition** [S, TIN 02-30A, 10 Mar 2003, checked by the coordinator's reader]: 5-s
   average before the sonic anemometer, 3-s running average after. The notice gives no install dates, so
   each station's break is taken from station metadata: NIST's sonic date for 16 stations (×1.03 before,
   ×1.0 after); the other 6 have no stated date and take ×1.03 throughout (at most 3% high after their
   install) — their break dates are open. Durst ×1.03 [S] is the factor used; NIST's 1.065 comes from a
   theoretical formulation, not the Durst curve, and is not used.
4. **ASOS QC culling** [S, Cook 2023]: about 10% of the false-positive culls remove the peak, and the events
   affected are about 0.23–0.76%. The NWS IFWS QC primer says 0.33% of good data is lost, Cook says 0.033%:
   unresolved. Small effect; Cook's neighbour floor (a station's 50-year value no lower than its neighbours'
   mean) is a candidate sensitivity, not applied.
5. **EG treatment** [S, Edwards et al. 2018]: for bulk research, drop in-situ EGs below 73 mph or multiply all
   estimates by 0.8; no regional factor is published. Consistent with W3 here (EG for occurrence, ÷1.25 =
   ×0.8 where a magnitude is used).
6. Tornado widths: SPC recorded mean width before 1995 and maximum width from 1995 [L]; the EF-era fit
   (2007 on) avoids that break, and the 1995–2006 sensitivity is on maximum widths too.
7. Along-path rating variation is not modelled (conservative). NUREG/CR-4461 gives intensity-by-area
   fractions [L, not read]; a candidate for the sub-swath rule.
8. The 146 peaks above 60 kt and the 314 dropped as uncorroborated are listed for a manual look.
9. Map layer of MG/EG cells and station curves onto the hail page: not done (site work, design guide).
10. Upstream candidate (listed, not sent): crc-sdk GHCNh annual maximum gust indicator.
11. Statewide run: the code takes the box as a parameter; the station fetch would grow to about 150
    stations.

## 9. Commits and checks

Commits on `hail/stage-wt`: Stage T (tracks, Weibulls, crossing), W.4 (spec, curves, vectors), Stage W
(stations, separation, NIST, fits, Storm Events), report and docs. `just regen` changed only the
inventory date stamp (put back); `set -o pipefail && bash tools/ci.sh` passed on 2026-12-13.

Model: all work in this stage by Opus 5.5 (one agent; token count not reported by the tool).
