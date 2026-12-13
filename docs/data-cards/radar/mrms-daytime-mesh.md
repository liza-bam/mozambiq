# Data card: MRMS daytime MESH maximum 12-03 UTC (from MESH_Max_60min), 2020-10-15 to 2025-12-31

| Field | Value |
| --- | --- |
| Source | NOAA Open Data, AWS `noaa-mrms-pds`, `CONUS/MESH_Max_60min_00.50/`, files valid 13:00-03:00 UTC |
| Fetched | 2026-12-13 ({'ok': 570, 'error': 177}) |
| Licence | NOAA open data, no restrictions |
| Coverage | only days whose 24-hour file has MESH >= 19 mm in the focus box 32-34.5 N, 96-101 W; stored for the Texas box, >= 19 mm |
| Use | calibration pairs only (decision R-e: daytime pairs, all hours for the hazard) |

Known biases and limits:

- Hours missing on the server are replaced by the file up to 4 minutes later; counts per day in the manifest.
