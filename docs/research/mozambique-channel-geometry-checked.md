# Lower Limpopo and Elefantes channel: statements of the Claude Research report R2 checked at their sources

Date: 2026-12-16. Checked by: Opus 5.5 (subagent of the main session), for review.

Scope: the statements in `docs/research/deep-research/mozambique-channel-geometry-2026-12-16.md` (the report, R2
of `mozambique-m5-research-prompts.md`) that would set or change a model input or a check in M8 and later:
channel width and in-channel relief, bed levels and their datum, station altitudes, the in-channel discharge of
the HEC-RAS study, the "bankfull-like" flows, any width or depth for Combomune, Macarretane and the Elefantes,
and what it says about SWORD and GRWL widths. The report is kept unedited. Sediment, water quality, the
Massingir release history and the list of other models are not checked. Tags follow
`mozambique-massingir-releases-checked.md`:

- **[S]** read in the primary text; a quote of at most 25 words and the URL are given.
- **[L]** lead: only from search, secondary text or the report; not opened at its primary text.
- **[I]** the report's own calculation or inference.

"Not confirmed" or "contradicted" is added where that is the finding. Page numbers are PDF pages. PDFs were read
as text with `pdftotext`; cross-section figures were rendered and read as images, so values read from a figure
are marked "about". Pages read are in the session scratch folder only. The Springer PDF was refused to scripts
and read in the Internet Archive copy of 11 Jul 2020 (the paper is CC BY 4.0). The DNGRH bulletin came through a
fetch tool; the open.ac.uk server refuses scripts. IWMI Report 4, which the report could not open, was downloaded
from CGSpace through its API and holds two surveyed cross-sections that the report did not have (items 9, 10).

## Checked statements

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| 1 | At Chókwè and Guijá the channel is up to 500 m wide with up to 8 m of relief inside it | [S] | Saveca et al. 2022, Frontiers in Water 3:731642, `https://www.frontiersin.org/journals/water/articles/10.3389/frwa.2021.731642/pdf`, p. 4: "The river channel at both locations is up to 500 m wide, and there are significant elevation differences (up to 8 m) within the channel." From a LiDAR survey checked with a total-station survey (p. 4). |
| 2 | Bed levels: about +27 to +34 m at Chókwè and +22 to +29 m at Guijá; datum not stated | [S]; datum not stated | Same, p. 4: "At the Chókwè site the elevation varies from 27 to 34 m, whereas at the Guijá site, further downstream, the elevation varies from 22 to 29 m." The high values are sand dunes in the channel, the low values "the perennial river", so 27 m and 22 m are about the low-flow water level, not a surveyed bed. No datum in the paper. The two sites are study sites near the towns, not the gauges. |
| 3 | Station altitudes: Combomune E33 78 m, Chókwè E35 24 m, Sicacate E36 11 m (also Xai-Xai E38 2 m, Massingir E607 89 m) | [S]; datum not stated | Brito et al. 2009, WaterNet Working Paper 11, `https://assets.publishing.service.gov.uk/media/57a08b47ed915d622c000be7/WP11-Mozambique.pdf`, p. 8, Tabela 2.3 (DNA, 1996): "E33 Combumune Limpopo 257 200 78"; "E35 Chókwè Limpopo 342 000 24"; "E36 Sicacate Limpopo 406 210 11". The table also gives coordinates (E35 24:30:30 S, 33:00:30 E). No datum or survey method. |
| 4 | Mean slope of the Limpopo between Pafuri and Xai-Xai 0.35 m/km; floodplain 1–3 km wide above the Elefantes confluence, 2–5 km below | [S] | Same, p. 9: "a inclinação média do rio Limpopo entre Pafúri e Xai-Xai é de 0,35 m/Km"; "uma largura de 1 a 3 Km entre o Pafúri e a confluência". |
| 5 | The same source says the river runs its last 175 km below 7 m above sea level; this conflicts with E35 at 24 m | [S]; contradicted by the same source | Same, p. 31: "O rio Limpopo corre os últimos 175 km entre Chókwè e a foz abaixo dos 7 m do nível do mar". It conflicts with Tabela 2.3 (item 3) and with items 2 and 9. Not used. |
| 6 | Macarretane is gauge E372, not E36 | [S] | AWARD Tech Report 40 (2014), `https://award.org.za/wp-content/uploads/2020/07/AWARD-TECH-REPORT-40-Overview-of-the-Olifants-catchment-2014-v1.pdf`, p. 37: "E372 at the Barrage near Chokwe"; "E36 at Chibuto/Sicacate". |
| 7 | HEC-RAS study: flows of 500–1,600 m³/s at Chókwè stayed mainly in the main channel | [S] in part | Mazzoleni et al. 2020, Natural Hazards, doi 10.1007/s11069-020-03963-4, archived `web.archive.org/web/20200711143744/https://link.springer.com/content/pdf/10.1007/s11069-020-03963-4.pdf`, p. 12: "different flood events (see Table 1) with maximum peak ranging between 500 and 1600 m3/s"; p. 16: "The flood events were selected so that the flood was mainly contained in the main river channel." The events were chosen for a 1D model, so in-channel flow is an assumption of the study, not a measured bankfull. Table 1 gives the largest peak as 1,690.0 m³/s and the calibration event as 900.3 m³/s, "contained within the main river channel" (p. 12). Reach: 30 km below the Macarretane barrage. |
| 8 | Same study: Manning's n 0.03 (channel) and 0.07 (floodplain) for the LiDAR model; downstream normal-depth slope 0.00025; SRTM sections 5–10 m off LiDAR and always too high | [S] | Same, p. 13: "set equal to 0.03 and 0.07, respectively"; p. 12: "A normal depth of 0.00025 was assumed as downstream boundary condition"; p. 6: "an absolute height difference of 5–10 m, when compared to LiDAR, bathymetry and UAV cross sections"; p. 16: "SRTM always overestimates both terrain elevation". The fitted n for the other terrains range from 0.015 to 0.043 (Table 2). The RTK-GPS survey is dated 2010 in the text (p. 5) and 2013 in Table 3. |
| 9 | (Added; the report had only a snippet) IWMI e-flow site LmEWR07r at Chókwè: 30 masl, at gauge E35, a wide sand macro channel; a surveyed cross-section of 17 Jun 2012 | [S] | Dickens et al. 2021, IWMI E-flows Report 4, doi 10.5337/2022.219, CGSpace bitstream `https://cgspace.cgiar.org/server/api/core/bitstreams/fba61f5a-1c78-4678-80f4-0329f3645052/content`, p. 136: "located on the Limpopo River at an elevation of 30 masl"; "about 150 m upstream of the gauging station staff for Mozambique gauging station E35". p. 138, Fig. 4.47 (read from the figure): about 325 m from left to right bank; banks about 9 m (left) and 4 m (right) above the channel bottom; wetted width at 18.8 m³/s about 60 m. Elevations are "above channel bottom"; no absolute datum. |
| 10 | (Added) The same report's rating at Chókwè: 18.8 m³/s at 1.36 m depth (observed), 90 m³/s at 2 m and 375 m³/s at 4 m (modelled), Manning's n 0.014–0.024 | [S] | Same, p. 138, Table 4.12: "Flood 2 4.00 0.024 0.00018 374.688 0.796 Modelled". The modelled points are extrapolated from one gauging at 18.8 m³/s with a single-section model; 4 m is about the right-bank height in Fig. 4.47. |
| 11 | No source gives width, depth or bed level at Combomune | [S] contradicted | Same report, p. 131, site LmEWR05r: "Combomune lies at an elevation of 85 masl"; "The macro channel is about 600 m wide"; the transect was "linked to the Combomune gauging station E33 datum". Table 4.10: 295 m³/s at 2 m and 3,330 m³/s at 5 m, both modelled. p. 133, Fig. 4.40: banks about 7 m (left) and 8 m (right) above the channel bottom. The 85 masl differs from the 78 m of item 3. |
| 12 | No source gives width, depth or bed level for the Elefantes between Massingir and the confluence | [S] confirmed in part | Same report, p. 123: an Elefantes ecology site "several kilometres downstream of Massingir Dam"; Fig. 5.8: "THE TRANSECT RAN PERPENDICULAR TO THE FLOW AND WAS APPROXIMATELY 400M IN LENGTH". This is the length of a vegetation transect, not a channel width. No hydraulic section found. |
| 13 | Macarretane stage thresholds (ARA-Sul daily levels 1952–2021): below 2 m in channel; at 5.5 m the whole sand river floods (return period 2.5 years); 13 m has a return period of 188.5 years; gauge datum not given | [S] | Saveca et al. (item 1), p. 10: "RST <2 m: The river water level is contained in the river channel, with <5% of the river valley being flooded"; "RST ≥ 5.5 m, the river floods the entire sand river system at both sites". Table 2: 5.5 m, 2.5 years; 13 m, 188.5 years. p. 4: levels "measured at the hydrometric station of Macarretane were provided by the ARA-Sul Water Authority, for the period 1952–2021". Gauge zero not given. |
| 14 | DNGRH alert levels: Combomune 4.50 m, Chókwè 5.00 m | [S] | DNGRH, Boletim Hidrológico Nacional nº 119, 31 Mar 2017, `https://university.open.ac.uk/technology/mozambique/sites/www.open.ac.uk.technology.mozambique/files/files/BHN_119_31%2003%202017.pdf`, p. 1, table "Nível Hidrométrico (m) … Nível de Alerta (m)": Combomune 3.64–3.70 with alert "4.50"; Chókwè 2.53–2.66 with alert "5.00". Gauge-scale values; gauge zero not given. |
| 15 | WMO (2012) for LIMCOM: Chókwè alert level 4.0 m; annual peaks average about 1,600 m³/s | [L] | Scribd copy, not opened (needs a login). |
| 16 | E-flow requirement: Chókwè "Add >1600 m3/s (3-5year flood for >7 days)"; Elefantes below Massingir "Add >500 m3/s (3-5year flood for >5 days)" | [S] | O'Brien et al. 2022, IWMI E-flows Report 7, `https://cgspace.cgiar.org/server/api/core/bitstreams/69bf9cdd-15c9-4995-8ec6-1e302a67abd1/content`, p. 15 (printed xiv), Table iii: "LIMP-Y30F-CHOKW … Add >1600 m3/s (3-5year flood for >7 days)"; "ELEP-Y30C-SINGU … Add >500 m3/s (3-5year flood for >5 days)". These are ecological flood requirements. |
| 17 | About 1,600 m³/s is the "bankfull-like" or channel-forming flood at Chókwè | [I]; not confirmed | The report's reading of items 15 and 16. Neither source calls it bankfull. The surveyed section at E35 (items 9, 10) puts the right bank at about 4 m and 375 m³/s (modelled), which does not support 1,600 m³/s in channel at that section. |
| 18 | Massingir controls 34% of the flow at Chókwè | [S] | FAO, `https://www.fao.org/4/y5744e/y5744e07.htm`: "The Massingir Dam controls 34 percent of the total flows at Chokwé." |
| 19 | The minimum dry-season release is 15 m³/s, which keeps the river perennial | [S] | Saveca et al. (item 1), p. 10: "the minimum dam release in the dry season (15 m3 /s)". |
| 20 | GRWL (and so SWORD) widths are widths at mean annual discharge, for rivers at least 30 m wide | [S] in part | Allen and Pavelsky 2018, Science 361:585, archived `web.archive.org/web/20250624014157/https://www.science.org/doi/10.1126/science.aat0636`, abstract: "global river and stream surface area at mean annual discharge is 773,000 ± 79,000 square kilometers". The "≥30 m wide" sentence is in the paywalled body, not read. |
| 21 | SWORD max_width (bars and islands included) is the better proxy for the active channel | [L]; [I] | Source is a community catalogue page, not opened. M5 already uses SWORD max_width (`MZ5-domain-terrain-structures.md`), and many nodes still carry exactly 42 m, so this proposal does not fix the width. |
| 22 | In SWOT, braided reaches give the widest widths against SWORD (median ratio 1.18), and width varies with stage two to four times more in braided rivers | [S] | Environ. Res. Lett., `https://iopscience.iop.org/article/10.1088/1748-9326/aec3c7`: "Braided SWOT widths were the widest relative to the SWORD reference widths (median ratio 1.18, against 0.96–1.03, Text S2)"; "river width varied with stage two to four times more". |
| 23 | SWORD's 42 m width and 12.8 m median depth are not plausible; bankfull depth is well below 12.8 m; the bed cannot be below sea level 100 km inland | [I]; supported | The report's inference. The sources agree: macro channels of about 325–600 m (items 1, 9, 11), banks 4–9 m above the channel bottom (items 9, 11), relief up to 8 m (item 1), and every stated elevation from 11 m upward in the reach (items 2, 3, 9, 11). |
| 24 | GEOGLOWS' 2-year flow of 1,800 m³/s at Combomune looks high | [I]; not tested | No E33 annual maxima were read. Note: by the Combomune rating (item 11), 1,800 m³/s falls between the modelled 2 m and 5 m depths of a 600 m section, so the flow is not what makes M5's channel deep. |

Count: 24 statements: 19 [S], 2 [L] (items 15, 21), 3 [I] (items 17, 23, 24); item 21 is also the report's
inference. Of the [S], two hold in part (items 7, 20), one is contradicted by its own source (item 5), one
contradicts the report (item 11: Combomune has a surveyed width), and one is confirmed in part (item 12). Items 9 to 11 are
new evidence from IWMI Report 4. Not confirmed: the 1,600 m³/s bankfull reading (item 17) and the GEOGLOWS
concern (item 24).

## What this changes

Proposals for M8, for the owner to accept or reject. Nothing in the requirements or the M5 code is changed here.

- **Width: the sand macro channel, not the wetted channel.** SWORD max_width, already used in M5, still gives 42 m
  on many nodes. Measured or surveyed macro-channel widths are about 600 m at Combomune (item 11), about 325 m
  bank to bank at the E35 section (item 9) and up to 500 m at the Chókwè and Guijá sites (item 1). Proposal: take
  the width from the sand-bed edge in a dry-season image (bar to bar) and check it at these three places. Where
  no image width is built, these three values are the anchors. The Elefantes stays without a sourced width
  (item 12) and is labelled an estimate.
- **Depth: a logged range of 4 to 9 m, not uniform-flow depths up to 30 m.** Banks stand about 4 m (right) and
  9 m (left) above the channel bottom at E35, and about 7 to 8 m at Combomune (items 9, 11); in-channel relief is
  up to 8 m (item 1). Proposal: bankfull depth in M8 is tuned inside 4–9 m, replacing the GVF depth (median
  12.8 m) and the 30 m cap. The values are read from figures; log them as "about".
- **Bed level: anchors and a hard check.** No anchor has a stated datum: Combomune 78 m (DNA) or 85 masl (IWMI),
  E35 24 m (DNA) or 30 masl (IWMI), the Chókwè low channel at about 27 m and Guijá at about 22 m (LiDAR), and
  Sicacate 11 m (items 2, 3, 9, 11). Proposal: (a) a hard check that the burned bed is above 0 m everywhere in
  the domain; (b) a check that the burned bed at the Chókwè and Guijá sites lies at or just below the low end
  of the LiDAR bands of item 2 (about 27 and 22 m, the perennial river), lower by no more than a low-flow depth
  (1.36 m at E35 on 17 Jun 2012, item 10). Spread between anchors at one place (24 against 30 against 27 m at Chókwè) is the
  tolerance until a datum is known. The 0.35 m/km mean slope (item 4) is a check on the bed profile between
  anchors.
- **The datum question.** No level in R2 states a datum: DNA altitudes, IWMI "masl", Saveca's LiDAR, the
  gauge stages and the UEM level of 31.57 m at E35 in 2000 (`mozambique-dikes-checked.md`, item 28). GLO-30 is on
  EGM2008. Proposal: read GLO-30 at each anchor, log the difference and do not shift anything. Ask DNGRH for the
  datum of the 2015 LiDAR and the gauge zeros of E33, E35 and E372 with the data.
- **Roughness.** M5's channel n of 0.035 is a placeholder. The sources fitted 0.03 (LiDAR model, item 8), 0.015
  to 0.043 (other terrains, item 8), 0.014 to 0.024 at E35 (item 10) and 0.019 to 0.023 at Combomune (item 11).
  Proposal: tune within 0.014–0.043, the span of these sourced values, with 0.03 as the start.
- **Downstream boundary.** The normal-depth slope of the HEC-RAS study is 0.00025 (item 8); the basin mean is
  0.00035 (0.35 m/km, item 4). Proposal: use the first and test the second.
- **In-channel checks, from the gauge record.** (a) At 900 m³/s from Macarretane down for 30 km, water should stay
  in the macro channel (item 7). (b) At the E35 section, the modelled 375 m³/s at 4 m depth (item 10) is a check
  on the burned channel's capacity there. Items 7 and 10 disagree on capacity, and both are modelled, so they are
  soft checks. (c) Stage-based checks (Macarretane below 2 m in channel and the whole sand river flooded at
  5.5 m, about 2.5 years; alert levels of 4.50 m at Combomune and 5.00 m at Chókwè; items 13, 14) need gauge zeros.
  Until they are obtained, use them only as rises above low-flow stage.
- **Do not use 1,600 m³/s as bankfull.** It is an ecological flood requirement (item 16), not a measured
  bankfull flow (item 17). The 2-year flow rule of M5 can stay until the width and depth above are in place.
- **Terrain.** SRTM sections sit 5–10 m high in this reach (item 8). GLO-30 is a different mission, so this does
  not transfer. M8 should still compare GLO-30 in the channel with the LiDAR bands of item 2 before burning.
