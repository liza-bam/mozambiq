# Flood-protection dikes of Chókwè and the lower Limpopo (Macarretane to Chókwè/Guijá): public sources, levels, history and data holders

There is no public, georeferenced alignment or surveyed crest-level profile for the Chókwè dikes. The best public sources give partial answers. ARA-Sul and World Bank documents give the length, condition and average height of the system: about 88 km of Chókwè dike (87.9 km in ARA-Sul's 16th SILUSBA condition table) with an average height of 3.5 m. A 2001 JICA design report gives one design crest level: EL 38.00 for the dike at the Macarretane intake, with no datum stated. Government and press sources give the names of dike sections and breach sites. The actual line and crest data sit with ARA-Sul and DNGRH and have to be requested. They include an ARA-Sul QField dike cadastre and a 1 m LiDAR survey of the Limpopo flown under World Bank project P149629.\[1\]\[2\]\[3\]

## TL;DR
- **Alignment:** no public map, shapefile or coordinates of the Chókwè dike line were found. What is public:
  - named sections: Machua (also written "Machine"), Chissime, Matuba Norte/Sul, Chilembene, Chiguidela, Chalucuane;
  - an ARA-Sul condition table (16th SILUSBA) totalling 87.9 km for Chókwè: 15.2 km good, 58.7 km medium, 14.0 km bad;
  - a World Bank table: "Chokwe … 88,00 [km total] 17,60 [km to rehabilitate] 3,5 [m average height]".
- **Levels:** the only design crest level found is JICA/Nippon Koei 2001: "Crest elevation of the dike is set at EL 38.00", 1.2 m above a 100-year water level of EL 36.80, at the Macarretane intake. No datum is stated. No surveyed crest profile for the Chókwè town or scheme dikes is public.
- **History and data:**
  - The construction date is disputed. Jornal Domingo (press) says the decision to build was taken in 1956. Máriam Abbas (Observador Rural nº 62, OMR, 2018), citing Valá (2006), says "Foi construído em 1977 um dique de defesa, de terra, de 90Km de comprimento".
  - Breaches are documented by the government for 2012/13 and after 2022–23. The 2013 works restored only a 1-in-20-year standard. In 2026 an ARA-Sul bulletin relayed by Preto e Branco reported "galgamento dos diques de proteção em Chókwè, Guijá e Macarretane". O País (26 Nov 2026) reported that the irrigation scheme "sofreu 12 rombos".
  - The data are held by ARA-Sul (dike management and cadastre), DNGRH (LiDAR, flood decision-support system, P180171 design studies), the World Bank (project files) and JICA (2001 drawings).

## Key Findings

1. **The system is about 88 km long and about 3.5 m high on average, according to official tables. No public line exists.** Two independent official sources agree on about 88 km:
   - An ARA-Sul condition table (16th SILUSBA) sums to 87.9 km: 15.2 km good (17.24%), 58.7 km medium (66.79%), 14.0 km bad (15.96%). It plans 1.5 km of CERC works and 17.6 km under the Climate Resilience programme, which would bring the "bad" length to 0 km.
   - The World Bank P180171 resettlement framework lists 88 km.\[4\]
2. **Only one crest elevation is public, and it is not for the town dike.** JICA set the dike crest at the new Macarretane intake at EL 38.00 with 1.2 m freeboard, but the report never defines the vertical datum. Treat it as a local design datum until ARA-Sul or HICEP confirm the reference.
3. **The design standard is low.** After 2013 the World Bank-financed works restored the dikes only "to their pre-flood capacity, which the GoM assessed as adequate for a one in 20-year flood event".\[5\] Your SFINCS model should assume the dikes will be overtopped in events like 2000 and 2026.
4. **Breach locations are known by place name, not by coordinate:**
   - 2013: Matuba Norte, Chissime and Machine, Matuba Sul, Chiguidela, Chalucuane, plus the scheme's drain gates (Vala I–III, AGRI-Sul).\[6\]
   - 2026: Chiguidela (a canal that doubles as a dike), the Machua threat, overtopping at Chókwè, Guijá and Macarretane.\[7\]\[8\]\[9\]\[10\]
5. **The best path to a usable dike layer is a formal data request** to ARA-Sul (Limpopo basin management unit) and DNGRH. Ask for three things: the QField/QFieldCloud dike cadastre, the P149629 LiDAR DEM, and the P180171 dike design studies. Then check what you receive against Copernicus EMSR857 flood edges and pre/post-flood optical imagery.

## 1. Alignment: maps, figures, coordinates, descriptions

| Source | What it gives | Page | Quote (≤25 words) | Type |
|---|---|---|---|---|
| ARA-Sul presentation, 16th SILUSBA, "Gestão de diques de protecção contra cheias usando plataformas digitais", https://www.aprh.pt/16silusba/docs/16SILUSBA_211.pdf | Limpopo has about 160 km of public dikes. Chókwè condition table: Good 15.2 km, Medium 58.7 km, Bad 14.0 km. Cadastre built in QField. | Slides "Contextualização" and "Ponto de situação" (slides not numbered) | "A bacia do Limpopo tem cerca de 160 km de diques públicos, que protegem perímetros de regra, estradas, cidades e vilas" | Primary (agency presentation). Maps on the slides were not extractable as text\[11\] |
| World Bank P180171, Quadro da Política de Reassentamento, March 2023, https://documents1.worldbank.org/curated/en/099032923104020986/pdf/P1801710559faf0050808f0981333785ab6.pdf | Table 3 "Diques por intervencionar": Chókwè, rehabilitation, 241,000 people, 88 km total, 17.6 km to rehabilitate, 3.5 m average height\[4\] | p. 6 | "Chokwe Reabilitação Proteção de comunidades e infraestruturas agrícolas 241 000 88,00 17,60 3,5" | Primary (government/World Bank safeguards)\[4\] |
| JICA/Nippon Koei, Basic Design Study Report, Rehabilitation of Chokwe Irrigation Scheme, June 2001, https://openjicareport.jica.go.jp/pdf/11671443_01.PDF | A dike around the Macarretane area on the right bank. The General Canal runs about 1.5 km from the river. Figure 2.3.1 "Layout of Chokwe Irrigation Scheme" is on p. F-1.\[12\] | S-3; p. 14; list of figures p. iv | "the rehabilitation plan of the dike to be provided surrounding the Macarretane area in the right bank of the Limpopo River" | Primary (design report)\[12\] |
| Same JICA report | Canal route relative to the river | p. 14 | "distributed to the Scheme through the General Canal running on a route in parallel along the route of 1.5 km far from the Limpopo River" | Primary |
| Government plan approved by the Council of Ministers, 12 Nov 2013 (FAOLEX), https://faolex.fao.org/docs/pdf/moz158408.pdf | Named Chókwè dike sections for Phase II rehabilitation\[6\] | Page unknown | "Diques de Matuba Norte Chissime e Machine, Matuba Sul, Chiguidela e Chalucuane no Distrito de Chókwè"\[6\] | Primary, but **the PDF could not be opened** (blocked by bot detection); the quote comes from the search-engine excerpt only\[6\] |
| O País, 31 Oct 2024, https://opais.co.mz/reabilitados-22-km-de-diques-na-provincia-de-gaza/ | Sections rehabilitated after the 2022–23 breaches\[13\] | Web page | "foram intervencionadas as secções de diques de Chókwè – Chissime e Machua, Matuba e Chilembene" | Secondary (press, quoting the Minister)\[13\] |
| ARA-Sul communiqué reported by Preto e Branco, https://pretoebranco.co.mz/noticia/ara-sul-alerta-para-subida-do-caudal-e-risco-de-inundacoes-em-chokwe | Locates the Machua dike at the Elefantes–Limpopo confluence and names the areas behind it | Web page | "na confluência dos rios Elefantes e Limpopo, onde o fluxo de água poderá romper o dique de Machua" | Secondary (press relaying an ARA-Sul communiqué)\[8\] |
| Ministério da Planificação e Desenvolvimento (MPD), https://mpd.gov.mz/mpd-perspectiva-reconstrucao-resiliente-e-transformacao-produtiva-de-gaza/ | At Chiguidela, a section of the main canal is also the defence dike | Web page | "O troço danificado desempenha simultaneamente as funções de canal de rega e dique de defesa." | Primary (government ministry)\[9\] |

What these mean for tracing the line:
- Machua sits at the Elefantes–Limpopo confluence, upstream of Chókwè. The areas behind it are the villages of Djodjo and 25 de Setembro and bairros 2 and 5 of Chókwè town.\[8\] The line therefore runs on the right (south-west) bank from near the confluence towards the town.
- Chissime, Matuba, Chilembene, Chiguidela and Chalucuane lie further downstream along the scheme's river side.
- Macarretane has its own right-bank ring dike around the intake.

No public source gives coordinates for any of these.

## 2. Crest levels and heights above the floodplain, with datum

| Source | Value | Page | Quote (≤25 words) | Datum and caveat |
|---|---|---|---|---|
| JICA/Nippon Koei 2001 (URL above) | Dike crest EL 38.00. 100-year water level EL 36.80. Freeboard 1.2 m. Crest width 6 m.\[12\] | p. 20, item (g); also S-3 | "Crest elevation of the dike is set at EL 38.00 based on the water level of EL 36.80 corresponding to 100–year probable flood." | The report defines "EL = Elevation (m)" only. **No vertical datum stated.** Applies to the dike at the Macarretane intake, not the town dike. |
| Same report, related levels | Macarretane full supply level EL 32.58. Intake sill EL 30.00. Canal water level WL 31.16 at the head and 29.53 at the end.\[12\] | p. 20; p. 19 | "Design intake water level is determined to be EL 31.38 lower by 1.2m compared with full supply level of EL 32.58" | Same undefined datum. Useful for checking whether your DEM is offset from the design datum. |
| World Bank P180171 QPR 2023 (URL above) | Chókwè dike "Altura média (m)" (average height) = 3.5 | p. 6, Table 3 | "Extensão total (Km) … Extensão a intervir (Km) … Altura média (m)" | A height, not a crest elevation. The reference surface is not stated.\[4\] |
| ARA-Sul 16th SILUSBA (URL above) | Qualitative only: sections with lowered crest levels | Final slide | "os diques apresentam diversas anomalias como, rombos em várias secções, troços com cotas rebaixadas, ravinas, entre outros" | No numbers given\[11\] |
| Jornal Domingo, 3 Mar 2013, https://jornaldomingo.co.mz/reportagem/comeco-e-fim-dos-dilemas-de-chokwe/ | "about eight metres", clay | Web page | "O actual dique possui cerca de oito metros, é feito de terra argilosa"\[14\] | **Press only.** It conflicts with the official 3.5 m average. Treat it as unreliable or as a local maximum.\[14\] |
| World Bank ICR00005264, 2021, https://documents1.worldbank.org/curated/en/432801624030222109/pdf/Mozambique-Water-Resources-Development-Project.pdf | Design standard after 2013: 1-in-20 years (target was 1-in-50)\[5\] | p. 18, para 36; p. 47 | "rehabilitation works restored the dikes to their pre-flood capacity, which the GoM assessed as adequate for a one in 20-year flood event" | No levels given\[5\] |

No source found gives a surveyed crest profile or a crest level in a national datum for the Chókwè town or scheme dikes. No crest level is estimated here.

## 3. Construction, rehabilitation and breach history

**Construction**
- **1950s:** The scheme was developed "from 1950s to 1970s" (JICA p. 3). The Macarretane weir was built 1953–55 (JICA p. 9).\[12\]
- **1956 or 1977 (conflicting secondary sources):**
  - Jornal Domingo states that "em 1956 foi tomada a decisão de construir um dique de protecção do sistema de regadio".\[14\] That is a decision date, not a completion date.
  - Máriam Abbas (Observador Rural nº 62, OMR, May 2018), citing Valá (2006), states "Foi construído em 1977 um dique de defesa, de terra, de 90Km de comprimento, ao longo do rio Limpopo". This was seen in a search excerpt only; the fetched PDF was cut off before that page.
  - No primary construction record was found.

**2000 flood**
- **When the town flooded:**
  - Relief reporting: "The river burst its banks on February 27, leaving all of Chokwe underwater" (UNICEF USA sitrep, https://reliefweb.int/report/botswana/mozambique-floods-situation-report-14-mar-2000; secondary).\[15\]\[16\]
  - Jornal Domingo gives 23:40 on 27 Feb 2000.\[14\]
- **Cause as reported by World Relief:** "a dam upstream on the Limpopo River broke" (https://reliefweb.int/report/mozambique/dam-breaks-flooding-mozambican-town-world-relief-staff-mounts-rescue-operation). \[17\] This is an unverified NGO statement; no dam failure is confirmed elsewhere.
- **No primary document found gives the location of a 2000 dike breach.**
- **Damage recorded by JICA:**
  - The Old Regulator "has overturned, due to scouring … from the flood discharge in February 2000" (p. 10).\[12\]
  - The Drain Inlet "was destroyed by the flood of February 2000" (p. 12).\[12\]
- **Weir overtopping:** Jornal Domingo reports debris on the Macarretane bridge deck, which shows the weir was overtopped (press only).\[14\]

**After 2000**
- Donors agreed at Paris in May 2000 to fund "rehabilitation work of Macarretane Weir and rehabilitation of the flood dike surrounding Macarretane area" (JICA p. 1).\[12\]
- The EU was assigned "right bank repairing around Macarretane Weir" (JICA S-1).\[12\]
- The JICA grant aid for the canal and intake works was signed in 2001 and 2002 (JICA project pages 0105400/0207500).\[18\]\[19\]

**2013 flood**
- **Government record:** the 2012/13 rainy-season review reported "vários rompimentos nos diques de defesa das Cidades de Chókwè e Xai-xai" (FAOLEX plan, search excerpt only; PDF not opened).\[6\]
- **Repairs planned in that document, by phase:**
  - Phase I: plug breaches so Macarretane can keep feeding the scheme.\[6\]
  - Phase II: Matuba Norte, Chissime and Machine, Matuba Sul, Chiguidela, Chalucuane.\[6\]
  - Phase III: the scheme's dike and gates of Vala I, II, III and Vala da AGRI-Sul.\[6\]
- **Cause, secondary sources:**
  - NASA Earth Observatory, citing UN Situation Report No. 2 of 24 Jan 2013, attributed the rise partly to "an unstable levee that had been damaged by a tropical storm in 2012"\[20\] (https://science.nasa.gov/earth/earth-observatory/close-up-of-flooding-in-mozambique-80297/).
  - AFP reported a UN finding that a damaged dyke needing "$27 million in repairs" was "one of the main issues that prompted the worsening"\[21\] (https://phys.org/news/2013-02-mozambique-due-early.html). \[21\]\[22\]
- **Satellite maps:** UNOSAT published TerraSAR-X (24 Jan 2013) and WorldView-2 (26 Jan 2013) flood maps of Chókwè\[23\]\[24\] (https://reliefweb.int/map/mozambique/situation-update-2-floods-over-chokwe-gaza-province-mozambique-29-jan-2013).
- **Repairs, 2013–14:** an IDA Additional Financing of US$32 m to P107350 (via P146098) paid for the repairs:\[5\]
  - "50 kilometers (km) of dyke system were rehabilitated … protecting a population of about 287,100 people" (ICR p. 18).\[5\]
  - Works covered "repairing damaged sections … widening the base of the dikes, reinforcing slopes and foundations" (ICR p. 18).\[5\]
  - Five works lots; four were complete by December 2014 (ICR p. 18, footnote 37).\[5\]
  - The ICR does not name the lots.

**2022–23 breaches and 2024 repairs (press only)**
- 22 km of Limpopo dikes were repaired after "rombos na época chuvosa 2022-2023".\[13\]
- The works "consistiram em elevações dos diques" (i.e. raising the dikes).\[13\]
- Chókwè sections repaired: Chissime and Machua, Matuba, Chilembene (O País, 31 Oct 2024).\[13\]

**2026 flood**
- **Mapping and onset:**
  - Copernicus EMS Rapid Mapping EMSR857 was triggered on 17 Jan 2026 (https://global-flood.emergency.copernicus.eu/news/231-Flooding%20in%20Mozambique,%20December%202025%20to%20February%202026/). \[25\]\[26\]\[27\]
  - The International Charter was activated (no. 1015) on 25 Jan 2026.\[28\]
  - Water entered Chókwè town around 15:00 on 16 Jan 2026 (O País, https://opais.co.mz/cheias-avancam-sobre-chokwe-e-colocam-cidade-em-risco/). \[29\]\[30\]
- **Dike performance (secondary only):**
  - An ARA-Sul, IP bulletin, as relayed by Preto e Branco, states: "Na bacia do Limpopo, além do galgamento dos diques de proteção em Chókwè, Guijá e Macarretane, a circulação permanece cortada em múltiplos troços". The same bulletin reports Massingir discharging 1,288.97 m³/s (https://pretoebranco.co.mz/noticia/regiao-sul-mantem-alerta-hidrologico-rios-acima-da-cota-e-estradas-interditadas-por-48h). This is overtopping, not necessarily breaching.
  - ARA-Sul warned the Machua dike could breach (communiqué via the same outlet).\[8\]
- **Damage to the irrigation scheme:**
  - O País (Ângelo Tsane, 26 Nov 2026) reported "A infra-estrutura sofreu 12 rombos".\[31\] The scheme can irrigate "mais de 33 mil hectares", and the damage affects "12 mil produtores agrícolas" (https://opais.co.mz/atraso-na-reabilitacao-dos-diques-agrava-riscos-de-inundacoes-em-gaza/).
  - The Chiguidela breach of the canal-dike affects about 2,600 ha (MPD, primary).\[7\]\[9\]
  - INIR reported "rupturas de diques"\[32\] (https://inir.gov.mz/conselho-de-direccao-do-inir-ip-avalia-impactos-das-cheias-nos-regadios-do-chokwe-e-baixo-limpopo-na-provincia-de-gaza/).
- **Extent:** 88% of Chókwè district flooded and "2.258 quilómetros quadrados ficaram submersos desde 15 de janeiro" (Lusa via RTP, https://www.rtp.pt/noticias/mundo/cheias-nunca-vistas-em-chokwe-ocuparam-88-do-celeiro-de-mocambique-e-ameacam-com-fome_n1716946). \[33\]\[34\]
- **Repairs:** emergency dike repairs launched on 2 Jul 2026 were described as behind schedule in late 2026\[35\] (O País, as above).\[31\]\[36\]

## 4. Who holds the data

| Holder | What they hold, per the sources | Evidence |
|---|---|---|
| **ARA-Sul** (Limpopo basin management unit, Xai-Xai/Chókwè) | Legal responsibility for dike management. QField/QFieldCloud inspection cadastre of the southern dikes.\[11\] Operates Macarretane. Gauges at Combomune, Chókwè and Sicacate.\[8\] | 16th SILUSBA: "as ARA´s tem … a gestão e manutenção de diques de protecção contra cheias" (Decreto 78/2019). ICR p. 36: Macarretane "operated by the … Limpopo watershed management units … within ARA-Sul".\[8\] |
| **DNGRH** | Limpopo flood decision-support system (DSS). Integrated flood management plan.\[5\] Dike priority table. Implements P180171, whose tasks include updating flood models for Chókwè, Xai-Xai and Guijá.\[4\] | ICR p. 16: "The DSS is managed by DNGRH … access has been shared with ARA-Sul". QPR p. 4.\[4\] |
| **World Bank** | PAD702 (2013 AF) and its ISRs and aide-memoires. P149629 LiDAR project (US$9.1 m). P180171 procurement plan, which lists "Construction/rehabilitation works of flood protection dikes in Chókwe" (snippet only).\[37\] | ICR p. 16: plan "made extensive use of light detection and ranging (LiDAR) data generated by aerial surveys conducted under another Bank project".\[2\]\[5\]\[38\] |
| **Consultec (Maputo)** | HEC-RAS 5.0 hybrid 1D-2D model of the lower Limpopo, built on 1 m LiDAR, calibrated to the January 2013 flood and validated against 2000 and 1996. Dike scenarios were modelled for Xai-Xai. | https://aprh.pt/14silusba/docs/14SILUSBA_88.pdf, p. 2: "topografia de alta resolução espacial [1 m], resultante de levantamento LiDAR"\[3\] |
| **JICA / Nippon Koei** | 2001 design report and its basic-design drawings. The figures and drawings are in companion PDFs 11671443_02–06, which were not opened. | https://openjicareport.jica.go.jp/833/833/833_521_11671443.html \[39\] |
| **HICEP / INIR** | Operation and maintenance of the scheme's primary system. INIR led the 2026 damage assessment.\[12\]\[32\] | JICA p. 24 and S-6. INIR page above. |
| **UEM** | Thesis by Albertino Thenesse Sinate (2002; advisers Roland Brouwer and Rui Brito) on gauge E-35 Chókwè and Macarretane flood mapping. At E-35 it gives the 2000 peak as "cota de 31,57 metros, um caudal de 12973 m3/s e uma largura inundada de cerca de 8770 metros". From a Pearson III fit it puts the return period at "5000 anos". No dike data found. | http://monografias.uem.mz/jspui/handle/123456789/1821 |
| **AfDB** | Massingir Dam rehabilitation completion reports. No dike geometry found. | AfDB PCR links in search results (not fetched) |

## How to trace the alignment on imagery with what is public

1. **Anchor points from the documents:**
   - The Macarretane intake ring dike: right bank, about 200 m from the river, about 1 km upstream of the weir (JICA p. 19–20).\[12\]
   - The General Canal, running about 1.5 km from the river.\[12\]
   - The Elefantes–Limpopo confluence (Machua).\[8\]
   - The named localities Chissime, Matuba, Chilembene, Chiguidela and Chalucuane.
2. **Use EMSR857 vector products** (observed flood extent, and flood traces where present). A dike that held shows as a sharp, straight flood edge; a breach shows as a lobe or fan of water and sediment. Download from the Copernicus EMS/JRC catalogue (https://data.europa.eu/data/datasets/f3b5a55c-c935-5a99-a567-35cf076290bc). \[40\]
3. **Look for fresh earthworks** (bare, compacted embankment surfaces) in archive imagery. The repair campaigns in 2013–14 and 2024, and the emergency works from July 2026, will show up this way. This works well on Sentinel-2 or high-resolution archives.
4. **Do not rely on GLO-30 to set crest heights.** At 30 m posting it will under-represent a 3.5 m-average embankment with a narrow crest; the JICA crest width is 6 m. Use GLO-30 only to locate the line. Take levels from the ARA-Sul cadastre or the P149629 LiDAR.

## Recommendations
- **Send a formal request** to ARA-Sul (Direcção / Unidade de Gestão da Bacia do Limpopo) and DNGRH. Ask for:
  - the dike cadastre exported from QFieldCloud, as GeoPackage or shapefile with crest heights;
  - the P149629 Limpopo LiDAR DEM and its vertical datum;
  - the post-2013 as-built drawings for the five lots;
  - the P180171 dike design studies.
  - Mention your open-model purpose and offer to share results.
- **Until the data arrive, run SFINCS in two configurations,** with no claimed crest levels:
  - (a) dikes as weirs at heights taken from LiDAR or a field survey;
  - (b) no dikes.
  - Use the documented 1-in-20-year standard and the 2026 overtopping reports as qualitative checks.
- **Ask JICA** (openjicareport) for the drawing annex of report 11671443 and confirm the "EL" datum with HICEP or ARA-Sul before using EL 38.00 anywhere.

## Caveats
- The FAOLEX government plan, the source of the 2013 section names, could not be opened. Its quote is from a search excerpt only.
- The 2026 statements on overtopping, breaches and the Machua risk come through the press (Preto e Branco, O País, Lusa). The original ARA-Sul bulletins were not retrieved.
- The dike height figures conflict: 3.5 m average (World Bank/DNGRH table) against "about eight metres" (Jornal Domingo, 2013).\[13\]\[14\] Prefer the official figure.
- The JICA EL 38.00 is a 2001 design value for one local dike. It has no stated datum and says nothing about as-built or current crest levels.

## What's missing / what to search for next
- **PAD702** (World Bank Project Paper, P146098, 2013): it should list the five lots, their lengths and possibly crest levels. Search `site:documents.worldbank.org 108591468058499614` or "PAD702 Mozambique flood response".
- **P146098/P107350 ISRs** (Nov 2013 – Feb 2015) and the December 2014 aide-memoire. Also any ESMP or ARAP for the dike lots.
- **P149629 LiDAR:** the ICR and any metadata (vertical datum, coverage). Request from DNGRH, or through the Mozambique open data portal if one exists.
- **The original ARA-Sul 2026 bulletins and communiqués** (ara-sul.gov.mz; fscluster.org hosts some, e.g. "Comunicado Especial nº 8").\[41\] INGD situation reports and OCHA flash updates for Gaza, January–February 2026.
- **EMSR857 AOI list:** check whether any area of interest covers Chókwè/Guijá, and whether "flood traces" or "built-up/infrastructure damage" layers show dike breaches.
- **JICA companion PDFs 11671443_02–06:** Figure 2.3.1 layout, the basic-design drawings list (B-8), and the Macarretane dike cross-section.
- **LIMCOM Limpopo River Basin monograph** and the DNGRH 2019 Limpopo basin plan / integrated flood management plan, for dike inventories. These were not searched in depth.
- **Christie & Hanlon (2001), *Mozambique and the Great Flood of 2000*:** check for a specific account of the 27 Feb 2000 Chókwè dike or bank failure. The book was not accessible online.
- **Contacts:** the ARA-Sul Limpopo basin unit (Ivan Cuna was named as head of the Limpopo management unit);\[42\]\[43\] the DNGRH project coordinator (Luís de Almeida is named in the ICR);\[5\] Consultec (J. Manane, Á. Carmo Vaz) for the HEC-RAS model geometry; and HICEP/INIR for the scheme's canal and dike levels.

## Sources

1. [The World Bank](https://ewsdata.rightsindevelopment.org/files/documents/37/WB-P166437_5gdIECZ.pdf)
2. [A fter the 2000 floods, Mozambique adopted a risk](https://www.gfdrr.org/sites/default/files/publication/country-profile-2016-mozambique.pdf)
3. <https://aprh.pt/14silusba/docs/14SILUSBA_88.pdf>
4. <https://documents1.worldbank.org/curated/en/099032923104020986/pdf/P1801710559faf0050808f0981333785ab6.pdf>
5. <https://documents1.worldbank.org/curated/en/432801624030222109/pdf/Mozambique-Water-Resources-Development-Project.pdf>
6. [\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_](https://faolex.fao.org/docs/pdf/moz158408.pdf)
7. [Regadios, Sementes E Agro-Indústria Podem Reposicionar Gaza Na Geografia Produtiva Nacional](https://www.oeconomico.com/regadios-sementes-e-agro-industria-podem-reposicionar-gaza-na-geografia-produtiva-nacional-mpd/)
8. [ARA-Sul alerta para subida do caudal e risco de inundações em Chókwè](https://pretoebranco.co.mz/noticia/ara-sul-alerta-para-subida-do-caudal-e-risco-de-inundacoes-em-chokwe)
9. [MPD Perspectiva Reconstrução Resiliente e Transformação Produtiva de Gaza - Ministério da Planificação e Desenvolvimento](https://mpd.gov.mz/mpd-perspectiva-reconstrucao-resiliente-e-transformacao-produtiva-de-gaza/)
10. [Região Sul mantém alerta hidrológico: rios acima da cota e estradas interditadas por 48h](https://pretoebranco.co.mz/noticia/regiao-sul-mantem-alerta-hidrologico-rios-acima-da-cota-e-estradas-interditadas-por-48h)
11. <https://www.aprh.pt/16silusba/docs/16SILUSBA_211.pdf>
12. <https://openjicareport.jica.go.jp/pdf/11671443_01.PDF>
13. [Reabilitados 22 km de diques na Província de Gaza - O País - A verdade como notícia](https://opais.co.mz/reabilitados-22-km-de-diques-na-provincia-de-gaza/)
14. [Começo e fim dos dilemas de Chókwè - Jornal Domingo](https://jornaldomingo.co.mz/reportagem/comeco-e-fim-dos-dilemas-de-chokwe/)
15. [Mozambique floods situation report 14 Mar 2000 - Botswana](https://reliefweb.int/report/botswana/mozambique-floods-situation-report-14-mar-2000)
16. [Mozambique floods situation report 3 Apr 2000 - Mozambique](https://reliefweb.int/report/mozambique/mozambique-floods-situation-report-3-apr-2000)
17. [Dam breaks, flooding Mozambican town; World Relief staff mounts rescue operation - Mozambique](https://reliefweb.int/report/mozambique/dam-breaks-flooding-mozambican-town-world-relief-staff-mounts-rescue-operation)
18. [ショクエ灌漑システム改修計画（第1期）](https://www.jica.go.jp/oda/project/0105400/index.html)
19. [ショクエ灌漑システム改修計画（第2期）](https://www.jica.go.jp/oda/project/0207500/index.html)
20. [Close-up of Flooding in Mozambique - NASA Science](https://science.nasa.gov/earth/earth-observatory/close-up-of-flooding-in-mozambique-80297/)
21. [Mozambique saved from floods due to early warning](https://phys.org/news/2013-02-mozambique-due-early.html)
22. [Early warning saved the day for flood-prone Mozambique](https://terradaily.com/early-warning-saved-the-day-for-flood-prone-mozambique-999/)
23. [Situation Update 2: Floods over Chokwe, Gaza Province, Mozambique (as of 29 Jan 2013) - Mozambique](https://reliefweb.int/map/mozambique/situation-update-2-floods-over-chokwe-gaza-province-mozambique-29-jan-2013)
24. [Flood Waters Over Chokwe, Guika, Bilene, and Xai-Xai Districts, Gaza Province, Mozambique (as of 25 Jan 2013) - Mozambique](https://reliefweb.int/map/mozambique/flood-waters-over-chokwe-guika-bilene-and-xai-xai-districts-gaza-province-mozambique)
25. [Flooding in Mozambique, December 2025 to February 2026](https://global-flood.emergency.copernicus.eu/news/231-Flooding%20in%20Mozambique,%20December%202025%20to%20February%202026/)
26. [Flooding in Mozambique, December 2025 to February 2026 - News](https://global-flood.emergency.copernicus.eu/react/news/231-flooding-in-mozambique-december-2025-to-february-2026/)
27. [Overall Orange Flood alert in Mozambique from 22 Dec 2025 01:00 UTC to 13 Jan 2026 01:00 UTC](https://www.gdacs.org/report.aspx?eventtype=FL&eventid=1103694)
28. [Flood in Mozambique - Charter Activations](https://disasterscharter.org/activations/flood-in-mozambique-activation-1015-)
29. [Cheias avançam sobre Chókwè e colocam cidade em risco - O País - A verdade como notícia](https://opais.co.mz/cheias-avancam-sobre-chokwe-e-colocam-cidade-em-risco/)
30. [Chókwè volta a viver o drama das cheias, 13 anos depois - Carta de Moçambique - Informação rigorosa e opinião de qualidade de e sobre Moçambique.](https://cartamz.com/destaque/48564/chokwe-volta-a-viver-o-drama-das-cheias-13-anos-depois/)
31. [Atraso na reabilitação dos diques agrava riscos de inundações em Gaza - O País - A verdade como notícia](https://opais.co.mz/atraso-na-reabilitacao-dos-diques-agrava-riscos-de-inundacoes-em-gaza/)
32. [Conselho de Direcção do INIR, IP Avalia Impactos das Cheias nos Regadios do Chókwè e Baixo Limpopo na Província de Gaza](https://inir.gov.mz/conselho-de-direccao-do-inir-ip-avalia-impactos-das-cheias-nos-regadios-do-chokwe-e-baixo-limpopo-na-provincia-de-gaza/)
33. [Cheias nunca vistas em Chókwè ocuparam 88% do celeiro de Moçambique e ameaçam com fome](https://www.rtp.pt/noticias/mundo/cheias-nunca-vistas-em-chokwe-ocuparam-88-do-celeiro-de-mocambique-e-ameacam-com-fome_n1716946)
34. [Ameaça de fome em Moçambique após inundações na região de Chókwè, o "celeiro do país"](https://observador.pt/2026/02/07/ameaca-de-fome-em-mocambique-apos-inundacoes-na-regiao-de-chokwe-o-celeiro-do-pais/)
35. [Mozambique Flood Dike Repairs Fall Behind](https://www.riotimesonline.com/mozambique-flood-dike-repairs-fall-behind/)
36. [Mozambique Flood Dike Repairs Fall Behind — urgent.news](https://urgent.news/2026/11/27/mozambique-flood-dike-repairs-fall-behind)
37. [REPUBLIC OF MOZAMBIQUE MINISTRY OF PUBLIC WORKS, HOUSING AND WATER RESOURCES](https://documents1.worldbank.org/curated/en/099082226054530374/pdf/P180171-7efa6dc5-4d94-4ee2-a118-715c64f358aa.pdf)
38. [REPUBLIC OF MOZAMBIQUE MINISTRY OF PUBLIC WORKS, HOUSING AND WATER RESOURCES](https://documents1.worldbank.org/curated/en/099042126041047515/pdf/P180171-9b5f82ba-cef0-4bf5-bb9c-83c74c7aade3.pdf)
39. [Basic design study report on the project for rehabilitation of Chokwe irrigation scheme in the Repub lic of Mozambique. -](https://openjicareport.jica.go.jp/833/833/833_521_11671443.html)
40. [Flood in Mozambique and South Africa (2026-01-10)](https://data.europa.eu/data/datasets/f3b5a55c-c935-5a99-a567-35cf076290bc?locale=en)
41. [COMUNICADO ESPECIAL ara-sul@ara-sul.gov.mz www.ara-sul.gov.mz Linha Verde:](https://fscluster.org/sites/default/files/comunicado_especial_no_8.pdf)
42. [Iminência de cheias em Chókwè, Guijà, Chibuto e Xai-Xai - Rádio Moçambique](https://www.rm.co.mz/iminencia-de-cheias-em-chokwe-guija-chibuto-e-xai-xai/)
43. [Alerta: Subida do caudal do rio Limpopo - Rádio Moçambique](https://www.rm.co.mz/alerta-subida-do-caudal-do-rio-limpopo/)
