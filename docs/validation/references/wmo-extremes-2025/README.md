# WMO: Records of Weather and Climate Extremes (table as of 31 July 2025)

Kept so that the physical ranges of the validation tier (stage B1,
`src/data_source_check/validation_tier/checks.py`, constants `WMO_*`) can be checked against the text
they cite. The ranges are tagged [S] because of this table.

| File | What it is | SHA-256 |
| --- | --- | --- |
| `Table_Records_25Jul2025.pdf` | *Records of Weather and Climate Extremes*, World Meteorological Organization, "As of 31 July 2025" (world, hemispheric and continental tables) | `24bb849f9fb53fa18cbe4d60e34fadf9d01cf359c816f9433b03aa7629c3b55c` |
| `Table_Records_25Jul2025.txt` | Text extracted with `pdftotext -layout`, for searching. The PDF is the reference. | |

- Source: <https://wmo.int/sites/default/files/2025-07/Table_Records_25Jul2025.pdf>, linked as
  "Download document" from <https://wmo.int/files/records-of-weather-and-climate-extremes-table>,
  itself linked as "Access Table" from <https://wmo.int/site/world-weather-and-climate-extremes-archive>.
  Downloaded 2026-12-12.
- The table's own note: records that have been the subject of a formal WMO evaluation are underlined,
  and it "does not include a number of potential Records which are under evaluation".
- Only page 1 (world extremes) is relied on; pages 2 and 3 were looked at, not used.

## Passages the checks rely on

Page 1, "World weather and climate extremes".

| Element | Value | Date, place | Used as |
| --- | --- | --- | --- |
| Highest temperature | 56.7 °C | 10 July 1913, Furnace Creek, CA, USA | upper bound of air and dew-point temperature |
| Lowest temperature | -89.2 °C | 21 July 1983, Vostok, Antarctica | lower bound of air and dew-point temperature |
| Highest sea-level air pressure above 750 m | 1 089.1 hPa | 30 December 2004, Tosontsengel, Mongolia | upper bound of sea-level pressure (the larger of the two highs; below 750 m: 1 083.8 hPa) |
| Lowest sea-level air pressure (excluding tornadoes) | 870 hPa | 12 October 1979, eye of Typhoon Tip | lower bound of sea-level pressure |
| Greatest 60-min rainfall | 305 mm | 22 June 1947, Holt, MO, USA | upper bound of a GHCNh precipitation report (nominally hourly) |
| Greatest 24-hr rainfall | 1.825 m | 7-8 January 1966, Foc-Foc, La Réunion | upper bound of a daily rainfall total (NEX `pr`) |
| Maximum gust | 113.2 m/s | 10 April 1996, Barrow Island, Australia | upper bound of wind speed and gust |

Limits of the use: a record is a bound on what has been measured, not on what a model may produce,
and a value inside the records can still be wrong. A calendar-day total (NEX) is compared with the
24-hour record, which may span two calendar days.
