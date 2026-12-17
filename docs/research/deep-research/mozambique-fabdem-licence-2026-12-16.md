# FABDEM for an open Limpopo flood model: licence terms, what they mean for your outputs, and how accurate it is

You should not use FABDEM as the published terrain of an openly licensed model whose hazard maps others may later use commercially. Use your own corrected Copernicus GLO-30 (or another permissively licensed bare-earth DEM) as the terrain, and keep FABDEM (or FathomDEM) as a non-commercial benchmark. The publishers' own licence statement says FABDEM "may not be used for commercial purposes", and that anything "remixed, transformed or built upon" must be redistributed under the same licence.\[1\]\[2\] Creative Commons' guidance leaves it legally unclear whether a flood depth raster is an "Adapted Material".\[3\] But no source supports the opposite reading, and the licensors state the broad one. This report is not legal advice.

## TL;DR

- **Licence:** FABDEM V1-2 (the current version, January 2023) and FathomDEM v1-0 (December 2024) are both CC BY-NC-SA 4.0. Commercial use requires a separate licence from Fathom. Copernicus GLO-30, by contrast, is free and worldwide, permits reproduction, distribution and adaptation, and does not restrict commercial use; it asks only for fixed notices and a liability disclaimer. The non-commercial (NC) and share-alike (SA) conditions are restrictions that FABDEM adds on top of GLO-30.
- **What CC BY-NC-SA requires of outputs:**
  - Under the legal code, NC and SA attach to "Adapted Material", meaning material modified "in a manner requiring permission under the Copyright and Similar Rights".
  - Creative Commons says facts are not copyrightable. It also says sui generis database rights exist mainly in the EU, and that whether something counts as an adaptation "depends primarily on the applicable copyright law".
  - So whether a SFINCS flood depth raster inherits NC-SA is unclear in law. Fathom/Bristol, a Copernicus contractor report, and common practice all treat such outputs as inheriting NC-SA.
- **Accuracy:** FABDEM is consistently more accurate than GLO-30 and MERIT DEM in floodplains (ICESat-2 floodplain mean error −0.03 m for FABDEM versus 0.17 m for GLO-30 and 0.66 m for MERIT). FathomDEM is better still: Uhe et al. 2025 report RMSE below 2 m in 15 of 23 landscape masks for FathomDEM, against 4 for FABDEM and 1 for Copernicus. The Fathom authors' AGU 2024 abstract says it cuts FABDEM's MAE and RMSE by half. However, no African floodplain validation of either was found. African flood studies that used FABDEM as terrain (Addis Ababa, Pungwe/Idai, Nigeria) did not discuss the licence of their outputs.

## Key Findings

1. **The licence is NC-SA for every published FABDEM version, and the publishers interpret it broadly.** The Bristol readme says that if FABDEM is "remixed, transformed or built upon you must redistribute your contributions under the same license".\[1\]\[2\] For an AGPL model whose hazard outputs may be used commercially, this means any FABDEM-derived output you publish should be labelled CC BY-NC-SA 4.0. Others then cannot use those outputs commercially, and you cannot relicense them as CC BY.
2. **GLO-30 carries no NC or SA condition.** Its licence grants "adaptation, modification and combination with other data", free of charge and worldwide. The obligations are the attribution notice, the liability disclaimer, no implied endorsement, and passing these obligations on to downstream users.\[4\] Outputs built on a corrected GLO-30 can therefore be released under CC BY 4.0 (or similar), carrying the Copernicus notices.
3. **Whether outputs count as "Adapted Material" is unresolved.** Creative Commons' own documents give a plausible argument that computed flood depths are not copyright adaptations of the DEM. No CC document addresses model outputs specifically, and CC states it "cannot advise you on what is and is not commercial use".\[5\] The safe interpretation is the licensor's.
4. **The accuracy gain is real but not proven for the Limpopo.**
   - Global and floodplain studies rank FABDEM as the best free bare-earth DTM up to 2024, and FathomDEM as better since 2025.\[6\]\[7\]\[8\]\[9\]
   - Africa-specific evidence consists of flood modelling applications, not vertical accuracy validations.
   - Your own GLO-30 correction should be benchmarked against ICESat-2 over the lower Limpopo floodplain. An open alternative also exists: GEDTM30 from OpenGeoHub (Ho et al. 2025, PeerJ 13:e19673, Zenodo 10.5281/zenodo.14900180). Its authors state that "GEDTM30 and all derivatives produced are available under the CC-BY 4.0 license".

## Details

### 1. FABDEM and FathomDEM licence terms (as stated by publishers)

**Licence text and publisher statements**

| Statement | Source URL | Quote (≤25 words) |
|---|---|---|
| FABDEM V1-2 is CC BY-NC-SA 4.0; commercial queries go to Fathom | https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn | "The FABDEM dataset is licensed under a Creative Commons "CC BY-NC-SA 4.0" license. For commercial use queries, please contact fabdem@fathom.global"\[10\] |
| Publisher's interpretation of NC and SA | https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/readme.txt | "FABDEM may not be used for commercial purposes, and if it is remixed, transformed or built upon you must redistribute your contributions under the same license."\[1\]\[2\] |
| Copernicus notice must accompany FABDEM use | same readme | "When using the data, users must include the below statements, as per the requirment of the original license."\[1\]\[2\] |
| Contacts for academic vs commercial use | same readme | "laurence.hawker@bristol.ac.uk for academic use or fabdem@fathom.global for commercial enquiries"\[2\] |
| V1-2 release date and contents | same readme | "FABDEM V1-2 (Release January 2023) • The underlying Copernicus DEM has been updated to Copernicus 2021_1."\[2\] |
| V1-1 was never released | same readme | "FABDEM V1-1 (Not Publicly Released)"\[2\] |
| V1-0 remains available as a previous version | https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn | "A previous version of this dataset is available as FABDEM V1-0 at https://doi.org/10.5523/bris.25wfy0f9ukoge2gs7a5mqpq2j7" \[10\] |
| Fathom offers a commercial FABDEM licence | https://www.fathom.global/insight/fabdem-download/ | "This data is available under a commercial license or free for non-commercial use."\[11\] |
| University of Bristol research portal (original FABDEM record) | https://research-information.bris.ac.uk/en/datasets/fabdem-2/ | "The FABDEM dataset is licensed under a Creative Commons "CC BY-NC-SA 4.0" license."\[12\]\[13\] |

**Inconsistency in the record:** the same data.bris page shows a metadata field "Licence: Non-Commercial Government Licence for public sector information", while its description says CC BY-NC-SA 4.0.\[10\] The readme and description name CC BY-NC-SA 4.0 explicitly and link to its legal code, so that appears to be the operative licence. The metadata field looks like a repository default. This should be confirmed with Bristol (see the final section). I did not open the "FABDEM-V1-2 Changelog.pdf" itself, only the readme's summary of it. No FABDEM version later than V1-2 was found.

**FathomDEM (successor) and commercial products**

| Statement | Source URL | Quote (≤25 words) |
|---|---|---|
| FathomDEM Eurasia & Africa tiles (covering Mozambique) are BY-NC-SA, and SA extends to derivatives | https://zenodo.org/records/14511570 | "FathomDEM is available under a CC BY-NC-SA 4.0 license. This allows non commercial use and requires that any derivatives of FathomDEM are also published under the same license."\[14\]\[15\] |
| Commercial route for FathomDEM | https://zenodo.org/records/14523356 | "If you are interested in a commercial use, please contact Fathom through our website"\[14\] |
| Paper's data statement | https://iopscience.iop.org/article/10.1088/1748-9326/ada972 | "FathomDEM is openly available (for non-commercial use)"\[16\]\[17\] |
| Fathom research page | https://www.fathom.global/academic-papers/fathomdem-research-paper/ | "For those in the scientific community, FathomDEM is available under a CC BY-NC-SA licence through Zenodo."\[18\] |
| FathomDEM+ (blended with LiDAR) is a licensed commercial product | same page | "FathomDEM+, combining FathomDEM with the largest collection of LiDAR and other high-resolution data is now available for license."\[18\] |

**Inconsistency:** Fathom's earlier press release (https://www.fathom.global/newsroom/fathomdem-research-paper/) said FathomDEM would be under "a Creative Commons Attribution Non Commercial license for academic research purposes", which omits ShareAlike.\[19\]\[20\] The Zenodo records, which are the actual distribution, say BY-NC-SA 4.0, and that should be treated as binding.\[14\]\[21\] I found no published price or standard terms for the commercial FABDEM or FathomDEM licences; they are available only on enquiry.

**Mirrors**

| Mirror | Source URL | Quote (≤25 words) |
|---|---|---|
| Google Earth Engine community catalog (projects/sat-io/open-datasets/FABDEM) | https://gee-community-catalog.org/projects/fabdem/ | "This is a non-commercial and ShareAlike license. In other words, FABDEM may not be used for commercial purposes"\[1\] |
| CSIRO composite DEM built on FABDEM inherited NC-SA | https://data.csiro.au/collection/csiro:64134 | "consequently the data files available with this Collection are also available with a Creative Commons NonCommercial ShareAlike 4.0 Licence"\[22\] |
| Academic Torrents copy of V1-0 | https://academictorrents.com/details/a3ce54e3de8177011a3c6e1b9ed130e0467c3f4e | Abstract repeats "CC BY-NC-SA 4.0"; the torrent's own licence field says "nolicensespecified"\[23\] |

I did not verify a source.coop or AWS mirror of FABDEM; the search returned none. The CSIRO example matters: a national science agency treated a DEM product built on FABDEM as inheriting NC-SA.\[22\]

### 2. What CC BY-NC-SA 4.0 requires for derived works such as flood depth rasters

**(a) Licence text (legal code)** — https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en (the full page could not be fetched directly because of a tool restriction; the quotes come from the search-indexed legal code and the .txt version at https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.txt)

- **Adapted Material:** "material subject to Copyright and Similar Rights that is derived from or based upon the Licensed Material and in which the Licensed Material is translated, altered, arranged, transformed…" This continues: "…or otherwise modified in a manner requiring permission under the Copyright and Similar Rights held by the Licensor."\[24\]
- **NonCommercial:** "NonCommercial means not primarily intended for or directed towards commercial advantage or monetary compensation."\[24\]
- **Grant:** you may "produce, reproduce, and Share Adapted Material for NonCommercial purposes only."\[24\]
- **Databases (Section 4):** including a substantial portion of the database in your own database makes "the database in which You have Sui Generis Database Rights (but not its individual contents)" Adapted Material. Quoted from the CC BY-NC 4.0 legal code, which has the same Section 4: https://creativecommons.org/licenses/by-nc/4.0/legalcode.en \[25\]
- **SA compatibility:** adaptations must be licensed under BY-NC-SA 4.0, a "later" version, "or a BY-NC-SA Compatible License" (legalcode.txt).\[26\] No other licence, such as CC BY or AGPL, is permitted for the adapted data.

**(b) Creative Commons' own guidance (commentary, not licence text)**

| CC guidance | Source URL | Quote (≤25 words) |
|---|---|---|
| Licences apply only where copyright or similar rights are triggered | https://creativecommons.org/faq/ | "CC licenses do not contractually impose restrictions on uses of a work where there is no underlying copyright."\[27\] |
| Facts are not copyrightable | https://wiki.creativecommons.org/wiki/data | "purely factual data (such as gene names or city populations) would not. Facts are not subject to copyright"\[5\]\[28\] |
| Using embedded facts needs no compliance | same | "use of the facts and ideas embedded within the contents will not require attribution (or compliance with other applicable license conditions)"\[5\]\[28\] |
| Database rights are geographically limited | same | "sui generis database rights exist in only a few countries outside the European Union, such as Korea and Mexico."\[28\] |
| Where database rights don't apply, conditions don't apply | same | "you do not have to comply with license restrictions or conditions unless copyright (or some other licensed right) is implicated."\[28\] |
| SA for databases covers your database, not your own content | same | "this does not require you to ShareAlike any copyright or other rights you have in the individual contents of the database."\[28\] |
| Outputs of data mining: SA applies if the output is an adaptation | same | "If you share an adaptation of material under an SA license, you must apply the same license to this adaptation."\[28\] |
| NC applies even to private use | same | "requires compliance with the NC term, even if the database is not publicly shared."\[28\] |
| CC discourages NC on science data | same | "CC does not recommend use of its NonCommercial (NC) or NoDerivatives (ND) licenses on databases intended for scholarly or scientific use."\[28\] |
| Adaptation is defined by national law | CC FAQ, search-indexed: https://creativecommons.org/faq/ (via mirror https://blog.csdn.net/yuanmeng001/article/details/83895652) | "Whether a modification of licensed material is considered an adaptation for the purpose of CC licenses depends primarily on the applicable copyright law."\[3\] |
| NC is fact-specific, and CC won't adjudicate | https://github.com/creativecommons/faq/blob/main/faq-en.md | "there will always be uses that are challenging to categorize as commercial or noncommercial. CC cannot advise you on what is and is not commercial use."\[5\] |
| Redistributing under NC is not itself a violation | https://creativecommons.org/faq/ | "If NC-licensed content is redistributed to the public under an NC license, that distribution would not violate the NC clause."\[29\] |
| The 2009 study is not an official interpretation | https://github.com/creativecommons/faq/blob/main/faq-en.md | "the results of the study are not intended to serve as CC's official interpretation of what is and is not commercial use"\[5\] |
| 2009 study finding | https://cyberlaw.stanford.edu/blog/2009/09/creative-commons-release-noncommercial-use-study | "there is more uncertainty than clarity around whether specific uses of online content are commercial or noncommercial."\[30\] |
| Licensors may grant extra permissions | https://creativecommons.org/faq/ | "creators and owners can enter into additional, different licensing arrangements for the same material at any time"\[27\] |
| CC does not recommend its licences for software | https://creativecommons.org/faq/ | "The only categories of works for which CC does not recommend its licenses are computer software and hardware."\[27\] |

**(c) Third-party commentary and practice (neither licence text nor CC guidance)**

- **Copernicus Land Service contractor report (EU-Hydro upgrade):** "any further product calculations involving FABDEM as input need to be redistributed under the same license." The report also notes that FABDEM "could finally not be included" in a planned ensemble DTM because of licensing. https://land.copernicus.eu/en/products/eu-hydro/eu-hydro_d3_scenarios_v1-0_forpub.pdf/@@download/file \[31\]
- **Czechia DEM validation (2026):** FathomDEM and FABDEM licensing "may limit their use in governmental and operational frameworks that require fully open and unrestricted data distribution."\[32\] https://link.springer.com/article/10.1007/s41064-026-00399-6
- **Analogous case, MERIT DEM authors (dual CC BY-NC / ODbL):** "if you create a flood hazard map using MERIT DEM and you'd like to provide a COMMERCIAL service… you have to make the hazard map PUBLICLY AVAILABLE." Here a DEM licensor explicitly treats flood hazard maps as derived data. https://hydro.iis.u-tokyo.ac.jp/~yamadai/MERIT_DEM/ \[33\]
- **Open flood-model repository (Honduras) that hard-codes the rule:** "FABDEM is CC BY-NC-SA 4.0, so maps and data made from it must be shared under the same terms and not for commercial use."\[34\] https://github.com/yani-rivera/SDG13-HND-FLOOD

**Where the guidance is unclear or contested**

1. **Copyright in the DEM.** A DEM is arguably a factual measurement of terrain. CC says facts are not copyrightable, but whether a machine-learning-corrected grid meets a copyright originality threshold is untested.\[28\] FABDEM's Copernicus notice reads "all rights reserved", and the Copernicus licence asserts that IPR is held by the provider.\[1\]\[2\]\[4\]
2. **Database rights.** Bristol (UK) and Fathom are the licensors. CC's FAQ ties sui generis rights to the EU and a few other countries.\[28\] I found no source on whether Mozambique, or the UK after Brexit, has an equivalent right, so where database rights apply to your use is undetermined.
3. **Is a flood depth raster "Adapted Material"?** The depth raster is computed from hydraulics, forcing and the DEM, and does not reproduce DEM values. There is a plausible argument that it is not a copyright adaptation. But SFINCS input files (the resampled `dep` grid, subgrid tables) and any water-surface-elevation raster do embed FABDEM-derived elevations. Those are much more clearly reproductions or adaptations. No CC document addresses hydrodynamic model outputs.
4. **The licensor's interpretation prevails in practice.** Bristol and Fathom state "remixed, transformed or built upon" (a summary of the deed), and Fathom's Zenodo text says "any derivatives".\[1\]\[2\]\[14\]\[15\] CC licences terminate on breach, and only the licensor can grant additional permission.\[27\] Relying on the narrow legal reading therefore carries risk for you and for your downstream commercial users.
5. **NC applied to your own publishing.** An open, grant-funded research model is very likely NonCommercial. Paid consultancy work using the model, or use by a commercial insurer, is likely not. CC itself declines to rule on borderline cases.\[5\]
6. **AGPL code versus NC-SA data.** These are separate licences on separate works. The AGPL code is unaffected as long as FABDEM tiles or FABDEM-derived input grids are not shipped inside the AGPL repository as if they were AGPL. If they are bundled, label those files CC BY-NC-SA 4.0 separately. CC BY-NC-SA is not AGPL-compatible for the data itself, because SA allows only BY-NC-SA or approved compatible licences.\[26\]

### 3. Copernicus GLO-30 licence, and what FABDEM adds

**Licence text** — "Licence for the use of the Copernicus WorldDEM-30" (COP-DEM-GLO-30-F), https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf

| Provision | Quote (≤25 words) |
|---|---|
| Scope | "The rights granted under this Licence are worldwide and without limitation in time."\[4\] |
| Art. 4 rights | "(a) reproduction; (b) distribution; (c) communication to the General Public; (d) adaptation, modification and combination with other data and information."\[4\] |
| Art. 5 | "The use rights granted under this licence are free of charge to the User."\[4\] |
| Art. 6(b) notice for modified data | "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved"\[1\]\[4\] |
| Art. 6(c) disclaimer | "The organisations in charge of the Copernicus programme by law or by delegation do not incur any liability for any use of the Copernicus WorldDEM-30"\[1\]\[4\] |
| Art. 6(d) | "not to convey the impression to the General Public that the user's activities are officially endorsed by the Provider, the Licensor…"\[4\] |
| Art. 6(e) pass-through | "he shall ensure that its Subsequent Users are bound by the above obligations."\[4\] |
| Art. 9 | "Neither the Licensor nor the Provider will claim any IPRs… as obtained by the User through his own work"\[4\] |
| Legal basis (footnote) | "(Copernicus) Regulation (EU) No 377/2014 and Commission Delegated Regulation (EU) No 1159/2013."\[4\] |

The licence text contains no commercial-use restriction and no share-alike clause. Secondary sources agree. The Google Earth Engine catalog says "The GLO-30 dataset is available worldwide with a free license" (https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_DEM_GLO30_2024_1). \[35\] The AWS registry says "GLO-30 Public and GLO-90 are available on a free basis for the general public" (https://registry.opendata.aws/copernicus-dem/). \[36\] The Copernicus Data Space records a "Free & Open release of the restricted countries: Armenia, Azerbaijan and Moldova" (https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM). \[37\] Mozambique was never among the restricted countries.

**What FABDEM adds:** FABDEM keeps all the Copernicus obligations (its readme reproduces the notice and disclaimer) and adds (i) NonCommercial, (ii) ShareAlike, and (iii) CC attribution of the FABDEM authors.\[1\]\[2\] GLO-30 does not require either NC or SA. Those two restrictions come from the FABDEM licensors' choice, not from Copernicus. Copernicus Art. 9 says Copernicus will not claim IPR in the user's "own work", which is what allows Bristol and Fathom to license their correction layer on their own terms.\[4\]

### 4. Accuracy evidence and use in data-poor flood studies

**Global and floodplain comparisons**

| Study | Source URL | Key result / quote (≤25 words) |
|---|---|---|
| Hawker et al. 2022 (ERL), ICESat-2 | https://iopscience.iop.org/article/10.1088/1748-9326/ac4d4f | "The MERIT DEM distribution is centered around 1 m error, which is reflected by the worst median error for floodplains, at 0.66 m, compared to −0.03 m of FABDEM." Floodplain RMSE: FABDEM 7.87 m vs MERIT 8.04 m. Share of errors under 2 m: 80.42% vs 80.19%.\[38\] |
| Hawker 2022 as summarised in a later paper | https://nhess.copernicus.org/articles/24/539/2024/ | "in floodplains, the mean error of FABDEM was −0.03 m for FABDEM and 0.17 and 0.66 m for Copernicus GLO-30 and MERIT DEM respectively."\[39\] |
| Meadows et al. 2024, 65 LiDAR sites in flood-prone areas | https://naturalhazards.com.au/sites/default/files/2024-02/Vertical%20accuracy%20assessment%20of%20freely%20available%20global%20DEMs%20%20FABDEM%20%20Copernicus%20DEM%20%20NASADEM%20%20AW3D30%20and%20SRTM%20%20in%20flood-prone%20environments%20(1)_0.pdf | "FABDEM consistently ranked first, improving on the second-place Copernicus DEM by reducing large positive errors associated with forests and buildings." Mean error 0.33 m vs 2.00 m; MAE 1.43 m vs 2.53 m.\[9\]\[40\] |
| Bielski et al. (DEMIX ranking) | https://arxiv.org/pdf/2302.08425 | "CopDEM consistently ranks best when compared to the reference DSM, and FABDEM ranks best when compared to a DTM." It adds that FABDEM improves on CopDEM "except for steep terrain".\[7\] |
| Uhe et al. 2025, FathomDEM (Fathom authors) | https://iopscience.iop.org/article/10.1088/1748-9326/ada972/meta | "FathomDEM has the lowest or within 0.01 m of the lowest error across every comparison. Errors are frequently around half that of FABDEM."\[6\]\[17\] |
| Guth et al. 2025, independent benchmark | https://www.mdpi.com/2072-4292/17/23/3919 | "FathomDEM emerged as the best among the DEMs, with CopDEM the best overall for the DEMs with unrestricted licenses."\[8\] |
| Czechia validation, 2026 | https://link.springer.com/article/10.1007/s41064-026-00399-6 | Highest accuracy: FathomDEM, then GEDTM, then FABDEM. In forests, FathomDEM's RMSE was 2.7 m, above the 1.7 m reported by its provider. GEDTM30 is "released under more permissive licenses (e.g. CC BY 4.0)" with "only slightly lower accuracy". |
| Forested mountain catchment, UAV lidar | https://iopscience.iop.org/article/10.1088/2515-7620/acc56d | "FABDEM provides a clear improvement over existing deforested DEM products in complex mountain topography such as the MERIT DEM."\[41\]\[42\] |

**Africa.** The subagent searched specifically for African floodplain validations of FABDEM or FathomDEM against LiDAR, ICESat-2 or GNSS from 2022–2026 and found none. The closest is an ICESat-2 assessment of Copernicus, NASADEM, ASTER and AW3D in Gabon and Cape Town that excludes FABDEM. It reports Copernicus in Cape Town with ME 0.82 m and RMSE 2.34 m; that result was seen only on ResearchGate (https://www.researchgate.net/publication/377874550). \[43\] Hawker 2022 trained on "LiDAR DTMs from 12 countries" listed in supplementary Table S2.\[38\] Uhe et al. 2025 drew FathomDEM's training data from LiDAR in "30 compared to 12 countries used in FABDEM". I opened neither Table S2 nor the FathomDEM supplement, so whether any African country is included is unconfirmed. Uhe et al. 2025 acknowledge that LiDAR "coverage is geographically biased towards more developed countries in Europe and North America".\[17\] Any accuracy claim for the lower Limpopo is therefore an extrapolation.

**Flood studies in data-poor regions that used FABDEM as terrain**

| Study | Source URL | Quote (≤25 words) | Licence handling |
|---|---|---|---|
| Carr et al. 2024, Addis Ababa (HEC-RAS 2D) | https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2024.1330295/full | "MERIT overestimated 1-in-100 years exposure by 75%; this figure was just 25% with FAB DEM" | No mention of NC-SA on outputs in the sections read\[44\] |
| Wing et al. 2024 (Fathom global flood model), Pungwe/Idai and Malawi | doi:10.1029/2023WR036460 (via subagent) | "these test cases are the only ones where FABDEM alone comprises the base terrain data of the model." Pungwe CSI rose from 0.60 to 0.70 (500-yr)\[45\] | Not checked; the authors are the licensor |
| LISFLOOD-FP in Vietnam (household survey validation) | https://nhess.copernicus.org/articles/24/539/2024/ | "the GFM that uses FABDEM DEM matches a relatively frequent flood event (∼ 1-in-10 year flood event) more closely than a GFM using the MERIT DEM." | Not stated\[39\] |
| SWOT-derived bathymetry + FABDEM, Beira/Idai (EGU25 abstract) | https://meetingorganizer.copernicus.org/EGU25/EGU25-12482.html | "This bathymetry data is then integrated with FABDEM for the simulation of compound flooding caused by Tropical Cyclone Idai near Beira" | Abstract only\[46\] |
| SFINCS, Nigerian coast (preprint, not peer-reviewed) | https://assets-eu.researchsquare.com/files/rs-9326217/v1/98eb1824-7849-454f-8029-62e1731a21a1.pdf | "a FABDEM v1.2 and GEBCO 2023 topobathymetric surface"\[47\] | No licence statement seen. The preprint's claim of "30–60%" error reduction does not appear to come from Hawker 2022\[47\] |

**Interpretation for the lower Limpopo.** FABDEM's advantage over GLO-30 comes mostly from removing forest and building bias. Copernicus GLO-30 in floodplains is already fairly unbiased: its ICESat-2 mean error is 0.17 m, against −0.03 m for FABDEM.\[39\] A well-designed correction of GLO-30 (vegetation-height removal using canopy-height data, ICESat-2 bias correction, river-channel burning and bathymetry) can therefore plausibly recover much of the gap on open floodplain such as that around Chókwè. The 1–2 m bias that matters for SFINCS flood depths sits mostly in the riparian woodland and settlements. FABDEM is valuable there as a benchmark. This is an inference from the error statistics, not a measured result for the Limpopo.

## Recommendations

Options, with the sources that support each:

1. **Recommended: use your own corrected GLO-30 as terrain, and FABDEM/FathomDEM as benchmark only.**
   - GLO-30 permits "adaptation, modification and combination" and has no NC or SA condition (Copernicus licence, Arts. 4–6).\[4\] Publish outputs as CC BY 4.0 with the Art. 6(b) and 6(c) notices.
   - Publish only summary comparison statistics against FABDEM (RMSE, bias, CSI), not FABDEM difference rasters. Per CC's Data FAQ, facts and statistics drawn from the data do not require compliance.\[28\] Difference grids embed FABDEM values and are more likely adaptations.
   - Run FABDEM-based comparison SFINCS runs privately. NC still applies to private use, but non-commercial research benchmarking satisfies it.\[28\]
2. **Use FABDEM as terrain and label all model inputs and outputs CC BY-NC-SA 4.0.** This is supported by the Bristol readme and the Zenodo FathomDEM wording, and is consistent with CSIRO's and the Copernicus contractor's practice.\[1\]\[14\]\[22\]\[31\] Consequence: hazard maps and curves cannot be used commercially by others, and cannot be relicensed. Keep data out of the AGPL code tree, or mark it separately.
3. **Dual release.** Publish a GLO-30-based "open" hazard set (CC BY) and, separately, a FABDEM-based "research" set (CC BY-NC-SA). This is permitted, since each set follows its own source licence. It doubles maintenance and can confuse users.
4. **Ask for permission.** Write to laurence.hawker@bristol.ac.uk (academic) and fabdem@fathom.global (commercial), quoting the readme contacts. Ask whether they consider flood depth rasters computed from FABDEM to be "Adapted Material", and whether they will grant a written exception for derived hazard outputs. CC confirms licensors can grant different terms at any time.\[27\] Commercial terms are not published.
5. **Consider GEDTM30 (CC BY 4.0) as an open bare-earth alternative or additional benchmark.** Two independent evaluations place it close behind FathomDEM, and in Czechia ahead of FABDEM.\[32\] Neither was conducted in Africa.

Whichever option you choose, validate the chosen terrain against ICESat-2 ATL08 ground photons over the Massingir–Chókwè floodplain. No published African floodplain validation exists.

## Caveats

- This report is not legal advice. The core question, whether hydrodynamic outputs are "Adapted Material", has no authoritative answer from Creative Commons, and it depends on national copyright and database law.
- Some pages could not be opened. The CC legal code HTML page was blocked by a tool restriction (its text was taken from the search index and the .txt version). The FABDEM-V1-2 Changelog PDF, the Hawker 2022 supplementary Table S2 and the Uhe 2025 supplement were not opened. Wing et al. 2024 and the Gabon/Cape Town paper were seen only through the subagent or ResearchGate.
- Licence metadata conflicts exist: the data.bris "Non-Commercial Government Licence" field, and Fathom's press release omitting SA.\[19\] They do not change the conclusion, since both readings are non-commercial.
- Fathom co-authored FABDEM, FathomDEM and several of the accuracy papers. The independent benchmarks (Meadows, Bielski/DEMIX, Guth, Czechia) broadly agree on the ranking.\[7\]\[8\]\[9\]

## What's missing / what to search for next

- **Written licensor position on model outputs.** Email fabdem@fathom.global and laurence.hawker@bristol.ac.uk. Ask: (a) is a SFINCS depth raster "Adapted Material"? (b) is a commercial or derived-output licence available, at what price? (c) which is the correct licence field on data.bris?
- **University of Bristol Research Data Service** (data.bris): correct the metadata licence field.
- **Creative Commons:** info@creativecommons.org will not give legal advice, but the CC Mozambique/Africa affiliate network or the "CC Friendly Lawyers" list (both referenced in the CC FAQ) could address database rights in Mozambique and the UK.\[27\]
- **Database rights:** search "Mozambique database right copyright law Lei 9/2022" and "UK sui generis database right after Brexit CC 4.0" to settle whether Section 4 is engaged.
- **Africa validation:** search "ICESat-2 FABDEM Limpopo", "Mocuba flood DEM control points", "FathomDEM Africa validation 2026". Also obtain Hawker 2022 Table S2 and the Uhe 2025 supplement to check for African training tiles.
- **Open alternatives:** search "GEDTM30 floodplain accuracy Africa" and "GEDTM30 licence CC BY 4.0 Zenodo 15689805"; check DeltaDTM's licence for the lower Limpopo/Xai-Xai reach if the model extends toward the coast.
- **Licence handling in published studies:** read the data/licence statements of Carr et al. 2024 and Wing et al. 2024 in full to see how FABDEM-derived outputs were licensed.

## Sources

1. [FABDEM (Forest And Buildings removed Copernicus 30m DEM) - awesome-gee-community-catalog](https://gee-community-catalog.org/projects/fabdem/)
2. <https://data.bris.ac.uk/datasets/s5hqmjcdj8yo2ibzi9b4ew3sn/readme.txt>
3. [Frequently Asked Questions About CC\_cc what of you do yes-CSDN博客](https://blog.csdn.net/yuanmeng001/article/details/83895652)
4. <https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/DEM/resources/license/License-COPDEM-30.pdf>
5. [faq/faq-en.md at main · creativecommons/faq · GitHub](https://github.com/creativecommons/faq/blob/main/faq-en.md)
6. [FathomDEM: an improved global terrain map using a hybrid vision transformer model - IOPscience](https://iopscience.iop.org/article/10.1088/1748-9326/ada972/meta)
7. [Novel approach for ranking DEMs: Copernicus DEM improves one arc second open global topography](https://arxiv.org/pdf/2302.08425)
8. [Next Article in Journal](https://www.mdpi.com/2072-4292/17/23/3919)
9. [Vertical accuracy assessment of freely available global DEMs (FABDEM, Copernicus DEM, NASADEM, AW3D30 and SRTM) in flood-prone environments](<https://naturalhazards.com.au/sites/default/files/2024-02/Vertical%20accuracy%20assessment%20of%20freely%20available%20global%20DEMs%20%20FABDEM%20%20Copernicus%20DEM%20%20NASADEM%20%20AW3D30%20and%20SRTM%20%20in%20flood-prone%20environments%20(1)_0.pdf>)
10. <https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn>
11. [License the data: FABDEM - Fathom](https://www.fathom.global/insight/fabdem-download/)
12. [Global elevation gate: FABDEM non-commercial rights and Copernicus GLO-30 2026 access split · Issue #1139 · pokekarten/OpenCatastrophe-data · GitHub](https://github.com/pokekarten/OpenCatastrophe-data/issues/1139)
13. [FABDEM - University of Bristol](https://research-information.bris.ac.uk/en/datasets/fabdem-2/)
14. [FathomDEM v1-0 Americas](https://zenodo.org/records/14523356)
15. [FathomDEM v1-0 Eurasia and Africa](https://zenodo.org/records/14511570)
16. [(PDF) FathomDEM: an improved global terrain map using a hybrid vision transformer model](https://www.researchgate.net/publication/387972006_FathomDEM_an_improved_global_terrain_map_using_a_hybrid_vision_transformer_model)
17. [FathomDEM: an improved global terrain map using a hybrid vision transformer model - IOPscience](https://iopscience.iop.org/article/10.1088/1748-9326/ada972)
18. [FathomDEM Global Terrain Map Research](https://www.fathom.global/academic-papers/fathomdem-research-paper/)
19. [AI used to produce 30m-resolution global DEM - Spatial Source](https://www.spatialsource.com.au/ai-used-to-produce-30m-resolution-global-dem/)
20. [New research paper: FathomDEM - Fathom](https://www.fathom.global/newsroom/fathomdem-research-paper/)
21. [FathomDEM v1-0 Americas](https://explore.openaire.eu/search/result?pid=10.5281%2Fzenodo.14523356)
22. [CSIRO Data Access Portal - Seamless composite high resolution Digital Elevation Model (DEM) for the Murray Darling Basin Australia](https://data.csiro.au/collection/csiro:64134)
23. [FABDEM - Academic Torrents](https://academictorrents.com/details/a3ce54e3de8177011a3c6e1b9ed130e0467c3f4e)
24. [Legal Code - Attribution-NonCommercial-ShareAlike 4.0 International - Creative Commons](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en)
25. [Legal Code - Attribution-NonCommercial 4.0 International - Creative Commons](https://creativecommons.org/licenses/by-nc/4.0/legalcode.en)
26. [Attribution-NonCommercial-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.txt)
27. [Frequently Asked Questions - Creative Commons](https://creativecommons.org/faq/)
28. [Data - CC Public Wiki](https://wiki.creativecommons.org/wiki/data)
29. [Frequently Asked Questions - Creative Commons](https://creativecommons.org/faq/#does-my-use-violate-the-noncommercial-clause-of-the-licenses)
30. [Stanford CIS](https://cyberlaw.stanford.edu/blog/2009/09/creative-commons-release-noncommercial-use-study)
31. [D3 - Description of feasible scenarios for the review and upgrade of EU-Hydro](https://land.copernicus.eu/en/products/eu-hydro/eu-hydro_d3_scenarios_v1-0_forpub.pdf/@@download/file)
32. [Validation of Global 30 m DEMs Over Czechia Identifies FathomDEM as the Most Accurate Model](https://link.springer.com/article/10.1007/s41064-026-00399-6)
33. [MERIT DEM: Multi-Error-Removed Improved-Terrain DEM](https://hydro.iis.u-tokyo.ac.jp/~yamadai/MERIT_DEM/)
34. [GitHub - yani-rivera/SDG13-HND-FLOOD: SDG13-HND-FLOOD · GitHub](https://github.com/yani-rivera/SDG13-HND-FLOOD)
35. [Copernicus DEM GLO-30 (2024\_1): Global 30m Digital Elevation Model | Earth Engine Data Catalog | Google for Developers](https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_DEM_GLO30_2024_1)
36. [Copernicus Digital Elevation Model (DEM) - Registry of Open Data on AWS](https://registry.opendata.aws/copernicus-dem/)
37. [Copernicus DEM - Global and European Digital Elevation Model](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)
38. [A 30 m global map of elevation with forests and buildings removed - IOPscience](https://iopscience.iop.org/article/10.1088/1748-9326/ac4d4f)
39. [NHESS - Assessing LISFLOOD-FP with the next-generation digital elevation model FABDEM using household survey and remote sensing data in the Central Highlands of Vietnam](https://nhess.copernicus.org/articles/24/539/2024/)
40. [Vertical accuracy assessment of freely available global DEMs](<https://www.bushfirecrc.com/sites/default/files/2024-02/Vertical%20accuracy%20assessment%20of%20freely%20available%20global%20DEMs%20%20FABDEM%20%20Copernicus%20DEM%20%20NASADEM%20%20AW3D30%20and%20SRTM%20%20in%20flood-prone%20environments%20(1)_0.pdf>)
41. [Validation of FABDEM, a global bare-earth elevation model, against UAV-lidar derived elevation in a complex forested mountain catchment - IOPscience](https://iopscience.iop.org/article/10.1088/2515-7620/acc56d)
42. [On the use of global DEMs in ecological modelling and the accuracy of new bare-earth DEMs](https://www.researchgate.net/publication/325270505_On_the_use_of_global_DEMs_in_ecological_modelling_and_the_accuracy_of_new_bare-earth_DEMs)
43. [(PDF) Assessment of the global Copernicus, NASADEM, ASTER and AW3D digital elevation models in Central and Southern Africa](https://www.researchgate.net/publication/377874550_Assessment_of_the_global_Copernicus_NASADEM_ASTER_and_AW3D_digital_elevation_models_in_Central_and_Southern_Africa)
44. [Frontiers](https://www.frontiersin.org/journals/environmental-science/articles/10.3389/fenvs.2024.1330295/full)
45. [A 30 m Global Flood Inundation Model for Any Climate Scenario - Wing - 2024 - Water Resources Research - Wiley Online Library](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2023WR036460)
46. [Abstract EGU25-12482](https://meetingorganizer.copernicus.org/EGU25/EGU25-12482.html)
47. [Compound Coastal Flood Hazard Assessment of the Nigerian Coastline](https://assets-eu.researchsquare.com/files/rs-9326217/v1/98eb1824-7849-454f-8029-62e1731a21a1.pdf)
