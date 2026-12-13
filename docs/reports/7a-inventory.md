# 7a data-source inventory (Texas hail/wind study)

Focus box: 32.0–34.5 N, 96–101 W. No data files were downloaded to the project. Working files are in `/private/tmp/claude-501/s/349471036311/scratchpad/` (SPC CSV 9.0 MB, ISD history 2.9 MB, GHCNh station list 3.5 MB, ISD format PDF 1.2 MB, GHCNh doc PDF 0.4 MB, one MYRORSS MESH file 14 KB). The SPC CSV is above the 5 MB guideline; it was allowed as "a few MB" and is 9.0 MB.

Tools: no `aws` CLI on this machine and no `jq`. All S3 listings used the public HTTPS list API (`?list-type=2&prefix=...&delimiter=/`), via curl.

---

## S0.2 Radar archives

### MYRORSS on AWS (`noaa-oar-myrorss-pds`)

- **Key layout:** `YYYY/MM/DD/<PRODUCT>/<SUBDIR>/YYYYMMDD-HHMMSS.netcdf`. For MESH: `YYYY/MM/DD/MESH/00.25/YYYYMMDD-HHMMSS.netcdf`. The `MESH_00.50/` folder exists as a prefix but is empty for 1998-05-01.
- **Years present:** 1998–2011 (top-level `1998/` … `2011/`).
- **Format:** uncompressed netCDF classic (`CDF\x02` magic, read with ncdump). It is a sparse lat/lon grid: `Lat=3501`, `Lon=7001`, 0.01° spacing, origin 55.005 N / −130.005, variables `MESH(pixel)`, `pixel_x`, `pixel_y`, `pixel_count`. Units mm.
- **Cadence:** about 296 files per day (about 5-minute volumes).
- **Bytes for one day:** 1998-05-01 = 296 files, 7.92 MB. Sampled days range from 0.23 MB to 19.2 MB, so per-day size depends on storm activity.
- **1998–2011 total (estimate, MESH only):** 4,993 day folders listed for 1998–2011. Mean of 41 sampled days (16th of Mar/Jun/Sep each year, 1998 has 2 samples) is 4.77 MB/day. Estimate about **24 GB** (4,993 × 4.77 MB). This is a sample-based estimate; the spread across sampled days is large.
- **Box cut:** no. The bucket has no server-side subsetting and each file is a whole-CONUS sparse grid. The files are small (14–65 KB each), so the practical unit is the whole day. A box can be cut only after download, by filtering pixel_x / pixel_y locally. For the box, pixel_y ≈ (55.005 − lat)/0.01 (2050–2300) and pixel_x ≈ (lon + 130.005)/0.01 (2900–3400) (arithmetic from the header; not yet verified against data).

### MRMS on AWS (`noaa-mrms-pds`)

- **Key layout:** `CONUS/MESH_Max_1440min_00.50/YYYYMMDD/MRMS_MESH_Max_1440min_00.50_YYYYMMDD-HHMMSS.grib2.gz` (about 30-minute cadence, gzipped GRIB2, one message per file).
- **First date (earliest prefix in the ordered listing):** **2020-10-14**. 2020-10-01 and 2020-10-10 are empty.
- **Size per day:** 2023-06-01 = 48 files, 56.4 MB (about 1.2 MB per file). Box cut: no (whole CONUS per file).

### Iowa State mtarchive MRMS

- **Path:** `https://mtarchive.geol.iastate.edu/YYYY/MM/DD/mrms/ncep/MESH_Max_1440min/`. Files are `MRMS_Max_1440min_00.50_YYYYMMDD-HHMMSS.grib2.gz`. (The earlier `.../mrms/MESH_Max_1440min/` path is 404, and some `ncep/` probes returned empty listings; the sizes below come from the listings that do have files.)
- **First date:** **2019-09-28** (47 files, 26.7 MB total, 0.37–0.71 MB each). Checked dates before it: 2019-09-20 to 09-27 empty; 2019-09-01 to 09-25 at 5-day steps empty; about six days per month from 2018-01 to 2019-08 empty. Not every day between 2018 and 2019-09 was checked.
- **Size per day (MESH_Max_1440min):** about 27 MB for 47 files on 2019-09-28; 37 MB (about 49 entries) on 2024-06-01; 56 MB for 2023-06-01 (matches the NOAA bucket). Declares no subset.

### GridRad-Severe MESH (Zenodo record 13887225)

- **Title:** MESH retrievals for the GridRad-Severe dataset (2010–2023), pub. 2024-10-03, DOI 10.5281/zenodo.13887225.
- **Files:** 14 yearly tar archives, `2010.tar` … `2023.tar`, each gzip-compressed (gzip magic seen in the first bytes). Sizes: 2010 3.05 GB, 2011 4.15, 2012 2.85, 2013 1.61, 2014 2.03, 2015 1.92, 2016 1.97, 2017 1.99, 2018 1.98, 2019 1.79, 2020 1.90, 2021 1.50, 2022 1.58, 2023 2.19 GB. **Total 30.49 GB.**
- **Format inside:** one netCDF per day (`2019/20190608.nc` seen in the stream head).
- **One year alone:** yes, each year is a separate file, and Zenodo serves byte ranges (HTTP 206 was returned for a range request).
- **One region alone:** no. The per-day files are CONUS-wide in the archive, and no region-level subset is published. Not checked inside the nc files.
- **Coverage:** only 2010–2023. No pre-2010 coverage.

### Hourly GridRad MESH 1995–2017 (Murillo, Homeyer & Allen 2021, MWR)

- **Hosting of the hourly GridRad base radar grid (1995–2017):** NCAR Research Data Archive / GDEX, dataset **ds841.0**, DOI 10.5065/D6NK3CR7 (CC-BY-4.0). Found via web search; the UCAR dataset page fetch returned 404 and was not read directly. Size: not found.
- **MESH product from that paper:** **not found** as a hosted product. Searches for MESH in the ds841 record returned nothing. The GridRad-Severe MESH on Zenodo covers 2010–2023 only.

---

## S0.3 Stations

### ISD (NOAA Integrated Surface Database)

- **History file:** `https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv` (2.9 MB, 29,661 lines). Columns include USAF, WBAN, STATION NAME, STATE, ICAO, LAT, LON, ELEV, BEGIN, END.
- **Stations within 50 km of the box:** 157 history rows (including duplicate USAF-99999 and WBAN-variant rows). Distinct stations with ICAO codes that overlap 2007–2025: **67**. Examples inside the box: KDFW (1973–2025), KDAL (1946–2025), KABI (1946–2025), KSPS (1942–2025), KCDS (1943–2025), KFTW (2005–2025), KAFW (2006–2025), KGYI (2006–2025).
- **ASOS flag:** ISD history does not flag ASOS. ICAO-coded stations are a proxy, not a confirmed ASOS list. Not found: an ASOS list.
- **Peak gust:** ISD format document (`https://www.ncei.noaa.gov/pub/data/noaa/isd-format-document.pdf`, 1.2 MB) defines `WIND-GUST-OBSERVATION` and `WIND_MAX` (maximum gust and direction) in the data sections. Whether a given station populates these fields is not checked (needs the per-station data, not downloaded).

### GHCNh (NCEI hourly)

- **Documentation (verified, 200):** `https://www.ncei.noaa.gov/oa/global-historical-climatology-network/hourly/doc/ghcnh_DOCUMENTATION.pdf` (0.4 MB).
  - `wind_gust` = peak short-duration (usually <20 s) wind speed in m/s that exceeds the wind_speed average.
  - Present weather: `pres_wx_MW1–3` (manual reports), `pres_wx_AU1–3` (automated ASOS/AWOS), `pres_wx_AW1–3` (automated), codes in `ghcnh-present-weather-elements.pdf`.
- **Station list (verified, 200):** `.../hourly/doc/ghcnh-station-list.txt` (3.5 MB). US stations within 50 km of the box: **146**. Examples (ids as listed; ASOS/AWOS status not checked): USW00003927 (DAL-FTW), USW00013960 (DAL FAA), USW00013961 (FTW Meacham), USW00023007 (Childress), USW00023033 (Sweetwater), USW00013966 (Wichita Falls), USW00013910 (Dyess AFB), USW00013962 (Abilene Regional).
- **Period of record:** not in the station list. The inventory file `ghcnh-inventory.txt` gives monthly record counts (93 MB, not downloaded). Period: not found.
- **Note:** the page `.../hourly/` returned 404 for the directory index; the doc and list URLs above are the ones that work.

### NIST extreme wind (Lombardo / Peterka peak-gust database)

- **Page:** `https://itl.nist.gov/div898/winds/nistttu.htm`. Describes the peak gust database (NCDC TD-3210 summary-of-the-day records, extracted through 1990).
- **Texas stations on the page:** 3 — Victoria (WBAN 12912), Corpus Christi (WBAN 12924), Perrin (WBAN 13923). None is in the focus box. Lat/lon and years of record: not found on the page.
- The per-station files (`XXXXX.PKY` / `XXXXX.PKD`) are on a CD-ROM, not linked from the page.

---

## S0.4 SPC tornado database

- **Current file used:** `https://www.spc.noaa.gov/wcm/data/1950-2025_actual_tornadoes.csv` (9.0 MB, 2025 end year). The 1950-2024 file is 8.0 MB; the 2025 version is the current one.
- **Columns:** om, yr, mo, dy, date, time, tz, st, stf, stn, **mag** (F/EF rating, −9 = unknown), inj, fat, loss, closs, **slat, slon, elat, elon** (start and end coordinates), **len** (miles), **wid** (yards), ns, sn, sg, f1–f4, fc, edat, etime.
- **Tornado start point in the box** (32 ≤ slat ≤ 34.5, −101 ≤ slon ≤ −96; rows with 0.0 coordinates excluded):

| Period | Total | EF/F0 | EF/F1 | EF/F2 | EF/F3 | EF/F4 | unknown (−9) |
|---|---|---|---|---|---|---|---|
| 2007–2025 | 719 | 371 | 164 | 49 | 24 | 6 | 105 |
| 1995–2006 | 518 | 390 | 97 | 23 | 8 | 0 | 0 |

- Pre-2007 ratings are the F-scale as listed in the file. (Context: 1950–1994 in the box = 1,585.)
- The 1995–2006 and 2007–2025 counts use the same rule and the same box.

---

## S0.5 Lightning

- **GOES-16 GLM-L2-LCFA** (`s3://noaa-goes16/GLM-L2-LCFA/YYYY/DDD/HH/`): public, HTTPS listing works (200). Filenames `OR_GLM-L2-LCFA_G16_sYYYYDDDHHMMSSs_eYYYY…_c….nc`.
  - Sample hour 2023-001 00Z: **180 files, 68.07 MB** (mean about 378 KB per file). So **about 4,320 files and about 1.6 GB per day** (24 h × 68 MB, extrapolated from one hour).
  - Coverage: 2018-001 has no files; 2018-200 does. The first date is inside 2018 and was not pinned down.
  - GOES-19 bucket `noaa-goes19` also serves GLM (2026-300 has files).
  - Box cut: no. Files are full-disk netCDF.
- **NLDN:** not openly available. The only free routes found are (a) a real-time LDM feed for US colleges and universities via UAlbany under a Vaisala agreement, and (b) Vaisala's research-use request policy (students/faculty without a license; limited to 5 years and 700,000 km²). Terms for 2018 Texas data not confirmed.

---

## Summary table

| Item | Answer | Size for the box | Access | Notes |
|---|---|---|---|---|
| MYRORSS MESH (1998–2011) | Per-day, per-5-min sparse netCDF, 0.01° CONUS grid | Whole CONUS: 4.77 MB/day mean, about 24 GB total (estimate) | Public S3 `noaa-oar-myrorss-pds`, key `YYYY/MM/DD/MESH/00.25/` | No server-side cut; cut locally by pixel_x/pixel_y |
| MRMS MESH_Max_1440min, NOAA | First date 2020-10-14 | 56 MB per full day (2023-06-01), whole CONUS | Public S3 `noaa-mrms-pds`, `CONUS/MESH_Max_1440min_00.50/` | gzipped GRIB2, one message per file, no cut |
| MRMS MESH_Max_1440min, mtarchive | First date 2019-09-28 | About 27 MB for 47 files that day | `https://mtarchive.geol.iastate.edu/YYYY/MM/DD/mrms/ncep/MESH_Max_1440min/` | Earlier dates scanned are empty (not every day checked) |
| GridRad-Severe MESH (Zenodo 13887225) | 2010–2023, yearly tars, daily netCDF | 30.49 GB total; 1.5–4.15 GB per year | Zenodo API content URL per year | One year: yes. One region: no |
| Hourly GridRad MESH 1995–2017 (Murillo 2021) | Base GridRad hourly grid hosted at NCAR RDA ds841.0 (DOI 10.5065/D6NK3CR7); MESH product not found | not found | RDA / GDEX | Hosting of the MESH product: not found |
| ISD stations (box + 50 km) | 157 history rows; 67 ICAO-coded stations overlapping 2007–2025 | Not found (per-station data not downloaded) | `isd-history.csv` (2.9 MB) | Gust fields defined in ISD format doc; ASOS flag not in history |
| GHCNh | `wind_gust` (m/s) and `pres_wx_MW/AU/AW` present weather documented; 146 US stations within 50 km | Not found (per-station files not downloaded) | `.../hourly/doc/ghcnh_DOCUMENTATION.pdf`, `.../doc/ghcnh-station-list.txt` | Period of record in `ghcnh-inventory.txt` (93 MB, not fetched) |
| NIST extreme wind (Texas) | 3 TX stations: Victoria, Corpus Christi, Perrin | Not applicable | `https://itl.nist.gov/div898/winds/nistttu.htm` | None in focus box |
| SPC tornado CSV (1950-2025) | Start-point counts in box: 2007–2025 = 719 (EF0 371, EF1 164, EF2 49, EF3 24, EF4 6, unknown 105); 1995–2006 = 518 (F0 390, F1 97, F2 23, F3 8) | 9.0 MB file | `https://www.spc.noaa.gov/wcm/data/1950-2025_actual_tornadoes.csv` | 1995–2006 uses F-scale |
| GOES-16 GLM-L2-LCFA | About 378 KB per file, 180 files/hour, about 4,320 files/day (about 1.6 GB/day) | Full-disk, not per box | `s3://noaa-goes16/GLM-L2-LCFA/`, also `noaa-goes19` | Present by 2018-200, absent 2018-001 |
| NLDN | Not openly available | Not applicable | UAlbany LDM feed for US academic use; Vaisala research request | Terms for 2018 Texas not confirmed |
