# Requirements: wind impact functions v0 — solar trackers, fixed racking, tornado

Draft, 2026-12-13 (Stage W.4 of `docs/implementation-plan-hail-wind-v2.md`). Built in
`src/crc_lab/impacts/wind_curves.py` with parameters in `src/crc_lab/impacts/wind_v0.json` (the block
below, unchanged). Form copied from `docs/requirements-hail-impact-v0.md`.

## Purpose and status

Three first-approximation curves that turn a wind hazard into a damage ratio of plant value. They wire the
pipeline end to end (gust curves of Stage W and crossing probabilities of Stage T to a loss) and expose
which numbers matter. **Every critical wind speed and every damage ratio is a placeholder.** No open
fragility data for utility-scale PV under convective wind or tornado was found (review §A6; research
question 6 unanswered), and tracker critical wind speeds are design-specific.

| Curve id | Asset | Input | Basis | Role |
| --- | --- | --- | --- | --- |
| `pv_tracker_wind_v0` | Single-axis tracker plant | 3-s gust at 10 m, open terrain (m/s) | Lognormal fragility by stow state and tracker type, mixed by `p_stow` | Baseline; placeholder |
| `pv_fixed_wind_v0` | Fixed-tilt plant | Same | Lognormal fragility | Baseline; placeholder |
| `pv_plant_tornado_v0` | Any plant | EF rating of the sub-swath over the footprint, share of the footprint | Step function by EF | Baseline; placeholder |

Tags, as in the hail spec and requirements v2:

- **[S]** stated in the source, read at source.
- **[L]** lead from the methods review, not read at source.
- **[I]** inferred or calculated by us from other values.
- **[P]** placeholder with no source; to be replaced or supplied by Yuri.

## Inputs and conventions

- Gust input `v`: the peak 3-second gust at 10 m over open terrain, m/s (decision W-a, ASCE 7 basis) [D
  2026-12-13]. Stage W gives it per station and per plant as GEV and Gumbel curves of the annual maximum
  thunderstorm gust (`docs/reports/7w-wind-tornado.md`).
- Tornado input: the EF rating of the sub-swath that covers the footprint (Stage T: equal-width zones
  across the path, the core at the maximum rating [P]) and the share of the footprint inside it.
- Output: damage ratio in [0, 1], repair or replacement cost over the plant's replacement value.
- Curves are monotone non-decreasing; `v` must be finite and non-negative; missing values are rejected,
  never read as zero. EF must be an integer 0 to 5; the share must lie in [0, 1].
- Each curve carries `native_metric`, `calibration_region`, `confidence`, `source` and `placeholders`.

**Lognormal fragility** with median critical gust `theta` and log spread `beta`:

```latex
F(v) = \Phi\!\left(\frac{\ln(v/\theta)}{\beta}\right), \qquad F(0) = 0
```

`F(v)` is read as the share of rows (tables) whose structure fails at gust `v`: the spread stands for the
variation of critical speed across rows (position in the array, sheltering, damping, wear) [P].

## Tracker plant: `pv_tracker_wind_v0`

```latex
D(v) = c \,\big[\, p_{stow}\, F(v;\theta_{stowed}) + (1 - p_{stow})\, F(v;\theta_{unstowed}) \,\big]
```

| Parameter | 1P (one module in portrait) | 2P (two in portrait) | Tag | Why |
| --- | --- | --- | --- | --- |
| `theta` stowed (m/s) | 55, range 45–70 | 50, range 40–65 | [P] | Above an assumed design gust; ISES SWC 2025 reports critical speeds above 70 m/s at high tilts for one 1P design [L] |
| `theta` unstowed / flat (m/s) | 40, range 30–50 | 36, range 28–45 | [P] | "Most unsheltered trackers can gallop below 40 m/s if stowed flat" (CPP Wind, Rohr et al. 2015) [L]; 2P has a larger chord and lower torsional frequency [P] |
| `beta` | 0.15 | 0.15 | [P] | Spread across rows |
| `p_stow` | 0.8 | 0.8 | [P] | Same default as hail v0; the gust front can arrive before stow completes |
| `c` consequence share | 0.55 | 0.55 | [P] | Modules 0.40 (hail v0 `module_cost_share`, itself [P]) plus structure and drives 0.15 [P] |

What the review adds and v0 leaves out [L]: critical speed varies with tilt in a W-shape at low damping
(Enshaei et al. 2023); the studies disagree on whether 0° is the weakest (ISES SWC 2025) or the strongest
(SJTU 2024) stow; wind losses at PV plants come from torsional galloping or liberated modules (kWh 2025).
The range columns are the sensitivity Stage J and V should run; the stow angle and wind direction enter
in Stage J (requirement J3).

## Fixed-tilt plant: `pv_fixed_wind_v0`

`D(v) = c F(v; theta)` with `theta` 60 m/s (range 50–70) [P], `beta` 0.15 [P], `c` 0.55 [P]. Fixed racking
does not gallop; its median is set above the trackers' stowed median [P].

## Tornado: `pv_plant_tornado_v0`

`D = r(EF) × share`, with `share` the part of the footprint inside the sub-swath of that rating.

| EF | 3-s gust (mph) [S] | 3-s gust (m/s) [I] | `r(EF)` [P] | Tracker curve averaged over the band [I] | Fixed curve averaged over the band [I] |
| --- | --- | --- | --- | --- | --- |
| 0 | 65–85 | 29.1–38.0 | 0.02 | 0.0165 | 0.0001 |
| 1 | 86–110 | 38.4–49.2 | 0.15 | 0.1138 | 0.0153 |
| 2 | 111–135 | 49.6–60.4 | 0.40 | 0.3254 | 0.1597 |
| 3 | 136–165 | 60.8–73.8 | 0.80 | 0.5032 | 0.4176 |
| 4 | 166–200 | 74.2–89.4 | 1.00 | 0.5471 | 0.5354 |
| 5 | over 200 | over 89.4 | 1.00 | 0.5500 | 0.5495 |

Gust ranges: SPC, "Enhanced F Scale for Tornado Damage", https://www.spc.noaa.gov/faq/tornado/ef-scale.html
(read 2026-12-13). The last two columns are `band_mean` of the wind curves at defaults (EF5 to 1.2 times its
floor). `r(EF)` sits above them from EF1 on because a tornado also destroys what the wind curves leave out:
inverters, collection system, substation, fences, and debris impact on modules [P]. The two sets of
numbers bracket a sensible range until research question 6 is answered.

## Machine-readable parameters

```json
{
  "schema": "wind-impact-curves/v0",
  "as_of": "2026-12-13",
  "hazard_input": {
    "name": "gust_3s_10m_open_ms",
    "unit": "m/s",
    "definition": "peak 3-second gust at 10 m over open terrain (ASCE 7 basis, decision W-a)",
    "source_v0": "station thunderstorm gust curves of Stage W (docs/reports/7w-wind-tornado.md)"
  },
  "tornado_input": {
    "name": "ef_rating_at_footprint",
    "unit": "EF scale step 0 to 5",
    "definition": "the highest EF sub-swath rating that covers the share of the footprint considered"
  },
  "curves": {
    "pv_tracker_wind_v0": {
      "asset": "solar_plant_single_axis_tracker",
      "output": "damage_ratio",
      "form": "stow_mixture_of_lognormal_cdf",
      "native_metric": "3-second gust at 10 m, open terrain",
      "calibration_region": "none (engineering placeholder)",
      "confidence": "placeholder: critical wind speeds are design-specific and the studies conflict on flat stow",
      "source": "placeholders, with leads from the methods review section A6 (CPP Wind 2015; Enshaei et al. 2023; ISES SWC 2025; SJTU 2024)",
      "tracker_types": {
        "1P": {
          "stowed": {"theta_ms": 55.0, "range_ms": [45.0, 70.0]},
          "unstowed": {"theta_ms": 40.0, "range_ms": [30.0, 50.0]}
        },
        "2P": {
          "stowed": {"theta_ms": 50.0, "range_ms": [40.0, 65.0]},
          "unstowed": {"theta_ms": 36.0, "range_ms": [28.0, 45.0]}
        }
      },
      "defaults": {
        "tracker_type": "1P",
        "beta": 0.15,
        "p_stow": 0.8,
        "consequence_share": 0.55
      },
      "placeholders": [
        "theta_ms and range_ms for every tracker type and stow state",
        "beta (spread of critical wind speed across rows)",
        "p_stow (tracker reaches wind stow before the peak gust)",
        "consequence_share (modules 0.40 as in hail v0, plus structure and drives 0.15)"
      ]
    },
    "pv_fixed_wind_v0": {
      "asset": "solar_plant_fixed_tilt",
      "output": "damage_ratio",
      "form": "lognormal_cdf",
      "native_metric": "3-second gust at 10 m, open terrain",
      "calibration_region": "none (engineering placeholder)",
      "confidence": "placeholder: median capacity set above an assumed design wind speed",
      "source": "placeholder",
      "theta_ms": 60.0,
      "range_ms": [50.0, 70.0],
      "beta": 0.15,
      "consequence_share": 0.55,
      "placeholders": ["theta_ms", "range_ms", "beta", "consequence_share"]
    },
    "pv_plant_tornado_v0": {
      "asset": "solar_plant",
      "output": "damage_ratio",
      "form": "step_by_ef_times_footprint_share",
      "native_metric": "EF rating of the sub-swath over the footprint",
      "calibration_region": "none (no PV tornado damage data found, research question 6)",
      "confidence": "placeholder",
      "source": "EF gust ranges: SPC, https://www.spc.noaa.gov/faq/tornado/ef-scale.html; damage ratios: placeholders",
      "ef_gust_3s_mph": {
        "0": [65, 85],
        "1": [86, 110],
        "2": [111, 135],
        "3": [136, 165],
        "4": [166, 200],
        "5": [201, null]
      },
      "ef_damage_ratio": {
        "0": 0.02,
        "1": 0.15,
        "2": 0.4,
        "3": 0.8,
        "4": 1.0,
        "5": 1.0
      },
      "placeholders": ["ef_damage_ratio for every rating"]
    }
  }
}
```

## Test vectors

The implementation is correct when it reproduces these values to 1% relative (absolute 6e-5 near zero,
the rounding to four decimals). Computed from the formulas and parameters above at defaults (`beta` 0.15,
`p_stow` 0.8, `c` 0.55).

| Gust (m/s) | 1P stowed `F` | 1P unstowed `F` | 1P plant `D` | 2P plant `D` | Fixed plant `D` |
| --- | --- | --- | --- | --- | --- |
| 25 | 0.0000 | 0.0009 | 0.0001 | 0.0008 | 0.0000 |
| 30 | 0.0000 | 0.0276 | 0.0030 | 0.0125 | 0.0000 |
| 35 | 0.0013 | 0.1867 | 0.0211 | 0.0506 | 0.0001 |
| 40 | 0.0169 | 0.5000 | 0.0624 | 0.1136 | 0.0019 |
| 45 | 0.0905 | 0.7838 | 0.1260 | 0.2086 | 0.0152 |
| 50 | 0.2626 | 0.9316 | 0.2180 | 0.3284 | 0.0617 |
| 55 | 0.5000 | 0.9831 | 0.3281 | 0.4342 | 0.1545 |
| 60 | 0.7191 | 0.9966 | 0.4260 | 0.5006 | 0.2750 |
| 70 | 0.9461 | 0.9999 | 0.5263 | 0.5445 | 0.4664 |

Extra checks: each `F` is exactly 0.5 at its `theta`; `D(0)` = 0; `D` tends to `c` = 0.55; at 40 m/s with
`p_stow` = 1 the 1P plant ratio is 0.55 × 0.0169; tornado ratios at share 1 are 0.02, 0.15, 0.40, 0.80,
1.00, 1.00, and EF3 at share 0.25 gives 0.20.

## Wiring into CRC

Not done in v0. The gust curves are tabulated like the hail curves (`impacts/crc_adapter.py`) once Stage J
fixes how stow state and wind direction enter; the tornado curve needs an event set of swaths (EF zones
over footprints), which Stage T's crossing model can generate.

## Proposed changes from research run 2 (2026-12-13, not yet applied to the parameters)

Checked in `docs/research/pv-fragility-run2-checked.md`. The machine-readable parameters below are unchanged
until v0.1; these proposals change ranges and tags, not the code's defaults.

| Parameter | Proposal | Evidence |
| --- | --- | --- |
| `theta` stowed 1P 55 / 2P 50 | No published value; keep [P]. The VDE 67 mph (30 m/s) check is a design minimum for hail stow, not a median | none exists; VDE [S] |
| `theta` flat 1P 40 (30–50) | Read 40 as an upper bound ("below 40 m/s at panel height, 3-s gust"), not a median | Rohr et al. 2015 [S] (was [L]) |
| `theta` flat 2P 36 (28–45) | Extend the low end to about 21 m/s: two field failures of two-in-portrait trackers at 21 m/s (Oakey 2, Australia) and 22 m/s (Lamar County, Texas); v0 gives about zero damage there | IEA PVPS T13-33 [S]; single events, no denominators |
| `beta` 0.15 | Keep the value, change the reason: onset happens on all rows at once (Zaracho), so the spread is not a row-position spread | Zaracho [S] |
| `p_stow` 0.8 | No published fleet rate; keep [P]. Only cases: Sandia passive design stowed only the exterior row at 58 mph | Sandia [S]; "a quarter of rows" not confirmed |
| `c` 0.55 | No change (run 4: modules 0.40 and structure 0.15 agree with the S&L cost lines; sensitivity 0.45–0.65); cross-check: a derecho with 20% of modules shattered had loss / insured value 0.20, where v0 at 100 mph gives 0.13 (1P) and 0.21 (2P) | Descartes, vendor, undated [S]; v0 figures [I] |
| Fixed tilt `theta` 60 (50–70) | No change; cross-check: fixed-tilt plants were damaged at 22–28 m/s, below the range | IEA PVPS T13-33 [S] |
| Tornado `r(EF)` | No published in-swath ratios (confirmed again by run 5 (`docs/research/tx-tornado-fieldhail-run5-checked.md`)); keep 0.02 / 0.15 / 0.40 / 0.80 / 1 / 1 [P]. Plant-level checks: Lake Placid EF2 (130 mph, 300 yd × 2.87 mi) stripped modules in the westernmost quadrant only, "thousands" of 180,000, and the plant ran at about 55% of the fleet capacity factor seven months later; Dunns Bridge I (265 MW, EF1) $16.2M impairment, about 4–6% of value; Desert Sunlight EF0, panels destroyed by blown rocks; 2 of 74 plants in Milton's footprint damaged, both by tornadoes. Next step: overlay NWS damage polygons on plant footprints to get the swath share | [S] runs 2 and 5; Dunns Bridge share [I] |

Also: drop "the studies disagree on whether 0° is the weakest" until the SJTU and ISES papers are read;
Zaracho and Cárdenas-Rondón both find 0° unstable later than 5–20°, but not immune [S].

## Known weaknesses and next iteration

- All fragility parameters are [P]; the largest effect is `theta` unstowed and `p_stow` (a flat tracker
  at 40 m/s loses half its rows).
- Stow angle and wind direction are not inputs: J3 adds them.
- The tornado ratios ignore the tornado's duration over the plant and debris loading explicitly; they are
  a step function in EF only.
- No repair-time or revenue loss (stage CA).

## Sources

- SPC, Enhanced F Scale for Tornado Damage, https://www.spc.noaa.gov/faq/tornado/ef-scale.html [S].
- Methods review `docs/research/deep-research/tx-hail-wind-methods-review-2026-12-13.md` §A6 [L]: Rohr et
  al. 2015 (CPP Wind), Enshaei et al. 2023, Martínez-García et al. 2021, ISES SWC 2025 HexaTracker study,
  SJTU 2024 aeroelastic study, kWh Analytics Solar Risk Assessment 2025.
- Hail v0 spec for `module_cost_share` and `p_stow` defaults [P there].
