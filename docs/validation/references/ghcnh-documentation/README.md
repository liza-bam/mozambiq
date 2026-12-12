# NOAA GHCNh documentation, version 1.1.0

Kept so that the units the validation tier states for GHCNh (stage B1,
`src/data_source_check/validation_tier/sources.py`, `GHCNH_ELEMENTS`) can be checked against the text.

| File | What it is | SHA-256 |
| --- | --- | --- |
| `ghcnh_DOCUMENTATION.pdf` | *Global Historical Climatology Network hourly (GHCNh)*, "Version 1.1.0 Updated March 10, 2026", 8 pages | `df5694efdc2d498f006a343165bae65701d14809174b9bed660149bd4fe591b7` |
| `ghcnh_DOCUMENTATION.txt` | Text extracted with `pdftotext -layout`, for searching. The PDF is the reference. | |

- Source: <https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/doc/ghcnh_DOCUMENTATION.pdf>.
  Downloaded 2026-12-12.
- A publication of a U.S. federal agency, reproduced unchanged.

## Passages the checks rely on

| Topic | Where | In short |
| --- | --- | --- |
| Units | Section IV, Table 1 | temperature and dew_point_temperature "⁰C to tenths"; station_level_pressure and sea_level_pressure "hPa"; wind_speed and wind_gust "meters per second"; precipitation "millimeters", "nominally for the hour, but may include intermediate reports within the hour" |
| Quality codes | Section VI, Tables 3 and 4 | GHCNh's own checks (e.g. "k: Repeating streaks", "n: Neighbour comparison outlier") apply to a subset of variables; codes of the component sources are carried for the others |
