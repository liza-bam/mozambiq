# IBTrACS tropical cyclone tracks: assessment

Generated from the records of the run of 2026-12-10T19:51:14Z against crc-framework 1.2.0, crc-sdk 1.2.0. **Draft: not yet reviewed.**
Do not edit: change the source file or re-run the assessment and rebuild.

- **What the framework adds:** Nothing is added to the values, and no unit is converted. crc-sdk downloads NOAA's file of all storms (ALL), keeps a checksummed copy, and for one agency returns two rows per track point the agency reported: the agency's wind in knots and its pressure in hPa, as numbers, at the agency's own position (WMO: at IBTrACS's combined position), with longitudes moved into -180..180 and an H3 cell. A reported point without a wind or a pressure keeps its row, with no value and a failure code; points the agency did not report are left out (since crc-sdk 1.2.0). Of NOAA's 174 columns seven are read; the season, basin, name and track type are not returned. Licence text, attribution, checksum and retrieval time travel with the output.
- **How it is compared:** NOAA's ALL file is downloaded independently and read with Python's csv module; for each of the ten agencies every row crc-sdk returns is recomputed from the file and compared field by field, in order, and the reference counts whether any value of the agency lies on a point it did not report, which the read leaves out. The address, the bytes, the declared units and the provenance attached to the output are checked separately.
- **Purpose (the framework's documentation):** Native storm point observations for one reporting agency: its maximum sustained wind and minimum central pressure at each track point, as published, for inspection. Not asset winds or return-period curves.
- **Publisher:** NOAA NCEI · https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/v04r01/access/csv
- **Entry points:** `IBTrACS`
- **Status:** exploration assessed, verification assessed, validation not assessed
- **Options, agency:** assessed BOM, CMA, HKO, NADI, NEWDELHI, REUNION, TOKYO, USA, WELLINGTON, WMO; not assessed none

## Exploration

### What is in the publisher's file

Counted from NOAA's ALL file by the reference reader.

| File | Rows | Storms | Seasons | Columns | Values missing | Last modified by publisher |
| --- | --- | --- | --- | --- | --- | --- |
| ALL | 730,752 | 13,639 | 1842 to 2027 | 174 | 82.4 % | Sun, 06 Dec 2026 14:51:31 GMT |

### What crc-sdk returns for each agency

Points and values counted from NOAA's file by the reference reader; rows and rows without a value as crc-sdk's report gives them. crc-sdk returns two rows per point the agency reported (its own latitude; WMO: a responsible agency), with or without a value.

| Agency | Points in the file | Points the agency reported | Reported points not at the combined position | Points with a wind | Points with a pressure | Storms with a value | Rows from crc-sdk | Rows without a value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| USA | 730,752 | 468,986 | 209,377 | 406,235 | 171,268 | 7,338 | 937,972 | 360,469 |
| TOKYO | 730,752 | 135,132 | 103,684 | 51,285 | 135,074 | 1,965 | 270,264 | 83,905 |
| CMA | 730,752 | 145,040 | 107,167 | 133,126 | 144,910 | 2,525 | 290,080 | 12,044 |
| HKO | 730,752 | 86,353 | 72,438 | 86,262 | 86,262 | 1,909 | 172,706 | 182 |
| NEWDELHI | 730,752 | 10,759 | 6,328 | 9,467 | 8,605 | 405 | 21,518 | 3,446 |
| REUNION | 730,752 | 86,404 | 48,107 | 34,288 | 33,626 | 503 | 172,808 | 104,894 |
| BOM | 730,752 | 70,940 | 50,912 | 42,162 | 55,193 | 1,090 | 141,880 | 44,525 |
| NADI | 730,752 | 8,531 | 6,399 | 7,829 | 8,151 | 194 | 17,062 | 1,082 |
| WELLINGTON | 730,752 | 23,892 | 17,255 | 23,472 | 23,285 | 431 | 47,784 | 1,027 |
| WMO | 730,752 | 232,326 | 0 | 170,343 | 174,031 | 7,474 | 464,652 | 120,278 |

Assessed by default: no selection, each agency read in full. Since crc-sdk 1.2.0 (pull request #97, answer to our issues #93 and #94, findings CRC-028-IBT and CRC-029-IBT) an agency returns only the points it reported, at its own position (`<AGENCY>_LAT`, `<AGENCY>_LON`); WMO, which has no position column of its own, returns the points with a responsible agency in WMO_AGENCY at the combined LAT and LON. Up to 1.1.0 every point of the file was returned for every agency, at the combined position. Times are ISO_TIME with a T and no zone designator; NOAA's times are UTC. Where a track crosses the date line NOAA's longitudes exceed 180 (combined LON up to 266.9; agency columns up to 255.0 for CMA in the file of 2026-11-11); crc-sdk moves them into -180..180. It does so by arithmetic on every longitude, so for many points the delivered longitude is not the number nearest to NOAA's decimal value but differs from it by at most 3e-14 degrees; the identifier, which hashes the position, then cannot be rebuilt from NOAA's text. In NOAA's file SEASON runs to 2027 because southern-hemisphere seasons are labelled by their second year; crc-sdk does not return it.

## What the framework does (transformation statement)

| Step | What crc-sdk does | Code | Outcome |
| --- | --- | --- | --- |
| address | Requests one file for every agency: `<root>/ibtracs.ALL.list.v04r01.csv`, NOAA's file of all storms. No basin or period file can be chosen. | crc_sdk/_observed_sources.py:113, 923-930 | **confirmed** |
| bytes | Saves the response unchanged and identifies it by the SHA-256 of its bytes. No announced length or publisher checksum is compared. | crc_sdk/_source_io.py:261-289, 383-400 | **confirmed** |
| cache | `Runtime()` keeps no cache, so every read downloads the file again. With `Cache.reuse(path)` a file already indexed for the address is served by its recorded checksum without asking NOAA whether it has changed; `Cache.offline(path)` never downloads and fails if the file is not cached; `Cache.refresh(path)` downloads again. | crc_sdk/_runtime.py:167; crc_sdk/_source_io.py:325-382 | **not checked**. Read in the code, not shown on data: showing that a reused copy is stale needs NOAA to change the file between two runs. Left to monitoring. |
| columns | Reads SID, ISO_TIME, the agency's own position `<AGENCY>_LAT` and `<AGENCY>_LON` (WMO: LAT, LON and WMO_AGENCY) and the agency's `<AGENCY>_WIND` and `<AGENCY>_PRES`; the read fails if one is absent. The other columns (season, basin, name, nature, track type, distance to land, radii) are not returned. | crc_sdk/_observed_decoders.py:469-482, 495-500 (v1.2.0) | **confirmed** |
| units | Reads line 2 of the file as units: the agency's wind must be `kts` or `knots` and its pressure `mb` or `hPa`, or the read fails. Declares the wind in knots and the pressure in hPa; no value is converted. The wind of agency USA is declared as a 60-second average; no averaging period is declared for the other agencies. | crc_sdk/_observed_decoders.py:479-485; crc_sdk/_observed_sources.py:318-345 | **confirmed** |
| schema | Returns observations with twelve columns: variable_id, scenario_id, period_id, support_id, cell_id, geometry, time, value, station_id, group_id, failure, coverage. The schema metadata of every batch carries the evidence metadata as JSON under `crc.evidence`. | crc_sdk/_evidence.py:432-470 | **confirmed** |
| trim | Removes leading and trailing whitespace from every value before it is used. | crc_sdk/_observed_decoders.py:486-491 | **confirmed** |
| time | The time is ISO_TIME with its space replaced by `T` (for example `2023-06-08T12:00:00`); it must parse as a date and time, or the read fails. No time zone is added. | crc_sdk/_observed_decoders.py:493-496; crc_sdk/_evidence.py:79-133 | **confirmed** |
| position | Parses the agency's own latitude and longitude (`<AGENCY>_LAT`, `<AGENCY>_LON`; for WMO the combined LAT and LON) as numbers; a longitude outside -180..360 or a latitude outside -90..90 fails the read. The longitude is moved into -180..180 as `(lon + 180) % 360 - 180`, so 180 becomes -180. The point is written as little-endian WKB. | crc_sdk/_observed_decoders.py:49-56, 66-68, 469-475, 508-518 (v1.2.0) | **confirmed**. Changed in crc-sdk 1.2.0 (pull request #97, finding CRC-028-IBT): up to 1.1.0 every agency's values were placed at the combined LAT and LON. |
| cell | Adds the H3 cell of resolution 9 that contains the point. | crc_sdk/_observed_decoders.py:74; crc_sdk/_observed_sources.py:1236 | **confirmed** |
| identifiers | variable_id is `ibtracs:<AGENCY>:maximum_sustained_wind` or `ibtracs:<AGENCY>:minimum_central_pressure`. support_id is `<SID>:<time>@` followed by the first 20 hexadecimal digits of the SHA-256 of the WKB point. group_id is the SID. station_id, scenario_id and period_id are null. | crc_sdk/_observed_decoders.py:66-76, 507-521; crc_sdk/_observed_sources.py:1530-1532 | **confirmed** |
| values | Parses the agency's wind and pressure as floating-point numbers; a value that is not a finite number fails the read. | crc_sdk/_observed_decoders.py:35-46, 518 | **confirmed** |
| missing | A value that is empty after trimming becomes a null value with the failure code `source_no_data` and the message 'The source reports no valid observation.'. coverage is null. | crc_sdk/_observed_decoders.py:35-37, 79-104 | **confirmed** |
| rows | Returns two rows, the wind and then the pressure, for every data row of the file on which the agency reported a point: its own latitude is not empty (WMO: WMO_AGENCY names a responsible agency). A reported point keeps both rows whether or not the agency gave a value; other rows of the file are left out. Rows are in the file's order; none is merged or sorted; two rows with the same identity fail the read. | crc_sdk/_observed_decoders.py:495-536 (v1.2.0); crc_sdk/_observed_sources.py:1514-1547; crc_sdk/_evidence.py:672-674 | **confirmed**. Changed in crc-sdk 1.2.0 (pull request #97, finding CRC-029-IBT): up to 1.1.0 every row of the file gave two rows for every agency. The check selection[<agency>] counts whether a value of the agency lies on a point it did not report and is therefore left out. |
| provenance | Attaches a source identity to the metadata, to the report and to every batch's schema metadata: provider `ibtracs`, product `ibtracs_v04r01_tracks`, member the agency, and one resource with the address, the SHA-256, the licence text 'NOAA open-use terms; originator terms may apply', the attribution 'NOAA NCEI IBTrACS v04r01, doi:10.25921/82ty-9e16' and the retrieval time in UTC. The release is `ibtracs:selected-source-snapshot` with a SHA-256 over the sorted (address, checksum) pairs. | crc_sdk/_observed_sources.py:113-118, 864-867, 923-930, 1075-1083; crc_sdk/_source_io.py:356, 383-397, 514-532 | **confirmed** |

## Checks

### address

The address crc-sdk records for the file it read against the documented address of NOAA's ALL file, which the reference downloads. Steps: address. Tolerance: address: identical.

| Check | Outcome | Result |
| --- | --- | --- |
| address | confirmed | the documented address |

### bytes

SHA-256 of an independent download of NOAA's file against the checksum crc-sdk records for the file it read, for every agency read. Steps: bytes. Tolerance: bytes: identical.

| Check | Outcome | Result |
| --- | --- | --- |
| bytes | confirmed | 333,337,961 bytes; SHA-256 6dbc6be62280… on both sides |

### declaration

The variables crc-sdk declares for the agency against the file: their names, the unit NOAA gives on line 2 for the agency's wind and pressure columns, read through the reference's own table of unit names, and the measurement fields; the output columns and their types against the statement. Steps: units, schema. Tolerance: names, units, fields, columns: identical.

| Check | Outcome | Result |
| --- | --- | --- |
| declaration[USA] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[TOKYO] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[CMA] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[HKO] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[NEWDELHI] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[REUNION] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[BOM] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[NADI] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[WELLINGTON] | confirmed | declared units hPa, knots; output columns as stated: True |
| declaration[WMO] | confirmed | declared units hPa, knots; output columns as stated: True |

### values

Every point of NOAA's file the agency reported, read with Python's csv module, turned into the two rows the statement describes (wind, then pressure, at the agency's own position; WMO at the combined position), against every row crc-sdk yields, in order, field by field. The point is decoded from crc-sdk's WKB; the part of support_id after '@' is checked against the SHA-256 of that WKB. Steps: columns, trim, time, position, cell, identifiers, values, missing, rows. Tolerance: numbers: within 1e-09 (longitude, latitude); others exact; text: exact; null equals null only.

| Check | Outcome | Result |
| --- | --- | --- |
| values[USA] | confirmed | 937,972 rows against 937,972; 15,007,552 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[TOKYO] | confirmed | 270,264 rows against 270,264; 4,324,224 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[CMA] | confirmed | 290,080 rows against 290,080; 4,641,280 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[HKO] | confirmed | 172,706 rows against 172,706; 2,763,296 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[NEWDELHI] | confirmed | 21,518 rows against 21,518; 344,288 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[REUNION] | confirmed | 172,808 rows against 172,808; 2,764,928 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[BOM] | confirmed | 141,880 rows against 141,880; 2,270,080 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[NADI] | confirmed | 17,062 rows against 17,062; 272,992 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[WELLINGTON] | confirmed | 47,784 rows against 47,784; 764,544 values compared, 0 differ; largest numeric difference 2.8e-14 |
| values[WMO] | confirmed | 464,652 rows against 464,652; 7,434,432 values compared, 0 differ; largest numeric difference 2.8e-14 |

### selection

Whether leaving out the points the agency did not report drops any value: every wind and pressure value NOAA's file gives in the agency's columns, counted by the reference reader, must lie on a point the agency reported (its own latitude, or for WMO a responsible agency in WMO_AGENCY). Steps: rows. Tolerance: values off reported points: none.

| Check | Outcome | Result |
| --- | --- | --- |
| selection[USA] | confirmed | 468,986 of 730,752 points reported; 0 values off them |
| selection[TOKYO] | confirmed | 135,132 of 730,752 points reported; 0 values off them |
| selection[CMA] | confirmed | 145,040 of 730,752 points reported; 0 values off them |
| selection[HKO] | confirmed | 86,353 of 730,752 points reported; 0 values off them |
| selection[NEWDELHI] | confirmed | 10,759 of 730,752 points reported; 0 values off them |
| selection[REUNION] | confirmed | 86,404 of 730,752 points reported; 0 values off them |
| selection[BOM] | confirmed | 70,940 of 730,752 points reported; 0 values off them |
| selection[NADI] | confirmed | 8,531 of 730,752 points reported; 0 values off them |
| selection[WELLINGTON] | confirmed | 23,892 of 730,752 points reported; 0 values off them |
| selection[WMO] | confirmed | 232,326 of 730,752 points reported; 0 values off them |

### provenance

The source identity crc-sdk attaches to the output (metadata, report and the schema metadata of the first batch) against the reference download: address, checksum, licence text present, attribution naming NOAA's DOI for v04r01, retrieval time with a time zone, and the release checksum recomputed from the (address, checksum) pair. Steps: provenance. Tolerance: facts: all true.

| Check | Outcome | Result |
| --- | --- | --- |
| provenance[USA] | confirmed | 12 of 12 facts hold |
| provenance[TOKYO] | confirmed | 12 of 12 facts hold |
| provenance[CMA] | confirmed | 12 of 12 facts hold |
| provenance[HKO] | confirmed | 12 of 12 facts hold |
| provenance[NEWDELHI] | confirmed | 12 of 12 facts hold |
| provenance[REUNION] | confirmed | 12 of 12 facts hold |
| provenance[BOM] | confirmed | 12 of 12 facts hold |
| provenance[NADI] | confirmed | 12 of 12 facts hold |
| provenance[WELLINGTON] | confirmed | 12 of 12 facts hold |
| provenance[WMO] | confirmed | 12 of 12 facts hold |

## Inputs

| Role | File | SHA-256 | Retrieved |
| --- | --- | --- | --- |
| reference download | ibtracs.ALL.list.v04r01.csv | 6dbc6be622801f2481de69b92ce01d0e56807e4afd30a6d61000990a621ec518 | 2026-12-10T19:46:30Z |
| crc-sdk resource | ibtracs.ALL.list.v04r01.csv | 6dbc6be622801f2481de69b92ce01d0e56807e4afd30a6d61000990a621ec518 | 2026-12-10T19:47:06.620017+00:00 |

## Findings

| Id | Kind | Finding | Basis | Status |
| --- | --- | --- | --- | --- |
| CRC-010-IBT | defect | The subset "active" is accepted but NOAA has no file under that name | reproduced | fixed in 0.11.2 |
| CRC-011-IBT | observation | The snapshot's manifest has a terms address and a citation but no licence field; the batches carry no provenance | reproduced | fixed in 1.0.0 |
| CRC-028-IBT | observation | An agency's wind and pressure are placed at the combined IBTrACS position, not at the position that agency reported | reproduced | fixed in 1.2.0 |
| CRC-029-IBT | observation | Every point of the file is returned for every agency, most of them as rows with no value | reproduced | fixed in 1.2.0 |
| CRC-030-IBT | doc-code difference | The documentation says an explicit agency; the constructor defaults to the United States agencies | code reading | open |

Details are in [the inventory](../inventory.md#findings).

## What this does not cover

- A `confirmed` outcome holds for these files, these options and crc-framework 1.2.0, crc-sdk 1.2.0.
- Verification says nothing about whether the publisher's values are right.
- Validation (fitness for a stated use) is not assessed.
