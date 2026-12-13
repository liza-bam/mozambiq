# Data card: MYRORSS MESH 1998-2011, Texas box cut

| Field | Value |
| --- | --- |
| Source | NOAA Open Data, AWS bucket `noaa-oar-myrorss-pds`, key `YYYY/MM/DD/MESH/00.25/YYYYMMDD-HHMMSS.netcdf.gz` (NSSL / NCEI, Multi-Year Reanalysis of Remotely Sensed Storms) |
| Fetched | 2026-12-13 (pull log `data/cache/myrorss/manifest.jsonl`; {'ok': 4986, 'error': 16, 'empty': 120}) |
| Licence | NOAA open data, no restrictions; attribution to NOAA/NSSL asked |
| Coverage | convective days 1998-01-02 to 2012-01-01 (12 UTC to 12 UTC, labelled by end date); box 25.5-37 N, 107-93 W; pixels >= 19 mm only |
| Bytes over the network | 20.73 GB; kept on disk: the daily maximum per pixel and the UTC hour of that maximum (`data/cache/myrorss/days/`) |
| Era | single-polarisation WSR-88D, WDSS-II, RUC environments (R6); MESH assumed to be the Witt et al. (1998) formula: no source read states it (run 3 check #55), open item in report 7 |
| Days read | 4985 |

Known biases and limits:

- MESH is an upper-quantile index of hail size, not observed size (R1).
- The grid corner (55.005 N, -130.005) is taken as the first pixel centre, which places the pixels on the MRMS centres; if it were the outer edge, the pixels are 0.005 degree off.
- Reprocessed with the algorithms and environments of its time; its MESH distribution differs from MRMS (era table in report 7). It is used only for the swath library, after quantile mapping, never for frequency.
- A day folder with no MESH files is a gap, not a hail-free day; it is not counted as read. The 120 empty folders are the nine dates the OSF wiki lists as missing (19980613, 19990116, 19990127, 19990829, 19991001, 20000101, 20000504, 20020417, 20040106; folder dates, labelled one day later here) and the 111 label days 1998-01-02 to 1998-04-22 before the archive starts (run 3 check #57).
- Eight day folders fail to decode on every try (some files unreadable) and are gaps, accepted by Yuri on 2026-12-13: 2003-05-10, 2004-06-07, 2006-07-06, 2007-06-04, 2007-06-10, 2007-10-19, 2008-07-27, 2009-10-13 (label dates).
