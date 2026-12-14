# Data card: MRMS daytime MESH maximum 12-03 UTC (from MESH_Max_60min), 2020-10-15 to 2025-12-31

| Field | Value |
| --- | --- |
| Source | NOAA Open Data, AWS `noaa-mrms-pds`, `CONUS/MESH_Max_60min_00.50/`, files valid 13:00-03:00 UTC |
| Fetched | 2026-12-13 ({'ok': 1394, 'error': 177}) |
| Licence | NOAA open data, no restrictions |
| Coverage | only days whose 24-hour file has MESH >= 19 mm in the northern Texas study area 31-36.5 N 93.5-103.1 W (the pilot box pull of 2026-12-13, then the Texas box pull of the same night); stored for the Texas box, >= 19 mm |
| Use | calibration pairs only (decision R-e: daytime pairs, all hours for the hazard) |

Known biases and limits:

- Hours missing on the server are replaced by the file up to 4 minutes later; counts per day in the manifest.
