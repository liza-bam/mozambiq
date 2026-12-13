# Data card: MYRORSS MESH 1998-2011, Texas box cut

| Field | Value |
| --- | --- |
| Source | NOAA Open Data, AWS bucket `noaa-oar-myrorss-pds`, key `YYYY/MM/DD/MESH/00.25/YYYYMMDD-HHMMSS.netcdf.gz` (NSSL / NCEI, Multi-Year Reanalysis of Remotely Sensed Storms) |
| Fetched | 2026-12-13 (pull log `data/cache/myrorss/manifest.jsonl`; {'ok': 4986, 'error': 16, 'empty': 120}) |
| Licence | NOAA open data, no restrictions; attribution to NOAA/NSSL asked |
| Coverage | convective days 1998-01-02 to 2012-01-01 (12 UTC to 12 UTC, labelled by end date); box 25.5-37 N, 107-93 W; pixels >= 19 mm only |
| Bytes over the network | 20.73 GB; kept on disk: the daily maximum per pixel and the UTC hour of that maximum (`data/cache/myrorss/days/`) |
| Era | single-polarisation WSR-88D, WDSS-II, RUC environments (R6); MESH by Witt et al. 1998 |
| Days read | 4985 |

Known biases and limits:

- MESH is an upper-quantile index of hail size, not observed size (R1).
- The grid corner (55.005 N, -130.005) is taken as the first pixel centre, which places the pixels on the MRMS centres; if it were the outer edge, the pixels are 0.005 degree off.
- Reprocessed with the algorithms and environments of its time; its MESH distribution differs from MRMS (era table in report 7). It is used only for the swath library, after quantile mapping, never for frequency.
- A day folder with no MESH files is a gap, not a hail-free day; it is not counted as read.
