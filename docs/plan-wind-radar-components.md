# Plan for review: radar hail loss, convective wind and tornado, plants as components, measures

Date: 2026-12-12, updated the same evening with an environmental swath filter (R4) · for Yuri's review ·
published as a private page (link in the session) · nothing is built yet beyond
Stage P (the port to crc-sdk 1.2.0, report `docs/reports/u6-hail-explorer-1.2.0.md`).

> 2026-12-13: after the Deep Research review, the stages are restated as requirements
> (`docs/requirements-hail-wind-v2.md`) and an implementation plan (`docs/implementation-plan-hail-wind-v2.md`).
> This page keeps the reasoning; where the two differ, the v2 documents hold.

## Conclusion

After the port, four stages follow. Each runs first in one hail-belt **focus box at 32–34.5°N, 96–101°W**, then
statewide. Hazard curves stay statewide; on crc-sdk 1.2.0 they reproduce the frozen 0.11.2 curves to 5×10⁻⁸
relative across all 5,046 hail and gust cells.

What the box holds:
- 50 plants, 6.4 GW AC, $8.36 B, which is 18% of the portfolio's value;
- $104.2 M of the $321.8 M bias-corrected hail loss a year (32%);
- 26 single-axis and 15 fixed-tilt plants;
- counties include Denton, Grayson, Haskell, Dallas, Cooke, Fannin, Hunt, Navarro, Hill and Childress.

Order: **P → R and W side by side → C → M.** Each stage ends with a report and a stop. Merges into main
happen at Yuri's go, and nothing goes upstream before his review of `local/upstream-review.md`.

| Work | Who | Model |
| --- | --- | --- |
| Tolerances, specs (W4, C1) from research answers, review of every stage | main session | Opus 5.5 |
| Look-ups: MYRORSS file layout, SPC tornado schema | agents | Haiku |
| R and W builds | one agent each, two worktrees | Opus |
| C and M | one agent, after R and W merge | Opus |

## Wind: three mechanisms, and what the "second gust" is

- **Convective gusts (in scope).** Thunderstorm outflow and downbursts: short, local, often with hail.
  Storm Events types Thunderstorm Wind and Tornado. This is the wind that forces the stow conflict.
- **Synoptic wind, the "second gust" (later, as a separate curve).** Fronts, deep lows, and downslope wind
  in the Trans-Pecos and Panhandle; it blows for hours over large areas (High Wind, Strong Wind). Its gusts
  have a different frequency and duration, so fitting one extreme-value curve to both populations mixes
  two distributions and distorts the tail. ASCE 7 and Lombardo et al. treat them separately.
- **Tropical cyclones (not here).** Gulf coast; CRC serves them through IBTrACS. They matter for the Gulf
  plants, which lie outside the box.

## R · Radar: review of the MRMS plan

Reviewed: Track A of `docs/plan-radar-loss-and-buildings.md` and §3 of `docs/plan-hail-exposure.md`. Three
things hold: MESH and observed size are kept apart, swaths are measured over each array rather than assumed
as discs, and the conversion gives a low, middle and high range.

What should change:

1. **Lengthen the record.**
   - The AWS archive now runs to December 2026 (6.2 years).
   - Iowa State adds August 2019 to October 2020.
   - **MYRORSS adds 1998–2011 (14 years).**

   About 21 years makes plant-level radar rates possible; 5 years did not (90 of 250 plants had no radar hail
   day). 2012–2019 stays a gap unless the hourly GridRad MESH of Murillo, Homeyer and Allen (2021),
   1995–2017, can be downloaded, which would cover 2012–2017. The 1995–2025 NEXRAD signatures check whether
   those years were different.
2. Fit the radar-to-observed-size conversion **in populated cells only** (Kopp et al. 2024). Pairing across
   all of Texas mixes reporting bias into the size conversion.
3. **Screen swaths with an environmental filter** before transposition, after Murillo, Homeyer and Allen
   (2021, MWR 149(4)): a linear discriminant on precipitable water and 0–6 km bulk shear (HRRR or RAP for
   MRMS, ERA5 for MYRORSS). Refit it in the box on populated-cell swaths labelled hit or false alarm against
   reports, then apply it to every swath as a weight, not a hard drop. The population mask leaves most
   plants in rural cells, where reports cannot say which swaths were real; the filter needs no reports where
   it is applied. In their 23-year GridRad climatology, false alarms came with higher precipitable water and
   lower shear. Their filter was fitted on hail days at 80 km, so it must be refitted at swath scale.
4. Find out which MESH MRMS publishes: Witt's, or the MESH75/MESH95 of Murillo and Homeyer (2019). The two
   give different conversions.
5. Feed each curve the quantity it was fitted to. The Swiss building and car curves take MESH directly;
   only the solar lab curve takes converted observed size.
6. Replace "pool over 25 km" with **transposed swaths**. Each measured daily swath is an event, moved at
   random within its region (the same idea as RainyDay in the flood lab). This gives an `EventSet` and an
   `EventLossTable` through `crc_event_loss`, and the same events can feed W and C.
7. Bring the swath table into CRC with `Observations.from_table` / `Layer.from_table`, so the radar hazard
   carries CRC provenance. MRMS is not a CRC source; whether to propose it is for the upstream review.
8. Add distance from the radar and beam height as columns, because MESH quality falls with range.

Steps, in the box first:
- **R1.** MYRORSS file layout and a read of the box for 1998–2011, and a check of whether hourly GridRad
  MESH for 2012–2017 can be downloaded.
- **R2.** Conversion table, with counts.
- **R3.** Swath catalogue from MRMS, MYRORSS, and GridRad if available.
- **R4.** Environmental filter: refit in populated cells, test it on held-out years, weight every swath.
- **R5.** Transposed event set from the weighted swaths.
- **R6.** Loss per plant, with its range.
- **R7.** Report 7, comparing reports, corrected reports and radar, with and without the filter.

Code: `src/crc_lab/radar/`, with new `myrorss.py`, `envfilter.py` and `events.py`.

**Decisions for Yuri**
1. Proposed answers to Track A's open questions:
   - A1: where pairs are few, use a published conversion, tagged as taken from the literature;
   - A2: do MYRORSS now, and leave 2012–2019 open;
   - A3: show radar as a fourth basis beside the other three.
2. The MYRORSS download for the box: measure its size first (13 GB free on 12 Dec), then download at his
   go.
3. Transposed swaths in place of 25 km pooling?
4. Put MRMS into `local/upstream-review.md` as a candidate CRC source, or keep it in the lab?
5. Add the environmental filter (R4), applied to swaths as a weight rather than a hard drop?
6. If hourly GridRad MESH can be downloaded, use it for 2012–2017 after quantile-mapping it to MRMS?

## W · Convective wind and tornado

| Step | What | Source |
| --- | --- | --- |
| W1 Gust basis | Separate measured from estimated gusts; convert to a 3-second gust at 10 m. The gust curves in `curves/fit.py` stay | Storm Events (already parsed) |
| W2 Tornado | Paths with EF rating and width onto H3 r8 cells; per plant, the yearly chance a path crosses the array, and EF along the path | SPC tornado tracks 1950–2025 (public domain) |
| W3 Check | Report-based gust curves against station annual maxima at airports in and near the box | GHCNh and ISD peak gusts through crc-sdk; the validation project has already validated these readers |
| W4 PV wind spec | `docs/requirements-wind-impact-v0.md`, in the hail spec's form with sourced, placeholder and inferred tags: trackers (by stow state), fixed racking, modules; tornado damage by EF | Research questions 5–7 |
| W5 Stow conflict | Hail stow tilts steeply; high-wind stow lays modules flat. Joint events come from Storm Events days with both hail and gust; the stow choice becomes a context case in both curves | Research questions 7 and 14 |

Code: `src/crc_lab/curves/` (wind), a new `src/crc_lab/tornado/`, and `impacts/wind_curves.py` with
`wind_v0.json`.

**Decisions for Yuri**
1. Use the 3-second gust at 10 m as the common basis?
2. Tornado record from 1950 (longer, with older EF ratings that are less reliable) or from 1996 (to match
   the hail window)?
3. Build W5 now with placeholder stow logic, or wait for the research answers?

## C · A solar plant as a composite asset

This reuses the flood lab's prototype (`src/flood_lab/risk/components.py`: `Component`, `check_shares`,
`collapsed`) and `crc_event_loss`. The plant becomes the second worked example of
`docs/flood/composite-assets-proposal.md`, and its first with more than one hazard. That tests the
proposal's own recommended change: one (component, hazard) table instead of the flood-only "height".

| Component | Value share | Hazards |
| --- | --- | --- |
| Modules | about 0.40 (today's placeholder) | hail, wind, tornado |
| Trackers or fixed racking | from cost benchmark [P] | wind, tornado |
| Inverters | [P] | wind, tornado, flood later |
| Collection cabling and electrical balance of system | [P] | tornado |
| Substation and transformer | [P] | tornado, flood later |
| O&M building | [P] | tornado, flood later |

- Shares come from the NREL PV cost benchmark and LBNL Utility-Scale Solar. Co-located batteries (EIA-860
  storage) are recorded, not modelled.
- Downtime: MWh lost = capacity × capacity factor × days out, priced at the ERCOT hub average. Days out by
  damage state are [P].
- Nullable function columns (`system`, `k_required`, `restoration_case`) are reserved.
- Tests:
  - component losses sum to the asset loss for every event, to 1e-9;
  - with only modules carrying a curve, the composite equals today's `pv_plant_hail_v0` loss.

Code: `src/crc_lab/assets/components.py`, `src/crc_lab/impacts/composite.py`.

**Decisions for Yuri**
1. Is the component list right?
2. Lost revenue priced at the ERCOT hub average, or left out of the first version?
3. Batteries recorded only?

## M · Simple resilience measures

| Measure | How it is modelled | Hazard |
| --- | --- | --- |
| Steeper hail stow, 60° to 75° | `stow_tilt_deg` | hail |
| More reliable stow (backup power, hail alerts) | `p_stow` 0.8 to 0.95 | hail |
| Thicker or tempered glass at repowering | `glass_class` case | hail |
| Wind stow and dampers | case in the tracker wind curve | wind |
| Joint stow rule: hail first or wind first | case in W5 | hail and wind |
| Spare module stock | days out in C | all |

The method is that of `src/flood_lab/risk/benefit_cost.py`:
- avoided expected annual loss;
- the cost at which the measure breaks even, at 7% over lives of 15 to 30 years.

No measure cost is assumed. The output is a per-plant table, a box summary and a "what moves the answer
most" table. Checks: avoided loss is never negative, and a measure that changes nothing gives exactly zero.

**Decisions for Yuri**
1. Is the measure list right for a first, simple pass?
2. Keep "no cost assumed, break-even only", or add sourced cost ranges once question 17 is answered?

## Research questions for the research model

For each question, give primary sources, numbers with units, and say what was read in the primary text and
what was only found by search.

**Wind hazard**
1. Convective against non-convective gusts in Texas: published separation methods (Lombardo et al. 2009 and
   later) and their effect on 50-year and 100-year gusts in North-Central Texas.
2. Storm Events thunderstorm-wind reports: known biases of estimated against measured gusts (Edwards et al.,
   Miller et al.). Is there a correction factor by period and region?
3. Converting report gusts to a 3-second gust at 10 m (ASCE 7 basis): typical exposure and height
   corrections for ASOS gusts.
4. Tornado path climatology for North-Central Texas: distributions of path width and length, how EF
   intensity varies along and across a path, and the ratio of damage width to recorded width.

**PV damage**

5. Wind fragility of single-axis trackers and fixed racking: field failure data, failure modes (torsional
   galloping, stow failure, clamps), critical gust speeds by stow state, and vendor stow thresholds.
6. Tornado and downburst damage at utility PV plants: documented events with damage ratios by component.
7. Hail on stowed modules in wind: field evidence (Fort Bend, March 2024, and others) on the inelastic
   correction, the angle of impact in wind, and the conflict between hail stow and wind stow in vendor
   control logic.
8. Field breakage rates against lab rates (NREL DuraMAT forensics, insurer loss data): how far above field
   outcomes is the Kiwa PVEL lab curve?
9. Module damage classes (IEC 61215 and IEC TS 63397 hail classes, UL 2218-like ratings): breakage against
   hail size for 3.2 mm and 4 mm glass and for glass-glass modules made after 2022.

**Radar hail**

10. MRMS MESH as published today (Witt against the MESH75/MESH95 of Murillo and Homeyer): which one it is,
    and the published conversion to observed size with its spread.
11. MYRORSS 1998–2011: file layout, MESH variant, known gaps, and whether it can be joined to MRMS from
    2020.
12. Any open gridded MESH for 2012–2019 (access to the SPC archive; where the hourly GridRad MESH of
    Murillo, Homeyer and Allen 2021, 1995–2017, is hosted and in what form; MESH derived from
    GridRad-Severe).
13. Hail-swath transposition or other stochastic hail event sets in the literature: transposition domain,
    keeping orientation, and validation.
14. Stow lead time: how many minutes of warning plants get in practice (hail forecasting services, radar
    nowcasts), and the share of hail events stowed in time, to source `p_stow`.

**Components, downtime and measures**

15. Cost breakdown of a Texas utility PV plant, 2020–2026 (modules, trackers, inverters, electrical balance
    of system, substation, soft costs): NREL PV benchmark, LBNL Utility-Scale Solar, ERCOT filings.
16. Repair and restoration times after hail or wind damage at PV plants (module supply lead time, tracker
    repair), by damage extent.
17. Costs of the measures: retrofitting a steeper stow, backup stow power, hail-alert services, thicker
    glass at repowering, wind dampers. Published or vendor ranges.
18. How insurers price hail for PV in Texas: deductibles, sublimits, rate changes since 2023, and which
    resilience features earn credit.
