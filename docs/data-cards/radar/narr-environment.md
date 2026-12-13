# Data card: NARR precipitable water and 500 hPa / 10 m wind, 21 UTC daily, 1997-2011 and 2019-2025

| Field | Value |
| --- | --- |
| Source | NOAA PSL THREDDS/OPeNDAP `https://psl.noaa.gov/thredds/dodsC/Datasets/NARR` (monolevel `pr_wtr`, `uwnd.10m`, `vwnd.10m`; pressure `uwnd`, `vwnd` at 500 hPa) |
| Provider | NCEP North American Regional Reanalysis (Mesinger et al. 2006), served by NOAA PSL |
| Fetched | 2026-12-13; cut on the server to the NARR grid window y 50-107, x 168-227 (24.5-38 N, 108-92 W) |
| Licence | NOAA data, no restrictions; PSL asks for acknowledgement |
| Fields | PW (kg m-2); 0-6 km shear approximated as |V500 - V10m| (m/s) [P] |

Known biases and limits:

- 32 km grid, 3-hourly: an environment, not a storm; one time per day (21 UTC of the first date) [P].
