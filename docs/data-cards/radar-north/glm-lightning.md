# Data card: GOES GLM lightning flashes (Level 2 LCFA), hours of the calibration pairs

| Field | Value |
| --- | --- |
| Source | NOAA Open Data, AWS `noaa-goes16`, `noaa-goes19`, `GLM-L2-LCFA/YYYY/DDD/HH/` (20-s files, full disk) |
| Fetched | 2026-12-14 (324 days, 778 hours, 139,772 files, 74.2 GB streamed and dropped, satellites goes16, goes19, 0 hours without files, 51 min) |
| Licence | NOAA open data (NODD): open to the public and can be used as desired; NOAA requests attribution |
| Citation | GOES-R Algorithm Working Group and GOES-R Series Program (2018): NOAA GOES-R Series Geostationary Lightning Mapper (GLM) Level 2 Lightning Detection: Events, Groups, and Flashes. NOAA NCEI |
| Coverage | only the hours in which a pixel of a masked pairing unit of the northern Texas study area 31-36.5 N 93.5-103.1 W has its daytime MESH maximum >= 19 mm, 2020-10-15 to 2025-12-31; flashes with quality flag 0 inside 30.4-37.1 N, 92.9-103.7 W, on the 0.01 degree grid of the NLDN cache; only flashed cells kept |
| Use | R3 lightning rule, second source beside NLDN (report 8 §2b): a flash within 40 km in the hour of the pixel's maximum |

Known biases and limits:

- Total lightning (in-cloud and cloud-to-ground) seen from orbit; NLDN counts cloud-to-ground only.
- Detection efficiency below NLDN's and storm-dependent (reported low for small, dim flashes in West Texas); the rule needs only one flash within 40 km in an hour, so it is less sensitive to this than a flash count.
- Flash positions as navigated by the GLM ground system (lightning ellipsoid); no parallax correction here.
- GOES-16 until its folders end in April 2025, then GOES-19 (tried in that order for each hour).
