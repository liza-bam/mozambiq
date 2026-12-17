# Chókwè dikes: statements of the Claude Research report R1 checked at their sources

Date: 2026-12-16. Checked by: Opus 5.5 (subagent of the main session), for review.

Scope: the statements in `docs/research/deep-research/mozambique-dikes-2026-12-16.md` (the report, R1 of
`mozambique-m5-research-prompts.md`) that would set or change a model input or a check in M8 and later: the
length and condition of the Chókwè dike, its height and crest levels with their datum, the named sections, the
construction date, the breaches and the design standard, the 2026 overtopping and breaches, and who holds the
data. The report is kept unedited. The rest of the report (relief reporting, satellite activations, contacts) is
not checked. Tags follow `mozambique-massingir-releases-checked.md`:

- **[S]** read in the primary text; a quote of at most 25 words and the URL are given.
- **[L]** lead: only from search, secondary text or the report; not opened at its primary text.
- **[I]** the report's own calculation or inference.

"Not confirmed" or "contradicted" is added where that is the finding. Page numbers are PDF pages. PDFs were
read as text with `pdftotext`; the slide maps of the ARA-Sul presentation were rendered and read as images.
Pages read are in the session scratch folder only. Two sources the report could not open were opened here: the
FAOLEX contingency plan (a direct PDF download worked) and the Natural Hazards 2020 paper (Internet Archive copy
of 11 Jul 2020; it is a source of R2 and holds one statement on the dikes).

## Checked statements

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| 1 | The Chókwè dike totals 87.9 km in the ARA-Sul condition table (16th SILUSBA) | [S] | ARA-Sul, "Gestão de diques de protecção contra cheias usando plataformas digitais", 16th SILUSBA 2025, `https://www.aprh.pt/16silusba/docs/16SILUSBA_211.pdf`, p. 18: table rows sum to 15.2 + 58.7 + 14.0 km. The map legend on p. 8 reads "Chokwe Dike Segment - 87,89 Km". |
| 2 | Condition split: 15.2 km good (17.24%), 58.7 km medium (66.79%), 14.0 km bad (15.96%); 1.5 km of CERC works and 17.6 km under the Climate Resilience programme bring "bad" to 0 km | [S] | Same, p. 18 table ("Chokwé … Good 15.2 17.24% … Medium 58.7 66.79% … Bad 14.0 15.96%", "Intervencionados 1,5 Km", "17,6 Km"; bad 0 after). The map legend on p. 8 gives the same split to the metre: "Bad - 14,031 Km … Good - 15,156 Km … Medium - 58,703 Km", from "Inspections 2022", map dated 2023-07-25. |
| 3 | The Limpopo basin has about 160 km of public dikes | [S] | Same, p. 4: "A bacia do Limpopo tem cerca de 160 km de diques públicos, que protegem perímetros de regra, estradas, cidades e vilas" |
| 4 | No public map, shapefile or coordinates of the Chókwè dike line exist | [S] contradicted in part | Same, pp. 8–9: two slide maps titled "Dique de Chokwe", scale 1:190,000, "Created by: ARA-Sul,IP / DOHM", "Date: 2023-07-25", draw the whole 87.89 km line coloured by condition along the river's south-west bank, with a layer named "dikegeometry". No coordinates or file are public, but the line can be traced from the map. |
| 5 | World Bank P180171 table: Chókwè, rehabilitation, 241,000 people, 88 km total, 17.6 km to rehabilitate, 3.5 m average height | [S] | P180171, "Quadro de Gestão Ambiental e Social, Março 2023", Tabela 3 "Diques por intervencionar", PDF p. 22 (printed p. 5), `https://documents1.worldbank.org/curated/en/099032923104020986/pdf/P1801710559faf0050808f0981333785ab6.pdf`: "Chokwe Reabilitação Proteção de comunidades e infraestruturas agrícolas 241 000 88,00 17,60 3,5". The column is "Altura média (m)"; the reference surface is not stated. The report calls the document a resettlement framework at p. 6; it is the environmental and social management framework. Xai-Xai in the same table: 74 km, 4 m. |
| 6 | JICA/Nippon Koei 2001: dike crest EL 38.00, 1.2 m above a 100-year water level of EL 36.80, crest width 6 m, at the Macarretane intake; part of the dike surrounding the Macarretane area on the right bank | [S] | JICA, Basic Design Study Report, Rehabilitation of Chokwe Irrigation Scheme, June 2001, `https://openjicareport.jica.go.jp/pdf/11671443_01.PDF`, PDF p. 42: "Crest elevation of the dike is set at EL 38.00 based on the water level of EL 36.80 corresponding to 100–year probable flood. (Freeboard of the dike is 1.2m.)"; "The crest width of the dike is decided to be 6 m". PDF p. 11: "the dike to be provided surrounding the Macarretane area in the right bank of the Limpopo River". The new intake is about 1 km upstream of the weir and 200 m from the river bank. |
| 7 | The JICA report states no vertical datum | [S] confirmed | Same, abbreviations list: "EL = Elevation (m)", "WL = Water Level (m)"; no datum, benchmark or "sea level" in the volume. The datum stays not stated. |
| 8 | Related JICA levels: Macarretane full supply level EL 32.58, intake sill EL 30.00, design intake water level EL 31.38 | [S] | Same, PDF p. 42: "Design intake water level is determined to be EL 31.38 lower by 1.2m compared with full supply level of EL 32.58"; sill "set at EL 30.00", from surveys of 1994 and 2000. Same undefined datum. |
| 9 | Sections named for Phase II rehabilitation in 2013: Matuba Norte, Chissime and Machine, Matuba Sul, Chiguidela, Chalucuane; Phase III: the scheme's dike and the gates of Vala I–III and Vala da AGRI-Sul | [S] | Conselho de Ministros, "Plano de Contingência para a época chuvosa e de ciclones 2013-2014", approved 12 Nov 2013, `https://faolex.fao.org/docs/pdf/moz158408.pdf`, PDF p. 38: "Diques de Matuba Norte Chissime e Machine, Matuba Sul, Chiguidela e Chalucuane no Distrito de Chókwè". The report could not open this PDF; it opened here. |
| 10 | 2012/13 season: several breaches in the defence dikes of Chókwè and Xai-Xai | [S] | Same, PDF p. 17: "vários rompimentos nos diques de defesa das Cidades de Chókwè e Xai-xai". No locations or lengths. |
| 11 | After 2013 the works restored the dikes only to their pre-flood capacity, assessed as adequate for a 1-in-20-year flood (target was 1-in-50); 50 km rehabilitated; four of five lots complete by December 2014 | [S] | World Bank ICR00005264 (2021), `https://documents1.worldbank.org/curated/en/432801624030222109/pdf/Mozambique-Water-Resources-Development-Project.pdf`, printed p. 18, para 36: "restored the dikes to their pre-flood capacity, which the GoM assessed as adequate for a one in 20-year flood event"; "did not achieve the original ambition of rehabilitating the dikes to sustain a one in 50-year flood"; footnote 37 on the lots. The 1-in-20 is a government assessment, not a design calculation; the ICR gives no levels and does not name the lots. |
| 12 | 2022–23 breaches; 22 km repaired by Oct 2024 by raising the dikes; Chókwè sections Chissime and Machua, Matuba, Chilembene | [S] | O País, 31 Oct 2024, `https://opais.co.mz/reabilitados-22-km-de-diques-na-provincia-de-gaza/`: "As intervenções, que consistiram em elevações dos diques, ocorreram em cinco perímetros críticos"; "foram intervencionadas as secções de diques de Chókwè – Chissime e Machua, Matuba e Chilembene". Press quoting the minister; no heights given. |
| 13 | Machua dike at the Elefantes–Limpopo confluence; behind it Djodjo, 25 de Setembro and bairros 2 and 5 of Chókwè | [S] | Preto e Branco, relaying an ARA-Sul communiqué, `https://pretoebranco.co.mz/noticia/ara-sul-alerta-para-subida-do-caudal-e-risco-de-inundacoes-em-chokwe`: "na confluência dos rios Elefantes e Limpopo, onde o fluxo de água poderá romper o dique de Machua". The page carries no article date. |
| 14 | At Chiguidela a section of the main canal is also the defence dike; the breach affects about 2,600 ha | [S] | Ministério da Planificação e Desenvolvimento, `https://mpd.gov.mz/mpd-perspectiva-reconstrucao-resiliente-e-transformacao-produtiva-de-gaza/`: "o rombo de Chiguidela, que afecta o fornecimento de água a uma área de aproximadamente 2.600 hectares"; "desempenha simultaneamente as funções de canal de rega e dique de defesa". |
| 15 | Construction: Jornal Domingo says the decision to build was taken in 1956 | [S] | Jornal Domingo, 3 Mar 2013, `https://jornaldomingo.co.mz/reportagem/comeco-e-fim-dos-dilemas-de-chokwe/`: "em 1956 foi tomada a decisão de construir um dique de protecção do sistema de regadio". A decision date in the press, not a completion date. |
| 16 | Construction: Abbas (OMR Observador Rural nº 62, 2018), citing Valá (2006): a 90 km earth dike built in 1977 | [L] | No URL in the report; the report saw it in a search excerpt only. Not opened. |
| 17 | (Added) The right-bank floodplain below Macarretane is bounded by a discontinuous levee system built after the February 2000 flood | [S] | Mazzoleni et al. 2020, Natural Hazards, doi 10.1007/s11069-020-03963-4 (CC BY 4.0), archived `web.archive.org/web/20200711143744/https://link.springer.com/content/pdf/10.1007/s11069-020-03963-4.pdf`, p. 4: "delimited by a discontinuous levee system built after the flood of February 2000, interrupted at some points by pumping systems". Concerns the 30 km reach below the Macarretane barrage. Together with items 15 and 16, the construction date is not settled: 1956 (a decision), 1977 (a lead) and after 2000 (for the reach below Macarretane) may describe different works or rebuilds. |
| 18 | Jornal Domingo: the dike is "about eight metres", clay; conflicts with the official 3.5 m | [S] | Same as item 15: "O actual dique possui cerca de oito metros, é feito de terra argilosa". Press, 2013; whether height or something else is meant is not stated. |
| 19 | 2026: an ARA-Sul bulletin, relayed by Preto e Branco, reports overtopping of the dikes at Chókwè, Guijá and Macarretane; the same bulletin gives Massingir discharging 1,288.97 m³/s | [S] quote; the year is not confirmed | Preto e Branco, `https://pretoebranco.co.mz/noticia/regiao-sul-mantem-alerta-hidrologico-rios-acima-da-cota-e-estradas-interditadas-por-48h`: "além do galgamento dos diques de proteção em Chókwè, Guijá e Macarretane, a circulação permanece cortada". The page has no article date (its metadata carries a site-wide 2025-09-02) and no Internet Archive capture. The same bulletin gives Massingir at 66.35% of capacity releasing 1,288.97 m³/s, far below the 10,000–17,000 m³/s reported for mid-January 2026 (`mozambique-massingir-releases-checked.md`), so it is not the January peak, and 2026 is the report's attribution. |
| 20 | O País (26 Nov 2026): the irrigation scheme "sofreu 12 rombos" | [S] in part | O País, Ângelo Tsane, 26 Nov 2026, `https://opais.co.mz/atraso-na-reabilitacao-dos-diques-agrava-riscos-de-inundacoes-em-gaza/`: "o perímetro irrigado, que tem capacidade para assegurar serviços de rega a mais de 33 mil hectares. A infra-estrutura sofreu 12 rombos". The 12 breaches are in the irrigation infrastructure (canals included); the article does not say they are in the river dike. Same article: Xai-Xai city dike, 16 breaches, 8 closed. |
| 21 | INIR reports dike ruptures in the Chókwè and lower Limpopo schemes after the 2026 floods | [S] | INIR, `https://inir.gov.mz/conselho-de-direccao-do-inir-ip-avalia-impactos-das-cheias-nos-regadios-do-chokwe-e-baixo-limpopo-na-provincia-de-gaza/`: "danos significativos em infra-estruturas hidráulicas, assoreamento de canais e valas, rupturas de diques". No locations. |
| 22 | Data holder: ARA-Sul is legally responsible for dike management and keeps a QField/QFieldCloud inspection cadastre | [S] | 16th SILUSBA (item 1), p. 3: "Ao abrigo do Decreto 78/2019 … a gestão e manutenção de diques de protecção contra cheias e inundações"; "foi desenvolvido um software Qfield". The map legend (item 4) names the layers "dikegeometry" and "inspections [443]". |
| 23 | Data holder: DNGRH manages the Limpopo flood decision-support system, shared with ARA-Sul; the flood plan used LiDAR from World Bank project P149629 | [S] | ICR (item 11), printed p. 16: "The DSS is managed by DNGRH, but as a web-based system, access has been shared with ARA-Sul"; footnote 27: "Enhancing Spatial Data for Flood Risk Management Project (P149629), approved June 2014". |
| 24 | (From the R2 sources) The 2015 LiDAR was flown by DNGRH with GFDRR: about 1 m, vertical accuracy 50–60 cm, at very low flow | [S] | Mazzoleni et al. 2020 (item 17), p. 5: "carried out in 2015 by the National Directorate of Water and Resource Management and the Global Facility for Disaster Reduction and Recovery"; "vertical accuracy between 50 and 60 cm". Table 3 gives "Dec 2015–Jan 2016" and extent "The whole Limpopo River floodplain". Datum not stated. |
| 25 | Data holder: Consultec built a HEC-RAS 5.0 1D-2D model of the lower Limpopo on 1 m LiDAR, calibrated to January 2013 and validated on 2000 and 1996; dike scenarios for Xai-Xai | [S] | Manane, Carmo Vaz, Viveros, 14th SILUSBA, `https://aprh.pt/14silusba/docs/14SILUSBA_88.pdf`, p. 2: "topografia de alta resolução espacial [1 m], resultante de levantamento LiDAR"; "calibrado para a cheia histórica de Janeiro de 2013 e validado para as cheias grandes históricas de 2000 e de 1996". |
| 26 | Data holder: Macarretane is operated by the Limpopo watershed management unit of ARA-Sul | [S] | ICR (item 11), PDF p. 41: the barrages "are owned by the GoM and operated by the Incomáti and Limpopo watershed management units, respectively". |
| 27 | JICA drawings (layout figure, Macarretane dike cross-section) are in companion PDFs 11671443_02–06 | [L] | Not opened. |
| 28 | UEM thesis (Sinate 2002): the 2000 peak at E-35 Chókwè was at "cota de 31,57 metros", 12,973 m³/s, flooded width about 8,770 m, a 5,000-year event | [S] in part | UEM repository abstract, `http://monografias.uem.mz/jspui/handle/123456789/1821`: "uma-cota, de. 3.1,57 metros, um caudal de 12973 m3/s e uma largura inundada de cerca de 8770 metros". The abstract text is garbled (the gauge reading before it reads "j 0,54 metros"), and the datum of the 31.57 m level is not stated. Thesis not opened. |
| 29 | The model should assume the dikes are overtopped in events like 2000 and 2026 | [I] | The report's inference from item 11. |

Count: 29 statements: 26 [S], 2 [L] (items 16, 27), 1 [I] (item 29). Of the [S], two hold in part (items 20
and 28), one has its year not confirmed (item 19), and one contradicts the report in part (item 4). Items 17
and 24 come from an R2 source that the report did not use for the dikes. Not confirmed: the 2026 date of the
overtopping bulletin (item 19), the 1977 construction date (item 16), and the reading of the 12 breaches as
river-dike breaches (item 20).

## What this changes

Proposals for M8, for the owner to accept or reject. Nothing in the requirements or the M5 code is changed here.

- **Alignment: trace the line from the ARA-Sul map.** The 16th SILUSBA slides (pp. 8–9) draw the whole Chókwè
  dike at 1:190,000 (item 4). Georeference the slide against imagery and trace the line, then check its length
  against 87.89 km (items 1, 2). Tag the trace "traced from an ARA-Sul slide", not a survey. The condition
  colours (bad 14.0 km) can mark where breach scenarios go. Ask ARA-Sul for the "dikegeometry" layer of its
  QField cadastre (item 22); it would replace the trace.
- **Height: 3.5 m replaces the uniform 2 m fallback as the central value.** The only official figure is an average
  height of 3.5 m (item 5). Apply it as height above the ground on the landward side, read per vertex (as the
  M5 review asked), and keep M5's 2 m as the low case. The press figure of about 8 m (item 18) conflicts with the
  official table and is not used as a case. Log that the reference surface of the 3.5 m is not stated.
- **Macarretane ring dike crest EL 38.00 (item 6) is not used until its datum is known.** The datum is not
  stated (item 7). A check is possible without guessing: compare the JICA levels of the same datum (full supply
  level EL 32.58, intake sill EL 30.00; item 8) with GLO-30 at the Macarretane pond and intake. M5 read the
  barrage crest at 33.54 m in GLO-30. If the offset is consistent, the 38.00 crest and the 36.80 m 100-year
  level can be converted and the 36.80 used as a check of the 100-year run at the intake. If not, both stay out.
- **Design standard as a check.** The government assessed the restored dikes as adequate for a 1-in-20-year flood
  (item 11). In the return-period runs, the dikes should not be overtopped at or below 20 years and should be
  overtopped in 2000 and 2026. This is a soft check: the 1-in-20 is an assessment, not a design calculation.
  The 2026 overtopping bulletin (item 19) is undated and is not used as event evidence.
- **Breach locations.** Chiguidela (a canal that is also a dike, item 14), Machua at the confluence (item 13) and
  the 2013 sections (item 9) are the named candidates for breach scenarios. The "12 rombos" (item 20) are breaches in the irrigation
  infrastructure. They are not a count of river-dike breaches and do not set the number of breaches modelled.
- **Structures in 2000.** The requirements default (today's structures for all three events) stands. One more
  sensitivity case is possible: Mazzoleni et al. (item 17) date the right-bank levees below Macarretane to after
  February 2000, so a 2000 run without them is a candidate. The construction date of the Chókwè dike itself is
  not settled (items 15–17).
- **Data request.** The checked holders are ARA-Sul for the cadastre and Macarretane operation (items 22, 26),
  DNGRH for the DSS and the 2015 LiDAR (items 23, 24), and Consultec for the HEC-RAS model (item 25). Their datum
  must be asked for with the data.
