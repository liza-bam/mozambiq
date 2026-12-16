# Data card: Stage R swath catalogue and transposed event set (derived)

| Field | Value |
| --- | --- |
| Built | 2026-12-16 by `python -m crc_lab.radar.stage_r` into `data/assets/radar_r_north/` (git-ignored) |
| Inputs | the four radar and environment cuts above, NOAA Storm Events (Texas table), GHS-POP, the plant table |
| Contents | `swaths.parquet` (one row per swath: era, day, anchor, area, max MESH, orientation, length, width, range, beam height, environment, weight), `swath_pixels.npz`, `pairs.parquet`, `event_set.json` (crc_event_loss EventSet), `event_loss_table.parquet`, `plant_loss.parquet`, `validation_targets.parquet` |
| Licence | derived from NOAA and JRC data; CC BY 4.0 applies through GHS-POP to the mask |

Known biases and limits:

- Frequency from 6.2 years of MRMS: short; the event set inherits that sampling error.
- Transposition assumes a homogeneous domain; see the domain sensitivity in report 7.
- MYRORSS MESH is mapped to MRMS with the bridged through GridRad-Severe (decision of 2026-12-13) quantile map. The freezing levels behind each archive's MESH come from different models: RUC (MYRORSS), MERRA-2 (GridRad-Severe) and MRMS's own analyses (RAP, later HRRR: [L]) (run 3 check, conflict 4).
- Every converted size is a quantile of reported size given MESH: it inherits the reports' size biases (coins and balls, rounding).
