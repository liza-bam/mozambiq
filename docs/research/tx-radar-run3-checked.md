# Radar hail hazard inputs (questions 10-14): statements of Deep Research run 3 checked at their sources

Date: 2026-12-13. Checked by: Sonnet agent, for review.

Scope: the claims of `docs/research/deep-research/tx-radar-run3-2026-12-13.md` (the report) that carry a number, a
date, a formula or a definition, in its TL;DR, Q10 to Q14 and summary table. Format and tags follow
`docs/research/tx-wind-run1-checked.md` and `docs/research/pv-fragility-run2-checked.md`; the earlier hail checks are
`docs/research/tx-hail-wind-checked.md` ("note 1": #n below means its numbered check) and `docs/reports/7a-*.md`.
The report is kept unedited. Its own labels map to ours: its **[P]** (read in primary) was re-checked and is
[S] only where we opened the source ourselves; its **[S]** (secondary) is [L] unless we opened the primary; **[NF]**
is not a claim, but where we found the thing the row says so.

Tags used per claim:

- **[S]** read in the primary text; a quote of at most 25 words and the URL are given (or the figure is given from the page read).
- **[S] in part**: the source holds some of the claim; the row says which.
- **[L]** lead: only from search, secondary text or abstract; not opened at its primary text.
- **[I]** inferred by us or by the report from other facts (arithmetic, reading across sources).
- **not confirmed** / **contradicted**: with what the source says.

Pages read are in the session scratch folder only. Pages read through the fetch tool (which summarises) are marked
"fetch". Wendt & Jirak 2021 was re-read from `crc-lab/local/papers/wendt-jirak-2021.pdf` (same text as the NOAA
repository copy, which returned HTTP 403 here). Nothing over 20 MB was downloaded.

Could not be opened (claims that rest on them stay [L]): Witt et al. 1998 (AMS, 403); the Murillo & Homeyer 2021
corrigendum (AMS 403; the UCAR "impacts" record behind a Cloudflare check); Williams et al. 2022 BAMS (AMS 403); the
WDTD/VLab MESH, SHI and MESH Tracks pages (403); the Murphy et al. 2023 GridRad-Severe paper (NOAA repository 403);
Punge et al. 2014 (Springer login redirect); Schlie et al. 2019 full text (Wiley 403; the abstract was read through
Crossref); Goda et al. 2025 and the HAMLET abstract (the abstract site redirected to a page that came back empty);
the Nextracker e-book (the fetch tool returned the PDF as binary; not read); the kWh Analytics 2024 case study page
(404). Proprietary model documents (Verisk, Moody's RMS, Aon) were not looked for.

## Counts

**113 numbered claims checked: 50 [S] (48 plus 2 where we found what the report called [NF]), 20 [S] in part, 27 [L],
12 [I], 2 not confirmed (#38, #55), 2 contradicted (#57, #71).** Of the [S] in part, the largest gaps are #17 (the
corrigendum was not opened) and #22 (holds only for the 2019 coefficients). The two contradicted items are both
absence claims that turned out false: a published MYRORSS list of missing days exists, and a MESH record for
GridRad-Severe exists on Zenodo. The report's own "[P] read in primary" labels held for Wendt & Jirak, Murillo et al.
2021, the VDE memo, the Xweather page and the kWh report; they did not hold for the 21,000-report count of Ortega
(the paper text does not give it), and its "[S] secondary" items for the AWS registry, the IEM page, the NSSL
tables, the DASH page and Ortega's skill scores were all opened here and are now [S].

## 1. Claims, tagged

### 1a. Q10: which MESH MRMS publishes

Sources read: Wendt & Jirak 2021 (WAF 36, 645-659; https://repository.library.noaa.gov/view/noaa/55032/noaa_55032_DS1.pdf),
Murillo & Homeyer 2019 (PMC8050948, https://pmc.ncbi.nlm.nih.gov/articles/PMC8050948/), Murillo, Homeyer & Allen 2021
(PMC8050942, https://pmc.ncbi.nlm.nih.gov/articles/PMC8050942/), NSSL pages, an NWS slide set.

| # | Claim in the report | Tag | What the source says |
| --- | --- | --- | --- |
| 1 | Operational MRMS MESH is still the Witt et al. (1998) MESH, not MESH75 or MESH95 | [S] to 2021 | Wendt & Jirak 2021 §1: "While the original Witt et al. (1998) MESH algorithm is currently used in the operational MESH product". The report's "NOAA's own product guide" half is [L] (VLab 403) |
| 2 | VLab MESH page "Latest Update: MRMS Version 10", only reference Witt 1998 | [L] | VLab returned HTTP 403 |
| 3 | No published change in any MRMS v12.x release | [S] in part | Absence of evidence. https://inside.nssl.noaa.gov/mrms/past-code-updates/ (fetch) lists 11.5.4 (17 May 2018), 11.6.1 (27 Nov 2018), 12.0 (14 Oct 2020), 12.1.0 (24 Feb 2021), 12.2.0 (22 Apr 2022), 12.2.6 (28 Nov 2023) and names v12.3 only as current "as of 5 August 2025"; no entry mentions MESH. The v12.0 post mentions only a dual-pol QPE and multi-sensor QPE. Same finding as note 1 #1 |
| 4 | MESH = 2.54 SHI^0.5 mm, quoted in the 2024 AMT C-band paper only [S] | [S] | Now read in a primary: Murillo & Homeyer 2019 §2: "resulting in the commonly used relation: MESH = 2.54 (SHI) 0.5" (eq. 6). Also an NWS slide ("MESH = 2.54(SHI)0.5", https://www.weather.gov/media/iln/research/2019_NWA_KC.pdf) and AMT 17, 6707 eq. 6. Witt 1998 itself still not opened. Stage R `gridrad.py` line 9 still says "from an NWS slide; Witt 1998 not opened" |
| 5 | Calibrated so that about 75% of observed sizes fall below the estimate | [S] | Wendt & Jirak §1: "the algorithm was designed to be an overforecast such that 75% of all observed hail sizes will fall below the radar estimate" |
| 6 | Calibrated only on Oklahoma and Florida events, none smaller than 19 mm | [S] | Wendt & Jirak: "only Oklahoma and Florida, none of which were smaller than 0.75 in." (about 19 mm) |
| 7 | Witt's fit used 147 reports | [S] | Murillo, Homeyer & Allen 2021: "empirically fit to the 75th percentile of 147 hail reports" |
| 8 | Resolution 0.01 deg, about 1.11 km by 1.01 km at 25 N and 0.73 km at 49 N, every 2 min (VLab) | [S] in part | The "about 1 km, updated every 2 min" part: Wendt & Jirak §2, "approximately 1-km spacing ... updated every 2 min". The 0.01 deg grid is what Stage R reads from the AWS files (own use) and the NSSL tables give "2-min". The lengths are our arithmetic (0.01 x 111.32 km x cos 25 deg = 1.009 km; cos 49 deg gives 0.730 km) [I]. The VLab wording itself is [L] |
| 9 | MRMS v12.0 operational 1330 UTC, 14 October 2020 | [S] | https://inside.nssl.noaa.gov/mrms/2020/10/mrms-v12-0-operational-at-the-nws/ (fetch): "became operational at the National Weather Service at 1330 UTC on 14 October 2020" |
| 10 | v12.1.0 on 24 Feb 2021 (VLab: 4 Feb 2021); v12.2.0 22 Apr 2022; v12.3 current from 5 Aug 2025 | [S] in part | Past-code-updates page: 24 February 2021, 22 April 2022, "as of 5 August 2025". The VLab date 4 February is [L] |
| 11 | v10 operational Oct 2014, v11 Dec 2016, v11.5 May 2018 | [S] in part | v11.5.4 on 17 May 2018 [S]; v10 and v11 dates not on the pages read. Note 1 #9 holds "29 Sep 2014" (NWS TIN 14-49) for v10 [S] |
| 12 | GRIB2 table (v12.2): MESH 209/3/28 at 2 min; MESHMax30/60min 29-30 at 2 min; MESHMax120/240/360/1440 31-34 at 30 min; units mm | [S] | https://www.nssl.noaa.gov/projects/mrms/operational/tables.php (fetch): table "current for MRMS Version 12.2", discipline 209 category 3, "MESH Hail Swath 1440-min" parameter 34, 30-min. Useful for Stage R: the 1440-min file is refreshed every 30 min, so a "12 UTC file" is only nominal |
| 13 | "MESH Tracks" page describes swaths as per-pixel maxima over the window | [L] | VLab 403 |

### 1b. Q10: MESH75 and MESH95

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 14 | Murillo & Homeyer 2019 sample: 30 severe days, 2013-2017, 10,650 tracked storms, 956 hail storms, 5,954 reports | [S] | Table 1 total row: "Total 10 650 (2212) 956 (5954)"; "The 30 severe weather days analyzed here". The 10,650 are all tracked storms, 2,212 of them severe. Dates in the table run 2013 to 2017 |
| 15 | One case (20 May 2013, 31.5-40 N, 93-99 W) and one 2015 case (6 May, 32.5-41.5 N, 95.5-100 W) overlap the focus box | [S] | Table 1: "20 May 2013 ... 31.5°-40.0°N, 93.0°-99.0°W"; "6 May 2015 ... 32.5°-41.5°N, 95.5°-100.0°W". Both overlap 32-34.5 N, 96-101 W |
| 16 | Author manuscript: MESH75 = 16.566 SHI^0.181, MESH95 = 17.270 SHI^0.272 | [S] | PMC8050948 §3c eqs. 15-16: "MESH 75 = 16.566 ( SHI ) 0.181 and MESH 95 = 17.270 ( SHI ) 0.272" |
| 17 | The coefficients used later, 15.096 SHI^0.206 and 22.157 SHI^0.212, come from the 2021 corrigendum (5,897 reports) | [S] in part | The numbers are in use: AMT 17, 6707 (2024) eqs. 7-8 give "MESH75 = 15.096 x SHI^0.206" and "MESH95 = 22.157 x SHI^0.212", cited to Murillo & Homeyer 2019 (https://amt.copernicus.org/articles/17/6707/2024/amt-17-6707-2024.pdf). The corrigendum exists: Crossref, JAMC 60(3), March 2021, doi 10.1175/JAMC-D-20-0271.1. Its text was not opened, so which set it calls "corrected" and the 5,897 count are [L]. A search snippet of the corrigendum record lists both sets and could not say which is which |
| 18 | Corrected sets nearly identical at low SHI; MESH75 at SHI 50 is 33.6 mm with either set | [I] checked | Our arithmetic: 16.566 x 50^0.181 = 33.6; 15.096 x 50^0.206 = 33.8. Holds to 0.2 mm |
| 19 | MESH95 at SHI 1000 about 113 mm (2019) versus about 96 mm (corrected) | [I] checked | Our arithmetic: 113.1 and 95.8 mm. Witt gives 80.3 mm and MESH75 57.8 / 62.6 mm |
| 20 | "Use the corrected set, verify against the corrigendum before production" | [I] | Reasonable but unverified, see #17. Note the 2019 manuscript is the PMC copy: if the corrigendum corrected eqs. 15-16, the PMC text we read is the pre-correction one |
| 21 | Peak-CSI severe thresholds about 29 mm (Witt), 40 mm (MESH75), 64 mm (MESH95); significant 47 mm (MESH75) and 83 mm (MESH95) | [S] | Murillo & Homeyer 2019: "an increase from 29 mm to 40 and 64 mm, respectively". Wendt & Jirak: "MESH75 ... best performance at 40 mm (47 mm) and MESH95 at 64 mm (83 mm) for severe (significant) hail" |
| 22 | All three thresholds correspond to essentially the same SHI, about 130 | [S] in part | Our arithmetic: Witt 29 mm = SHI 130.4; MESH75 40 mm = 130.4 and MESH95 64 mm = 123.5 with the **2019** coefficients; with the 15.096/22.157 set they are 113 and 149. So the claim holds for the 2019 set only. The thresholds belong to the coefficient set they were fitted with; mixing them is unsafe |
| 23 | Murillo, Homeyer & Allen 2021: GridRad hourly about 2 km, 1995-2017, 200,694 volumes kept, 930 removed (78% before 2006), MERRA-2, reports within 10 min, 80 x 80 km grid | [S] | PMC8050942: "200 694 hourly GridRad volumes are retained ... (930 out of 201 624 volumes had erroneous scans ..., 78% of which were found in years prior to 2006)"; MERRA-2 "for the 23-yr period"; reports "limited to +-10 min"; "80 km x 80 km grid". The "about 2 km, 1 km vertical" was not re-found in the pages read |
| 24 | MESH_Witt underestimates reported maxima; MESH75 matches except Central Plains; MESH95 best in Central Plains, high elsewhere | [S] | PMC8050942 §3: "MESH Witt broadly underestimates the reported hail sizes"; "MESH 75 better represents reported hail sizes in most areas excluding the Central Plains"; "MESH 95 provides more reliable estimates over the Central Plains, but generally is calibrated slightly high otherwise" |
| 25 | Applying the conventional 25.4 mm threshold to MESH75 or MESH95 gives 2-4 times more hail days than MESH_Witt | [S] in part | Fig. 5 caption: "the ranges in (b) and (c) are 2 and 4 times as large, respectively, as that seen in (a)": about 2x for MESH75 and 4x for MESH95, and a range, not a ratio of days. The text's "2-4 times more hail days per year" compares the conventional thresholds with the **max-skill** climatologies of the same formula |
| 26 | A 1 dB radar miscalibration can raise MESH by up to 20% (Warren et al. 2020) | [S] | PMC8050942: "may lead to an overestimate of MESH by up to 20% (Warren et al. 2020)"; 1 dB "commonly" reached by NEXRAD (OFCM 2005) |
| 27 | Table 1 max-CSI thresholds 35.56 / 41.91 / 63.25 mm; Witt entry inconsistent (1.14 in = 29 mm) | [S] | Table 1: "35.56 (1.14) 41.91 (1.65) 63.25 (2.49)". 1.14 in = 28.96 mm, so the Witt entry is inconsistent as the report says. Not in the report: the same table gives significant thresholds 45.72 / 50.55 / 76.71 mm, which differ from Wendt & Jirak's 47 (MESH75) and 83 (MESH95) (#21) |

### 1c. Q10: Wendt & Jirak 2021 (MRMS MESH 2012-2019)

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 28 | Lightning QC: MESH kept only if a flash within 40 km in the same hour | [S] | "Those MESH pixels that fall within 40 km of a detected flash during the same hour are included". Note 1 #2 |
| 29 | MESH above 127 mm discarded; 29 mm severe threshold; 80 km Lambert grid | [S] | "MESH values above 127 mm (5 in.) were removed"; "a 29 mm (1.14 in.) threshold was chosen based on ... Cintineo et al. (2012)"; "80-km LCC grid" |
| 30 | MESH gives 2-4 times more severe-hail hours than Storm Data, even in populated Plains; about 20 more hail hours a year over the High Plains | [S] | "estimated severe hail hours from the MESH can be 2-4 times greater than those estimated from Storm Data"; "MESH estimates on the order of 20 more hail hours per year across much of the High Plains" |
| 31 | MESH extends severe hail westward and southward toward the Big Bend | [S] | "a western extension of estimated severe hail hours into areas of low population density farther south-near the Big Bend region of Texas" |
| 32 | Reliability statements (25.4 mm: MESH75/95 more reliable; 25.4-50.8 mm: overestimate more; Witt has higher CSI at exactly 25.4 and 50.8 mm; all unreliable toward 101.6 mm) | [S] | §4: "At that threshold, both MESH75 and MESH95 more reliably predict hail size than MESHWitt, but ... more likely to overestimate hail size between 25.4 mm ... and 50.8 mm"; "MESHWitt has higher CSI than both MESH75 and MESH95 at the exact 25.4 mm ... and 50.8 mm"; "all formulations become less reliable" near 101.6 mm |
| 33 | About 30% of significant-hail reports at night versus about 40% of significant MESH | [S] | "approximately 30% of significant hail reports occurred during the nighttime while MESH showed around 40%" |
| 34 | MESH more accurate when several radars sample a storm (Ortega 2005, 2006) | [S] | "it will provide more accurate estimates when multiple radars are sampling a storm (Ortega et al. 2005, 2006)" |
| 35 | The SPC MESH archive 2012-2019 is not publicly documented | [S] in part | "there is no formal archive of the data. MESH data in this project were obtained by archiving the SPC operational MESH feed from NCEP with limited augmentation from NSSL and NCAR". That no public access exists is the report's own search result |

### 1d. Q10: Ortega 2018 (SHAVE verification of MRMS)

URL: https://ejssm.org/archives/wp-content/uploads/2021/09/vol13-1.pdf (PDF text read; this copy includes the reviewers' comments).

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 36 | MESH >= 30 mm best severe-hail discriminator: HSS 0.38, POD 0.6, POFD 0.18 | [S] | "MESH = 30 mm provides the best threshold with an HSS of 0.38"; "the probability of detection is expected to be 0.6 with a probability of false detection of 0.18" |
| 37 | RALA >= 55 dBZ best for hail of any size (HSS 0.42) | [S] | "RALA = 55 dBZ provides the best threshold with an HSS of 0.42" |
| 38 | More than 21,000 SHAVE reports | not confirmed | The paper text read gives no total of that size; the report took it from a third-party summary. Median spacing is [S]: "The median spacing between SHAVE reports is 1.72 km" (the conclusions give 1.74 km) |
| 39 | No MRMS product had skill for hail of 2 in or larger | [S] in part | Source: "None of the grids provided a good value for significant-severe hail, with all HSS values <0.20". Low skill, not zero |
| 40 | "MESH should not be used as a direct proxy for the actual hail size that fell" | [S] | Ortega's own conclusion: "exact values of MRMS MESH should not be used as a direct proxy for the actual hail size that fell". The report's attribution to a 2019 JAMC paper is a quotation of it |
| 41 | Cintineo et al. 2012: 21 mm <= MESH < 29 mm non-severe, >= 29 mm severe | [L] | Not opened. Wendt & Jirak cite Cintineo for the 29 mm choice [S] |
| 42 | Scarino et al. 2023 and a 2025 NASA manuscript: 1.5 in MESH95 (1 in MESH75) corresponds to about 0.75 in reported hail | [L] | Not opened |
| 43 | No published table of conditional quantiles or RMSE of reported size given MRMS MESH | [L] | An absence claim; not exhaustively checked. Stage R `convert.py` builds exactly this table from our own pairs |

### 1e. Q11: MYRORSS

Sources read: AWS registry (https://registry.opendata.aws/noaa-oar-myrorss-pds/, fetch), the OSF wiki through the OSF API
(https://api.osf.io/v2/wikis/wevbu/content/, project https://osf.io/9gzp2/), the NSSL 2015 poster
(https://www.nssl.noaa.gov/about/events/review2015/science/posters/Smith_NSSLReview2015_poster_MYRORSS.pdf), Crossref
for Schlie et al. The BAMS paper was not opened.

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 44 | April 1998 to December 2011, CONUS, 0.01 x 0.01 deg | [S] | Registry: "MYRORSS contains data from April 1998 through December 2011"; "The horizontal resolution is 0.01° by 0.01°". Our pull: first labelled day 1998-04-23 |
| 45 | Vertical spacing stretched from 250 m to 1000 m | [S] | Registry: lowest levels 250 m, top 1000 m. OSF: "vertical resolution of 0.25 km for 0.25 km - 3 km, 0.5 km for 3 km - 9km, 1 km for 9 km - 20km" |
| 46 | Timesteps about 5 min | [S] | Registry: "in general the temporal spacing is around 5-min"; OSF: "approximately 5 minutes". Each date is a convective day: "12 UTC on the date up to 12 UTC the following calendar date" |
| 47 | Environment from RUC analyses; reflectivity QC'd; manual QC on daily accumulations of hail-size and azimuthal-shear products | [S] | Registry (fetch): hourly model analyses from the Rapid Update Cycle; "Radar reflectivity was quality controlled to remove non-weather echoes"; manual QC from daily accumulations |
| 48 | S3 bucket `noaa-oar-myrorss-pds`, us-east-1, no AWS account needed | [S] | Registry: ARN `arn:aws:s3:::noaa-oar-myrorss-pds`, region us-east-1. Anonymous access is what Stage R's pull uses (own use) |
| 49 | DOIs 10.15763/DBS.CIMMS.MYRORSS and .DATA; licence "NOAA open data, with attribution requested" | [S] in part | Registry lists https://doi.org/10.15763/DBS.CIMMS.MYRORSS.DATA. Licence text: "NOAA data disseminated through NODD are open to the public and can be used as desired"; no attribution request was seen |
| 50 | Since March 2021 two trees (MYRORSS_Data, MYRORSS_Reorg_Data); products MESH (mm); MergerInputRadarsTable XML per timestep | [S] | OSF wiki: "March 2021 Update"; "MESH : Maximum Estimated Size of Hail, units: mm"; "MergerInputRadarsTable : These data are xml files and give information about the radars involved in the merger for the tilmestep". MergedReflectivityQC is "the most storage intensive product" |
| 51 | About 5 TB per processed year; processing took 1-1.5 months per year (legacy) and 1.5-2 (super-resolution) | [L] | BAMS 403; no other source read gives these |
| 52 | About 70 TB for 14 years | [I] | The report's own extrapolation of #51 |
| 53 | NSSL 2015 poster cites the 242 TB (compressed) NCDC Level-II input archive | [S] | Poster text: "NCDC NEXRAD radar data archive ... 242 TB (compressed)"; also "0.01 deg. Res.", "5 minute" |
| 54 | No published figure for the 2-D MESH volume | [S] (found) | Our own pull: 20.73 GB over the network for 1998-2011 (data card `docs/data-cards/radar/myrorss-mesh.md` in wt-radar; 7a estimated about 24 GB). The report's gap is filled by our measurement |
| 55 | MYRORSS MESH is the same SHI-based Witt formula as operational MRMS | not confirmed | The OSF page says MYRORSS uses "the Multi-Radar Multi-Sensor (MRMS) framework" and lists MESH; none of the pages read states the formula. The report cites an OSF snippet that does not say it. Stage R assumes it (see section 2) |
| 56 | No MYRORSS statement of MESH75 or MESH95 | [S] | None found in OSF or the registry |
| 57 | No published list of missing days, years or radar outages | contradicted | OSF wiki, "Missing MYRORSS Dates": "Due to missing Near Storm Environmental Data, the following dates are not in the MYRORSS database": 19980613, 19990116, 19990127, 19990829, 19991001, 20000101, 20000504, 20020417, 20040106 (nine). They are folder dates; our pull's empty days are exactly these nine (labelled one day later) plus the 111 label days 2 Jan to 22 Apr 1998 before the archive starts: 120 empty in all |
| 58 | Expect noisier pre-2006 years (GridRad experience, 78% of erroneous volumes before 2006) | [I] | The 78% is [S] (#23) but it is about GridRad hourly volumes, not MYRORSS |
| 59 | No published study of MYRORSS-to-MRMS homogeneity | [L] | An absence claim. Related, from the abstract of Schlie et al. 2019 (Crossref, https://doi.org/10.1002/joc.5805): "severe hail days decrease while severe hail outbreak days increase over the period 2000-2011", "a relatively short time-period": a within-era trend in MYRORSS itself |
| 60 | Discontinuities: RUC versus RAP/HRRR; 5 versus 2 min; legacy to super-resolution; dual-pol QC from about 2011-2013 | [I] | RUC [S] (#47). The rest are the report's reading, not a source statement |
| 61 | NSSL goal to "reproduce all MRMS products since 2011 ... using latest versions of algorithms from V12.2" | [L] | NWS "MRMS Deeper Dive" slides not opened |

### 1f. Q11-Q12: MRMS archives and open MESH for 2012-2019

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 62 | MRMS on AWS OpenData since October 2020, bucket `noaa-mrms-pds` | [S] | https://mesonet.agron.iastate.edu/archive/mrms.php (fetch): "Starting in October 2020, MRMS started to be archived at AWS OpenData". Note 1 #9 and 7a: first MESH_Max_1440min file 2020-10-14 |
| 63 | Iowa State MTArchive holds "a select number" of GRIB fields from October 2014 | [S] in part | Page: "a select number of MRMS grib fields", "back to October 2014 (NCEP implementation)". The date is true for other fields; not for MESH (next row) |
| 64 | Whether MESH and MESHMax are in MTArchive, and from when, was not verified | [S] (found) | We listed https://mtarchive.geol.iastate.edu/YYYY/MM/DD/mrms/ncep/ on 2026-12-13: 2014-10-15 (empty listing), 2015-06-01, 2016-05-20, 2017-05-10, 2018-05-20, 2019-05-20 hold QPE, PrecipRate, SeamlessHSR and similar but **no MESH folder**. `MESH/` is absent on 2019-08-15 and present on 2019-09-10; `MESH_Max_1440min/` is absent on 2019-09-27 and present on 2019-09-28. This confirms Stage R's 2019-09-28 start (note 1 #9, R6) and removes the report's "2014-2019 partially" |
| 65 | IEM is downsizing to a rolling 30 days; note dated 9 August 2026; "may reprocess the entire modern RADAR era"; older releases "had various bugs" | [S] in part | News 1481 "MRMS Archive Downsizing" (fetch), dated 2026-08-09: "may reprocess the entire modern RADAR era", "previous releases of the MRMS software, which had various bugs". The archive page's changelog gives 6 Aug 2026 and speaks of "the hourly zip files" with a 30-day cache. The news page says a 15 Sep 2026 update confirmed the scale-back will proceed. The news text speaks of the long-term archive of individual GRIB2 files; the changelog only of hourly zips. Which of these covers `mtarchive` is not stated. On 13 Dec 2026 the `mtarchive` MESH folders were still listed |
| 66 | SPC feed archive (2012-2019): no public access, DOI or licence | [L] | An absence claim; see #35 |
| 67 | GridRad-Severe: 0.02 deg, 5 min, about 100 severe days a year, 2010-2023, CC-BY, about 36.5 TB | [S] | DASH page (https://data.ucar.edu/dataset/gridrad-severe-three-dimensional-gridded-nexrad-wsr-88d-radar-data-for-severe-events, fetch): "0.021 degree"; begin 2010-01-21, end 2023-12-11; NetCDF4; CC BY 4.0; asset size 36,512,432 MB; "~100 of the most severe events in the US each year"; 5-minute volumes. Not in the report: dual-pol variables are absent for 2010-2012 |
| 68 | Domains report-centred, within 24-50 N, 125-66 W | [S] | DASH: 24.01 to 49.99 N, -124.99 to -66.01; "Domains vary per event" |
| 69 | Grid: 0.5 km vertical up to 7 km, 1 km to 22 km; fields Z, ZDR, KDP, rhoHV, spectrum width, azimuthal shear, divergence | [S] | arXiv 2310.09392 (secondary description of GridRad): "0.5 km vertical resolution up to 7 km above mean sea level and 1 km from 7 to 22 km". Fields from the DASH variable list |
| 70 | Paper scope about 100 severe days a year 2010-2019, more than 1.3 million tracked storms | [L] | Murphy et al. 2023 not opened (NOAA repository 403) |
| 71 | MESH is not a shipped variable of GridRad-Severe; compute SHI and MESH yourself from 3-D reflectivity with ERA5 or RAP | contradicted | The NCAR/DASH asset (36.5 TB, volumes) does not list MESH, as the report says. But Zenodo 13887225, "Maximum Expected Size of Hail (MESH) Retrievals for the GridRad-Severe Dataset (2010-2023)" (https://zenodo.org/api/records/13887225, published 2024-10-03, CC-BY 4.0), has 14 yearly tars, 1.5-4.15 GB each, 30.49 GB in all, "5-min radar volumes ... and MERRA-2 reanalysis", following Murillo & Homeyer 2019. This is what Stage R uses (7a, `gridrad.py`). The freezing-level source is MERRA-2, not ERA5 or RAP |
| 72 | Murillo/Homeyer climatology grids: no DOI or release found | [L] | Not searched again; 7a found the same (note: the Zenodo record above is the event-day retrievals, not the 23-year climatology) |
| 73 | TORUS 2019 MRMS MESH, 16 May to 19 June 2019, DOI 10.26023/KC1E-XVWV-QX10 | [L] | EOL page not opened |
| 74 | SWDI HSDA CSI 0.543 versus 0.324 for single-radar MESH (SHAVE handout) | [L] | Handout not opened |

### 1g. Q13: stochastic event sets

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 75 | No public source gives a numeric transposition domain or a stated orientation rule for hail swaths | [L] | An absence claim, not checkable. Our searches in the sources read found none either |
| 76 | Schlie et al. 2019: MYRORSS MESH 2000-2011, swaths as contiguous severe-MESH objects with major axis at least 15 km; outbreak days have more and longer swaths | [S] in part | Crossref abstract: "swaths (with a major-axis-length [MAL] of at least 15 km) on outbreak versus nonoutbreak days". "Contiguous severe-MESH objects" and "longer" are cut off or not in the abstract; full text not read |
| 77 | MeteoSwiss: 1 km grid, return values from resampling, return periods 2-100 yr | [S] in part | https://opendatadocs.meteoswiss.ch/c-climate-data/c5-radar-based-climate-data (fetch): "1 km-scale grid"; "return periods of 2, 5, 10, 20, 30, 50, 70 and 100 years"; "determined using a resampling approach". About 40,000 footprints, 2002-2020/21 and 3,000 synthetic years are not on this page: [L] (Kopp 2023, not opened) |
| 78 | HAMLET (KIT/Tokio Millennium Re): 5-min tracking, randomised length, width, orientation, diameter | [L] | Abstract not readable |
| 79 | Punge et al. 2014: 38,018 events, about 4,750 a year; extent-intensity relation preserved; elliptical footprints | [L] | Paper title and date [S] (Crossref: "A new physically based stochastic event catalog for hail in Europe", 2014); numbers not opened |
| 80 | Guy Carpenter G-CAT Europe; Schmidberger 2018 (TRACE3D 2005-2015, 10,000 years via Schmid 2024) | [L] | Not opened |
| 81 | AIR/Verisk US: macro- and micro-events, 10,000-year catalogue, about 260 severe days a year (230-280), orientation modelled | [L] | Vendor slides and blogs, not opened |
| 82 | Moody's RMS: more than 80,000 events, WDT swaths for 230 hail days 2001-2012, two hail classes | [L] | Not opened |
| 83 | PartnerRe: 100 versions of each day, 7,300 years, 80 million footprints; unadjusted set understates AEL by 30%, 25%, 43% | [L] | Not opened |
| 84 | Schmid et al. 2025/26: 330-year set, largest observed footprint 650 km2 | [L] | Not opened |
| 85 | Goda et al. 2025: Calgary 2020, 2021, 2024, MESHmax simulated along and off the swath centreline with spatial correlation | [L] | Abstract page came back empty |
| 86 | Recommendation: transpose within the 32-34.5 N band or shift domains of 100-200 km; preserve orientation | [I] | The report calls it a judgement call. Stage R's D0/D1/D2 (box, +1 deg, +2 deg: about 0, 110, 220 km) sit inside this range |

### 1h. Q14: lead time and stow

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 87 | VDE Americas / Wells Fargo memo TM240214-A, 14 Feb 2024; ROCC alert "30 minutes or less ahead"; up to 30 min to implement stow | [S] | https://www.vde.com/resource/blob/2302740/4deff2e307bc9e60c300db76ec070b51/hail-stow-tech-memo-pdf-data.pdf (text read): "ROCC staff will likely receive a hail alert 30 minutes or less ahead of an advancing storm"; remote operators "may need up to 30 minutes to fully implement defensive hail stow" |
| 88 | Alert radius at least 30 mi (48 km), up to 60 mi (97 km); storms up to 60 mph (97 km/h); some trackers take 15 min or more | [S] | "no less than 30 miles (48 km)"; "up to 60 miles (97 km)"; "A hailstorm can travel as fast as 60 mph (97 km/h) and some trackers take 15 minutes or more to reach hail stow after receipt of the command" |
| 89 | Maximum tilt 50-75 deg; ROCC takeover after about 2 min; 1 in (25 mm) minimum criterion; face east overnight; all-clear at least 30 min after last impact; one sensor per km2 | [S] | "maximum tilt angle (i.e., 50-75°)"; "(e.g., 2 minutes)"; "Use 1-in. (25-mm) hail events as a minimum remote alerting criterion"; "facing PV modules to the east"; "not less than 30 minutes"; "one hail sensor or system for each square kilometer" |
| 90 | Pre-emptive stow during NWS watches and warnings at a hail-prone Texas site costs 0.1% of annual revenue (kWh 2023) | [S] | Memo: "kWh Analytics estimates that preemptive hail stow during National Weather Service severe thunderstorm watches, warnings, and advisories would sacrifice only 0.1% of annual revenue" (a modelled figure, one site) |
| 91 | VDE in pv magazine USA, Jan 2025: tier 1 NWS watches and warnings; tier 2 storm within 30 mi with at least 30% probability of 0.75 in or larger; hold at least 1 h; required where the 100-year hail is 45 mm or larger | [S] in part | https://pv-magazine-usa.com/2025/01/22/actionable-insights-to-safeguard-solar-projects-from-hail-damage/ (fetch): "a storm is detected within 30 miles that has a >=30% probability of severe hail"; hold "at least one hour after either the last weather alert or the all-clear"; "return interval for >=45-mm hail" of 100 years or less. The 0.75 in qualifier was not in the page text returned. Added: a secondary trigger for severe-hail storms within 5 miles |
| 92 | Xweather validation (9 Nov 2026): 3,659 SPC severe-hail reports, Jan-Jun 2026, 30-mile buffer; POD 99.2 / 83.3 / 93.1%; mean lead 53 (13) / 50 (28) / 30 (15) min; at least 15 min: 95.9 / 72.2 / 76.6%; at least 30 min: 90.5 / 59.5 / 47.1%; at least 45 min: 82.9 / 45.2 / 16.6% (Xweather / MRMS MESH 1 in+ / NWS warnings) | [S] | https://www.xweather.com/blog/vaisala-xweather-forecasts-99-percent-of-severe-hail-events (fetch): every figure as listed; "Using a 30-mile buffer around each location". Vendor, not peer reviewed |
| 93 | No false-alarm ratio reported; lead time is measured against buffer entry, not hail onset at a plant; reports biased to populated areas | [S] in part | No false-alarm figure on the page [S]. What "lead time" is measured against is the report's reading [I] |
| 94 | NWS severe thunderstorm warning lead: 17.47 min isolated supercells, about 15 min lines, 11.24 pulse, 10.47 non-organised (Guillot 2007) | [S] | https://caps.ou.edu/reu/reu07/finalpapers/Guillot-finalpaper.pdf: "NWS method" lead times 17.47 (supercells), 14.91 (lines), 11.24 (pulse), 10.47 (non-organised); "hits only" values are higher (21.84, 21.91, 19.09, 19.24). An undergraduate project; the NWS method counts missed warnings as zero lead time |
| 95 | NWS Spokane: thunderstorm-warning lead "generally 30 minutes or less" | [S] | https://www.weather.gov/otx/NWS_Products_and_Criteria (fetch): "Lead-time for thunderstorm type events is generally 30 minutes or less." |
| 96 | NSSL: official lead time measured to the first report, which can inflate it | [L] | Page not opened |
| 97 | No 2015-2026 official NWS hail-specific lead statistic | [L] | An absence claim |
| 98 | Nextracker: up to 40 deg/min, defensive stow in 2 min or less, 60 or 75 deg, UPS, "four times faster" | [L] | E-book PDF not readable through the fetch tool. Vendor claim in any case |
| 99 | At 40 deg/min, 0 to 75 deg takes about 1.9 min | [I] | 75/40 = 1.875 min, on the unverified #98 rate |
| 100 | Arkansas check (Johnson County, April 2025): API polled about every 2 min, about 1 min to signal stow | [S] | kWh Resilient Power Report 2025, p. 9-10 (https://kwhanalytics.com/wp-content/uploads/2025/11/kWh-Analytics_Resilient_Power_Report_2025.pdf, text read): the system "queried the weather service APIs every 2 minutes" and "signaled hail stow activation within a minute of receiving a triggering alert" |
| 101 | Six storm systems within 30 mi in three days; nearest observed hail 4.4 mi; no false activations; minimum buffer 14.4 mi; 100% success | [S] in part | Same page: "six systems of severe thunderstorms generated hail within 30 miles"; "nearest hail observation only 4.4 miles"; "no false activations"; "minimum buffer ... was 14.4 miles"; headline "Confirms 100% Success". Caveat on the page: stow confirmed "using controller status as a proxy for in-field tracker position", so the 100% is a command-and-controller result |
| 102 | Fort Bend County, 15-16 Mar 2024: three plants stowed; damage limited to a small part of one plant with a pre-existing tracker motor issue | [S] | Same report: "isolated to a small portion of one PV power plant that did not achieve hail stow due to a pre-existing tracker motor issue" |
| 103 | VDE/pv magazine: motor issue left about 40 modules unstowed at Old 300; all stowed at 52 deg; hail 75-100 mm at Old 300 and Fighting Jays; about 2:30 a.m. | [S] in part | https://pv-magazine-usa.com/2025/01/08/texas-storms-show-industrys-solar-hail-defenses-work/ (fetch): "a tracker motor issue that left about 40 modules unstowed"; stowed at 52 deg; "75 to 100 mm hail on March 16"; "2:30 a.m. to 3:30 a.m. CDT". The page named no tracker maker for Cutlass I and II and gave no 270 MWp for Fighting Jays; no warning lead time appears on it (so our V4 line "warning ~1.5 h ahead" is still [L]) |
| 104 | Fighting Jays 270 MWp (VDE) versus 350 MW (developer to KHOU); stow status not established | [L] | Not opened (ecoportal article) |
| 105 | 13 MW Arkansas municipal project: Nextracker auto-stow to 60 deg, deductible cut 50%, no damage | [S] | kWh report p. 5-6: "upgraded system has stow capabilities up to 60 degrees"; "reduced deductibles by 50%"; "inspections revealed no damage" |
| 106 | NREL, Austin, Sept 2023: more than 11,000 PV systems in the hail path, 5.5% damaged | [S] | kWh report: "More than 11,000 PV systems were in the hail area ... yet only 5.5 % sustained" damage |
| 107 | kWh case study: 140 MW, $100 million North-Central Texas, 53 deg stow, stowed for over 90% of past hail events, 72% lower nat-cat rate | [L] | Case-study page 404; a search snippet gives the same figures. Self-reported, not peer reviewed. This is the only quantified stow rate in the report |
| 108 | Vaisala (Sept 2025) citing AXIS: $150,000/MW with successful stow versus $380,000/MW when stow failed | [S] | The AXIS page itself (https://axiscapital.foleon.com/thought-leadership/solarvshail/what-the-claims-data-is-telling-us, fetch): "a major or full failure of the tracker system resulted in an average gross claim amount of $380k/MW"; "A successful stow effort resulted in less than half of the average gross claim amount, at $150k/MW"; "open and closed solar PV hail claims, 2019-2025". Gross claim = PD + BI + DSU, no sample size given. The Vaisala release was not opened |
| 109 | kWh SRA 2025: hail is 73% of loss dollars, 6% of incidents (also "8% increase"); GCube average hail claim about USD 58.4 million, 54.21% of incurred cost | [S] in part | kWh report p. 9: "hail accounts for 6% of its solar project insurance claims by volume but roughly 73% of total dollar losses"; "GCube ... average solar hail claim expense is over $58 million". The "8% increase", 58.4 and 54.21% are [L] |
| 110 | Time budget: margin = lead - (2 min polling + 1 min signalling + 2 to over 15 min slew); a 48 km radius gives about 30 min at 97 km/h and 72 min at 40 km/h | [I] checked | Arithmetic: 48/97 h = 29.7 min; 48/40 h = 72 min. The 2 + 1 min come from #100, the 2 to 15+ from #98 [L] and #88 [S]. Alert latency of "about 3 min" is the sum of 2 + 1 |
| 111 | Stow success scenarios 0.8, 0.9, 0.98 | [I] | The report's own assumptions; 0.9 rests on #107 [L] |
| 112 | Radar geometry: KFWS covers the eastern third; west of 99 W MESH depends on KDYX, KSJT, KLBB with KFDR and KTLX at long range | [I] | The report's reading; Stage R has a NEXRAD site card (`nexrad-sites.md`) and computes range and beam height per pixel |
| 113 | SHI can be back-computed from Witt MESH as (MESH/2.54)^2, only for the unclipped raw 2-min field | [I] | Follows from #4; the 127 mm cap and the 19 mm floor in Stage R clip it |

## 2. Our own checks, Stage R and the report compared

Stage R is at `/Users/yuri/work/crc/wt-radar` (branch `hail/stage-r`, read only). Line numbers are of that checkout.

### 2a. Agreements

| Item | Report | Our checks / Stage R |
| --- | --- | --- |
| MESH is Witt, an upper-quantile (75%) index | #1, #5 | Requirements R1; note 1 #1; `convert.py` line 4; `algorithms.md` §39 |
| 127 mm cap | #29 | `pairs.py` line 34 and `swaths.py` line 6, "[S] Wendt & Jirak 2021 §3a" |
| 19 mm floor for swaths | #6 (Witt never fitted below 19 mm) | `algorithms.md` §40 (MESH >= 19 mm), `convert.py` 19-127 mm range |
| MRMS start dates: AWS Oct 2020; Iowa State MESH_Max_1440min from 2019-09-28 | #62-#64 | R6; `mrms.py`, `mrms_isu.py` lines 4-6; 7a. #64 gives a second, direct check |
| No homogeneous 2012-2019 MESH | report Q12 | 7a "leave 2012-2019 as a gap"; R6 |
| GridRad-Severe is event-day only: offsets, never frequency | #67 | R7; `gridrad.py` lines 3-6 |
| MYRORSS and GridRad-Severe sizes (about 24 GB / 30.5 GB) | #54, #71 | 7a: ~24 GB, 30.49 GB in all |
| Lightning confirmation too heavy to do | report suggests the rule, not the data | 7a/R-d: dropped; hook `pairs.lightning_ok` (`pairs.py` lines 18-20) |
| MESH-to-size is a conditional distribution, not a mean | Recommendation 1 | `algorithms.md` §39 (quantiles 0.1-0.9), R4 |
| Transposed swaths, orientation kept, domain sensitivity | #86 | `algorithms.md` §42, D0/D1/D2; reported effect 0.89-1.16x (report 7) |
| p_stow as a probability with scenarios | Recommendation 5 | V4; `stage_r.py` line 281 keeps v0's 0.8 as a placeholder |
| Fort Bend: stowed sites undamaged, damage tied to a motor fault | #102, #103 | V6 [S] note 1 #7 |

### 2b. Additions (new to our notes, or resolving an open item)

1. **Witt formula now has a primary source** (M&H 2019 eq. 6; #4). Stage R's comment (`gridrad.py` line 9) and note 1 #1 can cite it.
2. **MYRORSS missing dates are published** (#57), nine of them, and the nine plus the 111 pre-start days are exactly Stage R's 120 empty folders. Stage R's "120 empty, 8 failed" needs no further explanation of the empties.
3. **MTArchive has no MESH before 2019-09** (#64): the "partial Iowa State archive from October 2014" is no source of MESH for 2014-2019.
4. **A Zenodo MESH record exists for GridRad-Severe** (#71), which the report said did not exist; its environment is MERRA-2.
5. **GridRad-Severe has no dual-pol variables in 2010-2012** (#67): the 2010-2011 offset years are single-pol, like MYRORSS.
6. **MESH75/MESH95 thresholds belong to a coefficient set** (#22, #27): the 40 and 64 mm peak-CSI values go with the 2019 coefficients; Murillo et al. 2021 give 41.91 and 63.25 mm, and 50.55 and 76.71 mm for significant hail.
7. **Skill benchmarks for R4** (#36, #37, #39): MESH 30 mm HSS 0.38, POD 0.6, POFD 0.18 against dense SHAVE reports; HSS below 0.2 for hail of 50.8 mm and over.
8. **The 1440-min MRMS product is refreshed every 30 min** (#12); `mrms_isu.py` already handles irregular file times.
9. **Lead-time and stow evidence with sources** (#87-#108): none is a fleet statistic. The AXIS claim-cost ratio (150k/380k per MW, 0.39) is the only primary figure tied to stow outcome.
10. **IEM retention risk** (#65): an update of 15 Sep 2026 says the scale-back proceeds.

### 2c. Conflicts with Stage R's assumptions

| # | File and line | Assumption | What we found | Weight |
| --- | --- | --- | --- | --- |
| 1 | `src/crc_lab/radar/myrorss.py` line 6 ("Its MESH is the Witt et al. (1998) formula"); `cards.py` line 76 ("MESH by Witt et al. 1998"); `docs/algorithms.md` §40 era map | MYRORSS MESH equals the operational Witt MESH, so a quantile map to MRMS needs only a climatological offset | No source read states the MYRORSS MESH formula (#55). The report repeats the assumption from an OSF snippet that does not contain it. The era map and the GridRad bridge would absorb a formula difference only as a monotone change | High: it is the premise of R6 |
| 2 | `docs/algorithms.md` lines 854-861 (§38) and `daytime.py` lines 5-10 | Calibration pairs use daytime only (12-03 UTC, decision R-e); the fit is then applied to MESH at all hours of the 24-hour maximum | Wendt & Jirak: about 40% of significant MESH falls at night against about 30% of reports (#33). The Fort Bend hail (2:30-3:30 a.m. CDT = 07:30-08:30 UTC, #103) lies outside the fit window. Nothing in the sources says the MESH-to-size relation holds at night | Medium: needs a night check, see proposed R13 |
| 3 | `src/crc_lab/radar/mrms_isu.py` lines 2-9; `docs/data-sources.md` line 27 | Iowa State `mtarchive` keeps MESH_Max_1440min for 2019-09-28 to 2020-10-13 | Still listed on 2026-12-13, but IEM announced a scale-back (#65) and said it may reprocess its archive; older IEM releases "had various bugs". Stage R already pulled 363 of 382 days | Low now, high for a rebuild: keep the cached daily files and the manifest (R12 data card) |
| 4 | `src/crc_lab/radar/gridrad.py` lines 8-10; `docs/data-sources.md` line 29; `docs/data-cards/radar/radar-swath-catalogue.md` | The era table lists RUC for MYRORSS only | The GridRad-Severe MESH retrievals use MERRA-2 for the freezing level (#71), MRMS uses its own model analyses (RAP, later HRRR: [L]). Three different environment sources sit on the offset chain MYRORSS to GridRad to MRMS | Low to medium: record it in the era table |
| 5 | `docs/algorithms.md` lines 888-893 (§40): swath = 8-connected area of MESH >= 19 mm, at least 4 pixels | The library's "swath" is a 4-pixel object | Schlie et al. (the one US swath study the report found) counts swaths with major axis at least 15 km (#76). Our objects include much smaller ones, so counts per day are not comparable with Schlie's | Low |
| 6 | `src/crc_lab/radar/gridrad.py` lines 9-10 | GridRad's own MESH75 "kept beside" Witt MESH | Which coefficient set the Zenodo MESH75/MESH95 use is not stated on the record ("additional detail ... in Murillo & Homeyer, 2019"); the sets differ by up to 19% at SHI 1000 for MESH95 (#19) | Low: only matters if MESH75 is compared across sources |

No conflict was found with the 127 mm cap, the 19 mm floor, the AWS and Iowa State start dates, the 1440-min and 60-min products, the 6.2 MRMS years of frequency, or the choice not to concatenate eras.

## 3. Proposed changes (not applied; requirements and plan untouched)

Tags are those the new text would carry after this note.

| ID | Change | Reason and evidence |
| --- | --- | --- |
| R1 | Add the formula and calibration as [S]: MESH = 2.54 SHI^0.5 (mm), fitted to the 75th percentile of 147 reports from Oklahoma and Florida, none below 19 mm. Replace "NWS slide" as the formula source by Murillo & Homeyer 2019 eq. 6. Keep "no change found" as [S] in part; add the version dates (12.0 14 Oct 2020, 12.1.0 24 Feb 2021, 12.2.0 22 Apr 2022, 12.2.6 28 Nov 2023, 12.3 as of 5 Aug 2025) to the era table | #1, #4-#7, #3, #9, #10 |
| R1 (new sentence) | Any use of MESH75 or MESH95 names its coefficient set (16.566/0.181 and 17.270/0.272, or 15.096/0.206 and 22.157/0.212) and takes thresholds only from the paper that used that set. Which set is "corrected" stays [L] until the 2021 corrigendum is read | #16, #17, #22, #27 |
| R3 | Keep lightning out as decided (R-d), but say that it is a departure from Wendt & Jirak (40 km, same hour), that the 127 mm cap is [S] and the population mask carries the rest, and report the count of pixels removed by the cap | #28, #29 |
| R4 | Add benchmarks to the skill report: against dense SHAVE reports, MESH 30 mm gives HSS 0.38, POD 0.6, POFD 0.18 [S]; HSS stays below 0.2 for hail of 50.8 mm and over [S]. Report skill by class with counts and expect near-zero skill in the two top classes; compare with these numbers, noting that Storm Events is not SHAVE | #36, #37, #39 |
| R5 | Add "MESH gives 2-4 times the severe-hail hours of Storm Data, more in low-population cells" as [S] support for never tuning rural frequency to reports | #30 |
| R6 | Change the archive dates from [L] to [S]: AWS from October 2020 (v12.0 operational 14 Oct 2020); Iowa State `MESH_Max_1440min` from 2019-09-28 and instantaneous `MESH` from between 2019-08-15 and 2019-09-10; no MESH in `mtarchive` before that. Add for MYRORSS: April 1998 to December 2011, convective days 12 UTC to 12 UTC, nine documented missing folders, RUC environments [S]. Add the Witt-formula equivalence of MYRORSS as an open assumption [L], with a test: compare MYRORSS and MRMS daily maxima on a few matched storms, or ask NSSL. Add a column "freezing-level source" to the era table (RUC, MERRA-2, RAP/HRRR [L]) | #44-#47, #57, #62-#64, #55, #71 |
| R6 (risk) | Record that Iowa State is scaling back its archive; keep the pulled daily files under a manifest with checksums so a rebuild does not depend on the server | #65 |
| R7 | State that a Zenodo MESH record exists for GridRad-Severe (Witt MESH is still computed from SHI as in Stage R), that its environment is MERRA-2, that the 36.5 TB NCAR asset is a different (volume) product, and that 2010-2012 volumes have no dual-pol variables | #67, #71 |
| R7 (sensitivity) | Add a MYRORSS within-era check: Schlie et al. report fewer severe-hail days and more outbreak days over 2000-2011. Compare swath library shapes for 1998-2004 and 2005-2011 before pooling | #59 |
| R9 | Keep "the method is ours". Add that the report found no published hail transposition domain or orientation rule, and that published generators are either parametric (length, width, orientation, intensity resampled) or regime-conditioned resampling of observed footprints [L, except MeteoSwiss return-period method [S]]. D0/D1/D2 cover the 100-200 km range the report mentions; keep the orientation assumption flagged [I] | #75, #77, #86 |
| R10 | Add the report's third check as written in Stage R: reproduce held-out-year per-cell exceedance of 25, 38, 51 mm (leave-one-year-out within the 6.2 MRMS years) | Recommendation 4 of the report; `algorithms.md` §43 |
| R11 | Add "number of radars in the merger" for MYRORSS (MergerInputRadarsTable) as a column where available, because MESH is more accurate where several radars sample a storm [S]; say it is not available for MRMS | #34, #50 |
| R12 | Data-card fields: freezing-level source, archive retention status, licence wording ("NOAA data disseminated through NODD are open to the public"), and the missing-date list for MYRORSS | #47, #49, #57, #65 |
| R13 (new) | Night check: fit the MESH-to-size relation on the few night pairs available (or on hours 03-12 UTC reports) and compare with the daytime fit before applying the daytime conversion to all hours | Conflict 2; #33 |
| V4 | Replace "Fort Bend: warning ~1.5 h ahead [L]" by nothing until a source is read (the pv magazine page has no lead time). Give each factor its evidence: P(alert) from alert-service performance (vendor: POD 83-99% within a 30-mile buffer [S], not independent); lead time with the three published distributions (VDE "30 minutes or less" [S]; NWS warnings mean 30 (15) min, MRMS MESH 50 (28), Xweather 53 (13) at buffer entry, vendor [S]); rotation time 2 to 15+ min [S, VDE; vendor 2 min [L]] plus about 3 min polling and signalling [S, one site]; actuation from Johnson County 6 of 6 by controller status [S, proxy] and Fort Bend one plant with a motor fault of three [S]. Keep the factor values [P] with ranges. Do not cite 0.9 as sourced (the 90% figure is [L]) | #87-#108 |
| V4 (new row) | Add the AXIS claim-cost ratio (successful stow $150k/MW against $380k/MW for major or full tracker failure, gross of PD, BI and DSU, 2019-2025) as an outcome check on the damage ratio between stowed and unstowed cases, not as a parameter | #108 |
| V6 | Keep Fort Bend A and B; add the 52 deg stow at all three and the 2:30-3:30 a.m. CDT timing [S]; hail 75-100 mm at Old 300 and Fighting Jays [S]; tracker maker and Fighting Jays stow status stay [L] | #103, #104 |
| J2 | Add VDE's two-tier trigger [S in part] and the 5-mile secondary trigger as the case for "alert-driven stow"; add that the 13 MW Arkansas system "prioritize[s] hail stow over wind stow" [S, kWh p. 6] as one operator's rule | #91, #105 |
| J1, J3, J4 | No change from this report | The report does not touch the joint hail-gust event, tracker critical speeds or the 67 mph example |

## 4. What the report got right and wrong, in one paragraph

The core of Q10 holds against the primaries: Witt MESH is operational, was designed for 75%, from a small Oklahoma and
Florida sample with nothing under 19 mm, and Wendt & Jirak's and Ortega's numbers are quoted correctly (one reading of
Ortega's "no skill" is too strong, and the 21,000 report count is not in the paper). The MESH75/MESH95 coefficients are
real but the assignment of the second set to the corrigendum is not verified, and the report's "same SHI at all three
thresholds" holds only for the 2019 set. Q11 is right on the archive facts (AWS registry, IEM dates) but wrong that no
list of MYRORSS gaps exists, and silent on the Witt equivalence for MYRORSS. Q12 is wrong that MESH has to be computed
for GridRad-Severe (a Zenodo record has it, with MERRA-2), and the MTArchive question it left open is closed here.
Q13 is a literature survey, almost all [L]; its central finding is an absence, which we could not test. Q14 is mostly
vendor and consultant material; the VDE memo, the kWh/VDE Arkansas study and the Xweather table are read and quoted
correctly, the 90% stow rate and the 72% insurance figure are not independently sourced, and the AXIS claim-cost
ratio is the best primary number tied to stow outcome.
