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

*Since 2026-12-13 the default spreads each path's strength along its length (§11, NIST TN 2242); the
table above is the first model, kept as the sensitivity `whole_length_*`.*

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

## 10. Regional or station curve per plant

Added 2026-12-13 on `hail/wind-next` at Yuri's request; no default is chosen. `python -m crc_lab.wind.compare`
writes `data/wind/plant_gust_compare.parquet`. For each of the 50 plants: (a) the regional pooled curve,
(b) the inverse-distance-squared mean of the 3 nearest qualifying stations (the Stage W plant value), (c) the
single nearest qualifying station. Gusts are 3-s at 10 m, m/s. Damage is the indicative yearly damage
ratio of a 1P tracker plant (v0 curve at defaults, one event a year; for (b) the same weighted mean of the
three stations' damage ratios [P]); it rests on placeholders and only shows how the choice propagates.

**Summary.**

- (a) is the same everywhere: 39.0 / 40.9 m/s (GEV 50 / 100), 42.1 / 45.1 (Gumbel); damage 0.53% (GEV),
  0.80% (Gumbel) a year.
- (b) and (c) are lower than (a) at most plants: GEV 50-year b − a median −2.5 m/s (range −6.5 to +4.5),
  c − a median −1.6 (−7.3 to +4.6); Gumbel 50-year b − a median −4.4 (−9.6 to +10.5), c − a −6.2 (−10.7
  to +10.9). 43 of 50 plants are lower under (b) with GEV, 46 with Gumbel. The pooled sample holds every
  station's worst years, so it sits above most single stations.
- |b − a| exceeds 3 m/s (GEV 50) at 22 plants; |c − a| at 30.
- Damage: median ratio to (a) is 0.83 (b) and 0.68 (c) with GEV, 0.60 and 0.29 with Gumbel; averaged over
  the 50 plants (b) gives 94% (GEV) and 77% (Gumbel) of (a). Because damage depends on the upper tail, a
  few m/s change it by a factor of 2–4 at single plants.
- **Childress-driven plants (7):** Fagus Solar Park, Misae Solar, Roaring Springs, Texas Solar Nova 1, Lone
  Wolfe Phase One, Lumina, Lumina II (Childress among the 3 nearest). The first four reach Gumbel 50-year
  44–53 m/s and damage 1.5–2.9% a year under (b) or (c), against 42.1 and 0.80% regional. Childress's
  Gumbel is pulled up by one 89-kt squall (2009-07-30).
- **Nearest qualifying station over 50 km (18 plants):** Azure Sky (Abilene Rgnl, 65 km), BPL Files
  (Arlington, 52), Coniglio (McKinney, 54), G.S.E. One (McKinney, 53), Lone Wolfe Phase One (Dyess, 82),
  Lumina II (Dyess, 98), Lumina (Dyess, 119), Midpoint (Waco, 56), Millers Branch (Abilene Rgnl, 91),
  North Gainesville (Denton, 50), OCI Alamo 7 (Abilene Rgnl, 67), Roaring Springs (Childress, 83), TPE
  Erath (Mineral Wells, 59), TPE Whitney (Waco, 58), Texas Solar Nova 1 (Childress, 139), Walnut Springs
  (Waco, 72), Whitesboro and Whitesboro II (McKinney, 55, 56). For these, (b) and (c) describe another
  place; the AWOS stations nearer to them do not report peak wind.

| Plant | Nearest station (km) | GEV 50: a / b / c | GEV 100: a / b / c | Gumbel 50: a / b / c | Gumbel 100: a / b / c | b−a, c−a (GEV 50) | b−a, c−a (Gumbel 50) | Damage %/yr GEV a / b / c | Damage %/yr Gumbel a / b / c | Flags |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ANSON Solar Center, LLC | Abilene Dyess Afb (41) | 39.0 / 36.0 / 39.0 | 40.9 / 37.1 / 40.3 | 42.1 / 38.4 / 40.8 | 45.1 / 40.4 / 42.8 | -3.0, -0.0 | -3.6, -1.3 | 0.53 / 0.58 / 0.95 | 0.80 / 0.70 / 1.07 | — |
| Azure Sky Solar | Abilene Rgnl Ap (65) | 39.0 / 35.5 / 31.7 | 40.9 / 36.6 / 32.4 | 42.1 / 38.0 / 35.1 | 45.1 / 40.0 / 37.1 | -3.5, -7.3 | -4.1, -6.9 | 0.53 / 0.50 / 0.08 | 0.80 / 0.61 / 0.20 | >50 km |
| BKV-BPP Ponder Solar | Denton Municpal Ap (8) | 39.0 / 38.1 / 39.0 | 40.9 / 40.0 / 40.9 | 42.1 / 39.7 / 40.7 | 45.1 / 42.3 / 43.4 | -0.9, -0.0 | -2.4, -1.4 | 0.53 / 0.49 / 0.54 | 0.80 / 0.59 / 0.67 | — |
| BPL Files Solar | Arlington Muni Ap (52) | 39.0 / 34.4 / 33.3 | 40.9 / 36.3 / 34.7 | 42.1 / 36.9 / 35.2 | 45.1 / 39.4 / 37.4 | -4.7, -5.7 | -5.2, -6.8 | 0.53 / 0.21 / 0.11 | 0.80 / 0.30 / 0.19 | >50 km |
| BT Cooke Solar, LLC | Denton Municpal Ap (38) | 39.0 / 36.6 / 39.0 | 40.9 / 38.4 / 40.9 | 42.1 / 37.9 / 40.7 | 45.1 / 40.3 / 43.4 | -2.4, -0.0 | -4.1, -1.4 | 0.53 / 0.37 / 0.54 | 0.80 / 0.45 / 0.67 | — |
| BT Signal Ranch | Terrell Muni Ap (35) | 39.0 / 33.9 / 31.7 | 40.9 / 36.3 / 33.3 | 42.1 / 32.7 / 31.4 | 45.1 / 34.4 / 32.8 | -5.1, -7.3 | -9.3, -10.7 | 0.53 / 0.18 / 0.06 | 0.80 / 0.10 / 0.06 | — |
| Briar Creek Solar 1 | Corsicana Campbell Fld (17) | 39.0 / 39.1 / 39.9 | 40.9 / 43.6 / 44.7 | 42.1 / 35.3 / 35.2 | 45.1 / 37.3 / 37.2 | +0.1, +0.9 | -6.8, -6.9 | 0.53 / 0.50 / 0.54 | 0.80 / 0.21 / 0.20 | — |
| CoServ Community Solar Station | Denton Municpal Ap (22) | 39.0 / 38.6 / 39.0 | 40.9 / 40.9 / 40.9 | 42.1 / 39.0 / 40.7 | 45.1 / 41.5 / 43.4 | -0.5, -0.0 | -3.1, -1.4 | 0.53 / 0.51 / 0.54 | 0.80 / 0.55 / 0.67 | — |
| Compadre Solar | Denton Municpal Ap (29) | 39.0 / 37.9 / 39.0 | 40.9 / 39.9 / 40.9 | 42.1 / 39.1 / 40.7 | 45.1 / 41.6 / 43.4 | -1.1, -0.0 | -3.0, -1.4 | 0.53 / 0.48 / 0.54 | 0.80 / 0.55 / 0.67 | — |
| Coniglio Solar | Mckinney Muni Ap (54) | 39.0 / 35.2 / 34.4 | 40.9 / 37.9 / 36.6 | 42.1 / 33.6 / 33.8 | 45.1 / 35.4 / 35.6 | -3.9, -4.6 | -8.4, -8.3 | 0.53 / 0.24 / 0.15 | 0.80 / 0.13 / 0.13 | >50 km |
| Ellis Solar LLC | Arlington Muni Ap (22) | 39.0 / 33.8 / 33.3 | 40.9 / 35.5 / 34.7 | 42.1 / 37.0 / 35.2 | 45.1 / 39.5 / 37.4 | -5.2, -5.7 | -5.1, -6.8 | 0.53 / 0.18 / 0.11 | 0.80 / 0.30 / 0.19 | — |
| Elm Branch Solar 1 | Corsicana Campbell Fld (37) | 39.0 / 36.3 / 39.9 | 40.9 / 39.2 / 44.7 | 42.1 / 36.5 / 35.2 | 45.1 / 38.9 / 37.2 | -2.7, +0.9 | -5.5, -6.9 | 0.53 / 0.33 / 0.54 | 0.80 / 0.28 / 0.20 | — |
| Fagus Solar Park | Childress Muni Ap (23) | 39.0 / 43.5 / 43.6 | 40.9 / 45.1 / 45.1 | 42.1 / 51.7 / 53.0 | 45.1 / 55.9 / 57.6 | +4.4, +4.6 | +9.6, +10.9 | 0.53 / 1.70 / 1.54 | 0.80 / 2.91 / 2.93 | Childress |
| Fence Post Solar Hybrid Project, LLC | Corsicana Campbell Fld (14) | 39.0 / 39.4 / 39.9 | 40.9 / 44.0 / 44.7 | 42.1 / 35.2 / 35.2 | 45.1 / 37.1 / 37.2 | +0.4, +0.9 | -6.9, -6.9 | 0.53 / 0.51 / 0.54 | 0.80 / 0.20 / 0.20 | — |
| G.S.E. One LLC | Mckinney Muni Ap (53) | 39.0 / 35.3 / 34.4 | 40.9 / 38.0 / 36.6 | 42.1 / 33.7 / 33.8 | 45.1 / 35.5 / 35.6 | -3.8, -4.6 | -8.4, -8.3 | 0.53 / 0.24 / 0.15 | 0.80 / 0.13 / 0.13 | >50 km |
| Gaia Hybrid | Corsicana Campbell Fld (24) | 39.0 / 38.3 / 39.9 | 40.9 / 42.5 / 44.7 | 42.1 / 35.0 / 35.2 | 45.1 / 37.0 / 37.2 | -0.7, +0.9 | -7.0, -6.9 | 0.53 / 0.45 / 0.54 | 0.80 / 0.20 / 0.20 | — |
| Hecate Energy Longhorn Solar LLC | Mineral Wells Ap (39) | 39.0 / 38.2 / 37.4 | 40.9 / 40.1 / 39.5 | 42.1 / 39.8 / 38.3 | 45.1 / 42.5 / 40.7 | -0.8, -1.6 | -2.2, -3.7 | 0.53 / 0.49 / 0.36 | 0.80 / 0.63 / 0.42 | — |
| Highway 56 Solar | Mckinney Muni Ap (49) | 39.0 / 37.1 / 34.4 | 40.9 / 39.5 / 36.6 | 42.1 / 36.8 / 33.8 | 45.1 / 38.9 / 35.6 | -1.9, -4.6 | -5.3, -8.3 | 0.53 / 0.39 / 0.15 | 0.80 / 0.37 / 0.13 | — |
| Holstein 1 Solar Farm | Abilene Dyess Afb (49) | 39.0 / 36.1 / 39.0 | 40.9 / 37.1 / 40.3 | 42.1 / 38.5 / 40.8 | 45.1 / 40.4 / 42.8 | -3.0, -0.0 | -3.6, -1.3 | 0.53 / 0.59 / 0.95 | 0.80 / 0.71 / 1.07 | — |
| IKEA Grand Prairie Rooftop PV System | Arlington Muni Ap (8) | 39.0 / 33.6 / 33.3 | 40.9 / 35.0 / 34.7 | 42.1 / 36.6 / 35.2 | 45.1 / 39.0 / 37.4 | -5.4, -5.7 | -5.5, -6.8 | 0.53 / 0.16 / 0.11 | 0.80 / 0.29 / 0.19 | — |
| Kaufman Solar | Terrell Muni Ap (20) | 39.0 / 32.5 / 31.7 | 40.9 / 34.3 / 33.3 | 42.1 / 32.5 / 31.4 | 45.1 / 34.2 / 32.8 | -6.5, -7.3 | -9.6, -10.7 | 0.53 / 0.11 / 0.06 | 0.80 / 0.11 / 0.06 | — |
| Leon Solar | Mckinney Muni Ap (33) | 39.0 / 34.9 / 34.4 | 40.9 / 37.5 / 36.6 | 42.1 / 33.5 / 33.8 | 45.1 / 35.3 / 35.6 | -4.1, -4.6 | -8.5, -8.3 | 0.53 / 0.22 / 0.15 | 0.80 / 0.13 / 0.13 | — |
| Lily Solar Hybrid | Terrell Muni Ap (26) | 39.0 / 33.3 / 31.7 | 40.9 / 35.4 / 33.3 | 42.1 / 34.0 / 31.4 | 45.1 / 36.0 / 32.8 | -5.7, -7.3 | -8.0, -10.7 | 0.53 / 0.17 / 0.06 | 0.80 / 0.18 / 0.06 | — |
| Lone Wolfe Phase One | Abilene Dyess Afb (82) | 39.0 / 36.5 / 39.0 | 40.9 / 37.6 / 40.3 | 42.1 / 39.5 / 40.8 | 45.1 / 41.6 / 42.8 | -2.5, -0.0 | -2.6, -1.3 | 0.53 / 0.66 / 0.95 | 0.80 / 0.87 / 1.07 | Childress, >50 km |
| Lumina II Solar Project | Abilene Dyess Afb (98) | 39.0 / 37.0 / 39.0 | 40.9 / 38.1 / 40.3 | 42.1 / 40.5 / 40.8 | 45.1 / 42.9 / 42.8 | -2.0, -0.0 | -1.5, -1.3 | 0.53 / 0.72 / 0.95 | 0.80 / 1.03 / 1.07 | Childress, >50 km |
| Lumina Solar Project | Abilene Dyess Afb (119) | 39.0 / 37.3 / 39.0 | 40.9 / 38.5 / 40.3 | 42.1 / 41.2 / 40.8 | 45.1 / 43.7 / 42.8 | -1.7, -0.0 | -0.8, -1.3 | 0.53 / 0.76 / 0.95 | 0.80 / 1.13 / 1.07 | Childress, >50 km |
| Malakoff Solar Project | Corsicana Campbell Fld (40) | 39.0 / 36.9 / 39.9 | 40.9 / 40.5 / 44.7 | 42.1 / 34.8 / 35.2 | 45.1 / 36.8 / 37.2 | -2.1, +0.9 | -7.3, -6.9 | 0.53 / 0.37 / 0.54 | 0.80 / 0.20 / 0.20 | — |
| Midpoint Solar, LLC | Waco Rgnl Ap (56) | 39.0 / 35.8 / 34.2 | 40.9 / 36.9 / 35.1 | 42.1 / 39.5 / 38.5 | 45.1 / 42.1 / 41.0 | -3.3, -4.8 | -2.6, -3.6 | 0.53 / 0.41 / 0.19 | 0.80 / 0.67 / 0.42 | >50 km |
| Millers Branch Solar | Abilene Rgnl Ap (91) | 39.0 / 36.7 / 31.7 | 40.9 / 38.1 / 32.4 | 42.1 / 38.5 / 35.1 | 45.1 / 40.6 / 37.1 | -2.3, -7.3 | -3.5, -6.9 | 0.53 / 0.63 / 0.08 | 0.80 / 0.70 / 0.20 | >50 km |
| Misae Solar | Childress Muni Ap (13) | 39.0 / 43.5 / 43.6 | 40.9 / 45.1 / 45.1 | 42.1 / 52.6 / 53.0 | 45.1 / 57.1 / 57.6 | +4.5, +4.6 | +10.5, +10.9 | 0.53 / 1.59 / 1.54 | 0.80 / 2.92 / 2.93 | Childress |
| Noble Solar | Denton Municpal Ap (17) | 39.0 / 38.1 / 39.0 | 40.9 / 40.1 / 40.9 | 42.1 / 39.5 / 40.7 | 45.1 / 42.1 / 43.4 | -0.9, -0.0 | -2.5, -1.4 | 0.53 / 0.49 / 0.54 | 0.80 / 0.58 / 0.67 | — |
| North Gainesville Solar | Denton Municpal Ap (50) | 39.0 / 36.2 / 39.0 | 40.9 / 38.1 / 40.9 | 42.1 / 37.4 / 40.7 | 45.1 / 39.8 / 43.4 | -2.8, -0.0 | -4.6, -1.4 | 0.53 / 0.34 / 0.54 | 0.80 / 0.41 / 0.67 | >50 km |
| OCI Alamo 7 LLC | Abilene Rgnl Ap (67) | 39.0 / 35.5 / 31.7 | 40.9 / 36.6 / 32.4 | 42.1 / 38.0 / 35.1 | 45.1 / 40.0 / 37.1 | -3.5, -7.3 | -4.1, -6.9 | 0.53 / 0.50 / 0.08 | 0.80 / 0.61 / 0.20 | >50 km |
| Porter Solar, LLC (TX) | Denton Municpal Ap (19) | 39.0 / 37.4 / 39.0 | 40.9 / 39.2 / 40.9 | 42.1 / 39.3 / 40.7 | 45.1 / 41.9 / 43.4 | -1.6, -0.0 | -2.8, -1.4 | 0.53 / 0.43 / 0.54 | 0.80 / 0.56 / 0.67 | — |
| Roaring Springs, LLC | Childress Muni Ap (83) | 39.0 / 43.2 / 43.6 | 40.9 / 45.0 / 45.1 | 42.1 / 49.5 / 53.0 | 45.1 / 53.3 / 57.6 | +4.2, +4.6 | +7.5, +10.9 | 0.53 / 1.84 / 1.54 | 0.80 / 2.80 / 2.93 | Childress, >50 km |
| Sequoia 1 | Abilene Rgnl Ap (49) | 39.0 / 34.7 / 31.7 | 40.9 / 35.8 / 32.4 | 42.1 / 37.3 / 35.1 | 45.1 / 39.3 / 37.1 | -4.3, -7.3 | -4.7, -6.9 | 0.53 / 0.39 / 0.08 | 0.80 / 0.51 / 0.20 | — |
| Sterling Solar (TX) | Mckinney Muni Ap (39) | 39.0 / 34.8 / 34.4 | 40.9 / 37.5 / 36.6 | 42.1 / 33.4 / 33.8 | 45.1 / 35.2 / 35.6 | -4.2, -4.6 | -8.6, -8.3 | 0.53 / 0.22 / 0.15 | 0.80 / 0.13 / 0.13 | — |
| TPE Erath Solar, LLC | Mineral Wells Ap (59) | 39.0 / 38.7 / 37.4 | 40.9 / 40.5 / 39.5 | 42.1 / 40.8 / 38.3 | 45.1 / 43.6 / 40.7 | -0.3, -1.6 | -1.2, -3.7 | 0.53 / 0.58 / 0.36 | 0.80 / 0.77 / 0.42 | >50 km |
| TPE Whitney Solar, LLC | Waco Rgnl Ap (58) | 39.0 / 35.9 / 34.2 | 40.9 / 37.0 / 35.1 | 42.1 / 39.7 / 38.5 | 45.1 / 42.4 / 41.0 | -3.2, -4.8 | -2.3, -3.6 | 0.53 / 0.42 / 0.19 | 0.80 / 0.69 / 0.42 | >50 km |
| TX Fort Worth 5200 Gold Spike Drive | Ft Worth Meacham Fld (2) | 39.0 / 38.7 / 38.7 | 40.9 / 40.7 / 40.7 | 42.1 / 41.1 / 41.1 | 45.1 / 44.1 / 44.1 | -0.3, -0.3 | -0.9, -1.0 | 0.53 / 0.49 / 0.48 | 0.80 / 0.68 / 0.66 | — |
| TX Sunnyvale 367 Long Creek Road Solar | Dallas Faa Ap (26) | 39.0 / 35.8 / 42.4 | 40.9 / 38.7 / 48.3 | 42.1 / 35.9 / 36.4 | 45.1 / 38.2 / 38.5 | -3.3, +3.4 | -6.2, -5.7 | 0.53 / 0.33 / 0.75 | 0.80 / 0.27 / 0.27 | — |
| Texas Solar Nova 1 | Childress Muni Ap (139) | 39.0 / 38.6 / 43.6 | 40.9 / 39.8 / 45.1 | 42.1 / 43.7 / 53.0 | 45.1 / 46.6 / 57.6 | -0.4, +4.6 | +1.6, +10.9 | 0.53 / 0.92 / 1.54 | 0.80 / 1.51 / 2.93 | Childress, >50 km |
| Three W Solar | Waco Rgnl Ap (46) | 39.0 / 35.1 / 34.2 | 40.9 / 36.9 / 35.1 | 42.1 / 37.0 / 38.5 | 45.1 / 39.4 / 41.0 | -3.9, -4.8 | -5.0, -3.6 | 0.53 / 0.24 / 0.19 | 0.80 / 0.32 / 0.42 | — |
| Toyota HQ Plan | Mckinney Muni Ap (26) | 39.0 / 39.5 / 34.4 | 40.9 / 43.4 / 36.6 | 42.1 / 36.4 / 33.8 | 45.1 / 38.4 / 35.6 | +0.4, -4.6 | -5.7, -8.3 | 0.53 / 0.57 / 0.15 | 0.80 / 0.32 / 0.13 | — |
| Verizon Hidden Ridge Solar Project | Dal-Ftw Wscmo Ap (7) | 39.0 / 41.5 / 42.1 | 40.9 / 45.7 / 45.9 | 42.1 / 38.5 / 39.2 | 45.1 / 40.8 / 41.4 | +2.5, +3.1 | -3.5, -2.9 | 0.53 / 0.78 / 0.85 | 0.80 / 0.50 / 0.59 | — |
| Walnut Springs Solar | Waco Rgnl Ap (72) | 39.0 / 37.4 / 34.2 | 40.9 / 38.8 / 35.1 | 42.1 / 40.9 / 38.5 | 45.1 / 43.7 / 41.0 | -1.6, -4.8 | -1.1, -3.6 | 0.53 / 0.54 / 0.19 | 0.80 / 0.81 / 0.42 | >50 km |
| West Moore Solar II | Mckinney Muni Ap (49) | 39.0 / 37.0 / 34.4 | 40.9 / 39.4 / 36.6 | 42.1 / 36.6 / 33.8 | 45.1 / 38.7 / 35.6 | -2.1, -4.6 | -5.5, -8.3 | 0.53 / 0.38 / 0.15 | 0.80 / 0.35 / 0.13 | — |
| Whitesboro Solar | Mckinney Muni Ap (55) | 39.0 / 35.8 / 34.4 | 40.9 / 37.7 / 36.6 | 42.1 / 36.6 / 33.8 | 45.1 / 38.8 / 35.6 | -3.2, -4.6 | -5.5, -8.3 | 0.53 / 0.29 / 0.15 | 0.80 / 0.35 / 0.13 | >50 km |
| Whitesboro Solar II | Mckinney Muni Ap (56) | 39.0 / 35.8 / 34.4 | 40.9 / 37.7 / 36.6 | 42.1 / 36.6 / 33.8 | 45.1 / 38.8 / 35.6 | -3.2, -4.6 | -5.5, -8.3 | 0.53 / 0.29 / 0.15 | 0.80 / 0.35 / 0.13 | >50 km |
| Whitewright Solar | Mckinney Muni Ap (41) | 39.0 / 36.4 / 34.4 | 40.9 / 39.1 / 36.6 | 42.1 / 35.3 / 33.8 | 45.1 / 37.4 / 35.6 | -2.6, -4.6 | -6.8, -8.3 | 0.53 / 0.31 / 0.15 | 0.80 / 0.24 / 0.13 | — |

## 11. Tornado strength along the path (NIST TN 2242)

The first model (§5) rated the whole length of a path at its maximum rating. NIST TN 2242 measured how
the rating varies along a path: within an EF-m path, a share p(m, j) of the length is at local rating
j ≤ m ([S] TN 2242 Table 3-19 p.127; means over 181 tornadoes, mostly pre-1981 damage maps, the local
rating being the maximum across the width; the report calls them slightly conservative; not regional,
so applied unchanged). An EF2 path, for example, is EF2 over 49.1% of its length, EF1 over 31.0% and
EF0 over 19.9%; an EF3 path is EF3 over a third of it.

Across the width, in a segment of local rating j the whole width is at least EF0 and the width at j
itself is the mean maximum-damage width fraction of [S] TN 2242 Table 3-22 p.135 (for example 0.322
in an EF2 path's EF2 segments, 0.282 in an EF3 path's EF3 segments); between them the width falls
linearly with k [P] (the table gives no widths for the lower zones). The parts of a path at EF k or
more are treated as one band of the same length and area [P]: TN 2242 gives no order along the path,
and the peak is usually near the middle. Not used: the mean-to-maximum path width ratios of TN 2242
§3.5.3 (0.97 to 0.66 for EF0 to EF5). Rule in `docs/algorithms.md` §40; code `crossing.band`.

**Default and sensitivities, yearly probability that a path crosses the footprint, 50 plants:**

| At least | TN 2242 (default) median | range | Whole length at max rating (first model) | TN 2242 along, equal zones across | Full width and length | Empirical tracks | Box-only EF3+ | 1995–2006 tracks | Default ÷ whole length, median (range) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EF0 | 3.1e-03 | 5.7e-04 – 1.0e-02 | 3.1e-03 | 3.1e-03 | 3.1e-03 | 3.2e-03 | 3.3e-03 | 2.4e-03 | 1.00 (1.00–1.00) |
| EF1 | 1.4e-03 | 2.8e-04 – 4.4e-03 | 1.8e-03 | 1.4e-03 | 2.0e-03 | 1.5e-03 | 1.6e-03 | 1.1e-03 | 0.78 (0.76–0.81) |
| EF2 | 5.4e-04 | 1.1e-04 – 1.6e-03 | 8.9e-04 | 5.4e-04 | 1.0e-03 | 5.8e-04 | 6.5e-04 | 4.1e-04 | 0.61 (0.58–0.66) |
| EF3 | 1.7e-04 | 3.4e-05 – 5.1e-04 | 4.4e-04 | 1.7e-04 | 6.0e-04 | 2.0e-04 | 2.4e-04 | 1.5e-04 | 0.39 (0.38–0.44) |
| EF4 | 2.1e-05 | 3.4e-06 – 6.6e-05 | 7.2e-05 | 2.1e-05 | 1.0e-04 | 3.7e-05 | 3.2e-05 | 1.9e-05 | 0.29 (0.27–0.34) |

What it does:

- P(≥EF0) is unchanged: every path is at least EF0 over its whole length and width.
- P(≥EF k) falls with k: to about 0.78 of the first model at EF1, 0.61 at EF2, 0.39 at EF3 and 0.29
  at EF4. Most of the drop comes from the length: an EF3+ path is at EF3 or more over only 33% (EF3
  paths), 45% (EF4) or 57% (EF5) of its length, and the footprint term 2 r L dominates the hit area for
  plants of a few km².
- The width rule hardly matters here: Table 3-22 and equal zones give the same medians to two digits
  (5.4e-4 at EF2, 1.7e-4 at EF3), because the plants are wider than most rated zones.
- The spread between plants is still footprint size (rate density uniform over the box [P]).
- Indicative tornado damage, upper bound (share of the footprint 1, W.4): median 0.047% a year (range
  0.009–0.14%), down from 0.073% (0.014–0.20%) with the whole length at the maximum rating
  (`data/wind/indicative_loss.json`). §6 quotes the first model.

**Per plant (default), largest P(≥EF3) first:**

| Plant | Footprint km² | P(≥EF1) | P(≥EF2) | P(≥EF3) | P(≥EF4) | P(≥EF3), whole length |
| --- | --- | --- | --- | --- | --- | --- |
| Hecate Energy Longhorn Solar LLC | 14.98 | 4.4e-03 | 1.6e-03 | 5.1e-04 | 6.6e-05 | 1.2e-03 |
| Sequoia 1 | 9.25 | 3.2e-03 | 1.2e-03 | 3.8e-04 | 4.9e-05 | 9.1e-04 |
| Millers Branch Solar | 8.76 | 3.1e-03 | 1.2e-03 | 3.7e-04 | 4.7e-05 | 8.8e-04 |
| Fagus Solar Park | 7.64 | 2.9e-03 | 1.1e-03 | 3.4e-04 | 4.3e-05 | 8.2e-04 |
| Lumina II Solar Project | 7.53 | 2.9e-03 | 1.1e-03 | 3.4e-04 | 4.3e-05 | 8.2e-04 |
| Lumina Solar Project | 7.05 | 2.7e-03 | 1.0e-03 | 3.3e-04 | 4.1e-05 | 7.9e-04 |
| ANSON Solar Center, LLC | 6.35 | 2.6e-03 | 9.6e-04 | 3.1e-04 | 3.9e-05 | 7.5e-04 |
| Texas Solar Nova 1 | 6.13 | 2.5e-03 | 9.5e-04 | 3.0e-04 | 3.8e-05 | 7.4e-04 |
| OCI Alamo 7 LLC | 6.12 | 2.5e-03 | 9.4e-04 | 3.0e-04 | 3.8e-05 | 7.4e-04 |
| Roaring Springs, LLC | 5.76 | 2.4e-03 | 9.1e-04 | 2.9e-04 | 3.7e-05 | 7.1e-04 |
| Noble Solar | 5.63 | 2.4e-03 | 9.0e-04 | 2.9e-04 | 3.6e-05 | 7.1e-04 |
| Holstein 1 Solar Farm | 4.95 | 2.2e-03 | 8.4e-04 | 2.7e-04 | 3.4e-05 | 6.6e-04 |
| Misae Solar | 4.93 | 2.2e-03 | 8.4e-04 | 2.7e-04 | 3.3e-05 | 6.6e-04 |
| Kaufman Solar | 4.61 | 2.2e-03 | 8.1e-04 | 2.6e-04 | 3.2e-05 | 6.4e-04 |
| Fence Post Solar Hybrid Project, LLC | 4.49 | 2.1e-03 | 8.0e-04 | 2.6e-04 | 3.2e-05 | 6.3e-04 |
| Porter Solar, LLC (TX) | 3.96 | 2.0e-03 | 7.5e-04 | 2.4e-04 | 3.0e-05 | 5.9e-04 |
| Gaia Hybrid | 3.52 | 1.9e-03 | 7.0e-04 | 2.3e-04 | 2.8e-05 | 5.6e-04 |
| Compadre Solar | 3.46 | 1.8e-03 | 6.9e-04 | 2.2e-04 | 2.7e-05 | 5.6e-04 |
| Lily Solar Hybrid | 3.15 | 1.7e-03 | 6.6e-04 | 2.1e-04 | 2.6e-05 | 5.3e-04 |
| Briar Creek Solar 1 | 3.12 | 1.7e-03 | 6.6e-04 | 2.1e-04 | 2.6e-05 | 5.3e-04 |
| BPL Files Solar | 2.87 | 1.7e-03 | 6.3e-04 | 2.0e-04 | 2.5e-05 | 5.1e-04 |
| Elm Branch Solar 1 | 2.84 | 1.7e-03 | 6.3e-04 | 2.0e-04 | 2.5e-05 | 5.1e-04 |
| Coniglio Solar | 2.56 | 1.6e-03 | 6.0e-04 | 1.9e-04 | 2.3e-05 | 4.8e-04 |
| Three W Solar | 2.56 | 1.6e-03 | 6.0e-04 | 1.9e-04 | 2.3e-05 | 4.8e-04 |
| Midpoint Solar, LLC | 2.25 | 1.5e-03 | 5.6e-04 | 1.8e-04 | 2.2e-05 | 4.6e-04 |
| Azure Sky Solar | 2.01 | 1.4e-03 | 5.3e-04 | 1.7e-04 | 2.0e-05 | 4.3e-04 |
| G.S.E. One LLC | 1.87 | 1.3e-03 | 5.1e-04 | 1.6e-04 | 2.0e-05 | 4.2e-04 |
| Ellis Solar LLC | 1.59 | 1.2e-03 | 4.7e-04 | 1.5e-04 | 1.8e-05 | 3.9e-04 |
| BT Cooke Solar, LLC | 1.22 | 1.1e-03 | 4.2e-04 | 1.3e-04 | 1.6e-05 | 3.5e-04 |
| BT Signal Ranch | 0.90 | 9.4e-04 | 3.7e-04 | 1.2e-04 | 1.4e-05 | 3.0e-04 |
| Whitewright Solar | 0.30 | 6.0e-04 | 2.4e-04 | 7.5e-05 | 8.4e-06 | 2.0e-04 |
| Leon Solar | 0.30 | 6.0e-04 | 2.4e-04 | 7.5e-05 | 8.4e-06 | 2.0e-04 |
| TPE Erath Solar, LLC | 0.29 | 5.9e-04 | 2.3e-04 | 7.4e-05 | 8.2e-06 | 1.9e-04 |
| Sterling Solar (TX) | 0.28 | 5.9e-04 | 2.3e-04 | 7.3e-05 | 8.2e-06 | 1.9e-04 |
| TPE Whitney Solar, LLC | 0.25 | 5.6e-04 | 2.2e-04 | 7.0e-05 | 7.8e-06 | 1.8e-04 |
| Malakoff Solar Project | 0.23 | 5.5e-04 | 2.1e-04 | 6.8e-05 | 7.5e-06 | 1.8e-04 |
| Highway 56 Solar | 0.16 | 4.8e-04 | 1.9e-04 | 6.0e-05 | 6.5e-06 | 1.6e-04 |
| Whitesboro Solar | 0.15 | 4.8e-04 | 1.9e-04 | 5.9e-05 | 6.4e-06 | 1.6e-04 |
| Whitesboro Solar II | 0.15 | 4.7e-04 | 1.9e-04 | 5.9e-05 | 6.4e-06 | 1.6e-04 |
| West Moore Solar II | 0.14 | 4.7e-04 | 1.8e-04 | 5.8e-05 | 6.3e-06 | 1.5e-04 |
| Walnut Springs Solar | 0.14 | 4.7e-04 | 1.8e-04 | 5.8e-05 | 6.3e-06 | 1.5e-04 |
| North Gainesville Solar | 0.10 | 4.2e-04 | 1.7e-04 | 5.2e-05 | 5.6e-06 | 1.4e-04 |
| Toyota HQ Plan | 0.05 | 3.5e-04 | 1.4e-04 | 4.4e-05 | 4.6e-06 | 1.1e-04 |
| BKV-BPP Ponder Solar | 0.05 | 3.4e-04 | 1.4e-04 | 4.2e-05 | 4.4e-06 | 1.1e-04 |
| TX Sunnyvale 367 Long Creek Road Solar | 0.05 | 3.4e-04 | 1.4e-04 | 4.2e-05 | 4.4e-06 | 1.1e-04 |
| TX Fort Worth 5200 Gold Spike Drive | 0.04 | 3.3e-04 | 1.3e-04 | 4.1e-05 | 4.2e-06 | 1.1e-04 |
| CoServ Community Solar Station | 0.03 | 3.2e-04 | 1.3e-04 | 4.0e-05 | 4.1e-06 | 1.0e-04 |
| Lone Wolfe Phase One | 0.03 | 3.0e-04 | 1.2e-04 | 3.7e-05 | 3.8e-06 | 9.7e-05 |
| Verizon Hidden Ridge Solar Project | 0.02 | 2.9e-04 | 1.2e-04 | 3.6e-05 | 3.6e-06 | 9.4e-05 |
| IKEA Grand Prairie Rooftop PV System | 0.02 | 2.8e-04 | 1.1e-04 | 3.4e-05 | 3.4e-06 | 8.9e-05 |


**Statewide run (tonight, not started).** Both builds take an extent: `python -m crc_lab.tornado.build
--extent texas --centred` gives each plant a focus-sized box centred on it (centre rounded to 0.25°,
EF3+ from that box grown by 2°, as decided); `python -m crc_lab.wind.build --extent texas --fetch`
takes the stations within 50 km of Texas and the reports inside it. For wind the regional curve then
pools every Texas station, which mixes climates (coast, Panhandle, west): a per-region pooling is a
choice for Yuri before the statewide numbers are read. `--extent` also takes `south,north,west,east`.

## 12. Wind on the hail page (Hail evidence)

Two crc-lab sources in `site/layers.json`, built from `data/wind/` by `just wind-site`
(`src/crc_lab/wind/site_layer.py`; files committed under `site/data/wind/`, data card
`site/data/wind/card.json`):

- **Thunderstorm gust reports per cell** (`wind_reports`, kind `h3-compare`): measured (MG) and
  estimated (EG) thunderstorm gust reports per year in each of the 363 H3 r5 cells of the focus box,
  2006–2025, one at a time, swiped or as a ratio; a cell's panel adds the largest measured gust. The
  source, layer caveat and cell panel say: regional screening (a cell is about 253 km²), an empty
  cell may be unobserved, estimated gusts give occurrence only. The comparison view of the hail
  sources was generalised for it (layer-keyed state, optional reporting rate, a named extra value).
- **Thunderstorm gust stations** (`wind_stations`, kind `points`): the 22 qualifying stations, each
  with its GEV thunderstorm curve to 1 in 50 years (the number shown in the list and on hover); the
  panel gives the station's GEV and Gumbel 50- and 100-year gusts beside the regional pooled ones
  (39.0 / 40.9 GEV, 42.1 / 45.1 Gumbel). Two GHCNh ids are named ALTUS AFB (USW00003981, USAF
  723528; USW00013902, USAF 723520; about 40 km apart, different annual maxima): labelled with their
  ids.

Checks: `just site-hail` (8 layers), `node tools/smoke.mjs <dir> <url> 1440 900 --no-demo` with new
checks for both sources.

## 13. Gust regions (climate divisions, Hosking–Wallis check)

Yuri's decision of 2026-12-13: the regional gust curve pools stations by climate region, each plant
takes its own region's curve, and the stations' values are the spread beside it. Rule in
`docs/algorithms.md` §38: NOAA climate divisions [S], merged until each holds 3 or more qualifying
stations and 60 or more station-years [P], the neighbour picked by the lowest Hosking–Wallis H1 of the
union [P]; a region's curve pools the raw annual maxima of its stations [P]; index-flood scaling is
reported as a sensitivity.

**Why divisions, not clusters.** Divisions are published, can be looked up by a client, follow the
climate gradients of Texas and do not move when a station is added. Clusters on the stations'
annual-maximum statistics would follow sampling noise in 20–26-year records. H1 is used to choose a
neighbour and to report homogeneity.

**The 22 focus-box stations.** Together: H1 2.15, "definitely heterogeneous" (no station discordant).
By division: TX-03 North Central 13 stations, H1 1.37; TX-02 Low Rolling Plains 4, H1 1.20; OK-07
Southwest 4, H1 0.21; OK-06 East Central 1 (McAlester, 26 years), too small. McAlester's division
touches no group, so it joins the nearest one, TX-03 (H1 of the union 1.21). One plant stands in TX-04
East Texas, which holds no station; that division joins R1, the nearest region.

| Region | Divisions | Stations | Station-years | H1 (reading) | Pooled GEV 50 / 100 | Pooled Gumbel 50 / 100 | Station GEV 50, min–max (median) | Index flood GEV / Gumbel 50 | Plants |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | TX-03 North Central + OK-06 East Central (+ TX-04 East Texas for one plant) | 14 | 353 | 1.22 (possibly heterogeneous) | 36.5 / 38.1 | 39.4 / 42.2 | 31.4–42.4 (35.9) | 35.4 / 38.5 | 38 |
| R2 | TX-02 Low Rolling Plains | 4 | 96 | 1.34 (possibly heterogeneous) | 40.8 / 42.4 | 46.4 / 49.9 | 31.7–43.6 (40.8) | 39.7 / 46.2 | 12 |
| R3 | OK-07 Southwest | 4 | 82 | 0.20 (acceptably homogeneous) | 43.5 / 46.1 | 44.9 / 48.0 | 31.6–44.5 (39.3) | 38.1 / 40.5 | 0 |

m/s, 3-s gust at 10 m, open terrain, thunderstorm annual maxima. Against the single pool of all 22
(GEV 50-year 39.0), a plant's GEV 50-year changes by −2.5 (R1) or +1.8 (R2) m/s. Against the 3-station
distance-weighted value of §10, region minus IDW is median +0.7 (range −5.0 to +5.3) for GEV and
+2.8 (−6.2 to +8.4) for Gumbel at 50 years.

What to read from it:

- R1, the Dallas–Fort Worth area, has the lower curve; R2, the Rolling Plains (Abilene, Wichita Falls,
  Childress), the higher one. The 12 R2 plants include the 7 Childress-driven plants of §10.
- Pooling raw values mixes the station means (23.6 to 37.5 m/s): it widens the pooled distribution.
  That is why R3's pooled GEV is above every station but one, and why R2's Gumbel 50-year (46.4) is
  well above its stations' Gumbel median (40.9; range 35.1–53.0). The index-flood sensitivity removes that part: R3 drops from 43.5
  to 38.1. Which of the two the statewide run uses is a choice for Yuri; this report does not pick one.
- [L] Altus AFB USW00013902 (USAF 723520) has a mean annual maximum of 37.5 m/s, the highest of the
  22 by 6 m/s: its NIST height gives a factor 1.145 (about 3.8 m) and its raw peaks reach 66–74 kt
  most years. It lies in R3, which holds no plant, so it changes no plant value here. Check its
  anemometer history before the statewide run.
- Discordancy is computed from 7 stations up (with N stations, D cannot pass (N − 1)/3). In R1 none is
  above 3 (largest Corsicana 2.67, Terrell 2.31).

**On the map.** The hail page's Hail evidence tab has a source "Gust regions" with three layers:
region outlines (one colour each, lightly filled), the 22 stations coloured by region, and the 50
plants coloured by region. A region's panel gives its divisions, stations, station-years, H1, the
pooled GEV and Gumbel at 50 and 100 years, the station spread and the index-flood sensitivity. A
station's panel gives its own values beside its region's. A plant's panel says how its value is made:
the region's curve, the station spread beside it and the 3-station value for comparison. Files:
`site/data/wind/gust_regions.geojson`, `gust_region_stations.geojson`, `gust_region_plants.geojson`
(`just wind-site`).

**Statewide run (tonight, not started).** The build uses the regions at every extent:

    cd /Users/yuri/work/crc/wt-wind && caffeinate -i uv run python -m crc_lab.wind.build --extent texas --fetch > /tmp/wind-texas.log 2>&1 && uv run python -m crc_lab.wind.site_layer

- Stations: 459 GHCNh stations within 50 km of the Texas bounding box (391 USW, 40 USI, 22 USA,
  6 USM). 87 are cached; 372 are new.
- Size: the cache holds 4.1 MB per station after compaction (87 stations, 346 MB), so about 1.5 GB
  more, 1.9 GB in all. 6.6 GB were free at 09:30.
- Time: the focus fetch took about 6 minutes for 87 stations with 8 workers; 372 stations would take
  about 25–30 minutes if NOAA answers as fast, and up to an hour or two with retries. Parsing, separation
  and fits: the focus build (87 stations, with regions) took 2 min 15 s on 2026-12-13, so about
  12 minutes for 459. Regions and H1: seconds. The rebuilt focus summary gave the same regions and
  byte-identical site files.
- The tornado build needs no fetch: `uv run python -m crc_lab.tornado.build --extent texas --centred`
  (minutes).

## 14. Altus AFB (USW00013902): checked against NIST and ISD history

**What the records say.**

- ISD history: USAF 723520 / WBAN 13902 is ALTUS AFB AIRPORT (KLTS), 34.650 N, 99.267 W, 1943 to
  2025. The other station GHCNh names "ALTUS AFB", USW00003981, is USAF 723528 / WBAN 03981, FREDERICK
  MUNICIPAL AIRPT (KFDR), 34.353 N, 98.988 W: GHCNh's name for it is wrong, and the map label keeps the
  GHCNh name with its id.
- NIST station matrix 723520 (last modified 2025-09-19): anemometer heights 26, 30, 26, 11, 13, 30 and
  12 ft, the last change 1988-01-15 (Excel serial 32157), so 12 ft (3.66 m) from 1988; no ASOS or sonic
  date. Our height factor is (10/3.66)^(1/9.5) = 1.111, and with Durst ×1.03 the factor is 1.145 in
  every year.
- NIST's own thunderstorm annual maxima for 723520: mean 26.3 m/s over 1973–2006 (34 years, 2001 the
  only year above 37), then 35.9, 35.2, 42.4 and 34.4 m/s for 2007–2010. Ours for 2007–2010 are about
  3% higher (NIST applies no Durst factor where it has no sonic date; we do).
- Our raw peaks (all classes, kt): yearly maximum 42–54 kt in 2000–2006, then 55–74 kt in every year
  2007–2025. The neighbours did not change: Frederick (40 km) 47–74 kt with no step, Lawton and Fort Sill
  likewise. In the same years (2011–2025) Altus's thunderstorm annual maxima are 1.05 to 1.82 times Frederick's,
  median 1.39.

**Reading.** A step up of about 40% in 2007 at one station, not at its neighbours and not in its NIST
metadata, points to a change of sensor, siting or reporting at the base that the metadata do not
record [I] (the base's automated observing system may have been replaced around then; not checked). The
1988 height of 12 ft may also no longer hold; if the sensor now stands at 10 m, the factor 1.111 is too
high by 11%. Either way the 2007–2025 record is not comparable with the region's.

**Recommendation for tonight: exclude USW00013902 from the fits and pools** with the new option
`--exclude USW00013902` (recorded in the summary as `excluded`). This is a data-quality exclusion of one
station, not a change to the pooling rule. It affects only R3 (Southwest Oklahoma), which holds no plant:
R3 keeps 3 stations and 63 station-years, its pooled GEV 50-year falls from 43.5 to 36.4 m/s (Gumbel
44.9 to 38.7), and H1 goes from 0.20 to −1.31. R1, R2 and every plant value are unchanged. The decision
is Yuri's; the committed build does not exclude it by default. (Superseded: excluded by default
since 2026-12-13, §15.)

**A check for the statewide run.** The regions now flag (and do not act on) any station whose mean
annual maximum is 20% or more from its region's record-length-weighted mean [P]. In the focus box only
USW00013902 is flagged (1.26 × R3's). The statewide summary will list every such station under each
region's `flags`; they should be looked at before the statewide numbers are read.


## 15. Index flood as the main curve; Altus AFB left out (decided 2026-12-13)

Yuri's decisions of 2026-12-13:

1. **Index flood is the main pooling within a region [D] 2026-12-13.** A region's curve is GEV and
   Gumbel (crc-framework) fitted to the pooled growth values x / (station mean annual maximum), times
   the region's index. Raw pooling (GEV and Gumbel on the raw values, the main curve of §13) is kept,
   computed beside it, as the sensitivity.
2. **The plant's index [D] 2026-12-13.** A plant has no station of its own. The sensitivity code of §13
   already defined the index as the record-length-weighted mean of the station means, which equals the
   mean of all the region's pooled annual maxima; a plant takes that region index. So every plant in a
   region has the same curve, as before.
3. **Altus AFB USW00013902 is left out by default [D] 2026-12-13** (the step of §14). The default list
   with its reason is `DEFAULT_EXCLUDE` in `src/crc_lab/wind/build.py`; `--exclude <id>` adds to it,
   `--no-default-exclude` empties it. The summary lists it under `excluded`.

Rebuilt the same way as before (focus box, cached files, no fetch):
`uv run python -m crc_lab.wind.build`, then `uv run python -m crc_lab.wind.site_layer`. 21 qualifying
stations, 512 station-years (531 before the exclusion). The regions and their stations are the same as
in §13 except that R3 loses Altus; H1 is unchanged for R1 (1.22) and R2 (1.34), R3 goes from 0.20 to
−1.31; the mean-share flag is now empty everywhere.

| Region | Stations | Station-years | Index (m/s) | Index flood GEV 50 / 100 | Index flood Gumbel 50 / 100 | Raw pool GEV 50 / 100 (sensitivity) | Raw pool Gumbel 50 / 100 (sensitivity) | Plants |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R1 TX-03 North Central + OK-06 East Central | 14 | 353 | 26.0 | **35.4** / 36.8 | **38.5** / 41.1 | 36.5 / 38.1 | 39.4 / 42.2 | 38 |
| R2 TX-02 Low Rolling Plains | 4 | 96 | 29.2 | **39.7** / 41.0 | **46.2** / 49.6 | 40.8 / 42.4 | 46.4 / 49.9 | 12 |
| R3 OK-07 Southwest | 3 | 63 | 27.5 | **35.7** / 37.0 | **37.9** / 40.1 | 36.4 / 37.8 | 38.7 / 41.0 | 0 |

m/s, 3-s gust at 10 m, open terrain, thunderstorm annual maxima. Index = record-length-weighted mean of
the station means. The station spread is as in §13 for R1 and R2; for R3 without Altus it is GEV 50-year
31.6–39.8 (median 38.7), Gumbel 36.5–40.0 (37.0).

**What changed at the 50 plants.** All 50 change, because every plant takes the index-flood curve in
place of the raw pool; no plant changes region.

- GEV 50-year: −1.1 m/s at every plant (R1 −1.10, R2 −1.13); median −1.10, range −1.13 to −1.10.
- GEV 100-year: −1.4 (R1 −1.38, R2 −1.37).
- Gumbel 50-year: R1 −0.88, R2 −0.19; median −0.88, range −0.88 to −0.19.
- Gumbel 100-year: R1 −1.06, R2 −0.27.
- The raw-pool sensitivity at each plant is exactly the old main value (the Altus exclusion touches
  only R3, which holds no plant).
- Against the 3-station distance-weighted value of §10, region minus IDW at 50 years is now median −0.4
  (range −6.1 to +4.2) for GEV and +2.0 (−6.5 to +8.2) for Gumbel.

**Other numbers moved by the exclusion.** The single pool over all stations (§3, §10) is now
37.8 / 39.5 m/s (GEV 50 / 100; 39.0 / 40.9 before) and 41.1 / 44.1 (Gumbel; 42.1 / 45.1 before). Two
R2 plants had Altus among their 3 nearest stations; their distance-weighted values (comparison only)
moved: Fagus Solar Park GEV 50-year 43.5 to 43.4 (Gumbel 51.7 to 51.9), Roaring Springs 43.2 to 42.4
(Gumbel 49.5 to 48.9). The tables of §3 and §10 above keep their numbers of the day and are not
rewritten.

On the map: the region panel shows the index-flood curve with its index and the raw pool as the
sensitivity; the plant panel says how the value is made and gives the raw pool beside it; Altus is no
longer drawn among the gust stations.
