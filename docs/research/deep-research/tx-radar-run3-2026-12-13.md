# Radar hail hazard inputs for a North-Central Texas PV loss model: MESH formulations, MRMS and MYRORSS archives, stochastic event sets, and hail-stow lead time (Q10–Q14)

**Bottom line:** Operational MRMS MESH is still Witt et al. (1998) MESH, not MESH75 or MESH95. NOAA's own product guide and an SPC paper both say so, and I found no published change in any MRMS v12.x release. MESH75/MESH95 can be recomputed from the SHI-based formulas, but MRMS does not distribute them. Nothing published describes a homogenized 1998-to-present MESH record. No public catastrophe-model document gives a transposition domain or orientation rule for hail swaths. No fleet-wide statistic on the share of hail events that PV plants stowed in time has been published; only vendor and consultant case studies exist.

**Provenance labels used throughout:**
- **[P]** I opened and read the primary text.
- **[S]** secondary only: an abstract, a search snippet (including snippets of the primary page), or another source describing it.
- **[NF]** not found.

## Sources that could not be opened (listed first, per your preference)

- **Williams, Ortega, Smith & Reinhart (2022)**, "Comprehensive Radar Data for the Contiguous United States: MYRORSS," *BAMS* 103(3). https://doi.org/10.1175/BAMS-D-20-0316.1. The AMS site blocked automated access, so all MYRORSS processing and size figures from it are **[S]**.
- **Wendt & Jirak (2021)** on the AMS site (https://journals.ametsoc.org/view/journals/wefo/36/2/WAF-D-20-0158.1.pdf) was blocked. I read the identical NOAA Institutional Repository copy instead (https://repository.library.noaa.gov/view/noaa/55032/noaa_55032_DS1.pdf), so it is **[P]**.
- **Murillo & Homeyer (2021) Corrigendum**, *JAMC* 60(3). https://doi.org/10.1175/JAMC-D-20-0271.1. Not opened. The corrected MESH75/MESH95 coefficients are therefore **[S]**.
- **OSF MYRORSS project page** (https://osf.io/9gzp2/overview) rendered empty in the fetcher, so its contents are **[S]** (search snippet).
- **Ortega (2018)**, *EJSSM* 13(1), https://doi.org/10.55599/ejssm.v13i1.69. Not fetched; numbers from snippets of the EJSSM PDF are **[S]**.
- **Punge et al. (2014)** (Springer) and **Goda et al. (2025)** (ScienceDirect) failed to load. The **Schmidberger (2018)** thesis full text was not read. All three are **[S]**.
- Verisk, Moody's RMS and Aon model documentation is proprietary. Only brochures, blogs and conference slides were seen, all **[S]**.

---

## TL;DR

- **Q10:** MRMS MESH is the Witt (1998) formula, MESH = 2.54·SHI^0.5 mm, on a 0.01° grid every 2 min. It was calibrated so that about 75% of observed sizes fall below it.
  - The Murillo & Homeyer coefficients usually cited are 15.096·SHI^0.206 (MESH75) and 22.157·SHI^0.212 (MESH95). They come from the 2021 corrigendum. The 2019 manuscript had 16.566·SHI^0.181 and 17.270·SHI^0.272.
  - MESH is a weak size proxy. The best severe-hail threshold is about 29–30 mm: Heidke skill score (HSS) 0.38, probability of detection (POD) 0.6 and probability of false detection (POFD) 0.18 against SHAVE reports.
- **Q11–Q12:** MYRORSS runs April 1998 to December 2011 at 0.01° and about 5 min, on open AWS S3 at roughly 5 TB/yr. Operational MRMS has been archived on AWS since October 2020 and partially by Iowa State since October 2014.
  - No published study shows the two can be joined homogeneously.
  - For 2012–2019 the public options are GridRad-Severe (0.02°, 5 min, about 100 event days per year, CC-BY, about 36.5 TB, MESH must be computed by the user), small field-campaign MRMS subsets, and partial Iowa State archives. The SPC MESH archive used by Wendt & Jirak is not publicly documented.
- **Q13–Q14:** Published hail event sets are all parametric (length, width, orientation and diameter resampled) or resampled conditional on weather regime. None documents a transposition domain.
  - Alerts typically give 30 minutes or less of warning. Vendor validation reports mean lead times of 30 min (NWS warnings), 50 min (MRMS MESH) and 53 min (Xweather) within a 30-mile buffer.
  - Trackers need about 2 to more than 15 min to stow, plus about 3 min of alert latency.
  - No insurer publishes a stow-success rate. Case studies show near-100% success when automation works, and failures traced to tracker hardware.

---

## Key Findings

### Q10 — Which MESH is MRMS publishing, and how does MESH convert to observed hail size?

**Operational formula: Witt et al. (1998)**
- NOAA's Warning Decision Training Division (WDTD) MRMS Products Guide MESH page ("Latest Update: MRMS Version 10"), https://vlab.noaa.gov/web/wdtd/-/maximum-estimated-size-of-hail-mes-1 **[P]**:
  - The only reference given is Witt et al. 1998. The formula image did not render in my fetch.\[1\]
  - Resolution is 0.01° latitude (about 1.11 km) by 0.01° longitude (about 1.01 km at 25°N, 0.73 km at 49°N), updated every 2 min.\[1\]
- Wendt & Jirak (2021, *Wea. Forecasting* 36:645–659, https://doi.org/10.1175/WAF-D-20-0158.1) **[P]**:
  - They state that "the original Witt et al. (1998) MESH algorithm is currently used in the operational MESH product."\[2\]
  - The algorithm was designed so that 75% of observed sizes fall below the estimate.\[2\]
  - It was calibrated only on Oklahoma and Florida events, none smaller than 19 mm.\[2\]
- Murillo, Homeyer & Allen (2021) **[P]** add that Witt's fit used 147 reports.\[3\]
- The functional form MESH = 2.54·SHI^0.5 (mm, with SHI in J m⁻¹ s⁻¹) is quoted in the 2024 AMT C-band hail paper, https://amt.copernicus.org/articles/17/6707/2024/ **[S]**.\[4\]\[5\]
- **Version history [S]:**
  - MRMS v12.0 went operational at 1330 UTC on 14 October 2020 (NSSL news post, https://inside.nssl.noaa.gov/mrms/2020/10/mrms-v12-0-operational-at-the-nws/). \[6\]
  - The NSSL "Past Code Updates" page dates v12.1.0 to 24 February 2021 (VLab gives 4 February 2021) and v12.2.0 to 22 April 2022, and lists v12.3 as current from 5 August 2025.
  - I found **no** service-change notice that alters the MESH formula **[NF]**. The VLab page still lists v10 as MESH's last update.\[1\]

**Swath products (NSSL Operational GRIB2 tables for v12.2, https://www.nssl.noaa.gov/projects/mrms/operational/tables.php) [S]**

| Product | Discipline/category/parameter | Update cadence | Units |
|---|---|---|---|
| MESH | 209/3/28 | 2 min | mm |
| MESHMax30min, MESHMax60min | 209/3/29–30 | 2 min | mm |
| MESHMax120, 240, 360, 1440 min | 209/3/31–34 | 30 min | mm |

The VLab "MESH Tracks" page describes these as the per-pixel maximum over the window **[S]**.\[7\]

**Murillo & Homeyer (2019), *JAMC* 58:947–970, https://doi.org/10.1175/JAMC-D-18-0247.1 (PMC author manuscript PMC8050948)**
- Sample **[P]**: 30 severe days, 2013–2017; 10,650 tracked storms; 956 hail storms; 5,954 hail reports, matched to GridRad.\[8\]
  - One case (20 May 2013, 31.5–40°N, 93–99°W) and one 2015 case (6 May, 32.5–41.5°N, 95.5–100°W) overlap your focus box.\[8\]
- Coefficients:
  - The author manuscript shows MESH75 = 16.566·SHI^0.181 and MESH95 = 17.270·SHI^0.272 (search snippet of the PMC text, **[S]**).\[8\]
  - The coefficients used in later literature are MESH75 = 15.096·SHI^0.206 and MESH95 = 22.157·SHI^0.212. These appear in AMT 17:6707 (2024) and in the open pyhail code, which attributes them to the 2021 corrigendum and 5,897 reports **[S]**.\[4\]\[9\] I could not open the corrigendum to confirm.
- Where the two coefficient sets diverge (my arithmetic):
  - They are nearly identical at low SHI. At SHI = 50, MESH75 is 33.6 mm with either set.
  - They diverge for MESH95 at high SHI. At SHI = 1000, MESH95 is about 113 mm (2019) versus about 96 mm (corrected).
  - **Use the corrected set, and verify it against the corrigendum before production.**
- Peak-CSI severe thresholds: about 29 mm for MESH_Witt, 40 mm for MESH75 and 64 mm for MESH95. For significant hail they are 47 mm (MESH75) and 83 mm (MESH95). These are quoted in Wendt & Jirak **[P]** and in a 2019 text snippet **[S]**.\[2\]\[8\]
- All three thresholds correspond to essentially the same SHI, about 130 J m⁻¹ s⁻¹ (my calculation). With a skill-optimized threshold, the choice of fit therefore does not change detection. It only changes the size you assign.

**Murillo, Homeyer & Allen (2021), *MWR* 149:945–958, https://doi.org/10.1175/MWR-D-20-0178.1 (PMC8050942) [P]**
- Data: GridRad hourly, about 2 km horizontal and 1 km vertical, 1995–2017. 200,694 hourly volumes were kept after removing 930 with erroneous scans, 78% of them before 2006. MERRA-2 supplied the environment. Reports were matched within ±10 min on an 80 × 80 km grid.\[3\]
- Size bias by formula:
  - MESH_Witt broadly **underestimates** reported maximum sizes.\[3\]
  - MESH75 matches reports in most areas but underestimates in the Central Plains.\[3\]
  - MESH95 is best in the Central Plains and biased high elsewhere.\[3\]
- Applying the conventional 25.4 mm threshold to MESH75 or MESH95 gives 2–4 times more hail days than MESH_Witt.\[3\]
- Calibration sensitivity: a 1 dB radar miscalibration can raise MESH by up to 20% (citing Warren et al. 2020).\[3\]
- Table 1 lists the max-CSI severe thresholds as 35.56 mm "(1.14 in.)" for Witt, 41.91 mm for MESH75 and 63.25 mm for MESH95.\[3\] The Witt entry is internally inconsistent, since 1.14 in = 29 mm. **Treat 29 mm as correct.**

**Wendt & Jirak (2021) [P]: MRMS MESH 2012–2019, CONUS**
- Method: NLDN lightning QC (MESH pixel kept only if a flash occurred within 40 km in the same hour); MESH above 127 mm discarded as spurious; 29 mm severe threshold; 80 km Lambert grid.\[2\]
- MESH gives **2–4 times** more severe-hail hours per year than Storm Data, even in populated Plains areas. MESH shows about 20 more hail hours per year across much of the High Plains.\[2\]
- MESH extends severe hail westward and southward, toward the Big Bend of Texas.\[2\]
- Reliability (mean observed size per 1 mm MESH bin, against reports):
  - At 25.4 mm, MESH75 and MESH95 are more reliable than Witt.\[2\]
  - Between 25.4 and 50.8 mm they overestimate size more than Witt.\[2\]
  - At exactly 25.4 and 50.8 mm, Witt has the higher CSI.\[2\]
  - All formulas become unreliable toward 101.6 mm.\[2\]
- About 30% of significant-hail reports occurred at night, versus about 40% of significant MESH.\[2\]

**Ortega (2018), *EJSSM* 13(1): SHAVE verification [S]**
- High-density SHAVE phone surveys, more than 21,000 reports (third-party summary), with a median spacing of 1.72 km (Ortega AMS radar-conference handout).\[10\]\[11\]
- MESH ≥ 30 mm is the best severe-hail discriminator: HSS 0.38, POD 0.6, POFD 0.18.\[12\]\[13\]
- Reflectivity at the lowest altitude (RALA) ≥ 55 dBZ is best for hail of any size (HSS 0.42).\[12\]
- No MRMS product had skill for hail of 2 in or larger.\[10\]
- MESH along a storm's track did not correspond to the maximum hail observed along it. As quoted in a 2019 *JAMC* paper: "MESH should not be used as a direct proxy for the actual hail size that fell."\[11\]\[14\]

**Other conversion results [S]**
- Cintineo et al. (2012, *WAF* 27:1235): 21 mm ≤ MESH < 29 mm is non-severe; MESH ≥ 29 mm is severe.\[15\]
- Scarino et al. (2023, *AIES*) and a 2025 NASA/JAMC manuscript: a 1.5-in MESH95 (or 1-in MESH75) corresponds to about 0.75-in reported hail.\[16\]\[17\] That is a high bias of roughly a factor of 1.3–2.

**What "with its spread" means in the literature**
- The published spread is implicit: MESH_Witt and MESH75 are 75th-percentile curves of maximum report size given SHI, and MESH95 is the 95th-percentile curve.\[3\]
- No published table gives conditional quantiles (for example the 5th, 50th or 95th percentile of observed size given an MRMS MESH value), nor an RMSE or MAE in mm for MRMS MESH against reports **[NF]**.
- **Implication:** fit your own conditional distribution of P(D_obs | MESH) using Storm Events reports matched within ±10 min and 1–5 km of MRMS MESH60. Treat the Witt and corrected-MESH75 curves as bracketing roughly the 75th percentile.

### Q11 — MYRORSS: layout, MESH variant, gaps, access, and joinability with MRMS

**Coverage and grid (AWS Registry of Open Data entry, https://registry.opendata.aws/noaa-oar-myrorss-pds/) [S]**
- April 1998 to December 2011, CONUS, 0.01° × 0.01°.\[18\]
- Vertical spacing is stretched from 250 m at the lowest levels to 1,000 m at the top.\[18\]
- Mergers were made at "imperfect timesteps," generally about 5 min apart.\[18\]
- The environment came from RUC analyses. Reflectivity was QC'd to remove non-weather echoes, and the data were manually QC'd by inspecting daily accumulations of the hail-size and azimuthal-shear products.\[18\]

**Access [S]**
- S3 bucket `arn:aws:s3:::noaa-oar-myrorss-pds` in us-east-1. No AWS account is needed: `aws s3 ls --no-sign-request s3://noaa-oar-myrorss-pds/`. \[19\]
- DOIs: 10.15763/DBS.CIMMS.MYRORSS and .DATA.\[20\]
- Licence: NOAA open data, with attribution requested.\[18\]

**Layout (OSF snippet, https://osf.io/9gzp2/) [S]**
- Since March 2021 there are two trees:\[21\]
  - **MYRORSS_Data**: the original data, plus per-year "Azshear" folders of corrected per-date zip files and separate echo-top products.\[21\]
  - **MYRORSS_Reorg_Data**: reorganized by product.
- Products listed include MESH (mm), Reflectivity at 0°C, −10°C and −20°C, and ReflectivityAtLowestAltitude.\[21\] The BAMS figures show MESH, SHI and VIL as well.\[20\]
- **MergerInputRadarsTable** XML files list, for each timestep, which radars went into the merger.\[21\] This is the tool for reconstructing radar outages around 32–34.5°N.
- File format: the BAMS paper and NSSL describe WDSS-II-style netCDF. I did not verify the exact file naming.

**Size [S]**
- Williams et al. (2022) give about 5 TB per processed year, mostly the 3-D reflectivity.\[20\] That implies roughly 70 TB for 14 years (my extrapolation).
- Processing took 1–1.5 months per year for legacy-resolution data and 1.5–2 months for super-resolution data.\[20\]
- An NSSL 2015 poster cites the 242 TB (compressed) NCDC Level-II input archive.\[22\]
- If you pull only 2-D MESH, the volume is far smaller, but I found no published figure **[NF]**.

**MESH variant**
- MYRORSS uses the MRMS framework and the same SHI-based MESH as operational MRMS.\[21\] Cintineo et al. (2012) used early MYRORSS with Witt-style 21 and 29 mm thresholds.
- I found no statement that MYRORSS uses MESH75 or MESH95 **[S]**.

**Known gaps**
- No published list of missing days, years or radar outages exists **[NF]**.
- Proxies:
  - The MergerInputRadarsTable files.
  - GridRad's experience over the same era: 930 of 201,624 hourly volumes had erroneous scans, 78% of them before 2006 (Murillo et al. 2021, **[P]**).\[3\] Expect the pre-2006 years to be noisier.

**Joining MYRORSS (1998–2011) to MRMS (2014/2020 onward)**
- No published study demonstrates or quantifies homogeneity **[NF]**.
- Known sources of discontinuity:
  - Different environmental model: RUC in MYRORSS versus RAP and, in v12.2, HRRR.
  - Different cadence: about 5 min versus 2 min. This biases swath maxima upward in MRMS.
  - The legacy-to-super-resolution Level-II transition.
  - Dual-polarization QC, available operationally from about 2011–2013.
  - MRMS software releases: v10 (operational October 2014), v11 (December 2016), v11.5 (May 2018), v12.0 (October 2020), v12.1 (24 February 2021), v12.2 (22 April 2022), v12.3 (current as of 5 August 2025). Dates are from NWS training slides, NSSL posts and the NSSL "Past Code Updates" page **[S]**.
  - A 2012–2013 gap. MRMS was experimental at NSSL then, and the SPC feed archive used by Wendt & Jirak is not public.
- NWS training slides state an NSSL goal to "reproduce all MRMS products since 2011… using latest versions of algorithms from V12.2" **[S]**.\[23\]
- On 9 August 2026, Iowa State's Iowa Environmental Mesonet (IEM) noted that "upcoming projects may reprocess the entire modern RADAR era with present MRMS algorithms," and that its archive contains older MRMS releases "which had various bugs" **[S]**.\[24\]
- **Recommendation:**
  - Do not concatenate the raw records.
  - Bridge them with GridRad, which spans 1995–2017 in a single algorithm. Quantile-map MYRORSS and MRMS daily-maximum MESH per H3 cell to the GridRad-derived MESH distribution over overlapping years.
  - Alternatively, wait for the v12.2 reanalysis.

**MRMS archives [S]**
- IEM MRMS archive page (https://mesonet.agron.iastate.edu/archive/mrms.php):
  - AWS OpenData has archived MRMS since October 2020, in the `noaa-mrms-pds` bucket.\[25\]
  - IEM's MTArchive holds "a select number" of GRIB fields from October 2014, at `mtarchive.geol.iastate.edu/YYYY/MM/DD/mrms/ncep/<product>/`.\[26\]
  - IEM is downsizing its hourly-zip archive to a rolling 30 days. This is the 9 August 2026 note.\[24\]
- Whether MESH and the MESHMax fields are among the MTArchive fields, and from which date, was **not verified [NF]**. Check this directly before relying on it for 2014–2020.

### Q12 — Open gridded MESH for 2012–2019

**1. SPC operational-feed MESH archive (Wendt & Jirak 2021)**
- The paper says only that SPC archived MESH from the NCEP feed, 2012–2019 **[P]**.\[2\]
- I found no public access point, DOI or licence **[NF]**. Treat it as available on request only.

**2. GridRad-Severe (Murphy, Homeyer & Allen 2023, *MWR* 151:2257–2277, https://doi.org/10.1175/MWR-D-23-0017.1; NCAR GDEX/RDA d841006)**
- Paper scope **[S]**: about 100 severe-weather days per year, 2010–2019, more than 1.3 million tracked storms. Days are chosen to capture top-end tornado, hail and wind days.\[27\]
- Domains are report-centred, built with the GridRad v4.2 algorithm, and lie within 24–50°N, 125–66°W.\[28\]\[29\]
- Grid **[S]**:
  - 5-min analyses on 0.02° (about 1.5 km).
  - 0.5 km vertical spacing up to 7 km, then 1 km spacing up to 22 km (arXiv 2310.09392 description).\[30\]
  - Fields: reflectivity, differential reflectivity (ZDR), specific differential phase (KDP), correlation coefficient (ρhv), spectrum width, azimuthal shear and divergence.\[31\]
- UCAR DASH metadata **[S]**:
  - Temporal range 2010-01-21 to 2023-12-11, so the archive has been extended beyond the paper.
  - NetCDF4, 0.021° resolution, CC-BY 4.0 licence, asset size 36,512,432 MB (about 36.5 TB).\[32\]
- **MESH is not confirmed as a shipped variable [NF].** Plan to compute SHI and MESH yourself from the 3-D reflectivity plus 0°C and −20°C heights, for example from ERA5 or RAP.
- **Caveat:** event days only. It cannot give unconditional frequencies, but it is ideal for size calibration and swath geometry.

**3. Murillo/Homeyer MESH75/MESH95 grids (GridRad hourly 1995–2017)**
- I found no DOI, Zenodo or RDA release of the climatology grids **[NF]**.
- GridRad hourly volumes are public via RDA (the ds841.x series), so the grids are reproducible.

**4. NCAR EOL "MRMS MESH Data" (TORUS 2019)**
- 2-min CONUS MESH in GRIB2, 16 May to 19 June 2019 only. DOI 10.26023/KC1E-XVWV-QX10 **[S]**.\[33\]
- Useful only for testing.

**5. Iowa State MTArchive (October 2014 onward, selected fields)**
- Covers 2014–2019 partially, if MESH is among the archived fields (unverified, see Q11).

**6. NCEI SWDI NEXRAD Level-III hail signatures**
- These are single-radar cell-based Hail Detection Algorithm (HDA) points, not grids.
- Ortega's SHAVE work found the dual-polarization Hail Size Discrimination Algorithm (HSDA) outperformed single-radar SWDI MESH: CSI 0.543 versus 0.324 (AMS handout) **[S]**.\[11\]
- I did not research SWDI access details further **[NF]**.

**Bottom line for Q12:** no open, continuous, homogeneous CONUS MESH grid exists for 2012–2019. The defensible open path is to compute MESH from GridRad for that era.

### Q13 — Stochastic hail event sets and swath transposition

**Main finding:** no public source, academic or commercial, gives a numeric transposition domain (in km or degrees). None states explicitly that observed radar swaths are shifted with their orientation preserved **[NF]**. Published generators fall into three types.

**A. Parametric track generators: length, width, orientation and intensity fitted and resampled**
- **HAMLET (KIT with Tokio Millennium Re; EGU 2015 abstract) [S]:** radar cell tracking at 5-min intervals plus ESWD diameters. The stochastic set randomizes track "length, width, orientation, diameter."\[34\]
- **Guy Carpenter G-CAT Europe (HAIL2 workshop slides) [S]:** fits a statistical model for each track attribute at each grid cell, plus a linear two-predictor model for track centres, then simulates tracks.\[35\]
- **Schmidberger (2018, KIT, https://doi.org/10.5445/KSP/1000086012) [S]:**
  - TRACE3D 3-D radar tracks for 2005–2015 feed a stochastic track model, which is combined with insurance-based building vulnerability.\[36\]\[37\]\[38\]
  - Schmid et al. (2024) report that it simulates 10,000 years.\[39\]
- **Punge, Bedka, Kunz & Werner (2014, *Nat. Hazards* 73:1625–1645, https://doi.org/10.1007/s11069-014-1161-0) [S]:**
  - The catalog uses satellite overshooting-top events conditioned with ESWD hail reports: 38,018 events, averaging about 4,750 per year.\[40\]
  - The stochastic model "preserves the relationship between extent and intensity," and footprints are ellipses.\[41\]\[42\]
  - It underpins the Willis (WTW) European model.\[43\]
- **AIR/Verisk US (ECSS 2013 slides; Verisk blogs and brochures) [S]:**
  - Daily "macroevent" outbreaks made of "microevents" with length, width and intensity.\[44\]
  - Swath dimension distributions come from radar-tracked swaths, or from clustering of reports where radar is lacking.\[45\]\[46\]
  - 10,000-year catalog averaging about 260 severe-thunderstorm days per year (range about 230–280).\[46\]
  - NAIC slides list orientation as a modelled attribute (subagent finding).\[44\]
  - Validation is described against "more than $130 billion in detailed property claims" and aggregate exceedance probability (AEP) curves.\[47\] No quantitative metrics are public.
- **Moody's RMS US/Canada SCS (ESSL 2009 preprint; 2022 Louisiana presentation) [S]:**
  - More than 80,000 events.\[48\]
  - Hail calibrated on SPC reports (1955–2005) and Weather Decision Technologies (WDT) radar swaths for 230 hail days, 2001–2012.\[49\]
  - Swath size and shape are parametrized for two hail classes (0.75–2 in and above 2 in).\[49\]
  - Atmospheric conditioning resamples reanalysis to preserve spatio-temporal correlation.\[48\]\[50\]
  - Validation compares a Hail Damage Index (HDI) summed over swaths for modelled versus WDT and SPC events.\[49\]

**B. Resampling of observed footprints, conditional on weather regime**
- **MeteoSwiss Hail Climate Switzerland, "HailStoRe" (Schröer et al.; Kopp et al. 2023, *Weather*, https://doi.org/10.1002/wea.4306) [S]:**
  - About 40,000 MESHS footprints at 1 km, 2002–2020/21.\[51\]\[52\]
  - Footprints are resampled daily, conditional on large-scale weather type and topographic region.\[51\]
  - Maximum sizes are resampled from fitted distributions within storm-type groups, so intensity is resampled while shape is apparently kept.\[51\]
  - 3,000 synthetic years; return values for 2–100 years.\[51\]\[52\]
  - Validated qualitatively against claims-based hazard maps and about a century of large-hail records.\[53\] No skill numbers.
- **PartnerRe European model (PartnerRe article) [S]:**
  - ESSL daily hail probabilities (1950–2022) are combined with radar areal extent.
  - 100 stochastic versions of each day give 7,300 years and about 80 million footprints.
  - Detrended to present-day levels. The unadjusted set underestimates annual expected loss by 30% (France), 25% (Germany) and 43% (Italy).\[54\]
- **Schmid, Gebhart & Bresch (2025/26, CLIMADA, pseudo-global-warming) [S]:**
  - A 330-year "spatially resampled" daily-footprint set for Europe, explicitly without individual streaks.\[55\]
  - The authors note it cannot generate events larger than the largest observed, which was 650 km².\[55\]

**C. Stochastic intensity within a fixed swath geometry**
- **Goda et al. (2025, *IJDRR* 130:105819, https://doi.org/10.1016/j.ijdrr.2025.105819) [S]:**
  - Calgary storms of 2020, 2021 and 2024.\[56\]
  - MESHmax is simulated along the swath centreline and off-centre with spatial correlation; vulnerability comes from insurance claims.\[56\]
  - The 2020 loss is "reasonably" hindcast.\[56\]\[57\] There is no transposition and no annual set.

**US academic swath geometry for building a generator**
- Schlie et al. (2019, *Int. J. Climatol.*, https://doi.org/10.1002/joc.5805) **[S]**: MYRORSS MESH, 2000–2011. Swaths are defined as contiguous severe-MESH objects with major-axis length of at least 15 km. Outbreak days have more and longer swaths.\[58\]
- Verisk shows that mean swath length varies regionally and seasonally **[S]**.\[46\]

**Implication for your H3-5 maps (my recommendation, not from a source)**
- Build an empirical swath library from MRMS MESHMax1440 objects, using Schlie-style object rules plus a lightning QC like Wendt & Jirak's.
- Transpose swaths only within a climatologically homogeneous zone. Two sensible options:
  - The 32–34.5°N band, with longitude shifts limited by the east–west gradient in MESH frequency.
  - Shift domains of the order of 100–200 km. This is a judgment call to validate.
- Preserve orientation, because storm motion in North Texas is regime-dependent and mostly from the west or southwest.
- Validate three ways:
  1. Reproduce per-cell MESH-exceedance rates (≥29, 40 and 50 mm) from held-out years.
  2. Reproduce report rates after a reporting-efficiency correction.
  3. Check AEP curves against any loss history.

### Q14 — Hail-stow lead time and the share of events stowed in time

**Alert lead time in practice**

*VDE Americas & Wells Fargo technical memo TM240214-A (14 February 2024; https://www.vde.com/resource/blob/2302740/4deff2e307bc9e60c300db76ec070b51/hail-stow-tech-memo-pdf-data.pdf) [P]*
- Remote operations control centre (ROCC) staff "will likely receive a hail alert 30 minutes or less ahead," and may need "up to 30 minutes" to fully implement stow.
- Alert radius should be at least 30 miles (48 km) and up to 60 miles (97 km). Storms can travel at 60 mph (97 km/h), and "some trackers take 15 minutes or more" to stow.
- Maximum tilt is 50–75°.
- If the ROCC has not started stow within about 2 min, the on-site manager should take over.
- Use 1-inch (25 mm) hail as the minimum alert criterion.
- Stow overnight, facing east.
- Give the all-clear no sooner than 30 min after the last predicted impact.
- Install one hail sensor per km².
- Citing kWh Analytics (2023), pre-emptive stow during NWS watches and warnings at a hail-prone Texas site would cost only **0.1% of annual revenue**.\[59\]

*VDE (pv magazine USA, January 2025) [S]*
- Two-tier triggers:
  - Tier 1: NWS watches and warnings.
  - Tier 2: a storm within 30 mi with at least 30% probability of hail of 0.75 in or larger.
- Hold stow for at least 1 h.
- Require stow where the 100-year return interval of hail of 45 mm or larger applies.\[60\]

*Xweather vendor validation (9 November 2026), https://www.xweather.com/blog/vaisala-xweather-forecasts-99-percent-of-severe-hail-events [P; vendor, not peer-reviewed]*
- Sample: 3,659 SPC severe-hail reports, January–June 2026, with a 30-mile buffer.\[61\]

| Metric | Xweather | MRMS MESH ≥ 1 in | NWS severe thunderstorm warning |
|---|---|---|---|
| Probability of detection | 99.2% | 83.3% | 93.1% |
| Mean lead time (SD) | 53 (13) min | 50 (28) min | 30 (15) min |
| Share of events with ≥ 15 min lead | 95.9% | 72.2% | 76.6% |
| Share with ≥ 30 min lead | 90.5% | 59.5% | 47.1% |
| Share with ≥ 45 min lead | 82.9% | 45.2% | 16.6%\[61\] |

- **Critical caveats:**
  - No false-alarm ratio is reported.
  - "Lead time" is measured against entry into a 30-mile buffer, not against hail onset at a plant.
  - Reports are biased toward populated areas.

*NWS warning lead time*
- I found **no 2015–2026 official NWS statistic specific to hail [NF].**
- An older OU/CAPS REU study (Guillot, 2007, https://caps.ou.edu/reu/reu07/finalpapers/Guillot-finalpaper.pdf) **[S]** gives mean severe thunderstorm warning lead times (NWS method):
  - 17.47 min for isolated supercells.
  - About 15 min for lines.
  - 11.24 min for pulse storms.
  - 10.47 min for non-organized storms.\[62\]
- NWS Spokane's product page says thunderstorm-warning lead time is "generally 30 minutes or less" **[S]**.\[63\]
- NSSL notes that official lead time is measured to the first report, which can inflate it **[S]**.\[64\]

**Tracker response**
- Nextracker severe-weather e-book **[S, vendor]**: up to 40°/min rotation; most defensive stow positions reached in 2 min or less; 60° or 75° (Hail Pro-75) stow; an integrated UPS allows stow during a grid outage. Nextracker claims "up to four times faster than standard trackers."\[65\]\[66\]
- At 40°/min, 0° to 75° takes about 1.9 min.
- The Arkansas verification below measured about 2 min of API polling plus about 1 min to signal stow **[P]**.\[67\]
- **Time budget (my inference):**
  - Effective margin = alert lead − (up to 2 min polling + 1 min signalling + 2 to more than 15 min slew).
  - A 48 km radius gives about 30 min at 97 km/h storm motion, or about 72 min at 40 km/h.

**Share of events stowed in time**
- **No insurer or industry body publishes a fleet-level stow-success rate [NF].** The evidence is case-based.
- kWh Analytics *Resilient Power Report* (November 2025), https://kwhanalytics.com/wp-content/uploads/2025/11/kWh-Analytics_Resilient_Power_Report_2025.pdf **[P]**:
  - **Johnson County, Arkansas, April 2025 (VDE with GameChange Solar):**
    - Six storm systems produced hail within 30 mi over three days; the nearest observed hail was 4.4 mi away.
    - Every stow activation coincided with hail within 30 mi, so there were no false activations.
    - The minimum buffer between radar-indicated hail and stowed trackers was 14.4 mi.
    - Outcome: 100% success.\[67\]
  - **Fort Bend County, Texas, 15–16 March 2024:**
    - Three neighbouring plants stowed. Damage was limited to a small portion of one plant where a pre-existing tracker motor issue prevented stow.\[67\]
    - VDE Americas (pv magazine USA, 8 January 2025) reports that a tracker motor issue left about 40 modules unstowed at Old 300, while Cutlass I and II (Array Technologies trackers, stowed at 52°) were undamaged.
    - Hail was 75–100 mm at Old 300 and Fighting Jays on 16 March, around 2:30 a.m. local time.\[60\]\[68\]
    - VDE describes Fighting Jays as a 270 MWp site, but its developer, Copenhagen Infrastructure Partners, told KHOU 11 it is a 350 MW project.
    - The tracker stow status at Fighting Jays has not been publicly established **[S]**.\[69\]
  - **13 MW Arkansas municipal project:** retrofitted with Nextracker auto-stow up to 60°; the deductible was cut by 50%, and there was no damage through 2025 events.
  - **NREL, Austin, September 2023:** more than 11,000 PV systems lay in the hail path and only 5.5% were damaged.\[67\]
- Insurer and vendor claims about stow economics, as relayed by Vaisala and Xweather **[S]**:
  - kWh Analytics' case study "Resilient Assets Command Better Coverage" (3 September 2024) describes a 140 MW, $100 million North-Central Texas project with a 53° stow angle. It had stowed proactively for over 90% of past hail events and was offered a 72% lower natural-catastrophe insurance rate.
  - Vaisala's September 2025 press release attributes to AXIS Capital average claims of $150,000/MW with successful stow versus $380,000/MW when stow failed.
  - I did not open the kWh case study or the AXIS source myself.
- Loss context: kWh Analytics' *Solar Risk Assessment 2025* (article by Reilly Fagan) reports that hail is 73% of total financial losses but only 6% of loss incidents, an 8% increase on previous years **[S]**. GCube's *Hail No!* (6 December 2023), covering five years of its book, puts the average hail claim at about USD 58.4 million, 54.21% of incurred costs **[S]**.

---

## Details: implications for North-Central Texas (32–34.5°N, 96–101°W)

- **Radar geometry:**
  - KFWS covers the eastern third of the box well.
  - West of about 99°W, MESH depends on KDYX, KSJT and KLBB, with KFDR and KTLX at long range. Beam heights there are higher and single-radar sampling is more common.
  - Wendt & Jirak, citing Ortega et al. 2005/2006, note that MESH is more accurate when several radars sample a storm **[P]**.\[2\]
  - **Expect higher MESH noise and possible high bias in the western H3 cells.** Use the MergerInputRadarsTable files (MYRORSS) and radar counts to flag them.
- **Report bias:**
  - MESH-based hail frequency extends west and south of the report-based maximum, toward the Big Bend.\[2\]
  - MESH-to-report ratios are 2–4 times or more, highest in low-population cells (Wendt & Jirak **[P]**).\[2\] Your Storm Events point rates will undercount most in the rural western half of the box.
- **Formula choice:**
  - Murillo et al. (2021) find that MESH_Witt underestimates reported maxima in the Central Plains, while MESH95 fits there **[P]**.\[3\]
  - Use MRMS Witt MESH as the native variable, with a fitted conditional-size model. Optionally map SHI to MESH75 or MESH95 for sensitivity runs.
  - SHI can be back-computed from Witt MESH as (MESH/2.54)². That holds only for the unclipped, raw 2-min field.
- **Lightning QC:** adopt Wendt & Jirak's rule of a flash within 40 km in the same hour, and drop MESH above 127 mm.\[2\]

## Recommendations

1. Treat MRMS MESH as Witt MESH, and calibrate your own size distribution conditional on MESH. Report the 50th and 90th percentiles, not a single conversion.
2. Do not join MYRORSS to MRMS directly. Use GridRad (1995–2017) or GridRad-Severe (2010–2023) as a single-algorithm bridge for 2012–2019, and quantile-map the other records per H3 cell.
3. Before using Iowa State's MTArchive for 2014–2020 MESH, confirm which fields it holds, and request SPC's archive if needed.
4. For event sets, build an empirical MRMS swath library. Transpose within a homogeneous zone with orientation preserved, and validate against held-out per-cell exceedance rates. No published domain size exists to copy.
5. Model stow as a probability, not a certainty. The case evidence supports high success for automated systems with tracker health monitoring. The documented failures come from tracker hardware (a motor issue) and night-time storms without automation.
   - Run stow success of about 0.8, 0.9 and 0.98 as scenarios. These are my assumptions; the 90% figure is the only quantified operator number.

## Caveats

- The corrected Murillo–Homeyer coefficients and the Ortega (2018) statistics come from secondary or snippet sources. Verify them against the corrigendum and the EJSSM PDF.
- The Xweather and Nextracker figures are vendor claims without false-alarm data.
- The Fort Bend evidence is consultant-led (VDE with Array Technologies).
- The MYRORSS size and processing details come from a paper I could not open.

---

## Summary table

| Question | Short answer | Key numbers | Sources | Confidence |
|---|---|---|---|---|
| 10a: Which MESH is MRMS publishing? | Witt (1998); no MRMS version has changed it | 0.01°, 2 min; MESHMax 30/60 min every 2 min; 120–1440 min every 30 min; "latest update v10" | NOAA VLab MESH page; Wendt & Jirak 2021, doi:10.1175/WAF-D-20-0158.1; NSSL GRIB2 tables | Read in primary (formula form secondary) |
| 10b: MESH75/MESH95 coefficients | Corrected: 15.096·SHI^0.206 and 22.157·SHI^0.212; original 2019 manuscript: 16.566·SHI^0.181 and 17.270·SHI^0.272 | 5,954 reports, 30 days, 2013–2017; peak-CSI thresholds 29/40/64 mm (Witt/MESH75/MESH95), significant 47/83 mm | Murillo & Homeyer 2019, doi:10.1175/JAMC-D-18-0247.1; Corrigendum 2021, doi:10.1175/JAMC-D-20-0271.1 | Secondary only (corrigendum not opened) |
| 10c: Conversion to observed size and its spread | Witt/MESH75 are 75th-percentile and MESH95 95th-percentile curves; no conditional quantile or RMSE table published | Severe threshold 29–30 mm; HSS 0.38, POD 0.6, POFD 0.18; Witt underestimates reports, MESH95 high outside Plains; 1 dB error gives up to +20% MESH; MESH 2–4× report frequency | Ortega 2018 EJSSM; Murillo et al. 2021, doi:10.1175/MWR-D-20-0178.1; Wendt & Jirak 2021 | Read in primary (Murillo 2021, Wendt & Jirak); secondary (Ortega) |
| 11: MYRORSS | April 1998 to December 2011, 0.01°, about 5 min, RUC environment; open AWS bucket; MergerInputRadarsTable per step; no published gap list; no homogeneity study with MRMS | About 5 TB/yr (about 70 TB total, my estimate); vertical 250–1,000 m; MRMS on AWS since October 2020; Iowa State partial from October 2014 | AWS registry; Williams et al. 2022, doi:10.1175/BAMS-D-20-0316.1; OSF 9gzp2; IEM MRMS page | Secondary only (BAMS blocked); gaps and homogeneity not found |
| 12: Open MESH 2012–2019 | No continuous open MESH grid. GridRad-Severe (compute MESH yourself); TORUS 2019 subset; partial Iowa State; SPC archive not public | GridRad-Severe: 0.02°, 5 min, about 100 days/yr, 2010–2023, about 36.5 TB, CC-BY 4.0 | Murphy et al. 2023, doi:10.1175/MWR-D-23-0017.1; NCAR d841006; EOL doi:10.26023/KC1E-XVWV-QX10 | Secondary only; Murillo grids and SPC access not found |
| 13: Stochastic hail event sets | Parametric (length, width, orientation, diameter resampled) or regime-conditioned resampling; no published transposition domain or orientation rule | Verisk 10,000 yr, about 260 days/yr; RMS more than 80,000 events, WDT 230 days; Punge 38,018 events; MeteoSwiss about 40,000 footprints, 3,000 yr; PartnerRe 7,300 yr, 80 million footprints (AEL −25 to −43% if not detrended) | Punge 2014, doi:10.1007/s11069-014-1161-0; Schmidberger 2018, doi:10.5445/KSP/1000086012; Kopp 2023, doi:10.1002/wea.4306; Goda 2025, doi:10.1016/j.ijdrr.2025.105819; vendor docs | Secondary only; transposition domain not found |
| 14a: Stow lead time | Alerts typically ≤30 min (VDE); vendor test gives mean 30/50/53 min (NWS/MESH/Xweather) at 30-mile buffer; tracker stow about 2 to more than 15 min | Alert radius 48–97 km; storms up to 97 km/h; 40°/min slew; about 3 min alert latency; 0.1% revenue cost of pre-emptive stow | VDE/Wells Fargo TM240214-A (2024); Xweather 2026; kWh Analytics 2025; Nextracker e-book | Read in primary (VDE, Xweather, kWh); secondary (Nextracker, NWS) |
| 14b: Share of events stowed in time | No published fleet statistic; insurers do not publish rates | Arkansas 2025: 100%, 6 storm systems, 0 false activations; Fort Bend 2024: 3 plants stowed, failure from a tracker motor; a 140 MW North-Central Texas project with >90% stow rate was offered a −72% insurance rate (kWh 2024); $150k vs $380k per MW (AXIS Capital via Vaisala) | kWh Analytics Resilient Power Report 2025; kWh Analytics case study 2024; VDE/pv magazine 2025; Vaisala press release 2025 | Read in primary (cases); secondary (90% figure); fleet share not found |

## Sources

1. <https://vlab.noaa.gov/web/wdtd/-/maximum-estimated-size-of-hail-mes-1>
2. <https://repository.library.noaa.gov/view/noaa/55032/noaa_55032_DS1.pdf>
3. [A 23-Year Severe Hail Climatology Using GridRad MESH Observations - PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8050942/)
4. [Severe-hail detection with C-band dual-polarisation radars ...](https://amt.copernicus.org/articles/17/6707/2024/amt-17-6707-2024.pdf)
5. [AMT - Severe-hail detection with C-band dual-polarisation radars using convolutional neural networks](https://amt.copernicus.org/articles/17/6707/2024/)
6. [MRMS v12.0 Operational at the NWS - Inside NSSL - NOAA](https://inside.nssl.noaa.gov/mrms/2020/10/mrms-v12-0-operational-at-the-nws/)
7. [MESH Tracks - Warning Decision Training Division (WDTD) - Virtual Lab](https://vlab.noaa.gov/web/wdtd/mrms-products-guide/-/asset_publisher/IxcQMoMMU83h/content/mesh-tracks?_com_liferay_asset_publisher_web_portlet_AssetPublisherPortlet_INSTANCE_IxcQMoMMU83h_assetEntryId=668088)
8. [Severe Hail Fall and Hailstorm Detection Using Remote Sensing Observations - PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC8050948/)
9. [GitHub - joshua-wx/pyhail: Hail detection and size retrievals using Python3.9+ · GitHub](https://github.com/joshua-wx/pyhail)
10. [MESH Hail Size Explained: How Radar Hail Maps Work](https://www.hailpro.dev/guides/what-is-mesh-hail-size)
11. [An Overview of Hail Detection Techniques Using SHAVE Hail Reports](https://ams.confex.com/ams/38RADAR/webprogram/Handout/Paper320838/221_ortega_hail_shave.pdf)
12. [Evaluating Multi-Radar, Multi-Sensor Products for Surface Hailfall Diagnosis](https://ejssm.org/archives/wp-content/uploads/2021/09/vol13-1.pdf)
13. [(PDF) Evaluating Multi-Radar, Multi-Sensor Products for Surface Hailfall Diagnosis](https://www.researchgate.net/publication/361695533_Evaluating_Multi-Radar_Multi-Sensor_Products_for_Surface_Hailfall_Diagnosis)
14. [How to Express Hail Intensity—Modeling the Hailstone Size Distribution in: Journal of Applied Meteorology and Climatology Volume 58 Issue 10 (2019)](https://doi.org/10.1175/jamc-d-18-0334.1)
15. [An Objective High-Resolution Hail Climatology of the Contiguous United States in: Weather and Forecasting Volume 27 Issue 5 (2012)](https://doi.org/10.1175/waf-d-11-00151.1)
16. [1 File generated with AMS Word template 2.0](https://ntrs.nasa.gov/api/citations/20250010299/downloads/JAMC-D-25-0053_final.pdf?attachment=true)
17. [(PDF) Deriving Severe Hail Likelihood from Satellite Observations and Model Reanalysis Parameters Using a Deep Neural Network](https://www.researchgate.net/publication/371827701_Deriving_Severe_Hail_Likelihood_from_Satellite_Observations_and_Model_Reanalysis_Parameters_using_a_Deep_Neural_Network)
18. [NOAA Multi-Year Reanalysis of Remotely Sensed Storms (MYRORSS) - Registry of Open Data on AWS](https://registry.opendata.aws/noaa-oar-myrorss-pds/)
19. [open-data-registry/datasets/noaa-oar-myrorss-pds.yaml at main · awslabs/open-data-registry · GitHub](https://github.com/awslabs/open-data-registry/blob/main/datasets/noaa-oar-myrorss-pds.yaml)
20. [Comprehensive Radar Data for the Contiguous United States: Multi-Year Reanalysis of Remotely Sensed Storms in: Bulletin of the American Meteorological Society Volume 103 Issue 3 (2022)](https://journals.ametsoc.org/view/journals/bams/103/3/BAMS-D-20-0316.1.xml)
21. [OSF](https://osf.io/9gzp2/overview)
22. [Multi-Year Reanalysis of Remotely Sensed Storms (MYRORSS)](https://www.nssl.noaa.gov/about/events/review2015/science/posters/Smith_NSSLReview2015_poster_MYRORSS.pdf)
23. [MRMS Deeper Dive](https://www.weather.gov/media/ctp/Advanced%20Radar%20Class%20Material/MRMS%20Deeper%20Dive.pdf)
24. [IEM :: MRMS Archive Downsizing](https://mesonet.agron.iastate.edu/onsite/news.phtml?id=1481)
25. [IEM Provided MRMS Archives - Iowa State Mesonet](https://mesonet.agron.iastate.edu/archive/mrms.php)
26. [MRMS high temporal resolution dataset(s) · Issue #533 · dynamical-org/reformatters · GitHub](https://github.com/dynamical-org/reformatters/issues/533)
27. [\[PDF\] Development and Investigation of GridRad-Severe, a Multi-Year Severe Event Radar Dataset](https://www.semanticscholar.org/paper/Development-and-Investigation-of-GridRad-Severe,-a-Murphy-Homeyer/bce406a39dff90d6a969c1fc8cf23d542c1ca429)
28. [Development and Investigation of GridRad-Severe, a Multiyear Severe Event Radar Dataset](https://repository.library.noaa.gov/view/noaa/60509)
29. [Development and Investigation of GridRad-Severe, a Multiyear Severe Event](https://repository.library.noaa.gov/view/noaa/60509/noaa_60509_DS1.pdf)
30. [Machine Learning Estimation of Maximum Vertical Velocity from Radar](https://arxiv.org/pdf/2310.09392)
31. [NSF NCAR GDEX Dataset d841006](https://gdex.ucar.edu/datasets/d841006/citation/)
32. [GridRad-Severe - Three-Dimensional Gridded NEXRAD WSR-88D Radar Data for Severe Events - Dataset - DASH Search](https://data.ucar.edu/dataset/gridrad-severe-three-dimensional-gridded-nexrad-wsr-88d-radar-data-for-severe-events)
33. [MRMS Maximum Estimated Size of Hail (MESH) Data - Dataset - DASH Search](https://data.ucar.edu/dataset/mrms-maximum-estimated-size-of-hail-mesh-data)
34. [Hail statistic in Western Europe based on a hyrid cell-tracking algorithm combining radar signals with hailstone observations - ADS](https://ui.adsabs.harvard.edu/abs/2015EGUGA..1712218F/abstract)
35. [GUY CARPENTER A catastrophe model of extreme hail events over Europe based on](https://occrdata.unibe.ch/events/hail2/SKoumoutsaris.pdf)
36. [Hagelgefährdung und Hagelrisiko in Deutschland basierend...](https://reference-global.com/book/9783731508465)
37. [Outreach - Hagelrisiko\_Deutschland](https://www.imktro.kit.edu/english/8467.php)
38. [MPG.eBooks - Description: Hagelgefährdung und Hagelrisiko in Deutschland basierend auf einer Kombination von Radardaten und Versicherungsdaten](https://ebooks.mpdl.mpg.de/ebooks/Record/EB001980923)
39. [An open-source radar-based hail damage model for buildings and cars](https://nhess.copernicus.org/preprints/nhess-2023-158/nhess-2023-158-manuscript-version2.pdf)
40. [(PDF) A new stochastic event catalogue for hail in Europe](https://www.researchgate.net/publication/258777479_A_new_stochastic_event_catalogue_for_hail_in_Europe)
41. [(PDF) A new physically based stochastic event catalog for hail in Europe](https://www.researchgate.net/publication/271659347_A_new_physically_based_stochastic_event_catalog_for_hail_in_Europe)
42. [Bayesian modeling of insurance claims for hail damage](https://arxiv.org/pdf/2308.04926)
43. [Power of geostationary satellites for improved hail risk assessment - WTW](https://www.wtwco.com/en-us/insights/2023/09/the-power-of-geostationary-satellites-for-improved-hail-risk-assessment)
44. [Materials - Catastrophe Risk (E) Subgroup](https://content.naic.org/sites/default/files/national_meeting/materials-catrisksg-fallnm_1.pdf)
45. [©2013 AIR WORLDWIDE 7th European Conference on Severe Storms, June 3-7, 2013 1](https://www.essl.org/ECSS/2013/programme/presentations/44.pdf)
46. [Severe Thunderstorm Risk Data & Technologies](https://www.verisk.com/blog/us-severe-thunderstorm-risk-reassessing-hazard-new-data-technologies/)
47. [Severe Thunderstorms: A Frequency, Accumulation, and Volatility Peril](https://www.verisk.com/blog/severe-thunderstorms-a-frequency-accumulation-and-volatility-peril/)
48. [the rms us and canada severe convective storm model](https://www.essl.org/ECSS/2009/preprints/O11-7-guerrero.pdf)
49. [1 Copyright © 2022 Risk Management Solutions, Inc. All Rights Reserved 1](https://cdn.ymaws.com/www.lainsconf.org/resource/collection/3A51B99E-54DC-4B6E-AFA8-5EDA9558CA43/pdf_Neilson_Presentation__-_understanding_svere_convective_storm_modeling.pdf)
50. [©2013 Risk Management Solutions, Inc. SEVERE CONVECTIVE STORM MODELING](http://www.casact.org/community/affiliates/canw/0913/salustro.pdf)
51. [The summer 2021 Switzerland hailstorms: weather situation, major impacts and unique observational data - Kopp - 2023 - Weather - Wiley Online Library](https://rmets.onlinelibrary.wiley.com/doi/full/10.1002/wea.4306)
52. [Spatial climate analyses - Hail](https://opendatadocs.meteoswiss.ch/c-climate-data/c5-radar-based-climate-data)
53. [CO Meeting Organizer EGU21](https://meetingorganizer.copernicus.org/EGU21/EGU21-16123.html)
54. [The Contribution of Climate Change to Europe’s Increasing Hail Losses](https://www.partnerre.com/perspectives/the-contribution-of-climate-change-to-europes-increasing-hail-losses/)
55. [(PDF) Projected changes in European hail damage risk to buildings: Insights from 3 °C Pseudo Global Warming simulations with a km-scale regional climate model](https://www.researchgate.net/publication/399312384_Projected_changes_in_European_hail_damage_risk_to_buildings_Insights_from_3_C_Pseudo_Global_Warming_simulations_with_a_km-scale_regional_climate_model)
56. [Stochastic modeling of radar-derived maximum estimated size of hail for scenario-based hail loss estimation - ADS](https://ui.adsabs.harvard.edu/abs/2025IJDRR.13005819G/abstract)
57. [Stochastic modeling of radar-derived maximum estimated size of hail for scenario-based hail loss estimation - ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2212420925006430)
58. [A radar‐based study of severe hail outbreaks over the contiguous United States for 2000–2011 - Schlie - 2019 - International Journal of Climatology - Wiley Online Library](https://rmets.onlinelibrary.wiley.com/doi/10.1002/joc.5805)
59. <https://www.vde.com/resource/blob/2302740/4deff2e307bc9e60c300db76ec070b51/hail-stow-tech-memo-pdf-data.pdf>
60. [Actionable insights to safeguard solar projects from hail damage - pv magazine USA](https://pv-magazine-usa.com/2025/01/22/actionable-insights-to-safeguard-solar-projects-from-hail-damage/)
61. [Xweather forecasts 99.2% of severe hail events](https://www.xweather.com/blog/vaisala-xweather-forecasts-99-percent-of-severe-hail-events)
62. [Tornado and Severe Thunderstorm Warning Forecast Skill and its Relationship to](https://caps.ou.edu/reu/reu07/finalpapers/Guillot-finalpaper.pdf)
63. [NWS Products and Criteria](https://www.weather.gov/otx/NWS_Products_and_Criteria)
64. [Warning Verification Pitfalls Explained](https://inside.nssl.noaa.gov/ewp/2012/12/07/warning-verification-pitfalls-explained-part-5/)
65. [Nextracker Unveils Next Generation Tech Suite to Address Hail, Undulating Terrain, and Rapidly Changing Atmospheric Conditions](https://www.marketscreener.com/quote/stock/NEXTPOWER-INC-150491010/news/Nextracker-Unveils-Next-Generation-Tech-Suite-to-Address-Hail-Undulating-Terrain-and-Rapidly-Chang-44773489/)
66. [Severe Weather Management eBook For plant developers, owners and operators](https://www.ampacity.com/wp-content/uploads/2023/12/nxt-weather-ebook-r7-2.pdf)
67. <https://kwhanalytics.com/wp-content/uploads/2025/11/kWh-Analytics_Resilient_Power_Report_2025.pdf>
68. [Texas storms show industry’s solar hail defenses work - pv magazine USA](https://pv-magazine-usa.com/2025/01/08/texas-storms-show-industrys-solar-hail-defenses-work/)
69. [Golf ball sized hail shattered thousands of panels across a 3,300 acre Texas solar farm overnight, while nearby farms whose trackers had tilted their rows to 52 degrees came through with almost no broken glass](https://www.ecoportal.net/en/golf-ball-sized-hail-shattered-thousands/39119/)
