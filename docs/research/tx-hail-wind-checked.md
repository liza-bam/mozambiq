# Texas hail and wind plan: research statements checked at their sources

Date: 2026-12-13. Checked by: Sonnet agent, for review.

Scope: the nine statements of the [L] rows of `docs/requirements-hail-wind-v2.md` that set a
parameter, taken from `docs/research/deep-research/tx-hail-wind-methods-review-2026-12-13.md`
(the review). Each was checked against the primary source, not the review's summary of it. Verdicts
follow the convention of `docs/research/framework-comparison.md` §10: held, held in part, not held,
could not open.

**9 checked: 6 held, 3 held in part, 0 not held, 0 could not open.**

Some pages could not be opened and were replaced by another copy of the same source (AMS journal
pages and the WDTD page returned HTTP 403; the SPC and NOAA repository copies were read instead).
Witt et al. (1998) itself was not opened. Papers read are in `crc-lab/local/papers/` (git-ignored).
Where a page was read through the fetch tool, which summarises, that is said in the section.

## Summary

| # | Statement | Feeds | Verdict | Source read |
|---|---|---|---|---|
| 1 | Operational MRMS MESH is the Witt et al. 1998 formula, no change to MESH75/MESH95 | R1 | held in part | Wendt & Jirak 2021 §1, §2; NWS slide for the formula; MRMS release-note pages |
| 2 | Wendt & Jirak filters and findings (40 km lightning, 127 mm, 29 mm, 2–4×, 40% vs 30%) | R3, R1 | held | Wendt & Jirak 2021, WAF 36, §3a, §3b, §4a, §4b |
| 3 | Kopp et al. 2024 mask, daylight, 4 km upscaling, MESHS skill | R2, R3, R4 | held | Kopp et al. 2024, AMT 17, 4529–4552, §2.3, §2.6, §3, abstract |
| 4 | Edwards, Allen & Carbin 2018 counts and the 1.25 factor | W3 | held | JAMC 57(8), 1825–1845, abstract and §3 |
| 5 | Edwards, Brooks & Cohn 2021 widths 89 to 151 m, +40–68% | T1 | held | JAMC 60(10), 1465 ff., §4 |
| 6 | Lombardo et al. 2009: 0.5 day / 4 days, Durst 5-s to 3-s | W1, W2 | held in part | NIST database page (values); Lombardo et al. 2009 (method, other values) |
| 7 | kWh Analytics SRA 2025 figures and Fort Bend | V1, V2, V4, V5, V6 | held in part | SRA 2025 PDF pp. 6, 10, 11 |
| 8 | Previtali: tracker in hail stow must withstand 67 mph for 55–65 mm hail | J4 | held | VDE Americas copy of pv magazine USA part 2 |
| 9 | Archive starts: `noaa-mrms-pds` MESH_Max_1440min 2020-10-14; MRMS operational 29 Sep 2014 | R6 | held | S3 bucket listing; NWS TIN 14-49 Corrected |

Changes the requirements need, from the verdicts: cite the NIST database page, not the Lombardo
paper, for 0.5 day / 4 days and the Durst factor (W1, W2); read V2's "up to 48%" as percentage
points (36% to 84%), not a relative rise; R1 can say "unchanged as of Wendt & Jirak 2021, no change
found since", not "confirmed unchanged".

## 1. MESH is the Witt et al. (1998) formula; no change to MESH75/MESH95

Verdict: held in part. The 2021 statement holds. That the formula is unchanged since is an absence
of evidence in the notes read, not a positive statement.

- Wendt & Jirak 2021, WAF 36(2), 645–659, §1 (PDF, NOAA repository noaa_55032): "While the original
  Witt et al. (1998) MESH algorithm is currently used in the operational MESH product, new
  formulations have been developed to try to improve hail size estimates (see Murillo and Homeyer
  2019)." §2: MESH is "based on an exponential fit to the severe hail index (SHI; Witt et al.
  1998)"; "the algorithm was designed to be an overforecast such that 75% of all observed hail
  sizes will fall below the radar estimate"; formulated from "only Oklahoma and Florida, none of
  which were smaller than 0.75 in. (~19 mm)".
- The numeric formula is not printed in Wendt & Jirak. It is on an NWS Wilmington OH slide (2019
  NWA, https://www.weather.gov/media/iln/research/2019_NWA_KC.pdf): "MESH = 2.54(SHI)0.5". The
  review's formula is therefore right but secondary here; Witt et al. 1998 was not opened.
- Wendt & Jirak §4c: Murillo & Homeyer (2019) gave MESH75 and MESH95 as alternatives to MESHWitt.
  They are comparison fields in that paper, not the operational product.
- Release notes searched for a change to MESH, SHI, MESH75 or MESH95:
  - NSSL code updates and past-code-updates pages (https://inside.nssl.noaa.gov/mrms/code-updates/,
    .../past-code-updates/): versions 11.5.4 (2018-05-17), 11.6.1 (2018-11-27), 12.0 (2020-10-14),
    12.1.0 (2021-02-24), 12.2.0 (2022-04-22), 12.2.6 (2023-11-28), 12.3.0 (2025-08-05), 12.3.1
    (2026-02-04). No entry mentions MESH, SHI, hail swath or a hail algorithm (read through the
    fetch tool).
  - NCO SCN v12.1 supplemental (PDF read): lists MESH only in SBN product tables.
  - NWS v12.2 supplemental: no mention of MESH or hail (fetch tool).
  - NWS v12.3 supplemental: MESH appears only as a ProbSevere input; "There are no changes to the
    'probhail' section of ProbSevere features in this release."
  - Not found: separate notes for v12.2.1 to 12.2.5 and the v12.0 detail page (the page only says
    "a series of scientific advancements"). So a change in those builds is not excluded.

## 2. Wendt & Jirak 2021 filters and findings

Verdict: held. All five items are in the paper; the PDF text was read directly.

- NLDN: §3a: "Those MESH pixels that fall within 40 km of a detected flash during the same hour
  are included in this study." Flashes are quality-controlled cloud-to-ground NLDN data, hourly.
- Cap: §3a: "MESH values above 127 mm (5 in.) were removed as there is evidence to support those
  values being very rare and likely spurious."
- Severe threshold: §3b: "a 29 mm (1.14 in.) threshold was chosen" for severe hail in MESH.
- Frequency against Storm Data: §4a: "the estimated severe hail hours from the MESH can be 2–4
  times greater than those estimated from Storm Data", in plains areas of relatively high
  population; "In areas where population density is low, the differences can be even higher."
  "MESH significant hail hours are similarly 2–4 times larger".
- Night: §4b: "approximately 30% of significant hail reports occurred during the nighttime while
  MESH showed around 40%." This is for significant hail (not severe), as in R-row wording.

## 3. Kopp, Hering, Germann & Martius 2024

Verdict: held. Source: "Verification of weather-radar-based hail metrics with crowdsourced
observations from Switzerland", Atmos. Meas. Tech. 17, 4529–4552, https://doi.org/10.5194/amt-17-4529-2024,
https://amt.copernicus.org/articles/17/4529/2024/. Read through the fetch tool (first 100,000 of
157,510 characters); the EGUsphere PDF was too large to download.

- Population mask, §2.3: "we start by retaining only grid cells with more than 100 inhabitants"
  (1 km × 1 km radar grid, 2021 FSO GEOSTAT); a 3 km × 3 km morphological dilation; only
  contiguous areas of 200 km² or more kept; the result (Swiss100) covers 20,142 km². The paper says
  "more than 100", the requirements say "≥100"; no practical difference.
- Daylight, §2.3: daily maximum of the radar metric between 06:00 and 21:00 UTC; reports accepted
  if sent between 06:00 and 21:15 UTC; fewer than 6% of reports fall outside.
- Upscaling, §2.6 and §3.1: 4 km × 4 km maximum, chosen between wind-drift estimates (mostly
  below 4 km) and 4.3 km from Hohl et al. (2002).
- Skill, abstract: "For MESHS the highest CSI (0.25) and HSS (0.4) are obtained using a 2 cm
  threshold." The fetch tool also reported §3.2 as CSI 0.26 and HSS 0.41 for one filter
  combination (B19 + HRC 8 km/8 min); I did not read that section myself. FAR above 0.6 for MESHS
  was not checked in the text read. POH best: CSI 0.37, HSS 0.52 at 60%.
- Citation slip in the review: its source list entries 20 and 21 point to AMT 17, 407–422, which
  is a different paper ("Radar and environment-based hail damage estimates using machine learning",
  SHI matching within 4 km, best CSI at 40 mm). Kopp et al. is AMT 17, 4529–4552.

## 4. Edwards, Allen & Carbin 2018

Verdict: held. The percentage is arithmetic, not printed. Source: "Reliability and Climatological
Impacts of Convective Wind Estimations", JAMC 57(8), 1825–1845 (SPC copy,
https://origin-east-www-spc.woc.noaa.gov/publications/edwards/estdwind.pdf, read in full text).

- Abstract: "For the 10-yr period of 2006–15, 150 423 filtered convective-wind gust magnitudes are
  compared and analyzed, including 15 183 MGs and 135 240 EGs". 135,240 / 150,423 = 0.8991, so
  89.9%; the string "89.9" is not in the paper.
- Factor, §3: Agdas et al. (2012) "wind-chamber experiment on 76 in situ human subjects"; "Highest
  tested winds of 60 mph (27 m s-1) were perceived to be 75 mph (33.5 m s-1), an overestimate by
  1.25." The authors "use a rounded 1.25 perceived/actual (P/A) ratio for all estimates" and call
  it conservative. Applying 1/1.25 to EG magnitudes, as W3 does, follows the paper.

## 5. Edwards, Brooks & Cohn 2021

Verdict: held. Source: "Changes in Tornado Climatology Accompanying the Enhanced Fujita Scale",
JAMC 60(10), 1465 ff. (SPC copy, https://origin-east-www-spc.woc.noaa.gov/publications/edwards/f-ef.pdf,
read in full text).

- §4: "Mean F to EF path width for all tornadoes increased from 89 to 151 m, a 170% increase."
- §4: "Average path widths by rating increased across all bins, by 40%-68% from F to EF, with the
  largest percentage growth in EF1s."
- Context for T1: the paper uses a 24-year period (1995–2018) with constant width recording; widths
  rose "essentially stepwise" at the F to EF switch and also grew within the EF era (2016–18 widths
  over twice those of 1995–97 at every percentile). Using only 2007 onward is consistent, but the
  EF-era drift means width is not stationary even then; T2 should say so.

## 6. Lombardo et al. 2009: separation and Durst

Verdict: held in part. The values hold in the NIST database documentation built from the paper,
not in the paper.

- NIST, "Standardized extreme wind speed database for the United States",
  https://www.itl.nist.gov/div898/winds/NIST_TN/nist_tn.htm: "non-thunderstorm wind speeds with
  reduced statistical dependence were separated by no less than 4 days and thunderstorm wind speeds
  with reduced statistical independence by no less than 0.5 days." Durst: "To convert from the 5-s
  ... to 3-s gust involves the use of the Durst curve. This factor, for open terrain, is 1.03."
  The same page gives V(3s,0.03m,10m) = V(5s,0.03m,h)×[(h/10)^(1/α)]^(-1)×1.03 (1.065 appears in a
  related note on the page).
- Lombardo, Main & Simiu (2009), J. Wind Eng. Ind. Aerodyn. 97, 120–131 (PDF from the NIST page,
  read): the method is separation by a minimum interval Δt_min, applied separately to thunderstorm
  and non-thunderstorm winds. Its illustration uses 4 d for non-thunderstorm and 6 h for
  thunderstorm winds, and says "The values of the separation intervals used in Fig. 5 should not be
  taken as definitive recommendations." The paper does not contain 0.5 day or the Durst curve.
- Consequence: W1 and W2 should cite the NIST database page for 0.5 day / 4 days and 1.03, and say
  the intervals are the database's choice, to be tested per station.

## 7. kWh Analytics Solar Risk Assessment 2025

Verdict: held in part. Every number is in the report; two readings need care. Source:
https://kwhanalytics.com/wp-content/uploads/2025/06/Solar-Risk-Assessment-2025.pdf (24 pages; text
read from the PDF; page numbers are PDF pages).

- p. 6 (Reilly Fagan): "hail accounts for 73% of total financial losses despite representing only
  6% of loss incidents — an 8% increase from previous years." Held.
- p. 11 (Thompson and Sillerud, kWh Analytics and GroundWork): the elastic model "1/2 mv2 cos 2 θ
  underestimates the energy delivered to a sensor ... under angled impacts by up to 69% at 75°".
  Held. The impact is on a lab sensor; the report notes sensor and module dynamics differ.
- p. 11: "an increase in the probability of module breakage of up to 48% for 7.5cm (~3") hail when
  compared to the simple elastic model", with the example "a 2mm glass module has approximately a
  36% chance of breakage at 7.5cm hail under 40mph winds when stowing at 75°. When you include
  inelasticity ... approximately 84%." 84 − 36 = 48, so the "48%" is percentage points, not a
  relative rise (the relative rise would be 133%). V2 should say percentage points. The example
  assumes into-the-wind stow and uses RETC 2023 breakage probabilities.
- p. 11: GroundWork's "preliminary tests" on 3.2 mm/2 mm glass/glass found "withstanding around
  1.7x more impact energy than a 3.2mm glass/polymer backsheet module". Held, but preliminary and
  the report says "data collection and analysis are ongoing"; V5 should carry a range.
- p. 10, Fort Bend County, March 2024: "All hail stow angles were 52° and all projects have
  2.0-mm/2.0-mm dual glass panels." "The NWS issued a warning of golf-ball sized hail for this area
  at 3:30 p.m., about 1.5 hours before the first storms" (first storm about 5:00 p.m.). Held.
- Damage at Site C (radar-estimated 75–100 mm): "suffering only minor damage due to flying debris
  and a known tracker motor issue that prevented one set of rows from stowing properly"; "unstowed
  modules sustained hail damage, while stowed modules did not." Held in part: the damage was not
  only on rows left unstowed by the fault; flying debris is also named. Site A (40–50 mm) and
  Site B (50–75 mm) had no damage. V6's "undamaged up to 75 mm MESH" holds for sites A and B; Site
  C was at 75–100 mm with the debris damage above. The report also says radar tends to
  overestimate ground-level hail.
- The review's other statement here, "may overestimate the benefit of hail stow by 48% for ~3-in
  hail", is the report's headline on p. 11 and carries the same percentage-point ambiguity.

## 8. Previtali (VDE Americas), pv magazine USA

Verdict: held. Source: VDE Americas copy of the two-part article,
https://www.vde.com/en/vde-americas/newsroom/250115-pvmagazine-two-part-hail-article (read through
the fetch tool). Author Jon Previtali; part 2 of 2, section "Active storm management"; pv magazine
USA date 22 Jan 2025 (part 1 on 8 Jan; the VDE page is dated 15 Jan).

- "a tracker must be able to withstand 67-mph winds, after applying a safety factor, in hail stow
  position to resist 55- to 65-mm hail." It is given as an example from "a co-probability analysis
  of wind gust speed and hail size for Fort Bend County, Texas". The article does not tie it to
  one site; the review's listing of Cutlass I, Cutlass II and Old 300 belongs to the case study
  elsewhere in the article, not to this sentence. J4 should treat 67 mph as a county-level example,
  a check, not a parameter.

## 9. Archive start dates

Verdict: held.

- `noaa-mrms-pds` (S3 listing, https://noaa-mrms-pds.s3.amazonaws.com/): prefix
  `CONUS/MESH_Max_1440min_00.50/`, first date folder in the listing `20201014`; first object
  `MRMS_MESH_Max_1440min_00.50_20201014-002834.grib2.gz`. Listing is in key order, so no earlier
  date exists under that prefix. (The first file is at 00:28 UTC, before the v12.0 implementation
  at 13:30 UTC the same day, per NSSL; the start date equals the v12.0 date, 14 Oct 2020, which
  may be the reason.)
- Iowa State mtarchive (R6 says 2019-09-28): `2019/09/27/mrms/ncep/` has `MESH/` only;
  `2019/09/28/mrms/ncep/` has `MESH/` and `MESH_Max_1440min/`. Held for the first date; earlier
  dates were not scanned.
- MRMS operational date: NWS Technical Implementation Notice 14-49 Corrected, issued 2 Jul 2015
  (https://www.weather.gov/media/notification/tins/tin14-49mrms_ccb.pdf, PDF text read): "MRMS
  began operational production of gridded binary version two (GRIB2) formatted products on
  September 29, 2014." The notice's own subject is adding MRMS to the SBN and NOAAPort, effective
  8 July 2015; 29 Sep 2014 is production at NCEP, not distribution on the SBN.
