# Data card: MRMS NLDN cloud-to-ground lightning density, 5-min, hours of the calibration pairs

| Field | Value |
| --- | --- |
| Source | NOAA Open Data, AWS `noaa-mrms-pds`, `CONUS/NLDN_CG_005min_AvgDensity_00.00/` (MRMS gridding of Vaisala NLDN CG flashes; flashes per min per km², 0.01 degree CONUS grid) |
| Fetched | 2026-12-14 (902 days, 5028 hours, 59850 files read, 486 missing on the server, 208 MB over the network, 35 min with 8 threads) |
| Licence | NOAA open data (NODD): open to the public and can be used as desired; cite NLDN (Vaisala) and MRMS |
| Coverage | product from 2020-10-14 21:14 UTC; fetched only for the hours (12 files each, :05 to :00) in which a pixel of the northern Texas study area 31-36.5 N 93.5-103.1 W has its daytime MESH maximum >= 19 mm, 2020-10-15 to 2025-12-31; cut to 30.4-37.1 N, 92.9-103.7 W (that box + 0.6 degree); only flashed cells kept |
| Use | R3 lightning rule for the calibration pairs: a MESH pixel counts only with a CG flash within 40 km in the hour of its maximum [S] (Wendt & Jirak 2021) |

Known biases and limits:

- MRMS's real-time NLDN ingest, not Vaisala's quality-controlled archive: flashes that NLDN later reclassifies or relocates are as received.
- Cloud-to-ground only (no intra-cloud), as Wendt & Jirak used; no polarity.
- Window convention measured, not documented: the 5-min field at t is the mean of the 1-min fields t-4 ... t (correlation 0.996 on 2024-05-16 22:00 UTC); the grib message says only 'instant'.
- Hours before the product starts (the first hours of 2020-10-15) have no data; pixels there are kept.
