# Data card: resilience measures for solar plants, avoided loss and break-even cost (Stage M)

| Field | Value |
| --- | --- |
| What | Per plant and measure: composite expected annual loss (hail, thunderstorm wind, tornado; Stage CA) with and without the measure, avoided expected annual loss, avoided 1-in-100-year loss, avoided lost revenue (a separate line), break-even cost at 7% (3.1% as a sensitivity, not a FEMA rate) over 15, 20 and 30 years in $ and c/W AC |
| Files | `data/assets/measures/plant_measures.parquet` (one row per plant and measure), `data/assets/measures/summary.json`; `docs/reports/12-measures.data.json` |
| Built | 2026-12-16T12:26:43+00:00 by `python -m crc_lab.impacts.measures`; crc-sdk 1.2.0, crc-framework 1.2.0; seed 20261216 (the composite's), FM4 seed 20261216 |
| Inputs | hail: `data/assets/radar_r_north/plant_year_loss.parquet` (Stage R band event sets, each measure a case; built 2026-12-16T12:14:40+00:00); wind `data/wind/summary.json` and tornado `data/tornado/plant_crossing.parquet` (draws as Stage CA); AC capacity `data/assets/solar_tx.parquet`; parameters `src/crc_lab/impacts/measures.json`; size conversion range `docs/reports/8-radar-hail-north.data.json` |
| Coverage | 146 plants of the northern Texas study area 31-36.5 N 93.5-103.1 W, $30,257.8 M, 23,265 MW AC; 10,000 simulated years |
| Licence | derived from NOAA (SPC, MRMS, MYRORSS, Storm Events), NCEI GHCNh, USPVDB and EIA data (public domain; attribution asked) |
| Label | regional screening; draft for review |

Known biases and limits:

- The hail curve v1 rests on placeholders [P] (direction model, inelastic shape, time needed to stow); M1's stow rule (decision M-a) is a model of a control rule, not an observed behaviour.
- Wind and tornado curves are placeholders [P]; they enter only through the component cap, with the same draws in base and measure.
- Break-even is the present value of the avoided expected annual loss: no cost is assumed except the sourced ranges beside M2 and M4; source c/W read as DC [P] and converted with ILR 1.3 to 1.34 [S].
- M4 is valued as if the plant had the glass now; its benefit starts at repowering and its cost is incremental then.
- Avoided loss can be negative (decision M-c) and is never clipped.
- Project lives [P]; the 1-in-100-year loss is the 99% quantile of each plant's simulated years, the avoided one a difference of quantiles.
