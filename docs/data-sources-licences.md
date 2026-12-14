# Data sources in use: licences and commercial use

Date: 2026-12-14 · branch `hail/radar-north` · draft for Yuri. Companion to `docs/data-sources.md` (the full
catalogue, including probed and candidate sources); this page covers only the sources the hail, wind and
tornado pipelines use, and asks one question of each: **could a commercial re-work use it as it is?**

How this was checked: a web search of each publisher's terms on 2026-12-14 (one research pass, Sonnet),
then the two statements the lightning conclusion rests on were re-read from the live pages here (marked
"read here"). Other quotes came through a summarising fetch and should be re-read before anyone relies on
them in a contract. This is not legal advice.

## Lightning: the one source with a real problem

**What we use.** MRMS `NLDN_CG_005min_AvgDensity_00.00` from the AWS bucket `noaa-mrms-pds` (NOAA Open Data
Dissemination, NODD): cloud-to-ground flash density on a 0.01° grid, derived from Vaisala's National Lightning
Detection Network. Code `src/crc_lab/radar/lightning.py`, card `docs/data-cards/radar/nldn-lightning.md`.

**What it is used for.** Only requirement R3: a daytime MESH pixel enters the radar–report calibration pairs
only if a cloud-to-ground flash fell within 40 km in the hour of its maximum (Wendt & Jirak 2021). It does not
enter the hazard, the event set or the loss directly.

**How much it matters (pilot box, report 7 §13).** The rule removed 450 of 30,444 masked MESH pixels ≥ 19 mm
(1.5%), none in a unit-day with a report; the conversion from MESH to hail size is the same with and without it
(438 pairs either way). In the study area (report 8 §2b) it removes 714 of 48,085 pixels (1.5%) and moves the radar loss by 0.1%.

**Second source built and compared (2026-12-14).** GOES-16/19 GLM flashes for the 778 hours the study-area pairs test (`src/crc_lab/radar/glm.py`; 139,772 files, 74 GB streamed, 51 min, nothing kept but the flashed cells). With the same rule, GLM and NLDN agree on 99.96% of the 48,085 pixels (21 pixels confirmed by GLM only, none by NLDN only); the conversion is the same to 0.1 mm and the loss differs by 0.1% (report 8 §2b, §8). GLM can replace NLDN for R3 without changing the results.

**What the terms say.**

| Statement | Source |
| --- | --- |
| "NOAA data disseminated through NODD are open to the public and can be used as desired. … NOAA requests attribution for the use or dissemination of unaltered NOAA data." The page does not mention NLDN. (read here) | AWS Registry, `registry.opendata.aws/noaa-mrms-pds/` |
| "Under an agreement between NOAA and Vaisala, both the data and NCEP lightning decoders are restricted to remain within NOAA. These data … may not be redistributed at any time to entities outside of NOAA, nor to any other U.S government agency, any educational institution or research group, any foreign agency, or anyone in the general public." The page is about the raw NLDN feed at NCEP; it says nothing about gridded or derived products. (read here) | NCEP Central Operations, `nco.ncep.noaa.gov/pmb/docs/restricted_data/lightning/` |
| NCEI's NLDN products are "only available to NOAA employees and contractors"; certified flash data are "available for a fee from the Vaisala corporation". | `ncei.noaa.gov/products/lightning-products` |
| A 2022 Unidata support reply: the MRMS team "were told to remove the gridded CG Lightning product … due to proprietary/contract reasons, and had to change it over to a density product". Second-hand. | `support.unidata.ucar.edu/archives/awips/msg01336.html` |

**Reading.** So it is not an academic-only dataset in the usual sense. The raw NLDN data are restricted
to NOAA. The density grid is published under open NODD terms, apparently in a form chosen to fit the Vaisala
agreement. No public text says the density may, or may not, be used in a paid service. For a commercial
re-work, treat it as **unclear: fine for this research build, not to be relied on commercially until NOAA or
Vaisala confirms**. Three places could settle it:

1. NCEP Central Operations (`ncep.nco.ccsdata@noaa.gov`, the contact on the restricted-data page).
2. The MRMS team at NSSL, or the NODD contacts on the AWS registry page.
3. Vaisala (Xweather) licensing.

**Alternatives.**

| Option | Licence | Fit for R3 | Cost to adopt |
| --- | --- | --- | --- |
| Drop the rule | none needed | In the pilot it changed nothing measurable (above) | none; a flag in `stage_r` |
| GOES-16/19 GLM L2 flashes (`noaa-goes16`, `noaa-goes19`, NODD); **built, see above** | NODD open terms (same text as MRMS); data.gov lists CC0 | Total lightning (in-cloud plus ground), not cloud-to-ground only. Detection efficiency in West Texas storms is reported as low, under 20% for small, dim flashes (GOES-R GLM science meeting, Clayton 2020; not read here). Adequate as an "any lightning within 40 km in the hour" test, less so as a flash count | many small files (20-s granules, full disk); gridding to 0.01°, hours of pull for the pair hours only |
| NASA GHRC gridded GLM (DOI 10.5067/GLM/GRID/DATA101) | licence not stated on the record; NASA data are normally open; ask `support-ghrc@earthdata.nasa.gov` | as GLM | smaller than gridding L2 ourselves |
| Vaisala NLDN or GLD360 archive, commercial | contract; terms not public | the best match (it is the same network) | price on request |
| Earth Networks ENTLN | commercial; terms not found | total lightning | price on request; API history said to be 24 months |
| WWLLN | University of Washington copyright, "available at nominal cost", research cadence | lower detection efficiency over the U.S. | licence needed for commercial use |
| Blitzortung | CC BY-SA 4.0 but "may not represent commercial interests"; use for "risk analysis" not allowed | — | not usable |

**Proposal.** Make GLM the main lightning source for anything that may become commercial (open NODD terms,
same results), and keep NLDN as the check while its status is unclear. Yuri's decision (report 8 §9, question 4).

## Other sources the pipelines use

"Commercial" = may a paid service use the data and publish products derived from it. Federal U.S. works with no
licence text are taken as public domain by the general rule ("The information on National Weather Service (NWS)
Web pages are in the public domain, unless specifically noted otherwise", `weather.gov/disclaimer`). Endorsement
may never be implied, and modified data may not be passed off as original.

| Source | Used for | Licence or terms | Commercial | Attribution / note |
| --- | --- | --- | --- | --- |
| MRMS MESH (`noaa-mrms-pds`): daily and hourly maxima | radar hazard, event set, pairs | NODD open terms | yes | "NOAA Multi-Radar/Multi-Sensor System (MRMS) was accessed on DATE from https://registry.opendata.aws/noaa-mrms-pds" |
| MYRORSS (`noaa-oar-myrorss-pds`) | swath library 1998–2011 | NODD open terms | yes | cite registry and Williams et al. |
| Iowa State Mesonet MRMS archive | MRMS 2019-09-28 to 2020-10-13 | "There are no usage restrictions for this website" | yes | the data are NOAA's (above) |
| GridRad-Severe MESH (Zenodo 13887225) | era offsets | CC BY 4.0 | yes | cite DOI 10.5281/zenodo.13887225 (Homeyer) |
| NARR (NOAA PSL) | environmental weight | no licence; "we ask that you acknowledge us" | yes (federal) | "data provided by the NOAA PSL, Boulder, Colorado, USA" |
| WSR-88D site list (NCEI HOMR) | radar range, beam height | federal | yes | — |
| GHS-POP R2023A (JRC) | population mask | CC BY 4.0 | yes | Schiavina et al. 2023 |
| NCEI Storm Events | reports, curves, pairs | "Cite dataset when used as a source"; NWS does not guarantee accuracy | yes | — |
| NCEI SWDI hail signatures | hail evidence | federal | yes | licence text not found |
| SPC tornado database | tornado | federal (SPC page itself refused automated access) | yes | — |
| NOAA GHCNh hourly | gust stations | no licence text found on the product page | probably yes | check the readme for third-party parts |
| NIST extreme wind database | station check | federal; no terms found | probably yes | — |
| NOAA ISD station history | station lookup | federal | yes | — |
| NCEI climate divisions | gust regions | federal; no terms found | probably yes | — |
| NIST TN 2242, SPC EF scale | tornado parameters | federal publications | yes | cite |
| USPVDB (USGS/LBNL) | plants | CC0 | yes | Fujita et al., DOI 10.5066/P9IA3TUS |
| NREL ATB | plant value | CC BY 4.0 (OEDI record; ATB site not reached) | yes | cite the ATB year |
| Census boundaries, tracts, TIGER roads | Texas outline, reporting-bias covariates | public domain (no licence page reached); "TIGER" is a trademark | yes | do not use the name in a product name |
| NWS forecast zones | event geometry | federal | yes | — |
| CRC Open (RiskThinking.AI) | explorer, validation | **CC BY-NC 4.0** ("Free for non-commercial use") | **no** without a licence | commercial access through RiskThinking (CDT); `opensource@riskthinking.ai` |
| crc-sdk, crc-framework (code) | fits, event loss | **AGPL-3.0-or-later** | yes, with obligations | offering them inside a network service obliges sharing that service's source |
| OpenStreetMap through OpenFreeMap / OpenMapTiles | basemap | ODbL (OSM), MIT (OpenFreeMap); "Is commercial usage allowed? Yes." | yes | "OpenFreeMap © OpenMapTiles Data from OpenStreetMap"; OpenFreeMap's terms cap automated downloads, so a product at volume should host its own tiles |

## For a commercial re-work: the list

1. **Lightning (NLDN through MRMS)**: unclear; ask NOAA, or replace it with GOES GLM, or drop the rule (above).
2. **CRC Open data**: non-commercial; a licence from RiskThinking, or keep it out of the product (the hail
   pipeline does not need it: it is used by the explorer and the validation pages).
3. **crc-sdk / crc-framework**: AGPL; fine for internal batch runs, but a hosted service that runs them
   would have to publish its source. Decide before building a service around them.
4. **Basemap tiles**: self-host from OSM data (ODbL, attribution), not OpenFreeMap's public servers.
5. Everything else is NOAA/NIST/USGS/Census public domain, or CC0, or CC BY 4.0 with attribution.

## Questions only a direct inquiry can settle

- MRMS NLDN density: is it covered by the NOAA–Vaisala restriction? (NCEP NCO, NSSL MRMS, NODD)
- Vaisala: price of NLDN or GLD360 archive data for Texas, 2018–2025, and terms for derived products.
- GHRC gridded GLM licence.
- RiskThinking: commercial terms for CRC Open, and whether validation-only use counts as non-commercial.
