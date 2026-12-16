# Data card: solar plants as components, loss per component and hazard (Stage CA)

| Field | Value |
| --- | --- |
| What | Expected annual loss per plant by component (CA.1) and hazard (hail, thunderstorm wind, tornado), 1-in-100-year plant loss, downtime and lost revenue (CA.3, a separate line) |
| Files | `data/assets/composite_texas/plant_composite.parquet` (one row per plant), `data/assets/composite_texas/plant_year.parquet` (plant x simulated year), `data/assets/composite_texas/summary.json`; `docs/reports/13-statewide.data.json` |
| Built | 2026-12-16T15:17:35+00:00 by `python -m crc_lab.impacts.composite`; crc-sdk 1.2.0, crc-framework 1.2.0; seed 20261216 |
| Inputs | hail: `data/assets/radar_r_texas/plant_year_loss.parquet` (Stage R band event sets, case v1, built 2026-12-16T15:01:43+00:00); wind: `data/wind/summary.json` (built 2026-12-15T10:49:20+00:00); tornado: `data/tornado/plant_crossing.parquet` (built 2026-12-16T11:52:09+00:00, extent texas, centred boxes True); AC capacity: `data/assets/solar_tx.parquet`; shares: `src/crc_lab/assets/components.json` |
| Coverage | 250 plants of the whole of Texas 25.8-36.5 N 93.5-106.65 W, $45,231.9 M; 10,000 simulated years |
| Licence | derived from NOAA (SPC, MRMS, MYRORSS, Storm Events), NCEI GHCNh, USPVDB and EIA data (public domain; attribution asked) |
| Label | regional screening; draft for review |

Known biases and limits:

- Every wind and tornado curve is a placeholder [P] (wind_v0.json); so is the split of the wind curve over modules and racking (0.40 : 0.15).
- Wind and tornado are drawn independently of hail [P]; one thunderstorm gust a year (the annual maximum); one outage a year.
- The tornado ratio applies to the whole footprint (share 1): an upper bound for large plants [P].
- The component cap (1 of a component's value a year) removes the hail loss above the modules' value in years with several hail events; Stage R caps at the plant's value (report 11 §5).
- Downtime tiers, output lost at the start and linear recovery are [P], anchored on claims data (run 4 §4b); lost revenue at $23/MWh and a 25% capacity factor [S].
- Shares are replacement-cost shares from one cost study (Sargent & Lundy Case 16) [I]; their ranges are the sensitivity.
- Wind: thunderstorm (convective) wind only: tropical cyclones are not in the gust fits (Lombardo separation, Stage W), so coastal plants' wind loss leaves out hurricane winds (decision S-c). Hail south of the study area uses the north's MESH-to-size conversion (S-a).
