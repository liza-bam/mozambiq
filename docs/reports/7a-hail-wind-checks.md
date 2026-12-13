# Report 7a: checks before building (Stage S0 of the hail and wind plan v2)

Date: 2026-12-13 · branch `hail/s0-checks` · plan `docs/implementation-plan-hail-wind-v2.md` · awaiting review.
No data was downloaded into the project; nothing was built.

Two parts, each in its own file:
- **Research statements checked at source** (S0.1): `docs/research/tx-hail-wind-checked.md`.
- **Archive, station, tornado and lightning inventory** (S0.2–S0.5): `docs/reports/7a-inventory.md`.

## 1. Research statements (S0.1)

9 checked: 6 held, 3 held in part, 0 not held, 0 could not open (some AMS pages refused the fetch; other
copies of the same texts were read, and the note says which). The requirements were corrected where a
statement held only in part:

| Requirement | Correction |
| --- | --- |
| R1 | "Witt MESH in use as of Wendt & Jirak 2021, no change found since" (some build notes not read), not "confirmed unchanged" |
| V2 | The inelastic correction raises breakage by up to 48 percentage points (36% → 84%), not 48% relative |
| W1, W2 | The 0.5-day / 4-day separation windows and the Durst factor 1.03 are from the NIST database page; Lombardo et al. 2009 give them as examples |
| V6 | Fort Bend: sites A and B undamaged up to 75 mm MESH; site C's minor damage was flying debris and a tracker motor issue |
| J4 | The 67 mph figure is a county-level example: a check, not a parameter |

Rows that held are now tagged [S] with a pointer to the checked note. Rows still [L]: Perry et al. 2025,
Ridder et al. 2024, Das & Allen 2024, the Vasquez & Liu bias figures and the GridRad-Severe era-offset idea.

## 2. What the inventory changes in the plan

| Item | Found | Consequence |
| --- | --- | --- |
| MYRORSS 1998–2011 MESH | Public S3, one sparse whole-CONUS netCDF per ~5 min (14–65 KB), ~296 a day; ~24 GB for the period (estimate from 41 sampled days); no server-side cut | **Stream a day, cut the box, delete.** Disk use stays in megabytes; ~24 GB passes over the network. No external disk needed |
| MRMS `MESH_Max_1440min` | AWS from 2020-10-14 (~56 MB a day, gzipped GRIB2); Iowa State from 2019-09-28 | Same stream-and-cut; the MRMS era is 2019-09-28 onward through Iowa State |
| GridRad-Severe MESH | Zenodo, 14 yearly tars 2010–2023, 1.5–4.15 GB each, 30.49 GB in all; a year can be fetched alone, a region cannot | Era offsets need only the overlap years 2010–2011 and 2020–2023: six tars, one at a time (≤4.15 GB each fits in 6.2 GB free, but only just) |
| Hourly GridRad MESH 1995–2017 | Base radar grid hosted (NCAR RDA ds841.0); the MESH product of Murillo et al. 2021 not found hosted | The 2012–2017 fill would mean computing MESH from 3-D reflectivity: a project of its own. Proposed: leave 2012–2019 as a gap |
| Lightning | GOES GLM from mid-2018, ~1.6 GB a day full-disk, no box cut; NLDN not open | **Drop lightning confirmation** (R3): too heavy for a check. Use the 127 mm cap and the population mask, and say so |
| Stations | GHCNh documents `wind_gust` and present-weather codes; 146 US stations within 50 km of the box; 67 ICAO stations overlap 2007–2025 | W1 is feasible through the validated GHCNh reader |
| NIST extreme wind database | 3 Texas stations (Victoria, Corpus Christi, Perrin), none in the box | W5 (NIST check) becomes weak; keep it as a method check on those three only |
| SPC tornadoes, start point in the box | 2007–2025: 719 (EF0 371, EF1 164, EF2 49, EF3 24, EF4 6, unknown 105); 1995–2006: 518 | Enough for rating-conditional width and length fits below EF3; EF3–EF4 rest on few tracks: pool the box with a wider North Texas region for those ratings [P] |

## 3. Decisions updated

| Decision | Before S0 | After S0 (proposed) |
| --- | --- | --- |
| R-c downloads | decide after measuring | Stream and cut MYRORSS and MRMS (no external disk); GridRad-Severe overlap years one tar at a time; no 2012–2017 fill |
| R-d lightning | GLM if practical | Skip: GLM is ~1.6 GB a day full-disk |
| T-a tornado years | 2007 onward | Unchanged; pool a wider region for EF3+ |

## 4. Next

Stage R and Stage W/T can start in parallel once Yuri has answered the plan's decisions (R-a … V-a). Stage CA
and M wait for research run 4.

Models: Sonnet 5.5 checked the statements (112,527 tokens); Haiku 5.5 made the inventory (145,043 tokens);
Opus 5.5 in the main session wrote this report and the requirement corrections (tokens not reported).
