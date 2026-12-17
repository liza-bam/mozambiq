# Mozambique M5: three questions for Claude Research

Date: 2026-12-16. Written by the main session at the owner's request ("farm those 3 questions for research by
Claude Research"), from the open points of `docs/flood/reports/MZ5-domain-terrain-structures.md`.

How to use:
1. Paste each prompt below into Claude Research as it stands; each one is self-contained.
2. Save each report unedited as `deep-research/mozambique-<topic>-<date>.md` and add a line to
   `deep-research/README.md`.
3. Check the statements that set a parameter at their source, in a `-checked.md` note, as was done for
   `mozambique-massingir-releases-checked.md`.

Received on 16 Dec 2026:
- R1 as `deep-research/mozambique-dikes-2026-12-16.md`; checked on 16 Dec 2026 in
  [`mozambique-dikes-checked.md`](mozambique-dikes-checked.md);
- R2 as `deep-research/mozambique-channel-geometry-2026-12-16.md`; checked on 16 Dec 2026 in
  [`mozambique-channel-geometry-checked.md`](mozambique-channel-geometry-checked.md);
- R3 as `deep-research/mozambique-fabdem-licence-2026-12-16.md`.

**Owner decision on R3 (16 Dec 2026):** FABDEM is not used in the model, because of its licence (CC BY-NC-SA 4.0;
its publishers read share-alike as passing to derived outputs). The terrain stays the lab's own corrected GLO-30.
A comparison with FABDEM is wanted for reference, but only on a small area and never published: no number,
figure or table from it goes into a commit, a record, the gallery or the site. The report names an open
alternative to look at in M8: GEDTM30 (OpenGeoHub, CC BY 4.0).

Until a statement is checked, it stays a lead; R3 is not checked (the owner decided on its licence alone). M8 (the SFINCS build) is the first stage that needs the answers.

---

## R1. Chókwè dikes: where they run and how high they are

> I am building an open 2D flood model (SFINCS) of the lower Limpopo River in Mozambique, from Combomune and
> Massingir Dam (Elefantes River) down to just below Chókwè and Guijá (Gaza Province). OpenStreetMap has no
> dikes mapped there. A terrain search of the Copernicus GLO-30 elevation model found low ridges, but none that
> can be confirmed as a flood dike.
>
> Find every public source on the flood-protection dikes (diques, diques de proteção) of the Chókwè
> irrigation scheme (Regadio de Chókwè, HICEP) and the town of Chókwè, and on the levees of the Limpopo between
> Macarretane and Chókwè. In particular, find:
> 1. the alignment: maps, figures, coordinates, or descriptions that let the line be traced on imagery;
> 2. design or surveyed crest levels and heights above the floodplain, with their datum;
> 3. dates of construction, rehabilitation (for example after 2000 and 2013) and documented breaches, with
>    their locations, in the 2000, 2013 and 2026 floods;
> 4. who holds the data: ARA-Sul, HICEP, DNGRH, the World Bank or JICA rehabilitation projects, FAO, the
>    Universidade Eduardo Mondlane.
>
> Prefer primary documents: project appraisal and completion reports, engineering reports, theses, government
> bulletins, papers. Search in Portuguese as well as English. For each statement give the source URL, the page,
> and a quote of at most 25 words. Say plainly where only secondary reports exist. Do not estimate a crest level
> that no source gives.

## R2. Channel geometry of the lower Limpopo and the Elefantes below Massingir

> For a 2D flood model of the lower Limpopo in Mozambique (Combomune to below Chókwè), plus the Elefantes from
> Massingir Dam to its confluence with the Limpopo, I need the main channel's bankfull width, bankfull depth
> and bed level.
>
> A first estimate from the SWORD v16 river database and a gradually varied flow calculation at the 2-year flow
> (about 1,800 m³/s at Combomune, from the GEOGLOWS v2 retrospective) gave a median depth of 12.8 m on the
> Limpopo, up to 30 m. Widths were often 42 m, and in places the bed fell below sea level more than 100 km from
> the coast. This looks far too deep for a sandy, braided lowland river.
>
> Find published measurements or well-founded estimates of:
> 1. channel cross-sections, bankfull width and depth, or bed levels at Combomune, Chókwè (station E35),
>    Macarretane, Sicacate, and on the Elefantes below Massingir;
> 2. rating curves or the gauge zero elevations of these stations (DNGRH or ARA-Sul), with their datum;
> 3. bankfull discharge or channel-forming flow on the lower Limpopo, and how Massingir regulation changed it;
> 4. bed character (sand, braiding, aggradation after the 2000 and 2013 floods) and any sediment surveys;
> 5. satellite-derived river widths for this reach (for example GRWL, SWOT) that disagree with SWORD's.
>
> Include hydraulic studies of the Limpopo (HEC-RAS, LISFLOOD-FP, MIKE) and say what channel geometry they
> used. For each statement give the source URL, the page, and a quote of at most 25 words. Mark estimates as
> estimates, and do not invent values.

## R3. FABDEM as the terrain of a flood model: licence and practice

> FABDEM (Hawker et al. 2022, University of Bristol and Fathom) is the Copernicus GLO-30 DEM with forests and
> buildings removed, published under CC BY-NC-SA 4.0. I am deciding whether an open research flood model of
> the lower Limpopo (Mozambique) may use FABDEM as its terrain, or should use it only as a benchmark against
> its own correction of GLO-30. The model's code is AGPL, and its outputs will be published openly. Some
> outputs (hazard maps and curves) could later be used by others for non-commercial and possibly commercial
> purposes.
>
> Find:
> 1. the current licence terms of FABDEM (v1-2 and any later version), as stated by its publishers, and any
>    separate commercial licence offered (Fathom's FathomDEM or other);
> 2. what CC BY-NC-SA 4.0 requires for derived works such as flood depth rasters computed from the DEM: does
>    share-alike and non-commercial pass on to model outputs, according to Creative Commons' own guidance?
> 3. the licence of Copernicus GLO-30 itself, and whether it carries any restriction that FABDEM adds to;
> 4. accuracy comparisons of FABDEM with GLO-30 and with other corrected DEMs (FathomDEM, MERIT DEM, others)
>    in floodplains, preferably in Africa, and whether published flood studies in data-poor regions used
>    FABDEM as their terrain.
>
> For each statement give the source URL and a quote of at most 25 words. Separate the licence text from
> commentary, and say where the guidance is unclear.
