# Texas convective wind and tornado: statements of Deep Research run 1 checked at their sources

Date: 2026-12-13. Checked by: Sonnet agent, for review.

Scope: the numbered claims of `docs/research/deep-research/tx-wind-run1-2026-12-13.md` (the report) that carry a
number, a date or a definition, in its TL;DR, Key Findings, Q1 to Q4 details and summary table. Format and tags
follow `docs/research/tx-hail-wind-checked.md` (the earlier note, "note 1" below). The report is kept unedited.
Its Google Drive folder and connector remarks (Key Findings 1 and 2, filing list) are ignored here: the folder
is empty and the OpenAlex, Consensus and SciSpace connectors were not available to it.

Tags used per claim:

- **[S]** read in the primary text; a quote of at most 25 words and the URL are given (or the figure is given from the page read).
- **[L]** lead: only from search, secondary text or abstract; not opened at its primary text.
- **not confirmed** / **contradicted**: with what the source says.

Pages read are in the session scratch folder only (nothing is kept in the repository). Papers already in
`crc-lab/local/papers/` (Edwards et al. 2018, Edwards et al. 2021, Lombardo et al. 2009) were re-read from there.
Pages read through the fetch tool (which summarises) are marked "fetch". Not opened: NIST TN 2242 (103 MB, over
the 20 MB limit; the download was started before its size was known and was deleted unread) and NIST SP 500-301
(42 MB, same; deleted unread). ASCE 7, Cook 2023 JWEIA, Lombardo 2012/2014, Lombardo & Zickar 2019 and the Iowa
2024 paper are paywalled; AMS pages returned HTTP 403.

## Counts

**93 numbered claims checked: 67 [S], 22 [L], 2 not confirmed, 1 contradicted, 1 [I].** Of the 67 [S], four
hold only in part (#3, values yes but the "Big Spring" identification is not in the paper; #6; #14; #22), and #54 carries a nuance in its row. The one contradicted item is a reading, not a number: Cook 2023's
"around 10%" is the share of false-positive culls that remove the peak, not the share of convective events.
The report's own summary labels ("read in primary") held for Simiu, TIN, the NIST page, Cook 2024, Edwards 2018,
Lincoln and Wurman; they did not hold for Edwards et al. 2021 (it was a snippet, now read) or Tirone (abstract).

## 1. Claims, tagged

### 1a. Simiu et al. (2003), J. Struct. Eng. 129(4), 427-439 (NIST copy, full text read)

URL: https://www.itl.nist.gov/div898/winds/pdf_files/J25.pdf

| # | Claim in the report | Tag | What the source says |
|---|---|---|---|
| 1 | San Angelo 44 m/s (98 mph), record 19 yr, SD 4 m/s (8 mph) | [S] | Superstation 99117 listing: "San Angelo [44(98),19,4(8)]". The report omits the other San Angelo record: "San Angelo [28(64),11,2(5)]", 11 years, anemometer height unknown for 1948-52 and 20-43 m for 1953-58 |
| 2 | Midland 43 m/s (96 mph), 19 yr, SD 3 (7) | [S] | "Midland [43(96),19,3(7)]" |
| 3 | "Webb (Big Spring)" 48 m/s (107 mph), 23 yr, SD 5 (10) | [S] for the values; "Big Spring" not in the paper | "Webb [48(107),23,5(10)]". The paper names Webb only; that Webb is the Big Spring station is not stated in it |
| 4 | Combined superstation 99117: 45 m/s (101 mph) | [S] | "45(101)" for the superstation, and "should be assigned a peak gust speed of about 45 m/s (100 mph) or more" |
| 5 | Waco 33 and 38 m/s (75, 85 mph); Austin 36 and 35 m/s (81, 78 mph) | [S] | Waco [33(75),17,3(6)] and [38(85),19,4(8)]; Austin [36(81),43,2(5)] and [35(78),20,3(6)]; superstations 99115 and 99114: 36 (80) each |
| 6 | ASCE 7 maps ASCE 7-95 to 7-05 gave 40 m/s (90 mph) for the area | [S] in part | "the ASCE 7 peak-gust map specifies a speed of 40 m/s (90 mph)". The paper (2003) names ASCE 7-95; "to 7-05" is not in it |
| 7 | Method-of-moments Gumbel fit to annual peak gusts, 3 s, 10 m, open terrain | [S] | "method of moments applied to the Extreme Value Type I distribution"; V50 = mean + 2.6 s; speeds "at 10 m elevation ... in open terrain" |
| 8 | DFW, Fort Worth, Abilene, Mineral Wells, Wichita Falls, Lubbock appear only as superstation members | [S] | Appendix Table 1: superstations 99120 to 99125 list them; no individual 50-year value is given for them |
| 9 | Values are commingled, 1990s-era data, mixed heights | [S] | Paper's own caveats on station records and elevations (San Angelo item above) |

### 1b. NWS TIN 02-30A and the IFWS primer

URL: https://www.weather.gov/media/asos/ASOS%20Implementation/IFWS_BelfordWS_comparison.pdf (PDF text read)

| # | Claim | Tag | Source |
|---|---|---|---|
| 10 | Date 10 March 2003 | [S] | Header: "TECHNICAL IMPLEMENTATION NOTICE 02-30A ... 420 PM EST MONDAY MARCH 10 2003" |
| 11 | Belfort 2000 stored the highest 5-s average each minute | [S] | "ASOS STORES THE HIGHEST 5-SECOND AVERAGE SPEED FOR THE PAST MINUTE" |
| 12 | Vaisala 425NWS sonic stores the highest 3-s running average | [S] | "THE HIGHEST 3-SECOND RUNNING AVERAGE SPEED IS STORED FOR GUST AND PEAK WIND PROCESSING" |
| 13 | Both use twenty-four 5-s averages for the 2-min mean; "more gusts and peak winds" | [S] | "WE CAN EXPECT TO SEE MORE GUSTS AND PEAK WINDS REPORTED WITH THE NEW SENSOR" |
| 14 | The notice is the change itself ("ASOS gusts changed ... under TIN 02-30A") | [S] in part | The notice says the programme "WILL SOON DEPLOY" the sensor; it gives no install dates. The report says the station dates were not retrieved, which is right |
| 15 | NWS primer: "0.33% of ASOS 5-second wind data is not processed"; 97% reduction | [S] | IFWS QC primer, https://www.weather.gov/media/asos/ASOS%20Implementation/IFWS%20QC%20Algorithm_primer.pdf: "0.33% of ASOS 5-second wind data is not processed ... in exchange for a 97% reduction in bogus wind observations" (a median loss of good data) |
| 16 | Cook quotes 0.033%, the primer says 0.33%: "conflict to note" | [S] | Cook 2024 and Cook 2023 both write 0.033%; the NWS primer writes 0.33%. The report's observation holds. Cook 2023 builds on 0.033% ("an order of magnitude greater than the 0.033%") |
| 17 | ASOS anemometers typically 33 ft or 27 ft (1998 User's Guide) | [L] | Search snippet; User's Guide copies not opened |

### 1c. NIST extreme wind database page and Lombardo et al. (2009)

URL: https://www.itl.nist.gov/div898/winds/NIST_TN/nist_tn.htm (HTML read in full); Lombardo et al. 2009 re-read from `local/papers/`.

| # | Claim | Tag | Source |
|---|---|---|---|
| 18 | Thunderstorm flags TSB/TSE/MW, plus TSRA and CB, window of 1.5 h either side | [S] | "involve specific times of thunderstorm beginning and ending ('TSB' and 'TSE') and manual weather reports ('MW')"; "'windowed' by 1.5 hr on either side"; "'TSRA' ... 'CB'" |
| 19 | Independence 0.5 day thunderstorm, 4 days non-thunderstorm | [S] | "separated by no less than 4 days and thunderstorm wind speeds ... by no less than 0.5 days" (agrees with note 1, #6) |
| 20 | Standardised to 10 m, z0 = 0.03 m, 3 s | [S] | "converted to standardized conditions z = 10 m, z0 = 0.03 m and t = 3 s" |
| 21 | 5-s to 3-s factor 1.03 (Durst) | [S] | "To convert from the 5-s ... to 3-s gust involves the use of the Durst curve. This factor, for open terrain, is 1.03" |
| 22 | "or 1.065" as an alternative 5-s to 3-s factor | [S] in part | The page gives 1.065 as the result of a different route (theoretical filtering formulation, Eq. 2): "the factor to convert from a 5-s block average gust ... and a 3-s moving average ... is 1.065, greater than the 1.03 using the Durst Curve". It is not a second Durst option |
| 23 | Reports above 110 kt discarded | [S] | "a complete discarding of all wind speeds greater than 110 knots (~127 mph)" |
| 24 | Power-law exponent 9.5 for open terrain | [S] | "9.5 for open terrain (Exposure C) in ASCE 7-10". The page says ASCE 7-10; the report's "7.0/9.5/11.5 and zg = 1,200/900/700 ft ... ASCE 7-16" is not on the page: [L] |
| 25 | Lombardo 2009: "significant number of high wind speeds occurred within the 30 min intervals preceding" thunderstorm beginnings, outflow boundaries | [S] | Lombardo et al. 2009, abstract: "within the 30 min intervals preceding reported thunderstorm beginnings, most likely associated with thunderstorm outflow boundaries" (three New York City-area ASOS stations) |
| 26 | Thunderstorm winds dominated long return periods at the New York stations | [L] | Secondary (ResearchGate abstract); not checked in the paper |

### 1d. SP 500-301, Lombardo 2012/2014, Lombardo & Zickar 2019, Iowa 2024

| # | Claim | Tag | Source |
|---|---|---|---|
| 27 | Poisson peaks-over-threshold model, thresholds may differ by wind type | [S] | NIST project page https://www.nist.gov/programs-projects/maps-non-hurricane-non-tornadic-extreme-wind-speeds-contiguous-united-states: "a two dimensional Poisson process for exceedances of a high threshold"; "thunderstorm and non-thunderstorm winds may have different thresholds" |
| 28 | Six parameters; 1,180 stations; MRI 10 to 100,000 yr; basis of ASCE 7-16 maps | [L] | PDF is 42 MB, not opened. The project page does not give these numbers |
| 29 | Lombardo 2012: about 50 West Texas Mesonet stations, thunderstorms dominate "at practically all MRIs", 31 m/s limit | [L] | Paywalled; abstract only through the report |
| 30 | Lombardo 2014: mixed distribution "on average" more conservative | [L] | Paywalled |
| 31 | Lombardo & Zickar 2019: 10 clusters, negative tail-length parameter in all | [L] | Paywalled |
| 32 | Iowa 2024 thunderstorm-type paper | [L] | Paywalled |
| 33 | German study: "up to 50 m/s for RV 50a" West Texas | [L] | The report itself marks it "secondary only, unverified" |

### 1e. Cook (2023) and Cook (2024), Meteorology (MDPI, open access, full text read)

URLs: https://www.mdpi.com/2674-0494/2/2/17 and https://www.mdpi.com/2674-0494/3/3/15

| # | Claim | Tag | Source |
|---|---|---|---|
| 34 | Cook 2023: QC introduced end of 2013 culls the peak gust in "around 10%" of convective events; 450 stations simulated on pre-2014 data | **contradicted** (reading) | The abstract does say "The peak gust is culled in around 10% of these events". The body is different: "only 10% of the culls result in an underestimate of the peak gust" and "the ~10% of simulated Test 10 false positives that cull the peak". Events potentially affected are 0.76% (Class 4) and 0.65% (Class 5) at the 6 kn threshold, 0.23% and 0.33% at 13 kn. So about 10% of the false-positive culls remove the peak, not 10% of convective events. The 450 stations are right [S] |
| 35 | Recovery impossible; floor each station's 50-year gust at the neighbour mean | [S] | Abstract: "the 50-year MRI gust speed at any given station is not less than the mean for nearby surrounding stations" |
| 36 | Cook 2024: 642 WMO category 1-2 stations, 2000-2023, 14,517,129 events of at least 20 kn | [S] | "642 well-exposed ASOS stations"; "peak gusts >= 20 kn ... comprising 14,517,129 events in total" |
| 37 | Five valid classes (Synoptic, Storm-burst, Front-down, Front-up, Thunderstorm); penultimate XIMIS; Gomes-Vickery mixture | [S] | Class list in Section 2.2; "sub-asymptotic, or penultimate, XIMIS model"; "Gomes and Vickery joint mixture model" |
| 38 | 700-year gusts "typically ~10% lower" than ASCE 7-22, "only ~2.5% lower at the maximum in the High Plains" | [S] | Abstract: "the V700 values appear typically ~10% lower but only ~2.5% lower at the maximum in the High Plains". The 2.5% is at the maximum "centered on Nebraska"; no North-Central Texas value is given |
| 39 | Recommendation: "expect convective-dominated values about 2.5-10% below code" for the plants | not confirmed | An extrapolation. 2.5% is the Nebraska maximum, not a typical value, and the paper gives no Texas figure. Say "about 10% below code on average nationally; 2.5% at the High Plains maximum" |
| 40 | No exposure correction to convective gusts: "no established procedure" | [S] | "No exposure corrections were made ... there is no established procedure applicable to the physical structure of a convective downburst" |
| 41 | Fetch O(1 km), shelter corrections for category 2 "typically <5%" | [S] | "likely to be O(1 km)"; "shelter corrections ... typically < 5% [10] and limited to a narrow range of directions" |
| 42 | QC relaxed in 2017; peak culled in 0.23% of frontal and 0.33% of isolated thunderstorm downbursts; about 1 kn on the 50-year MRI | [S] | "In 2017, the QC was relaxed ... 0.23% of frontal downbursts and 0.33% of isolated thunderstorm downbursts ... limited to about 1 kn for a 50-year MRI" |
| 43 | 2023 neural net 8% misclassification; trained on 9,014 events; refined network error below 5% | [S] | "misclassification rate of 8%"; "9014 gust events"; "prediction error is reduced to below 5%" (Cook adds this "may also be indicative of over-training") |
| 44 | ASOS 1-min data installed 2000-2007 at 864 locations | [S] | "installed between 2000 and 2007 at 864 locations" |
| 45 | Cook 2023 JWEIA 234:105330 (the classifier paper) | [L] | Paywalled; known only through Cook 2024 |

### 1f. Edwards, Allen & Carbin (2018), JAMC 57, 1825-1845 (SPC PDF, full text re-read)

| # | Claim | Tag | Source |
|---|---|---|---|
| 46 | 150,423 values: 15,148 MG, 35 measured sustained, 135,053 EG, 187 estimated sustained | [S] | "A total of 150 423 ... values remain ... encompassing 15 148 MGs, 35 MSs, 135 053 EGs, and 187 ESs". 135,053 + 187 = 135,240, the figure in note 1 #4 |
| 47 | EGs = 89.8% | [S] | Arithmetic (135,053 / 150,423 = 0.898); not printed. Note 1 gave 89.9% for 135,240 |
| 48 | 50-kt bin 54,229 against 366 at 51 kt | [S] | "contained 54 229 reports, compared to 366 51-kt" |
| 49 | 6.3% of EGs significant, 8.8% of MGs | [S] | "6.3% of EGs were significant, compared to 8.8% of MGs" |
| 50 | Official instruments 63.0% of MGs (ASOS 21.0, mesonet 25.5, AWOS 10.1); EG sources 22.15% law enforcement, 16.20% spotters, 16.51% emergency managers | [S] | Source tables, 10-yr columns |
| 51 | 0.38% of instrument gusts misfiled as estimates | [S] | "0.38% of" in section 3d |
| 52 | EG/MG 78:1 South Carolina; 3:1-4:1 Utah and Nevada; Oklahoma lowest of plains states (Oklahoma Mesonet) | [S] | "South Carolina ... 78:1 ratio of EGs to MGs"; "Oklahoma has the lowest EG/MG ratio of the plains states" |
| 53 | Texas EG/MG ratio only in Fig. 7, not extractable | not confirmed | Agreed: the text does not give a Texas ratio; Fig. 7 was not read as a figure. MG maxima at Dallas-Fort Worth and mesonet maxima in west Texas are in the text [S] |
| 54 | Agdas 1.25 factor, 60 mph perceived as 75; ×0.8; values below 73 mph disregarded; 93% of EGs below severe | [S] | "perceived winds can be multiplied by ~0.8"; "values <73 mph (32.6 m/s), or 126 474 data points (93% of all EGs), fall below severe limits"; "in situ estimated values <73 mph can be disregarded ... and all such estimates multiplied by 0.8". The 93% is the result of applying 0.8, as the report says. The 0.8 is applied to "all such estimates", not only "the rest" |
| 55 | ±5 mph uncertainty at the 73 mph threshold | [S] | Text reads "uncertainty of 65 mph" in the PDF text layer (an OCR-type garble of "±5"); the sense is the A12 interval at 73 mph |
| 56 | Miller et al. 2016 factor about 1.33 (non-convective) | [S] | "(~1.33) overestimation factor of M16" |
| 57 | Mobridge, SD, 10 Aug 2016: estimate 65 mph against measured 54 mph, factor 1.2 | [S] | "peak gust of 54 mph"; "estimated 65-mph"; "at a factor of 1.2" |
| 58 | Agdas et al. slope 1.311 (SE 0.054), quadratic term 0.0061 | [L] | Agdas et al. (PLOS ONE) not opened |

### 1g. Lincoln (2024), NWS CR Technical Attachment 24-01 (PDF read in full)

URL: https://www.weather.gov/media/crh/publications/TA/TA_2401.pdf

| # | Claim | Tag | Source |
|---|---|---|---|
| 59 | Seven Midwest states, 2000-2022; 58,397 filtered estimated reports | [S] | "dataset of 58,397 estimated wind reports was available"; MN, WI, MI, IA, IL, IN, MO |
| 60 | Matched within 15 min: 88, 335, 1,420, 7,176 at 0.5, 1, 2, 5 mile | [S] | Table 2. The text of section 2 says "4-mile" once; the table and figures say 5-mile |
| 61 | R-squared 0.05, 0.03, 0.02, 0.02 | [S] | "coefficient of determination (R2 = 0.05)" (0.5 mile), "R2 = 0.03" (1 mile), "R2 = 0.02" (2 mile and 5 mile) |
| 62 | An observed 50 mph gust "may have been estimated as any speed from approximately 40 mph to approximately 100 mph" | [S] | Same words in section 3.4 |
| 63 | Regression close to, or about one SD below, the Agdas mean curve; no single correction factor published | [S] | "slightly lower than ... and not outside of one standard deviation"; no factor given |

### 1h. Gallus/Tirone (ECSS 2023) and Tirone et al. (2024), BAMS 105, E623-E638

| # | Claim | Tag | Source |
|---|---|---|---|
| 64 | "roughly 90%" of Storm Events wind reports are estimates, 2007-2021 | [S] (fetch) | https://meetingorganizer.copernicus.org/ECSS2023/session/45774: "Roughly 90% of the thunderstorm wind reports" |
| 65 | "40% of the estimates" at exactly 50 kt against "only 13% of the measurements" | [S] (fetch) | Same page |
| 66 | Average probability for 50-kt reports: 57% estimated, 81% measured | [S] (fetch) | Same page |
| 67 | Trained on "roughly 20,000 measured reports during 2007-2017" | [S] (fetch) | Same page |
| 68 | BAMS: six ML models, 11 years of measured reports, AUC around 0.9, Brier around 0.1, best model stacked GLM | [S] | Abstract through the Crossref record of https://doi.org/10.1175/BAMS-D-22-0268.1: "AUC around 0.9 and a Brier score around 0.1"; "almost 90% of the database" are estimates |
| 69 | 2018 held out for testing; plus population density and elevation | [L] | Elevation and population density are in the abstract [S]; the 2018 hold-out is not in the abstract; paper not opened (AMS 403) |

### 1i. Edwards, Brooks & Cohn (2021), JAMC 60(10), 1465 ff. (SPC PDF, re-read)

| # | Claim | Tag | Source |
|---|---|---|---|
| 70 | Mean path width 89 to 151 m, F era 1995-2006 to EF era 2007-2018 | [S] | "Mean F to EF path width for all tornadoes increased from 89 to 151 m, a 170% increase" (12-yr bins). The report's "snippet, not re-confirmed" is now confirmed (agrees with note 1 #5) |
| 71 | By rating 40-68%, largest in EF1 | [S] | "increased across all bins, by 40%-68% from F to EF, with the largest percentage growth in EF1s" |
| 72 | "major and essentially stepwise expansion", further expansion within the EF era | [S] | Abstract: "stepwise expansion of tornadic path widths occurred immediately upon EF usage, and widths have expanded still farther within the EF era" |
| 73 | EF widths skew upward by about half a quartile | [S] | "skewed upward by about half a quartile relative to F-scale tornadoes, for the middle quartiles" |
| 74 | EF ratings replaced F in February 2007 | [S] | "February 2007 (LaDue and Ortega 2008)" |
| 75 | SPC width definition changed 1995 (mean to maximum) | [L] | From Brooks 2004, not opened in this pass |
| 76 | Agee & Childs 2014 adjusted pre-1995 widths upward; F2-over-F1 bias | [L] | Only cited inside Edwards et al. 2021; Agee & Childs not opened |

### 1j. Wurman et al. (2021) and the 2025 correction (PMC, read)

URLs: https://pmc.ncbi.nlm.nih.gov/articles/PMC8040662/ and https://pmc.ncbi.nlm.nih.gov/articles/PMC12519134/

| # | Claim | Tag | Source |
|---|---|---|---|
| 77 | 120 DOW tornadoes (<500 m ARL), 1995-2006; core sample May-June in TX, OK, KS, NE | [S] | "DOWs conducted ... 140 supercell tornadoes ... from 1995 to 2006"; filter "500 m (120 cases)"; "May and June ... Texas, Oklahoma, Kansas, and Nebraska" |
| 78 | Median Xd 449, 504, 254 m for the <500 m, Tier 1 and <60 m filters | [S] | "Median Xd for DOW-observed tornadoes are 449, 504, and 254 m". The paper lists the values in the order of Fig. 2 (A all <500 m, B Tier 1, C <60 m); it says the lowest is the <60 m case. The report's assignment follows that order |
| 79 | 10-15% exceed 1 km | [S] | "Median tornado diameter is 250 to 500 m, with 10 to 15% >1 km" |
| 80 | NWS median width below 100 m | [S] | "NWS reports median Xd < 100 m" |
| 81 | NWS ratings 1.2-1.5 EF categories (about 20 m/s) below DOW | [S] | "1.2 to 1.5 categories (~20 m/s) lower than DOW observations" |
| 82 | NWS width = maximum damage swath, Xd = maximum-wind ring; no damage-to-recorded ratio given | [S] | "NWS Xd are maximum widths of damage swaths, while DOW Xd ..." ; no ratio found in the text read (absence) |
| 83 | 2025 correction: sin(theta) becomes (1 - cos(theta)); median Vp 10 m/s, extreme 25 m/s | [S] | "sin(theta) should read (1-cos(theta))"; "The median Vp is 10 m/s ... with an extreme of 25 m/s" (PNAS 122, e2525962122) |
| 84 | The correction "does not affect the width statistics" | [I] | The correction text concerns V_gmax only and is silent on Xd; Xd is a radar-measured diameter, so unaffected is likely, but the correction does not say so |

### 1k. NIST TN 2242 and other tornado sources

| # | Claim | Tag | Source |
|---|---|---|---|
| 85 | TN 2242 abstract: EF, length, width, direction, speed; width ratios; 51 maps | [L] | PDF 103 MB, not opened. A search snippet repeats "51 tornado wind speed maps ... 8 target sizes ... 8 return periods from 300 to 10 million years" |
| 86 | Region 407 covers Oklahoma, Kansas, northern Texas, northern Louisiana | [L] | Only from a vendor page (Vayuh) quoting Table 7-3; not checked in TN 2242 |
| 87 | Table 3-19 "I0 9.2%, I1 26%", EF class unstated | [L] | NCSU thesis snippet; truncated, as the report says. Values must not be used |
| 88 | Tables 3-22 (damage width ratio) and 3-11 (counts per class) | [L] | Secondary |
| 89 | Standohar-Alfano & van de Lindt 2015; Fan & Pang 2019 quartile bins; Fricker et al. 2014; WCS 2021 county-warning-area paper | [L] | Not opened; the report marks them secondary |

### 1l. ASCE 7 and design-value claims

| # | Claim | Tag | Source |
|---|---|---|---|
| 90 | Dallas Risk Category II 105 mph (ASCE 7-16), 115 mph in 7-10 | [L] | IIBEC 2019 paper snippet; ASCE 7 paywalled |
| 91 | Commercial calculators 105-115 mph for DFW | [L] | Vendor pages, "mutually inconsistent" per the report |
| 92 | Hazard Tool printouts: 107 mph V700 gives 86-88 mph at 50 yr and 91-93 mph at 100 yr; DFW 50-yr 84-86 mph, 100-yr 89-91 mph | [L], and [I] for the DFW numbers | Printouts are from permit documents outside the box; the DFW figures are the report's own inference. Do not use as a parameter: query the ASCE 7 Hazard Tool |
| 93 | ASOS West Texas Mesonet 05103 anemometer at 10 m, "peak 3-second gust"; AWOS 5-s peak gust; WIND-Bench; Harper et al. 2010 factors for tropical cyclones | [L] | Snippets or secondary; not opened |


Open items the report leaves, unchanged by this check: nothing published for North-Central Texas thunderstorm
versus non-thunderstorm 50/100-year gusts; no period- or region-specific correction for estimated gusts; no
Texas or NWS-office tornado path statistics; TN 2242 tables 3-11, 3-19, 3-22 and 7-3 unread.

## 2. Against `tx-hail-wind-checked.md` (note 1)

- **Agrees.** Edwards et al. 2018 counts (135,053 EG + 187 estimated sustained = 135,240, note 1 #4) and the 1.25 / 0.8
  factor; Edwards, Brooks & Cohn 89 to 151 m and 40-68% (note 1 #5); NIST 0.5 day / 4 days and Durst 1.03 (note 1 #6).
- **Adds.** (a) 73 mph cut-off and the 93% below severe are now read at source, and the same paper says the 0.8
  applies to "all such estimates"; (b) Edwards 2018 gives no Texas ratio in text; Oklahoma has the lowest ratio of
  the plains states; (c) TIN 02-30A, Simiu 2003 and Cook 2023/2024 are new; (d) the NWS primer says 0.33% where Cook
  writes 0.033% (a discrepancy in Cook, not in the report); (e) 1.065 on the NIST page is a theoretical-formulation
  factor, not a second Durst choice; (f) Edwards 2021 confirms widths kept growing within the EF era (2016-18 more
  than twice 1995-97), which note 1 already used for T1/T2.
- **Contradicts.** Nothing in note 1. One refinement of note 1 #6: it said 1.065 "appears in a related note on the
  page"; the page's wording is given in row 22.
- **Different from the report's own claims.** Cook 2023 "10% of events" (row 34); "2.5-10% below code" for the plants
  (row 39).

## 3. Proposed changes (proposals only; requirements and plan are not edited)

Requirements `docs/requirements-hail-wind-v2.md`:

| ID | Proposal | Reason | Evidence |
| --- | --- | --- | --- |
| W1 | Keep 0.5 day / 4 days; add the thunderstorm flags (TSB/TSE/MW, TSRA, CB, window of 1.5 h) as the starting rule, and a 30-min pre-window test, since Lombardo 2009 found high winds in the 30 min before reported thunderstorm start | Gives a testable flag rule; the window is the database's choice | [S] rows 18, 19, 25 |
| W1 | Add: discard gusts above 110 kt; manual check above 60 kt | Database QC rule | [S] row 23 |
| W1 | Add a Cook-style QC test: ASOS gusts after the end of 2013 may be culled (peak in about 10% of false-positive culls; 0.23-0.33% of downbursts after 2017); floor each station's 50-year gust at the neighbour mean, and compare pre-2014 and post-2017 years | A known bias in ASOS peaks for convective events, effect about 1 kn at 50 yr | [S] rows 34, 35, 42; read "10%" as in row 34 |
| W2 | Keep 3 s, 10 m, open terrain, 1.03; state it applies to years before the sonic sensor; add a per-station break at the IFWS install date (dates not in the TIN: take from NWS ASOS pages or station metadata) | The notice gives the 5-s to 3-s change but no dates | [S] rows 10-14, 21 |
| W2 | Do not apply exposure or height corrections to convective gusts beyond a recorded shelter effect of about 5%; record per station | Cook: no established procedure, fetch O(1 km), shelter <5% | [S] rows 40, 41 |
| W2 | Do not use 1.065 as an alternative; if wanted, call it a sensitivity from the NIST theoretical route | Different derivation | [S] row 22 |
| W3 | Keep occurrence-only EGs and ×1/1.25 (= 0.8); state the 73 mph cut-off option as a sensitivity; say the 0.8 is a national, 2006-2015 factor from perception tests, with Lincoln's R-squared of 0.02-0.05 (Midwest) as the caveat; add Tirone's P(wind >= 50 kt) as an optional weight | The bulk factor is the only one published; no Texas figure | [S] rows 54, 59-63, 68; Texas ratio [not confirmed] row 53 |
| W3 | Compute the Texas EG/MG ratio and the 50-kt share ourselves from Storm Events in the box | Not in the text of any source read | row 53 |
| W4 | Keep GEV and Gumbel; no new evidence for the shape value -0.1. Add that Lombardo and Zickar's negative tail parameter is only a lead | Papers paywalled | [L] rows 29-31 |
| W4 | Add Cook 2024's penultimate XIMIS fit as a possible third family | He found it more reliable than GEV and GPD in his tests | [S] row 37 |
| W5 | Add Simiu et al. 2003 as a check: San Angelo 44 m/s (98 mph, 19 yr), Midland 43 (96), Webb 48 (107); 3-s, 10 m, open terrain, 50 yr, commingled Gumbel. Use as a rough check, not as a target (San Angelo has a second 11-yr record at 28 m/s and mixed anemometer heights). Add Cook 2024: about 10% below ASCE 7-22 at 700 yr nationally | First primary Texas 50-yr values in the repo | [S] rows 1-8, 38; the DFW/ASCE 7-16 numbers stay [L]/[I] (rows 90-92) |
| W5 | Add a step: query the ASCE 7-22 Hazard Tool at each plant (the report's recommendation) as the design anchor, outside the sources checked | The report's own advice; not a published number | [I] |
| T1 | Keep EF era (2007 onward); note that widths still grew within the EF era (2016-18 at over twice 1995-97) | Not stationary even in the EF era | [S] rows 70-73 |
| T2 | Keep Weibull by rating; add Wurman's DOW diameters (median 449-504 m; 254 m for <60 m) as an upper-bound sensitivity, not a replacement, with the definition note (max-wind ring against max damage swath) | Radar and damage widths differ in definition | [S] rows 77-82 |
| T2 | Do not take TN 2242 values (region 407, Tables 3-19, 3-22) into the spec until the tables are read in the PDF | Only secondary | [L] rows 85-88 |
| T3 | No change; if the width ratios of TN 2242 are wanted, they come after the manual read | | [L] |

Plan `docs/implementation-plan-hail-wind-v2.md`:

- **W.1:** add the Cook QC test and the IFWS break to the step; add the 110 kt discard.
- **W.2:** the "NIST check" row can use the Simiu values above as a first, rough check; SP 500-301 point values still need the maps read from the figures.
- **W.3:** add the Texas EG/MG ratio computation and the 73 mph / ×0.8 sensitivity; Tirone weight as optional.
- **T.1:** add Wurman DOW widths as sensitivity; rating-conditional Weibull stays.
- **S0 / stage 0 checks:** this note closes the [L] rows for W1, W2, W3 (once more), T1; W4, W5 (SP 500-301, Lombardo 2012/2014) remain [L]. A manual follow-up task: download and read TN 2242 Tables 3-11, 3-19, 3-22, 7-3 and SP 500-301 (both over 20 MB; to be fetched by Yuri or on a machine with disk).

## 4. Not covered

Google Drive folder and connectors (report Key Findings 1 and 2, filing list): ignored as instructed. Sources the report itself says were not read were not read here either, except where listed above.
