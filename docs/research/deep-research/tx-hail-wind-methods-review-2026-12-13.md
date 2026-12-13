# Hail and Convective-Wind Risk for Texas Utility-Scale PV: Methods and Data Review (2020–Dec 2026), Mapped to the crc-lab Plan

The radar-plus-reports hybrid you plan is consistent with current best practice, with one correction. Treat operational MRMS MESH, which is still the Witt et al. (1998) formula and built to over-forecast, as a biased upper-quantile index.\[1\] Calibrate it to ground size only where reporting is dense (Kopp et al.'s ≥100 inhabitants per 1-km cell, daylight only, 4 km × 4 km max-upscaling).\[2\] Then convert it through a quantile relationship rather than a point fit, because every published MESH–size comparison shows very wide spread.

## TL;DR
- **Hail hazard (R):** MRMS MESH (Witt 1998, unchanged in operations as of the latest confirmable source) yields 2–4× more severe-hail hours than Storm Data even in the populated Plains, overestimates small hail and underestimates ≥2-in hail. Fit a size conversion as a conditional distribution (quantiles), restricted to populated, daytime, lightning-confirmed cells. Bridge MYRORSS (Apr 1998–Dec 2011) to MRMS (Oct 2020→) with GridRad-Severe MESH (2010–2023, event days), and expect inhomogeneity across eras.
- **PV vulnerability (C/M):** Reilly Fagan's analysis in the kWh Analytics Solar Risk Assessment 2025 finds hail is 6% of solar loss incidents but 73% of dollar losses. Fort Bend (March 2024) is the best field evidence that a 52° stow on 2.0/2.0-mm glass-glass modules works. kWh Analytics and GroundWork Renewables (SRA 2025) report that physics-based elastic cos²θ stow models may overestimate the benefit of hail stow by 48% for ~3-in hail. Model p_stow explicitly (motor faults, lead time) and add an inelastic correction to pv_plant_hail_v0.
- **Wind (W):** In Edwards, Allen & Carbin (2018, JAMC 57(8)), 135,240 of 150,423 filtered 2006–2015 convective-gust magnitudes (89.9%) were estimated. Human estimates run about 1.25× high, per the Agdas et al. (2012) wind-chamber test that Edwards et al. apply. Use measured gusts (ASOS/GHCNh, Lombardo-type separation, 3-s/10-m standardisation) for intensity and reports only for occurrence. Use EF-era tornado records only: Edwards, Brooks & Cohn (2021) find mean path width rose from 89 to 151 m and widths by rating rose 40–68% at the F→EF switch. Size hail-stow capability against co-occurring gusts. Jon Previtali of VDE Americas (pv magazine USA, Jan 2025) says a tracker in hail stow must withstand 67-mph winds, after a safety factor, to resist 55–65 mm hail in Fort Bend County.

## 1. Executive summary

**State of the evidence.** Between 2020 and 2026, hail-risk research converged on hybrid systems. Radar proxies (MESH, POH/MESHS, ZDR columns, dual-pol CNNs) provide spatial completeness. Ground observations (Storm Data, crowdsourcing, insurance claims, hailpads/sensors) provide calibration. Bias handling is now explicit: population masks, daylight windows, report clustering, lightning confirmation and Bayesian reporting models.

**Most transferable methods.**
- **Swiss crowdsourced verification (Kopp et al. 2024):** population mask ≥100 inhabitants/km², ST-DBSCAN report filtering and 4 km max-upscaling. The best MESHS skill was only CSI 0.25 / HSS 0.40 at 2 cm, with FAR >0.6.\[2\]
- **US MESH–report comparisons:** Wendt & Jirak 2021 and Vasquez & Liu 2024.\[1\]\[3\]
- **Bayesian extreme-value hail-size return levels:** Das & Allen 2024 at CONUS scale.\[4\]
- **Stochastic event sets** from radar swaths plus environmental probabilities: RMS, AIR/Verisk, Punge et al., PartnerRe.\[5\]\[6\]\[7\]\[8\]

**Gaps in the US record.** There is no public, homogeneous, gridded CONUS MESH record for 2012–2019 except on GridRad-Severe event days and the SPC's internal archive.\[1\]\[9\]

**PV-specific evidence is mostly non-peer-reviewed.** It comes from kWh Analytics, VDE Americas, RETC, GroundWork, Kiwa PI Berlin and NREL technical reports, plus a few peer-reviewed lab and remote-sensing studies (Chakraborty et al. 2023; Perry et al. 2025). It is consistent on three points:
1. Hail dominates solar loss dollars.\[10\]
2. Thinner glass and larger modules increase vulnerability.\[10\]\[11\]
3. Steep stow works when it is achieved.\[10\]

It is not consistent on how much stow is worth.\[12\]

**Climate.** Projections point to fewer small and near-surface severe hail days in the southern and High Plains but more very large hail (≥4–4.5 cm) (Gensini et al. 2024; Raupach et al. 2021).\[13\]\[14\] For PV, which is broken mostly by large stones, this means risk does not fall even where hail-day counts do.

## 2. Part A — Decision support for the crc-lab plan

### A1. Cross-checking radar hail with reports and other observations (PRIORITY)

**Kopp, Hering, Germann & Martius (2024), Switzerland** [READ — EGUsphere preprint egusphere-2024-729; later published in AMT, 2024].\[2\] This is the template for "fit only where people are".
- **Population mask:** 100 m population data are aggregated to the 1 km radar grid and only cells with >100 inhabitants are kept. A 3 km × 3 km morphological dilation fills holes and allows for hail drift, and only contiguous areas ≥200 km² are retained. The result, "Swiss100", covers 20,142 km²; a 1,000 km² Zurich box is analysed separately.\[2\]
- **Time windows:** only 01 Aug 2020–15 Oct 2023, after the app's reporting function became easy to find. Only daylight radar maxima (06–21 UTC) and reports (06:00–21:15 UTC) are used, and only June–August, to exclude graupel and sleet.\[2\]
- **Report filtering:** de-duplication, Barras et al. (2019) suspicious-user filters, and removal of users sending more than 4 reports/day. Then either a ≥35 dBZ reflectivity check within 4 km/15 min (B19), or ST-DBSCAN clustering (EpsD/EpsT 8 km/8 min, 12/12 or 16/16, at least 5 reports per cluster). ST-DBSCAN is independent of the radar being verified.\[2\]
- **Verification:** daily maximum grids are max-upscaled over 1×1 to 10×10 km boxes. The authors argue hail drift beyond 5 km is physically unlikely and adopt 4 km × 4 km.\[2\]
- **POH results:** best CSI 0.37 and HSS 0.52 at the 60% threshold (Zurich), and optimum near 80% for Swiss100. FAR ranges 0.3–0.7, and POH is not calibrated as a probability.\[2\]
- **MESHS results:** best CSI 0.25 and HSS 0.40 at the 2 cm threshold, with FAR 0.6–0.85 across filters. Samples shrink rapidly with size: in the Zurich region, 1,722 reports for ≥2 cm, 296 for ≥3 cm, 75 for ≥4 cm and 20 for ≥6 cm.\[2\]
- **Data volume:** more than 250,000 app reports by Oct 2023, and the MeteoSwiss app reaches about 56% of the population.\[2\]

**Wendt & Jirak (2021, WAF 36, 645–659)**, US operational MRMS [READ].\[1\]
- **Data and filters:** 2012–2019 MRMS MESH from the SPC/NCEP feed. MESH pixels are kept only within 40 km of an NLDN cloud-to-ground flash in the same hour, and values above 127 mm are discarded as spurious.\[1\]
- **Thresholds:** severe is MESH ≥29 mm (Cintineo et al. 2012; Murillo & Homeyer 2019), close to Ortega's (2018) 30 mm. Significant uses 50.8 mm, though neither Cintineo nor Ortega found a skilful MESH threshold for significant hail.\[1\]
- **Method:** data are regridded to the 80 km SPC grid and smoothed with a Gaussian kernel (σ = 120 km in space; σ = 15 days or 2 h in time).\[1\]
- **Results:** MESH severe-hail hours are 2–4× Storm Data even in populated Plains areas, and higher still where population is sparse, with about 20 more hail hours per year across the High Plains. MESH places about 40% of significant hail at night versus about 30% for reports.\[1\]
- **Comparison of formulations:** CSI does not differ significantly between Witt, MESH75 and MESH95. Their best thresholds are MESH75 40/47 mm and MESH95 64/83 mm (severe/significant). MESH75 and MESH95 overestimate between 25.4 and 50.8 mm.\[1\]

**Vasquez & Liu (2024, MWR 152(10), 2323–2339)** [SEARCH/subagent snippet only — journal blocked]. They matched six years of reports, including crowdsourced small-hail reports, to MRMS features and ERA5.\[3\]\[15\]
- MESH overestimates small hail and underestimates significant hail. For ≥2-in hail, most regions are underestimated by 15–40 mm.\[16\]
- Bias is smallest in the eastern Central Plains and Midwest.\[16\]
- A correlation of r ≈ 0.54 with report size appears in snippets, but which radar feature it belongs to is unconfirmed.\[3\]
- To reduce population influence, reports are binned into 1.5° boxes with Gaussian interpolation.\[3\]

**Australia.**
- **Brook et al. (2021, JAMC, "HailTrack")** [SEARCH]: hailstone trajectories are modelled to shift radar swaths. Against SE-Queensland insurance claims, uncorrected MESH scored HSS 0.46 and the best damage threshold was MESH 46 mm.\[17\]
- **Brook et al. (2024, MWR 152)** [SEARCH]: the first national radar hail climatology from more than 50 radars, with a C-band reflectivity-bias correction. Secondary snippets disagree on which way C-band biases MESH; flagged as a conflict.\[18\]\[19\]
- **Ridder et al. (2024, AMT 17, 407–422)** [SEARCH]: more than 10 years of insurance and radar data feed a deep-network hail damage estimate (CSI 0.88, R² 0.79 against damage). It identifies environments where MESH is biased: low bias with low CAPE and moist mid-levels, high bias with high CAPE and dry air aloft.\[20\]\[21\]
- **"A Bayesian framework for the probabilistic interpretation of radar observations and severe hailstorm reports" (WAF 39(12), 2024; UNSW thesis lineage)** [SEARCH]: this calibrates MESH probabilistically while modelling the spatial bias of reports explicitly. It estimates 5.04 severe-hail days/yr per 10,000 km² (95% CI 4.16–6.41), versus 3.67 from insurance.\[22\]\[23\] Methodologically it is the closest published analogue to a report-bias-aware MESH calibration.

**Other ground truth.**
- **Automatic hail sensors** are used in Swiss verification (Kopp et al.).\[2\]
- **ZDR columns linked to crowdsourced reports** have been studied with population masks (arXiv 2410.10499, preprint — not peer-reviewed).\[24\]
- **French C-band dual-pol CNNs** were trained on crowdsourced plus observer plus hailpad truth (Forcadell et al. 2024, AMT 17, 6707).\[25\] MESH variables were the most important CNN features, with a MESH75 threshold near 30 mm.\[26\]\[27\]
- mPING and CoCoRaHS hailpad pairing with MRMS did not surface in this review's searches. Treat them as under-exploited rather than absent.

**Implications for the plan.**
1. Keep the populated-cell calibration but copy Kopp's mechanics on H3:
   - Use a population-density threshold of ~100/km² at ~1 km, plus dilation.
   - Restrict to daytime radar maxima and reports.
   - Verify on 4 km max-upscaled neighbourhoods.
   - Report CSI, HSS and FAR by size class, so the conversion's skill is documented.
2. Add the Wendt & Jirak filters: lightning confirmation within 40 km/1 h and a 127 mm cap.\[1\]
3. Fit the conversion as conditional quantiles (or a Bayesian model with a reporting-probability term, as in the 2024 WAF paper), not a mean regression. In the North-Central Texas box, the Dallas–Fort Worth urban core and its exurbs give enough populated cells, but expect ≥2-in samples to be thin.
4. In rural cells, do not use reports to tune frequency. Use them only to check that the converted size distribution is plausible.

### A2. Which MESH formulation does MRMS publish today?

- **Last firm evidence:** Wendt & Jirak (2021) state the original Witt et al. (1998) MESH "is currently used in the operational MESH product" [READ].\[1\] Its formula is MESH = 2.54·SHI^0.5 (mm). It was designed so that about 75% of observed sizes fall below it, and it was fit on a small Oklahoma/Florida sample with no hail under 19 mm.\[1\]\[26\]
- **No later change found:** this review found no NOAA/NSSL release note moving MRMS v12.x to MESH75 or MESH95. The status is "Witt, unchanged as far as can be verified", and it should be confirmed against MRMS release notes.
- **Murillo & Homeyer (2019, JAMC)** refits: MESH75 = 15.096·SHI^0.206 and MESH95 = 22.157·SHI^0.212. These were fit to the 75th/95th percentiles of about 5,900 reports from 2010 onward using GridRad. Formulas are as reproduced in Forcadell et al. 2024 [SEARCH].\[26\]\[28\]\[29\]
- **Caution:** Brook et al. warn that MESH is extremely sensitive to reflectivity bias. An SHI–MESH fit derived on smoothed GridRad reflectivity is therefore not directly transferable to the 1 km MRMS grid [SEARCH, arXiv 2306.12016].\[30\]
- **Published thresholds and spread:**
  - Severe: 29–30 mm (Witt MESH).\[1\]
  - MESH75/95 optima: 40/64 mm.\[1\]
  - Australian damage optimum: 46 mm.\[17\]
  - Swiss MESHS: FAR >0.6 at all sizes.\[2\]
  - US significant hail: underestimation of 15–40 mm.\[16\]

**Implications for the plan.**
- Do not apply MESH75 or MESH95 equations to MRMS-published MESH: the operational file stores Witt-MESH, not SHI.
- If you want M&H-type percentiles, either recompute SHI from 3-D reflectivity (heavy) or fit your own quantile mapping from Witt-MESH to report size in populated cells. The latter is what the plan already intends.
- Document the formulation per era, because MYRORSS MESH is also MRMS/Witt-based but built with RUC environments.

### A3. MYRORSS, MRMS archives and the 2012–2019 gap

**MYRORSS** (Williams, Ortega, Smith & Reinhart 2022, BAMS 103(3), E838–E854) [SEARCH; AWS registry read by subagent].\[31\]
- **Coverage:** April 1998–December 2011, built from WSR-88D Level-II data and 20 km RUC analyses run through the MRMS framework.\[32\]\[33\]
- **Grid:** 0.01° × 0.01°, with 31 vertical levels spaced 250 m near the surface, stretching to 1 km aloft. Time steps are irregular, about 5 min.\[32\]\[33\]
- **Products:** 3-D reflectivity, echo tops, MESH/SHI/POSH/VIL and two azimuthal-shear layers.\[32\]\[34\]
- **QC:** automated non-weather-echo removal plus manual QC using daily MESH and azimuthal-shear accumulations; days with bad data were reprocessed.\[32\]\[35\]
- **Access:** public S3 bucket noaa-oar-myrorss-pds (no sign-in, "no updates"). Documentation is on OSF (osf.io/9gzp2); data DOI 10.15763/DBS.CIMMS.MYRORSS.DATA.\[32\]
- **Not verified here:** file format and key layout (historically WDSS-II netCDF, often gzipped, but unconfirmed) and a list of gaps. Enumerate both with `aws s3 ls --no-sign-request` before committing.
- **No published joined record found:** no paper was found that stitches MYRORSS to the operational MRMS archive into a homogenised 1998–present MESH series.

**MRMS operational archives.**
- **Operational since:** MRMS GRIB2 products became operational on 29 Sep 2014 (NWS TIN 14-49). That notice lists MESH and MESH Tracks (60 and 1,440 min).\[36\]\[37\]\[38\]
- **AWS:** the noaa-mrms-pds MESH_Max_1440min archive begins 2020-10-14 [SEARCH, secondary repository notes]. The CONUS grid is 7000 × 3500 at 0.01°, as gzipped GRIB2.\[39\]\[40\]\[41\]
- **Iowa State (mtarchive):** holds MESH_Max_1440min every 30 min. One open-source project reports that this product starts 2019-09-28 there, which conflicts slightly with your Aug 2019 start; other MESH fields may start earlier, so verify.\[41\]\[42\]

**2012–2019 options.**
1. **GridRad-Severe** (Murphy, Homeyer & Allen 2023, MWR 151(9), 2257–2277) [SEARCH].\[43\]
   - About 100 of the most severe days per year, 2010–2019 in the paper and extended to 2023 on NCAR GDEX d841006.\[9\]\[44\]
   - 5-min volumes on a ~0.02° grid (48 points/degree); 0.5 km vertical spacing below 7 km and 1 km from 7–22 km; dual-pol from 2013.\[44\]\[45\]
   - More than 1.3 million tracked storms with matched reports.\[9\]
   - Companion MESH retrievals for 2010–2023 (Zenodo 13887225; 30.5 GB; MERRA-2 environments; Murillo & Homeyer 2019 method).\[46\]
   - Days are selected by report thresholds, so it is biased toward outbreak days and multicell/MCS modes.\[47\]\[48\]
2. **GridRad MESH 23-year climatology** (Murillo, Homeyer & Allen 2021, MWR) [SEARCH].\[29\]\[49\] It shows a long GridRad MESH series exists, but its public gridded availability was not verified.
3. **SPC internal MRMS MESH archive, 2012–2019** (used by Wendt & Jirak). This is not a public product, so request access.\[1\]

No "NSSL MESH reanalysis" for 2012–2019 was found.

**Implications for the plan.**
- Treat the record as three eras: MYRORSS 1998–2011 (single-pol, RUC); a 2012–2019 gap; and MRMS 2019/2020→ (dual-pol network, RAP/HRRR environments, different QC).
- Use the GridRad-Severe MESH overlap with MYRORSS (2010–2011) and with MRMS (2020–2023) to estimate era offsets in exceedance frequency at 25/50 mm.
- Quantile-map each era to MRMS before pooling.
- Fit the event-set frequency on MRMS only, and use MYRORSS mainly to enlarge the swath library (shapes and sizes) for transposition.

### A4. Stochastic hail event sets, transposition and return periods

**Industry models (non-peer-reviewed).**
- **RMS US/Canada SCS** (ECSS 2009 [SEARCH]): more than 80,000 stochastic events, combining 50+ years of reports with WDT-interpreted WSR-88D swaths. Later documentation cites radar swaths from 230 hail days in 2001–2012 and a Hail Damage Index comparing model events with radar and SPC observations [SEARCH, 2022 RMS presentation].\[5\]\[50\]
- **AIR (now Verisk)** (ECSS 2013 [SEARCH]): a 10,000-year day-by-day "macroevent" set with length/width/intensity distributions from radar and clustering of reports where radar is missing.\[6\]

**Peer-reviewed and preprint models.**
- **Europe:** Punge et al. (2014, Natural Hazards 73, 1625–1645) [SEARCH]. Satellite overshooting tops define 38,018 events, which are complemented by ESWD hailstone observations and simulated into more than 1 million events. Event extent and intensity correlation is preserved; this raises the frequency of long, large-hail events about 5× versus an uncorrelated sample.\[7\]
- **HAMLET / TRACE3D Germany** [SEARCH]: tracked radar cells are randomised in length, width, orientation and diameter.\[51\]\[52\]
- **Calgary, Canada** (Int. J. Disaster Risk Reduction, 2025) [SEARCH]: MESHmax is simulated along swath centrelines and off-centreline with spatial correlation. It hindcasts the 2020 event's insured loss and shows that spatial variability of MESHmax dominates loss uncertainty.\[53\]
- **Austria** (arXiv 2507.06429, preprint): a radar hail database with distributional neural networks inside a metastatistical extreme-value framework.\[54\]

**Trend-adjusted event set.** PartnerRe's European model [SEARCH; industry] combines ESSL daily hail probabilities for 1950–2022 with radar storm extents: 100 realisations per day, about 7,300 years and roughly 80 million footprints. It adjusts older years for trend; the unadjusted set underestimates annual expected loss by 30% (France), 25% (Germany) and 43% (Italy).\[8\]

**Return levels.** Das & Allen (2024, npj Natural Hazards 1, 47) [SEARCH; summarised by the authors in kWh SRA 2025, READ] fit Bayesian GEV hail-size models smoothed with Gaussian-process regression.\[4\]
- For 4,184 US utility PV plants within 0.25°, 100% have a 25-yr return level above 2 in and 64.12% above 3 in; 91.18% exceed 2 in at the 10-yr level.\[10\]
- The authors stress that these are areal (about 17 mi radius) rather than plant-point probabilities.\[10\]
- A follow-up, "An environmental approach to return levels for maximum hail size", is listed as conditionally accepted in MWR (2026).\[55\]

**No peer-reviewed hail transposition study found.** This review did not find a published RainyDay-style transposition of measured daily MESH swaths with explicit domain and orientation rules and validation. Your approach would be novel in the open literature, though conceptually close to RMS/AIR and the Calgary work.

**Implications for the plan.**
- **Transposition domain:** define it as a region homogeneous in MRMS severe-MESH frequency and environment. The 32–34.5°N box sits in a gradient between High Plains maxima and the Metroplex, so test sensitivity to domain extent.
- **Orientation:** preserve the observed orientation distribution rather than rotating freely; supercell swaths in N-Central Texas are predominantly SW→NE.
- **Validation:** check transposed-set point exceedance curves against (a) MRMS-only empirical rates at the plant scale, (b) Das & Allen areal return levels, and (c) report-based curves in populated cells.
- **Swath intensity:** add within-swath stochastic perturbation (Calgary-style) rather than treating MESH swaths as deterministic.

### A5. Hail and solar PV

**Loss data** [READ — kWh Analytics Solar Risk Assessment 2025; industry, not peer-reviewed].
- Hail is 73% of total financial losses but 6% of loss incidents, "an 8% increase from previous years".\[10\]\[56\]
- 19% of hail losses were in North Carolina.\[10\]
- 23% of sites had at least one partial loss; the average loss history is only about 4 years.\[10\]
- GCube reports an average solar hail claim of more than $58 million (via VDE/kWh 2025).\[57\]
- **Conflict:** a pv-magazine (Sept 2025) headline gives "1% of filed claims, over 50% of losses".\[58\] This is a different dataset and should not be mixed with the kWh figures.

**Fort Bend County, TX, March 2024** (VDE Americas in kWh SRA 2025) [READ].\[57\]
- **Storm 1:** 15 Mar, ~17:00, gusts to 51 mph, MESH 30–75 mm.\[10\]
- **Storm 2:** 16 Mar, ~02:30, gusts to 31 mph, MESH up to 100 mm.\[10\]
- **Outcomes:** Site A (40–50 mm MESH) had no damage. Site B (under construction, already stowed; 50–75 mm) had no damage. Site C (75–100 mm) had damage only on rows left unstowed by a motor fault (about 40 modules per press reports) plus debris.\[10\]\[57\]\[59\]\[60\]
- **Configuration:** all sites stowed at 52°, with 2.0/2.0-mm glass-glass modules.\[10\]\[60\]
- **Warning lead time:** the NWS issued a golf-ball hail warning about 1.5 h before the first storm.\[10\]
- **Recommendations:** hail stow where the return interval for ≥45 mm hail is under 100 yr (this area: 25–50 yr), with a two-tier alert at >25 mm (NWS plus a private service).\[10\]
- **Conflicts:**
  - VDE's newsroom calls the events "one-in-500-year", while the same authors give a 25–50 yr return interval for ≥45 mm.\[10\]\[57\]
  - A press piece claims 77° stow; the primary source says 52°.\[10\]\[56\]\[60\]
  - The neighbouring 350 MW Fighting Jays plant suffered thousands of broken modules; its claim "up to a $50M sublimit" is press-reported and unverified.\[56\]\[61\]\[62\]

**Stow physics** [READ, kWh/GroundWork, lab, non-peer-reviewed].
- The elastic ½mv²cos²θ model underestimates energy delivered to a sensor by up to 69% at 75° impact.\[10\]
- Correcting for inelasticity raises breakage probability for 7.5 cm hail by up to 48%. Example: 2 mm glass, 75° stow, 40 mph wind into the face: 36% → about 84%.\[10\]
- 3.2/2.0-mm glass-glass modules withstood about 1.7× the impact energy of 3.2-mm glass-backsheet modules.\[10\]
- Authors note momentum may be the better basis and that the sensor geometry is a limitation.\[10\]

**Glass and design.**
- **Chakraborty et al. 2023 (Renewable Energy)** [SEARCH]: tested 2.8, 3.2 and 4 mm front glass with 25–55 mm ice at 23–34 m/s.\[63\] Reported power loss was 21.8% (abstract highlights say 21.47%), 11.74% and 1.1% respectively, and the authors recommend ≥4 mm in hail-prone zones.\[64\]\[65\]\[66\]
- **NREL "Tough Break"** (NREL/TP-5K00-91695, Nov 2024) [SEARCH]: 2-mm heat-strengthened or tempered glass has lower surface compression, and size-L "floppy" modules and mounting raise breakage.\[67\]\[68\]
- **Perry et al. 2025** (Progress in Photovoltaics 33, 1012–1023) [SEARCH]: remote-sensing damage mapping. Newer module vintages are more hail-susceptible, and hail ≥60 mm gives "consistent" damage.\[69\]
- **Kiwa PI Berlin** (SRA 2025) [READ]:
  - Glass failures make up to 10% of identified failures.\[10\]
  - Field breakage rate was 1.2% across 55 MW at five sites, traced to frame/clamp tolerances.\[10\]
  - Surface compression measured 124 ± 8 MPa, against an industry norm of about 120 MPa.\[10\]
- **RETC PV Module Index 2024** [SEARCH]: more hail breakage as projects move into hail-prone regions.\[70\]

**Standards.**
- **IEC 61215-2 MQT 17:** baseline 25 mm at 23 m/s, pass if power loss <5%.\[71\]\[72\]
- **IEC TS 63397:2022** [SEARCH, standard preview]: hail pre-stress followed by MQT 20 (cyclic mechanical load), MQT 11 (thermal cycling) and related tests, measuring additional power loss versus control modules.\[63\] It uses the Swiss Hail Register classes.\[73\]
- **HW classes** (marketing source; verify): HW3 is 30 mm at 29.2 m/s, typically 2+2 mm glass-glass. HW4 is 40 mm at 27.5 m/s, 3.2-mm glass-foil. HW5 is 50 mm at 30.8 m/s, 3.2+2.0-mm glass-glass or 4-mm glass-foil.\[74\]
- **Reviews:** Technologies 13(10), 473 (2025) and Energy Reports (2026) [SEARCH].\[63\]\[64\]

**Implications for the plan.**
1. Re-express pv_plant_hail_v0 as breakage probability versus the effective normal impact quantity (energy or momentum), with an inelastic correction factor, for each glass class: 2.0/2.0, 3.2-glass-backsheet, 3.2/2.0, 4.0.
2. Make wind-driven impact angle explicit: hail falls with horizontal drift ≈ gust speed, so the incidence angle on a 52–60° stowed module depends on the wind's direction relative to the stow face.
3. Model p_stow as the product of (alert issued) × (lead time ≥ rotation time) × (actuation reliability).
   - Fort Bend gives one success/failure split: some rows failed on Site C.
   - The kWh database averages only about 4 years of history, so put a prior on actuation failure rather than assuming 1.0.
4. Use ≥60 mm as a field cross-check for "consistent damage" on modern modules.

### A6. Convective wind and tornado

**Report biases.**
- **Edwards, Allen & Carbin (2018, J. Appl. Meteor. Climatol. 57(8), 1825–1845)** [SEARCH]: since 2006 Storm Data separates measured (MG) from estimated (EG) gusts. Of 150,423 filtered 2006–2015 convective-gust magnitudes, 135,240 (89.9%) were EGs and 15,183 were MGs. Estimates cluster at 50 kt and at values ending in 5. Edwards et al. apply the 1.25 overestimate factor from Agdas et al.'s (2012) wind-chamber test of 76 people, in which 60 mph (27 m/s) winds were perceived as 75 mph (33.5 m/s). They call this factor conservative next to Miller et al.'s ≈1.33. After this bias reduction, only about 7% of EGs qualify as severe.
- **Miller et al. (2016)** [SEARCH]: humans overestimate gust factors by about a third.\[75\]
- **Bunkers et al. (2020, WAF; hail–wind ratios)** [SEARCH; attribution inferred from the NOAA repository record]: the estimated-to-measured ratio is about 9:1, highest in the East and lowest in the Plains.\[76\]
- **BAMS 105(3) (2024), "A machine learning approach to improve the usability of severe thunderstorm wind reports"** [SEARCH]: trained on measured reports from 2007–2017 to assign each estimated report a probability that it was truly severe.\[77\]\[78\]

**Separating convective from non-convective gusts.**
- **Lombardo et al. (2009), NIST database** [SEARCH]: ASOS thunderstorm flags define a time window. Independence separation is ≥4 days for synoptic and ≥0.5 day for thunderstorm peaks. 5-s ASOS gusts are converted to 3-s with the Durst curve.\[79\]
- **Later work** [SEARCH]:
  - Self-organising-map and CNN classifiers.\[80\]
  - Automated CONUS gust classification, with GEV shape ≈ −0.1 (so Gumbel is conservative).\[81\]
  - A k-means study of 400+ ASOS stations finding 10 thunderstorm-wind regions with negative tail parameters (J. Wind Eng. Ind. Aerodyn. 2019).\[82\]
  - An Iowa study (JWEIA 2024) showing MCSs dominate extreme convective gusts and that gust factor and duration differ by storm type.\[83\]\[84\]
- **ASOS peak gust vs radar outflow speed** (WAF 36(4), 2021) [SEARCH]: uses ASOS gusts only, explicitly avoiding estimated reports.\[85\]

**Tornado tracks.**
- **Edwards, Brooks & Cohn (2021, JAMC 60(10), 1465–1482)** [SEARCH]: mean path width rose from 89 to 151 m at the F→EF change. Widths by rating rose 40–68%, and lengths also increased. Weibull scale and shape grow with rating.
- **Strader et al. (2015, Meteorol. Appl.)** [SEARCH]: post-event surveys show EF2+ mean length 30.6 km and mean maximum width 785 m, larger than Storm Data's. Rating varies along and across the path.\[86\]
- **Elsner et al. (2014, PLOS ONE)** [SEARCH]: path length and width explain part of the rating variance (correlation of length with EF ≈ 0.55).\[87\]
- **2025 tornado-emergency study** (arXiv 2510.25011, preprint): longer tracks hit more damage indicators, inflating rating with length.\[88\]
- No N-Central-Texas-specific EF-along-path climatology was found.

**Single-axis tracker wind fragility.**
- **CPP Wind (Rohr et al. 2015)** [SEARCH]: most unsheltered trackers can gallop below 40 m/s if stowed flat.\[89\]
- **Enshaei et al. (2023, CPP)** [SEARCH]: critical wind speed (Ucr, defined at >30° peak-to-peak oscillation) follows a W-shaped curve versus tilt at low damping. It improves with torsional stiffness and damping.\[90\]
- **Martínez-García et al. (2021)** [SEARCH]: Ucr depends on inertia and aspect ratio.
- **Conflict on flat stow:**
  - An ISES SWC 2025 wind-tunnel study of Brametal's HexaTracker found the lowest Ucr at 0° and Ucr above 70 m/s at higher tilts.\[91\]
  - A 2024 SJTU aeroelastic study reports instability in the −45° to 45° range with higher Ucr at 0°.\[92\]
  - The differences are design-specific, so use vendor curves.
- **kWh 2025:** wind losses come from torsional galloping or liberated modules.\[10\]

**Joint hail–wind and stow conflict.**
- **VDE/Wells Fargo tech memo** [SEARCH]: hail stow should take precedence over wind stow where the manufacturer allows. Stow to the nearest maximum tilt, and avoid rotating through 0° ahead of a fast front. If stowing away from the wind is impossible, stow into the wind.\[93\]\[94\]
- **Jon Previtali (VDE Americas), pv magazine USA two-part series, Jan 2025** [SEARCH]: wind direction during hail is unpredictable. From co-probability analysis for Fort Bend County, "a tracker must be able to withstand 67-mph winds, after applying a safety factor, in hail stow position to resist 55- to 65-mm hail". The stowed sites in that analysis were Cutlass I, Cutlass II and Old 300.
- **Vendors** [SEARCH]:
  - Terrasmart sets a combined hail/wind stow of ±50° (1P) and ±60° (2P).\[95\]
  - Nextracker markets "360°" stow in any direction.\[96\]
  - Other trackers prioritise wind.\[97\]
  - Patents describe wind-dependent hail stow angles, e.g., a shallower angle near 40 mph wind.\[98\]

**Implications for the plan.**
1. Fit gust hazard from ASOS/GHCNh measured gusts with Lombardo separation and 3-s/10-m/open-terrain standardisation. Use Storm Events MG for spatial checks. Use EG only as occurrence, with magnitude scaled by about 0.8 (1/1.25) or by a probabilistic ML weighting.
2. For tornadoes, use EF-era tracks (2007→), sample widths and lengths from rating-conditional Weibulls, and assign EF sub-swaths along and across the path (inner core at maximum rating, outer zones lower) rather than the full path at maximum EF.
3. Build the joint (MESH, gust) distribution from MRMS swaths matched to ASOS gusts within ±30 min and ~20 km. Feed it into the stow-conflict model: P(damage | hail, gust, stow angle, wind direction, Ucr(tilt)).

## 3. Part B — State of the field (2020–2026)

### B1. Data sources

| Dataset | Coverage | Resolution | Access | Key caveats |
|---|---|---|---|---|
| NOAA MRMS MESH (Witt) incl. MESH_Max_60/1440min | Operational GRIB2 since 2014; AWS from 2020-10-14; Iowa State archive from ~2019 | 0.01° (~1 km), 2-min updates | AWS noaa-mrms-pds; mtarchive.geol.iastate.edu; NCEP real-time | Over-forecast by design; overestimates small and underestimates ≥2-in hail; needs lightning QC and a 127 mm cap |
| MYRORSS | Apr 1998–Dec 2011 | 0.01°, 31 levels, ~5 min | AWS noaa-oar-myrorss-pds; OSF docs | Pre-dual-pol; RUC environments; format and gaps to verify |
| GridRad-Severe (+ MESH retrievals) | 2010–2023, ~100 severe days/yr | ~0.02°, 0.5–1 km vertical, 5 min | NCAR GDEX d841006; Zenodo 13887225 | Event days only; MCS-skewed; MESH via Murillo & Homeyer 2019 |
| GridRad MESH climatology | ~23 yr (Murillo et al. 2021) | ~0.02° | Paper (PMC); public grid unverified | Different reflectivity smoothing from MRMS |
| NCEI Storm Events / SPC reports | Hail 1955→, wind 1955→, tornado 1950→; MG/EG flag since 2006 | Point/track | NCEI, SPC | Population and daylight bias, size quantisation; ~90% of wind estimated; F→EF discontinuity |
| ASOS/ISD/GHCNh gusts | Decades | Station | NCEI, IEM | 5-s vs 3-s; sparse; exposure; Lombardo separation needed |
| MeteoSwiss app crowdsourcing | 2015→ (>250,000 reports by 2023) | GPS point | Research use | Joke reports; category labels changed 2017/2021 |
| ESWD (ESSL) | Europe, decades | Point | ESSL | Reporting density varies by country (Hulton & Schultz 2024, NHESS) |
| Australian radar archive (50+ radars) | ~2000–2022 | ~1 km | BoM/research | C-band attenuation/bias correction needed |
| Insurance claims (Suncorp; Swiss building/car; kWh solar) | Varies | Address/site | Proprietary | Vulnerability thresholds filter out small hail; short histories |
| NREL DuraMAT Hail Forensics Database | 2024→ | Site | Crowd-sourced, via VDE/NREL/FM/CAC | Early; selection bias toward reported events |
| ERA5 / MERRA-2 / HRRR environments | 1940→ / 1980→ / 2014→ | 31 km / 50 km / 3 km | Public | Proxies give potential, not occurrence |

### B2. Methods by theme

- **Radar proxies:**
  - SHI-based MESH (Witt) with percentile refits (MESH75/95).
  - Echo-top methods: POH (Waldvogel/Foote) and MESHS (Treloar/Joe).\[2\]
  - Dual-pol signatures and ZDR columns.
  - Trajectory correction of swaths (HailTrack).\[99\]
  - C-band bias corrections (Brook et al.).\[19\]
- **Verification design (Kopp et al. 2024):** the field has moved from distance buffers of 10–15 km to explicit neighbourhood max-upscaling at 2–5 km. Report filtering independent of radar (ST-DBSCAN) and population/daylight masks are now standard.\[2\]
- **Bias-aware statistics:**
  - Bayesian joint models of radar and reports (WAF 2024; UNSW).\[22\]\[23\]
  - Bayesian GEV with Gaussian-process smoothing (Das & Allen 2024).\[4\]
  - Environmental-proxy models: Allen & Tippett-type, and XGBoost on ERA5 trained on more than 120,000 US/EU/AU reports (Prein et al. 2026).\[100\]
- **Impact functions:** open-source radar-based damage models for buildings and cars (Schmid et al. 2024, NHESS 24, 847–872, CLIMADA-based) and crop footprints (Portmann et al. 2024, NHESS 24, 2541–2558) [SEARCH].\[101\]\[102\] MESHS-calibrated building and car functions showed FAR similar to Kopp's.\[2\]
- **Event sets:** radar-swath libraries plus stochastic perturbation (RMS, AIR, Calgary); satellite overshooting-top catalogues (Punge); reanalysis probability × radar extent (PartnerRe).\[5\]\[6\]\[7\]\[8\]\[53\]

### B3. Machine learning

- **Detection and sizing:**
  - CNNs on French C-band dual-pol radar (Forcadell et al. 2024, AMT).\[25\]\[27\]\[103\]
  - Deep hail-damage estimates from radar plus environment (Ridder et al. 2024, AMT).\[21\]
  - A satellite-plus-reanalysis deep network for severe-hail likelihood (Scarino et al. 2023).\[104\]
  - An MRMS swath-based ML hail climatology from MYRORSS (Williams, OU, work in progress). Its ML size predictions show spread similar to MESH itself.\[105\]
- **Nowcasting:**
  - 3-D U-Nets combining WoFS, lightning and radar (Schmidt et al. 2024, WAF).\[106\]
  - Next-hour hail from NWP via U-Nets (2022).\[107\]
  - MeteoSwiss multi-hazard deep learning (Leinonen et al. 2023, GRL 50(8); 2024 NHESS 24, 133–144).\[108\]
  - Diffusion-model hail nowcasting (arXiv 2503.22724) and input-ablation studies (arXiv 2609.04427).\[109\] Both are preprints and not peer-reviewed.
- **Climate and statistical ML:** XGBoost proxies diverge from physically based convection-permitting projections over Europe (Prein et al. 2026, npj Natural Hazards 3, 58), which is a warning against using ML proxies for trend attribution.\[101\]
- **Lesson:** ML improves discrimination, but no ML size estimator has yet removed the large intrinsic spread between radar and ground maximum size.

### B4. Climate trends and projections

- **Raupach et al. (2021, Nat. Rev. Earth Environ. 2, 213–226)** [SEARCH]: severity is expected to rise in most regions. Frequency changes are regionally mixed because melting-level rise opposes greater instability, and observations are too short and inhomogeneous for robust trends.\[13\]\[110\]
- **Gensini et al. (2024, npj Clim. Atmos. Sci. 7, 185)** [SEARCH], using convection-permitting WRF with HAILCAST-type diagnostics:
  - Near-surface severe hail days fall by 2–4 per year in the High Plains, mostly in summer.\[14\]
  - Near-surface hail of 1.5–3.5 cm decreases, while ≥4.5 cm increases, with an inflection at 4–4.5 cm.\[14\]
  - Column-maximum severe hail days rise in most areas outside the southern Plains.\[14\]
- **Europe:** PartnerRe's trend-adjusted event set implies material loss trends (industry). Prein et al. (2026) show method-dependent divergence.
- **Implication:** PV damage is dominated by ≥45–60 mm hail, so a stationary event set may under-state future plant risk even if hail-day counts fall. Run a size-tail scaling sensitivity rather than a frequency-only adjustment.

### B5. Industry and company landscape (all non-peer-reviewed unless noted)

- **Cat modellers:** Moody's RMS, which uses radar swaths from 2001–2012 and a hail damage index; and Verisk/AIR, with a 10,000-yr day-by-day set.\[6\]\[50\] KCC, CoreLogic, Aon and Gallagher Re were not covered in this review's searches, so no claims are made about them.
- **Reinsurers:** PartnerRe (European trend-adjusted event set).\[8\] Swiss Re and Munich Re material was not retrieved.
- **Solar risk:** kWh Analytics (annual SRA, Resilient Power Report, Nov 2025), GCube, VDE Americas (hail stow tech memo, Fort Bend and Arkansas stow audits, a hail stow risk evaluation form), RETC (PV Module Index), GroundWork Renewables (angled-impact lab work), Kiwa PI Berlin and Kiwa PVEL (scorecard hail sequence), and NREL/DuraMAT (forensics database, "Tough Break").\[10\]\[111\]
- **Trackers:** Nextracker ("Hail Pro", 360° stow), Terrasmart (±50°/±60° combined stow), Array Technologies (supported the Fort Bend study), GameChange (not retrieved), and CPP Wind (aeroelastic testing).\[10\]\[95\]\[96\]
- **Data products and start-ups:** many hail-index and roof-claims tools simply repackage MRMS MESH_Max_1440min (e.g., "HailScore").\[112\]\[113\] Treat their size claims as raw MESH unless a calibration is documented.

### B6. Open-source tools and datasets

| Resource | What it provides |
|---|---|
| MYRORSS (AWS) | Historical MRMS-framework reanalysis |
| MRMS (AWS) | Operational archive |
| GridRad-Severe + Zenodo MESH | Event-day volumes and MESH retrievals |
| Iowa Environmental Mesonet | MRMS archive and ASOS one-minute/gust data |
| NIST extreme wind database | Lombardo-separated ASOS series |
| CLIMADA hail module (Schmid et al. 2024) | Radar-based damage functions |
| ST-DBSCAN Python implementation (Cakmak et al. 2021) | Report clustering, as used by Kopp |
| NREL Panel-Segmentation | PV site damage mapping |
| RainyDay | Storm transposition template, rainfall only |

### B7. Open problems

1. Radar-to-ground maximum-size spread remains large (Swiss MESHS FAR >0.6; US significant-hail underestimation of 15–40 mm).\[2\]\[16\] Probabilistic size products are needed.
2. There is no homogeneous public 1998–present CONUS MESH, and 2012–2019 is a gap.
3. Reporting-bias models are rarely coupled to radar calibration outside Australia and Switzerland.
4. Hail-swath transposition lacks published validation protocols.
5. PV vulnerability has few independent datasets: short insurer histories, survivorship bias, an angled-impact physics debate, and no peer-reviewed field fragility curve keyed to MESH.
6. There is no quantitative climatology of joint hail–gust co-occurrence at plant scale.
7. Climate projections diverge between ML proxies and convection-permitting models.

## 4. Source evidence register (annotated)

READ = methods/numbers taken from primary full text in this review; SEARCH = abstract/snippet/secondary only; SUB = subagent snippet.

| Source | Type | Status | Key numbers / use |
|---|---|---|---|
| Kopp, Hering, Germann, Martius 2024, egusphere-2024-729 (AMT 2024) | Preprint → peer-reviewed | READ | >100 inhabitants/km² mask; 4 km upscaling; POH CSI 0.37/HSS 0.52; MESHS CSI 0.25/HSS 0.40, FAR >0.6 |
| Wendt & Jirak 2021, WAF 36, 645–659 | Peer-reviewed | READ | Witt MESH operational; 29 mm severe; NLDN 40 km QC; 127 mm cap; MESH 2–4× reports |
| Vasquez & Liu 2024, MWR 152, 2323–2339 | Peer-reviewed | SUB | MESH over-sizes small, under-sizes ≥2-in hail by 15–40 mm |
| Murillo & Homeyer 2019, JAMC | Peer-reviewed (foundational) | SEARCH | MESH75/95 equations; ~5,900 reports |
| Murillo, Homeyer & Allen 2021, MWR | Peer-reviewed | SEARCH | 23-yr GridRad MESH climatology |
| Murphy, Homeyer & Allen 2023, MWR 151, 2257–2277 | Peer-reviewed | SEARCH | GridRad-Severe, ~100 days/yr, 1.3 M storms |
| Homeyer, Murillo & Kumjian 2023, MWR 151(10) | Peer-reviewed | SEARCH | 10-yr supercell radar traits vs hail size |
| Williams et al. 2022, BAMS 103, E838–E854 | Peer-reviewed | SEARCH/SUB | MYRORSS 1998–2011, 0.01°, ~5 min |
| Forcadell et al. 2024, AMT 17, 6707 | Peer-reviewed | SEARCH | CNN dual-pol hail; MESH formulas |
| Ridder et al. 2024, AMT 17, 407–422 | Peer-reviewed | SEARCH | DNN hail damage, CSI 0.88, R² 0.79 |
| Brook et al. 2021 JAMC (HailTrack); 2024 MWR 152 | Peer-reviewed | SEARCH/SUB | MESH HSS 0.46; damage threshold 46 mm; national climatology |
| WAF 39(12) 2024 Bayesian radar-report framework | Peer-reviewed | SUB | 5.04 severe hail days/yr/10⁴ km² |
| Das & Allen 2024, npj Nat. Hazards 1, 47 | Peer-reviewed | SEARCH (+READ summary in kWh SRA) | 100% of 4,184 PV sites: 25-yr RL >2 in within 0.25° |
| Gensini et al. 2024, npj Clim. Atmos. Sci. 7, 185 | Peer-reviewed | SEARCH | −2 to −4 severe hail days; ≥4.5 cm increases |
| Raupach et al. 2021, Nat. Rev. Earth Environ. 2, 213–226 | Peer-reviewed review | SEARCH | Severity up, frequency mixed |
| Prein et al. 2026, npj Nat. Hazards 3, 58 | Peer-reviewed | SEARCH | ML vs physical projections diverge |
| Punge et al. 2014, Nat. Hazards 73, 1625–1645 | Peer-reviewed (context) | SEARCH | 38,018 OT events → >1 M stochastic events |
| Calgary stochastic MESHmax 2025, IJDRR | Peer-reviewed | SEARCH | Swath-centreline simulation; hindcast 2020 loss |
| Schmid et al. 2024, NHESS 24, 847–872 | Peer-reviewed | SEARCH | Open-source radar damage model |
| Edwards, Allen & Carbin 2018, JAMC 57(8), 1825–1845 | Peer-reviewed | SEARCH | 135,240 of 150,423 gusts estimated (89.9%); 1.25× factor (Agdas et al. 2012); 7% truly severe |
| Edwards, Brooks & Cohn 2021, JAMC 60(10), 1465–1482 | Peer-reviewed | SEARCH | Tornado width 89→151 m F→EF; +40–68% by rating |
| Strader et al. 2015; Elsner et al. 2014 | Peer-reviewed (context) | SEARCH | Path dimensions vs EF |
| Lombardo et al. 2009 / NIST database | Peer-reviewed / agency | SEARCH | ASOS separation; 4 d / 0.5 d; Durst 5-s→3-s |
| Chakraborty et al. 2023, Renewable Energy | Peer-reviewed | SEARCH | 2.8/3.2/4 mm: 21.8/11.74/1.1% power loss |
| Perry et al. 2025, Prog. Photovolt. 33, 1012–1023 | Peer-reviewed | SEARCH | ≥60 mm hail → consistent damage; newer modules weaker |
| NREL/TP-5K00-91695 (2024) "Tough Break" | Agency report | SEARCH | Thin glass and large-module breakage factors |
| kWh Analytics SRA 2025 (Fagan; Allen & Das; Kiwa; VDE; kWh/GroundWork) | Industry | READ | 73%/6%; Fort Bend 52° stow; +48% breakage; 1.7× energy for 3.2/2.0 |
| VDE Americas hail-stow tech memo; Previtali, pv magazine USA, Jan 2025 | Industry | SEARCH | Hail stow over wind stow; 67 mph design gust for 55–65 mm hail |
| IEC TS 63397:2022 | Standard | SEARCH (preview) | Hail pre-stress + MQT sequences |
| CPP Wind 2015, 2023; ISES SWC 2025; SJTU 2024 | Conference/industry | SEARCH | Galloping Ucr vs tilt; conflict on flat-stow stability |
| RMS (ECSS 2009, 2022), AIR (ECSS 2013), PartnerRe | Industry | SEARCH | Event-set designs; trend-adjusted AEL +25–43% |

## 5. Caveats

- Several key items are SEARCH-level only, because publisher pages blocked fetching: Vasquez & Liu's r value, Brook et al.'s C-band bias direction, and the MYRORSS file layout. Verify them before quoting externally.
- Whether MRMS v12.x still uses Witt MESH is inferred from a 2021 statement plus the absence of a found change notice.
- PV hail evidence is dominated by industry sources with commercial interests (insurers, consultants, tracker vendors). Fort Bend is one event family, not a statistical fragility curve.
- Some press figures conflict with primary sources: stow angle 52° vs 77°, return interval 500 yr vs 25–50 yr, and claim-share statistics. Primary sources were preferred here.
- Several sources named in your brief could not be retrieved within this review's search budget, so nothing is claimed about them: Kiwa PVEL's scorecard hail curve details, KCC/CoreLogic/Aon/Swiss Re/Munich Re/Gallagher Re material, the Canadian Northern Hail Project, mPING/CoCoRaHS pairing studies, and radar wind-damage products.

## Sources

1. <https://repository.library.noaa.gov/view/noaa/55032/noaa_55032_DS1.pdf>
2. <https://egusphere.copernicus.org/preprints/2024/egusphere-2024-729/egusphere-2024-729.pdf>
3. [(PDF) Radar-Derived Convective Features and Atmospheric Environments of Hail-Producing Storms over the Contiguous United States](https://www.researchgate.net/publication/382988846_Radar-derived_Convective_Features_and_Atmospheric_Environments_of_Hail-Producing_Storms_over_the_Contiguous_United_States)
4. [Bayesian estimation of the likelihood of extreme hail sizes over the United States](https://www.nature.com/articles/s44304-024-00052-5)
5. [the rms us and canada severe convective storm model](https://www.essl.org/ECSS/2009/preprints/O11-7-guerrero.pdf)
6. [©2013 AIR WORLDWIDE 7th European Conference on Severe Storms, June 3-7, 2013 1](https://www.essl.org/ECSS/2013/programme/presentations/44.pdf)
7. [(PDF) A new physically based stochastic event catalog for hail in Europe](https://www.researchgate.net/publication/271659347_A_new_physically_based_stochastic_event_catalog_for_hail_in_Europe)
8. [The Contribution of Climate Change to Europe’s Increasing Hail Losses](https://www.partnerre.com/perspectives/the-contribution-of-climate-change-to-europes-increasing-hail-losses/)
9. [Development and Investigation of GridRad-Severe, a Multiyear Severe Event Radar Dataset in: Monthly Weather Review Volume 151 Issue 9 (2023)](https://journals.ametsoc.org/view/journals/mwre/151/9/MWR-D-23-0017.1.xml)
10. <https://kwhanalytics.com/wp-content/uploads/2025/06/Solar-Risk-Assessment-2025.pdf>
11. [Assessing the Impacts of Extreme Weather Events on Photovoltaic Installations Using Remote Sensing Imagery - Perry - 2025 - Progress in Photovoltaics: Research and Applications - Wiley Online Library](https://onlinelibrary.wiley.com/doi/full/10.1002/pip.70001)
12. [Mind the Gap: are traditional models underestimating hail damage to PV? - kWh Analytics](https://kwhanalytics.com/mind-the-gap/)
13. [The effects of climate change on hailstorms](https://www.semanticscholar.org/paper/The-effects-of-climate-change-on-hailstorms-Raupach-Martius/561ba26fe87fd12724ddaf21d82bc9e08221970f)
14. [Hailstone size dichotomy in a warming climate](https://www.nature.com/articles/s41612-024-00728-9)
15. [EXPLORATION OF RELATIONSHIPS BETWEEN THE HAIL REPORT SIZES AND THE](https://tamucc-ir.tdl.org/bitstream/handle/1969.6/96904/Vasquez_Edward_Thesis.pdf?sequence=1)
16. [EXPLORATION OF RELATIONSHIPS BETWEEN THE HAIL REPORT SIZES AND THE](https://tamucc-ir.tdl.org/server/api/core/bitstreams/bc2e618e-b273-400d-bbea-5fe8eba86f54/content)
17. [Improving Radar-Based Hailfall Estimates by Modeling Hail ...](https://journals.ametsoc.org/view/journals/apme/aop/JAM-C-D-20-0087.1/JAM-C-D-20-0087.1.pdf)
18. [A national radar-based hail climatology of Australia on a 100-km grid....](https://www.researchgate.net/figure/A-national-radar-based-hail-climatology-of-Australia-on-a-100-km-grid-a-Climatological_fig5_377343476)
19. [A Radar-Based Hail Climatology of Australia - Science Explorer Abstract](https://scixplorer.org/abs/2024MWRv..152..607B/abstract?fromADS=true&ads_compat=1)
20. [Atmos. Meas. Tech., 17, 407–422, 2024 https://doi.org/10.5194/amt-17-407-2024 ©](https://amt.copernicus.org/articles/17/407/2024/amt-17-407-2024.pdf)
21. [AMT - Radar and environment-based hail damage estimates using machine learning](https://amt.copernicus.org/articles/17/407/2024/)
22. [A Bayesian Framework for the Probabilistic Interpretation of Radar Observations and Severe Hailstorm Reports in: Weather and Forecasting Volume 39 Issue 12 (2024)](https://journals.ametsoc.org/view/journals/wefo/39/12/WAF-D-24-0019.1.xml)
23. [What the hail? A Bayesian analysis of remotely sensed and in situ severe hail observations.](https://unsworks.unsw.edu.au/entities/publication/7b2a4c3e-4cc0-45f3-b695-dd461d17b660)
24. [Differential reflectivity columns and hail -- linking C-band radar-based estimated column characteristics to crowdsourced hail observations in Switzerland](https://arxiv.org/pdf/2410.10499)
25. [EGUsphere - Severe hail detection with C-band dual-polarisation radars using convolutional neural networks](https://egusphere.copernicus.org/preprints/2024/egusphere-2024-1336/)
26. [Severe-hail detection with C-band dual-polarisation radars ...](https://amt.copernicus.org/articles/17/6707/2024/amt-17-6707-2024.pdf)
27. [AMT - Severe-hail detection with C-band dual-polarisation radars using convolutional neural networks](https://amt.copernicus.org/articles/17/6707/2024/)
28. [Severe Hail Fall and Hail Storm Detection using Remote Sensing Observations](https://www.researchgate.net/publication/331426504_Severe_Hail_Fall_and_Hail_Storm_Detection_using_Remote_Sensing_Observations)
29. [A 23-Year Severe Hail Climatology Using GridRad MESH Observations - PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8050942/)
30. [Generated using the official AMS LATEX template v6.1 two-column layout. This](https://arxiv.org/pdf/2306.12016)
31. [Comprehensive Radar Data for the Contiguous United States: Multi-Year Reanalysis of Remotely Sensed Storms](https://repository.library.noaa.gov/view/noaa/39052)
32. [NOAA Multi-Year Reanalysis of Remotely Sensed Storms (MYRORSS) - Registry of Open Data on AWS](https://registry.opendata.aws/noaa-oar-myrorss-pds/)
33. [An automated system for processing the Multi-Year Reanalysis Of Remotely-Sensed Storms (MYRORSS)](https://www.researchgate.net/publication/268082604_An_automated_system_for_processing_the_Multi-Year_Reanalysis_Of_Remotely-Sensed_Storms_MYRORSS)
34. [j9.3 an automated system for processing the multi-year](https://ams.confex.com/ams/91Annual/webprogram/Manuscript/Paper182332/MYRORSS_extendedAbstract2011.pdf)
35. [New data product offers a more complete picture of storms](https://inside.nssl.noaa.gov/nsslnews/2020/12/new-data-product-offers-a-more-complete-picture-of-storms/)
36. [tin14 49mrms ccb](https://www.weather.gov/media/notification/tins/tin14-49mrms_ccb.pdf)
37. [AFFILIATIONS: Smith, Lakshmanan, Ortega, Cooper, Calhoun,](https://repository.library.noaa.gov/view/noaa/32168/noaa_32168_DS1.pdf)
38. [MRMS Meaning: Multi-Radar Multi-Sensor Explained](https://www.exovzn.com/blog/what-is-mrms-multi-radar-multi-sensor)
39. [\[Workflow Gap\] Read gzip-compressed GRIB2 inputs (.grib2.gz) transparently · Issue #370 · NOAA-GSL/zyra · GitHub](https://github.com/NOAA-GSL/zyra/issues/370)
40. [GitHub - brianlindsey1998-ship-it/hail-index: NOAA Hail Data · GitHub](https://github.com/brianlindsey1998-ship-it/hail-index)
41. [Show how far free hail history actually goes by diamondstatepdr · Pull Request #36 · diamondstatepdr/hailmap · GitHub](https://github.com/diamondstatepdr/hailmap/pull/36)
42. [Index of /2024/03/19/mrms/ncep/MESH\_Max\_1440min](https://mtarchive.geol.iastate.edu/2024/03/19/mrms/ncep/MESH_Max_1440min/)
43. [Development and Investigation of GridRad-Severe, a Multiyear Severe Event Radar Dataset](https://repository.library.noaa.gov/view/noaa/60509)
44. [NSF NCAR GDEX Dataset d841006](https://gdex.ucar.edu/datasets/d841006/citation/)
45. [Relationships between 10 Years of Radar-Observed Supercell Characteristics and](https://repository.library.noaa.gov/view/noaa/60508/noaa_60508_DS1.pdf)
46. [Maximum Expected Size of Hail (MESH) Retrievals for the GridRad-Severe Dataset (2010-2023)](https://zenodo.org/records/13887225)
47. [\[PDF\] Development and Investigation of GridRad-Severe, a Multi-Year Severe Event Radar Dataset](https://www.semanticscholar.org/paper/Development-and-Investigation-of-GridRad-Severe,-a-Murphy-Homeyer/bce406a39dff90d6a969c1fc8cf23d542c1ca429)
48. [Supercell environments using GridRad-Severe and the HRRR: Addressing discrepancies between prior tornado datasets](https://arxiv.org/pdf/2503.15466)
49. [An Hourly Climatology of Operational MRMS MESH-Diagnosed Severe and Significant Hail with Comparisons to Storm Data Hail Reports](https://www.researchgate.net/publication/349575716_An_Hourly_Climatology_of_Operational_MRMS_MESH-Diagnosed_Severe_and_Significant_Hail_with_Comparisons_to_Storm_Data_Hail_Reports)
50. [1 Copyright © 2022 Risk Management Solutions, Inc. All Rights Reserved 1](https://cdn.ymaws.com/www.lainsconf.org/resource/collection/3A51B99E-54DC-4B6E-AFA8-5EDA9558CA43/pdf_Neilson_Presentation__-_understanding_svere_convective_storm_modeling.pdf)
51. [Hail statistic in Western Europe based on a hyrid cell-tracking algorithm combining radar signals with hailstone observations - ADS](https://ui.adsabs.harvard.edu/abs/2015EGUGA..1712218F/abstract)
52. [(PDF) Hail hazard and hail risk modelling for Germany based on a combination of radar and insurance data](https://www.researchgate.net/publication/263713943_Hail_hazard_and_hail_risk_modelling_for_Germany_based_on_a_combination_of_radar_and_insurance_data)
53. [Stochastic modeling of radar-derived maximum estimated size of hail for scenario-based hail loss estimation - ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2212420925006430)
54. [Building a high-resolution hail database for Austria and estimating hail hazard using a metastatistical approach - ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2212094726000678)
55. [Allen Research Group - Publications](https://people.se.cmich.edu/allen4jt/allen_publications.html)
56. [Solar Farm Hail Stow: Panels Tilt to 77 Degrees Before Storms](https://www.autonocion.com/us/american-solar-farm-hailstorm/)
57. [VDE Americas case study featured in inaugural Resilient Power Report](https://www.vde.com/en/vde-americas/newsroom/vde-case-study-in-resilient-power-report)
58. [Solar risks: Hail, AI error, wildfire, and more](https://pv-magazine-usa.com/2025/06/10/solar-risks-hail-ai-error-wildfire-and-more/)
59. [From oversight to innovation: Hail stow protocols provide crucial solar project protection](https://www.vde.com/en/vde-americas/newsroom/250115-pvmagazine-two-part-hail-article)
60. [Operators in Fort Bend County stood 3 solar farms up to 52 degrees before the hail arrived, and the only glass that broke was on the 40 panels a failed motor had left lying flat](https://www.ecoportal.net/en/3-texas-farms-solar-panels-tilted/35292/)
61. [Texas hailstorm damages thousands of solar panels at 350-MW farm](https://www.renewableenergyworld.com/solar/utility-scale/texas-hailstorm-damages-thousands-of-solar-panels-at-350-mw-farm/)
62. [Thousands of Solar Panels in Texas Destroyed by Hailstorm - Newsweek](https://www.newsweek.com/thousands-solar-panels-texas-destroyed-hailstorm-1883546)
63. [Large hail impacts on photovoltaic systems: A review of damage, testing, and mitigation - ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2352484726000259)
64. [Hailstorm Impact on Photovoltaic Modules: Damage Mechanisms, Testing Standards, and Diagnostic Techniques](https://doi.org/10.3390/technologies13100473)
65. [Analysis of the hail impacts on the performance of commercially available photovoltaic modules of varying front glass thickness - ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0960148122018468)
66. [Protecting solar panels from hail—the thicker the glass, the better - The American Ceramic Society](https://ceramics.org/ceramic-tech-today/protecting-solar-panels-from-hail-the-thicker-the-glass-the-better/)
67. [NREL finds thinner and taller modules contribute to breakages - PV Tech](https://www.pv-tech.org/nrel-finds-thinner-taller-modules-contributing-increased-rate-breakages/)
68. [NREL is a national laboratory of the U.S. Department of Energy](https://docs.nlr.gov/docs/fy25osti/91695.pdf)
69. [Progress in Photovoltaics: Research and Applications, 2025; 33:1012–1023](https://www.osti.gov/pages/servlets/purl/2574727)
70. [RETC 2024 PV Module Index Report (RE+ Edition)](https://static1.squarespace.com/static/5f3fe5c95592812f68d3eae5/t/66e5fba5f3b7f93a89b821c9/1726348200409/RETC_PV_Module_Index_Report_2024_RE%2B_edition_FINAL.pdf)
71. [Roof integrated photovoltaic module with spacer](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11309828)
72. [Can your solar project weather a hailstorm?](https://www.solarpowerworldonline.com/2020/12/can-your-solar-project-weather-a-hailstorm/)
73. [IEC TS 63397 Edition 1.0 2022-12 TECHNICAL SPECIFICATION](https://cdn.standards.iteh.ai/samples/105290/4027ca2e86b043dd8b9241f2c711d20b/IEC-TS-63397-2022.pdf)
74. [Hail resistance for solar modules explained](https://www.solyco.com/en/post/hail-resistancefor-solar-modules-explained-simply)
75. [(PDF) Quantitative Assessment of Human Wind Speed Overestimation](https://www.researchgate.net/publication/299503430_Quantitative_Assessment_of_Human_Wind_Speed_Overestimation)
76. [Simple effects: Wind perception as a function of actual wind speed.](https://www.researchgate.net/figure/Simple-effects-Wind-perception-as-a-function-of-actual-wind-speed_fig17_233888836)
77. [Using machine learning to improve severe thunderstorm wind reports and diagnose](https://dr.lib.iastate.edu/server/api/core/bitstreams/95270a9f-e87d-4b97-9810-d661f8c8bb7b/content)
78. [A Machine Learning Approach to Improve the Usability of ...](https://journals.ametsoc.org/view/journals/bams/105/3/BAMS-D-22-0268.1.pdf)
79. [Standardized extreme wind speed database for the United States](https://www.itl.nist.gov/div898/winds/NIST_TN/nist_tn.htm)
80. [An automated classification method of thunderstorm and non-thunderstorm wind data based on a convolutional neural network](https://www.researchgate.net/publication/344725036_An_automated_classification_method_of_thunderstorm_and_non-thunderstorm_wind_data_based_on_a_convolutional_neural_network)
81. [Automated classification of gust events in the contiguous USA](https://www.researchgate.net/publication/368890547_Automated_classification_of_gust_events_in_the_contiguous_USA)
82. [Characteristics of measured extreme thunderstorm near-surface wind gusts in the United States - ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0167610519305525)
83. [The influence of thunderstorm type on extreme near-surface wind speeds: Iowa case study - ScienceDirect](https://www.sciencedirect.com/science/article/pii/S0167610524001685)
84. [The influence of thunderstorm type on extreme near-surface wind characteristics](https://www.ideals.illinois.edu/items/132907)
85. [Radar-Based Comparison of Thunderstorm Outflow Boundary Speeds versus Peak Wind Gusts from Automated Stations in: Weather and Forecasting Volume 36 Issue 4 (2021)](https://journals.ametsoc.org/view/journals/wefo/36/4/WAF-D-20-0221.1.xml)
86. [A climatology of tornado intensity assessments - Strader - 2015 - Meteorological Applications - Wiley Online Library](https://rmets.onlinelibrary.wiley.com/doi/10.1002/met.1482)
87. [Tornado Intensity Estimated from Damage Path Dimensions](https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0107571&type=printable)
88. [Reflecting on a Decade of Formalized Tornado Emergencies](https://arxiv.org/pdf/2510.25011)
89. [1 14th International Conference on Wind Engineering](https://www.cppwind.com/wp-content/uploads/2020/12/Torsional-Instability-of-Single-Axis-Solar-Tracking-Systems-Rohr-Bourke-Banks-2015.pdf)
90. [1 Wind Tunnel Testing of Torsional Instability in Single-Axis Solar](https://cppwind.com/wp-content/uploads/2023/04/Wind-Tunnel-Testing-of-Torsional-Instability-in-Single-Axis-Solar-Trackers-Enshaei-Chowdhury-Sauder-Banks-2023.pdf)
91. [Solar World Congress 2025 INSTRUCTIONS FOR EXTENDED ABSTRACTS](https://proceedings.ises.org/conference/swc2025/papers/swc2025-0299-Souza.pdf)
92. [An experimental study on wind-induced torsional aerodynamic instability of single-axis trackers under all wind directions#br#](https://jvs.sjtu.edu.cn/EN/Y2024/V43/I20/221)
93. [12 takeaways from VDE tracker hail stow strategies report](https://solarbuildermag.com/projects/12-takeaways-from-vde-tracker-hail-stow-strategies-report/)
94. [hail-stow-tech-memo-pdf-data.pdf](https://www.vde.com/resource/blob/2302740/4deff2e307bc9e60c300db76ec070b51/hail-stow-tech-memo-pdf-data.pdf)
95. [TERRASMART DE-RISKS HAIL DAMAGE WITH NEW TRACKER STOW FEATURE · Terrasmart](https://www.terrasmart.com/about-terrasmart/company/terrasmart-de-risks-hail-damage-with-new-tracker-stow-feature/)
96. [Hail damage to solar projects: 1% of filed claims, but over 50% of total losses](https://www.pv-magazine.com/2025/09/19/hail-damage-to-solar-projects-1-of-filed-claims-but-over-50-of-total-losses/)
97. [Reducing extreme weather damage risk for solar trackers](https://www.solarpowerworldonline.com/2024/04/reducing-extreme-weather-damage-risk-for-solar-trackers/)
98. [Stowing of photovoltaic modules for hail mitigation](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/12445087)
99. [HailTrack—Improving Radar-Based Hailfall Estimates by ...](https://repository.library.noaa.gov/view/noaa/31633/noaa_31633_DS1.pdf)
100. [ARTICLE IN PRESS ARTICLE IN PRESS https://doi.org/10.1038/s44304-026-00218-3](https://www.nature.com/articles/s44304-026-00218-3_reference.pdf)
101. [Divergent European hail projections from machine learning and physically based models under global warming](https://www.nature.com/articles/s44304-026-00218-3)
102. [Divergent European hail projections from machine learning and physically based models under global warming](https://www.researchsquare.com/article/rs-8731533/v1.pdf)
103. [(PDF) Severe-hail detection with C-band dual-polarisation radars using convolutional neural networks](https://www.researchgate.net/publication/386137996_Severe-hail_detection_with_C-band_dual-polarisation_radars_using_convolutional_neural_networks)
104. [JOHN ALLEN](https://www.cmich.edu/people/JOHN-TERRENCE-ALLEN)
105. [Research](https://skylarswilliams.oucreate.com/research/)
106. [Developing Machine Learning-Based Watch-to-Warning Severe Weather Guidance from the Warn-on-Forecast System](https://arxiv.org/pdf/2603.20250)
107. [Explainable Deep Learning for Probabilistic Nowcasting of Radar Reflectivity in Tornadic Storms](https://arxiv.org/pdf/2609.35675)
108. [Exploring the role of input data on hail nowcast skill using spatiotemporal neural networks](https://arxiv.org/pdf/2609.04427)
109. [A Spatial-temporal Deep Probabilistic Diffusion Model for Reliable Hail Nowcasting with Radar Echo Extrapolation](https://arxiv.org/pdf/2503.22724)
110. [(PDF) The effects of climate change on hailstorms](https://www.researchgate.net/publication/349143679_The_effects_of_climate_change_on_hailstorms)
111. [Published: November, 2025 Resilient Power Report Executive Summary In June](https://kwhanalytics.com/wp-content/uploads/2025/11/kWh-Analytics_Resilient_Power_Report_2025.pdf)
112. [HailScore Methodology White Paper](https://www.myhailscore.com/methodology)
113. [How HailScore Works](https://www.myhailscore.com/how-it-works)
