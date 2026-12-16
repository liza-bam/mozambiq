# MZ5. Chókwè domain, corrected terrain, channel and structures (stage M5)

Generated from `site/flood/tests/records/m5.json` (2026-12-16T17:39:11Z); do not edit.

> Independent screening study using public data. Not an official flood hazard map and not endorsed by any Mozambican authority.

**Verdict: not judged.** Requirements FR-9 and FR-10; plan M5 steps 1 to 9.

## Checks

| Check | Verdict | Value | Threshold |
| --- | --- | --- | --- |
| synthetic_tests | pass | 0 tests failed | 0 |
| domain_recorded | pass | 0 places | 0 |
| terrain_corrected | pass | 1,031,235 pixels | > 0, and no pixel raised |
| channel_continuous | pass | 1  | 1 |
| channel_depth_solved | pass | 0.01 share of nodes | 0.1 |
| structures_have_source_and_decision | pass | 0 rows | 0 |
| weirs_above_floodplain | pass | 0 rows | 0 |
| dikes_above_floodplain | not judged | –  | not judged: no dike is traced in OpenStreetMap inside the domain |
| benchmark_not_shipped | pass | 0 files | 0 |

## 1. Domain

- Decision: default domain of requirements section 7 kept; Xai-Xai not included (owner, 16 Dec 2026); Q6 stays open, deferred to M8.
- Area 6,140 km²; bounds (W, S, E, N) [32.1413, -24.9196, 33.5121, -23.4904].
- downstream: last main-stem node west of 33.5 E, SWORD node 12430000090505 at 33.4993 E 24.7581 S.
- upstream_elefantes: Massingir tailwater (first node below the SWORD dam reach), SWORD node 12440300010791 at 32.1502 E 23.8813 S.
- upstream_limpopo: Combomune, SWORD node 12450100080331 at 32.4610 E 23.5032 S.
- Xai-Xai inside: False.

| Place | Lon | Lat | Role | Tag | Source |
| --- | --- | --- | --- | --- | --- |
| Combomune | 32.4697 | -23.4983 | upstream end, Limpopo | S | Wikidata Q5150937, coordinate of the settlement (the gauge site itself was not found in OSM or Wikidata) |
| Massingir Dam | 32.1615 | -23.9065 | upstream end, Elefantes (tailwater) | S | centre of EMSR857 AOI 12 'Massingir Dam' (32.138 to 32.185 E, 23.949 to 23.864 S), Copernicus EMS activation record |
| Macarretane barrage | 32.8850 | -24.3965 | structure on the main stem | S | centre of EMSR857 AOI 11 'Barragem de Macarretane' (32.859 to 32.911 E, 24.420 to 24.373 S) |
| Chókwè | 33.0037 | -24.5249 | town, right bank | S | OpenStreetMap node 2130849762 (place=town) |
| Guijá | 33.0262 | -24.5015 | village, left bank | S | OpenStreetMap node 561058033 (place=village, name 'Guija') |

![domain](../figures/m5/m5_domain.png)

## 2. Terrain

GLO-30 corrected for trees and buildings with ESA WorldCover 2021 and the GLAD 2020 forest height (statement in `src/flood_lab/mozambique/terrain.py`). FABDEM is benchmark-only here (requirements section 6) and is not the terrain.

Corrected minus uncorrected (m):

| Area | Pixels | km² | Mean | p5 | Median | p95 | Min | Share changed | Mean where changed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| domain | 7,079,580 | 6,153.4 | -0.23 | -1.715 | 0.0 | 0.0 | -11.42 | 0.1457 | -1.581 |
| domain_built | 155,165 | 134.7 | -0.997 | -3.44 | -0.585 | 0.0 | -10.0 | 0.7558 | -1.319 |
| domain_tree | 3,793,115 | 3,298.9 | -0.402 | -2.631 | 0.0 | 0.0 | -11.42 | 0.2482 | -1.618 |
| jrc_rp100_extent | 3,491,946 | 3,032.6 | -0.118 | -0.465 | 0.0 | 0.0 | -11.42 | 0.0667 | -1.764 |

Shares of the domain: {'built': 0.0219, 'target': 0.5529, 'tree': 0.5358, 'unreached': 0.0}; lowered 0.1457. Mean GLAD canopy height on tree pixels: 0.89 m.

![terrain](../figures/m5/m5_terrain_difference.png)

### Step 9: FABDEM benchmark (not shipped)

| Comparison | Mean | RMSE | p5 | p95 |
| --- | ---: | ---: | ---: | ---: |
| glo30_minus_fabdem | 0.252 | 0.75 | -0.559 | 1.552 |
| corrected_minus_fabdem | 0.021 | 0.736 | -0.939 | 1.099 |
| glo30_minus_fabdem_rp100 | 0.089 | 0.654 | -0.612 | 1.122 |
| corrected_minus_fabdem_rp100 | -0.028 | 0.635 | -0.765 | 0.831 |

Figure kept in the cache only: `$FLOOD_CACHE/mozambique/m5/benchmark/m5_fabdem_difference.png`.

## 3. Channel

Flow source: GEOGLOWS ECMWF Streamflow Service, v2 retrospective simulation (REST API v2, service version 2.3.0), CC BY 4.0; not GloFAS, so Q13 is not touched.

| Place | GEOGLOWS river id | Years | 2-year flow, median (m³/s) | Gumbel 2-year | Mean flow | Retrieved |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| elefantes_tailwater | 120623292 | 86 (1940 to 2025) | 1033.7 | 1186.6 | 91.5 | 2026-12-16T17:13:21Z |
| limpopo_below_confluence | 120691550 | 86 (1940 to 2025) | 2443.3 | 2899.8 | 233.7 | 2026-12-16T17:22:17Z |
| limpopo_combomune | 120711461 | 86 (1940 to 2025) | 1813.8 | 2116.4 | 133.0 | 2026-12-16T17:19:01Z |

| River | Nodes | Length km | Width min/median/max m | Depth min/median/max m | Flows m³/s | Critical | Capped |
| --- | ---: | ---: | --- | --- | --- | ---: | ---: |
| limpopo | 1194 | 237.3 | 42 / 94 / 1337 | 2.11 / 12.81 / 30.0 | [1813.8, 2443.3] | 0 | 3 |
| elefantes | 440 | 86.3 | 42 / 94 / 150 | 4.58 / 5.82 / 13.79 | [1033.7] | 0 | 0 |

Centreline 323.6 km; 55,281 pixels burned.

![channel](../figures/m5/m5_channel_profile.png)

![q2](../figures/m5/m5_q2.png)

## 4. Structures (FR-10)

OSM: 521 ways returned (OSM base 2026-12-16T17:02:06Z), 41 river centrelines dropped; 606 rows in the table; 306 DEM candidates.

| Found by | Decision | Count |
| --- | --- | ---: |
| DEM only | listed for review against imagery; not in the model | 295 |
| both | excluded: canal banks not raised in the DEM; conveyance not modelled | 3 |
| both | excluded: no profile on the terrain | 2 |
| both | excluded: not raised enough in the DEM to act as an embankment | 12 |
| both | line weir at the DEM crest (placeholder) | 8 |
| both | line weir at the DEM crest (placeholder); gates not modelled | 2 |
| both | line weir at the DEM crest of the canal bank (placeholder) | 7 |
| traced only | excluded: canal banks not raised in the DEM; conveyance not modelled | 132 |
| traced only | excluded: no crest above the ground on both sides in the DEM | 3 |
| traced only | excluded: no profile on the terrain | 31 |
| traced only | excluded: not raised enough in the DEM to act as an embankment | 106 |
| traced only | line weir at the DEM crest (placeholder); gates not modelled | 5 |

By kind: {'canal': 151, 'dam_or_weir': 10, 'dem_ridge': 295, 'railway': 35, 'road': 115}.

Macarretane barrage: {'crest_m': 33.54, 'decision': 'line weir at the DEM crest (placeholder); gates not modelled', 'height_m': 0.4, 'id': 'osm-way-44166539', 'source': 'OpenStreetMap'}.

Dikes traced: 0; fallback variants (without dikes and with a uniform 2 m dike): True.

Imagery: no imagery was traced: OSM holds the Macarretane barrage, the canals and the roads; no dike is mapped in OSM inside the domain, so the plan's fallback is taken and DEM-only ridges are listed for a review against imagery.

Table: `site/flood/data/mozambique/m5_structures.csv`.

![structures](../figures/m5/m5_structures.png)

![table](../figures/m5/m5_structure_table.png)

![profiles](../figures/m5/m5_cross_profiles.png)

## Cut

- Step 7 (old channels after Spaliviero et al. 2014): cut line taken first: the paper is not in the project's literature list (docs/research/mozambique-flood-literature.md) and was not obtained; mapping its channels needs the paper's figures.

## Not obtained

- none

## Open questions

- Q6 (domain to Xai-Xai): open, deferred to M8 by the owner (16 Dec 2026).
- Q13 (GloFAS v4.0 or v5.0 for 2026): open, due before the M8 freeze; M5 sized the channel with GEOGLOWS v2 and does not answer it.
- Dike lines: none in OSM; a source for the Chókwè dike alignment (imagery tracing, ARA-Sul or the irrigation scheme) is needed before M8 replaces the fallback.

Found at the owner's review (16 Dec 2026). M5 is merged with these carried into M8:

- **Channel depth looks too deep.** The Limpopo median is 12.8 m at the 2-year flow, with a maximum of 30 m, and the
  bed falls below sea level (−8 to −20 m) more than 100 km from the coast. Likely causes: SWORD widths that are too
  narrow (99 nodes at exactly 42 m), and GEOGLOWS having no reservoirs. Research question R2 asks for measured
  geometry. M8 sets the depth from it, or tunes it within a logged range.
- **One crest level per structure.** A line weir carries one level along its whole length, so on a sloping
  floodplain the level can sit below the ground. For example, on R452 (`osm-way-194293178`) the crest is 23.94 m
  where the profile shows ground at 28–31 m. M8 should give each vertex its own crest level, read along the line.
- **An exclusion to check.** `osm-way-196934756` (R452, height 3.05 m) is excluded as "not raised enough". Check
  the rule against its profile.
- **Dikes and FABDEM** go to Claude Research as R1 and R3. Channel geometry is R2
  (`docs/research/mozambique-m5-research-prompts.md`).

## Parameters

| Name | Value | Tag | Source |
| --- | --- | --- | --- |
| domain_period | 500 | I | the largest JRC map, so the domain holds every mapped extent |
| buffer_m | 2000.0 | P | margin around the centreline and the wet area; not tuned |
| wet_reach_m | 25000.0 | P | wet pixels kept up to this distance from the centreline |
| downstream_lon | 33.5 | I | east edge of the M3 Chókwè box (page_mozambique.CHOKWE), so the scored footprint lies inside the domain |
| limpopo_start_reach | 12450100111 | S | SWORD v16 reach upstream of Combomune |
| olifants_start_reach | 12440300043 | S | SWORD v16 Massingir reservoir reach |
| worldcover_share_min | 0.5 | P | share of 10 m pixels of a class for a 30 m pixel to be corrected |
| grow_px | 1 | P | pixels added around corrected areas for their edges |
| fill_search_px | 100 | P | largest inverse-distance search, about 3 km |
| built_max_m | 10.0 | P | largest lowering of a built-up pixel |
| keep_traced | OSM roads, railways, canals, dams and weirs, grown by 1 pixel | I | WorldCover counts roads as built-up; correcting them removes embankments |
| glad_codes_above | 60.0 | S | GLAD forest height: values 0 to 60 m, 101 to 103 water, snow, no data (glad.umd.edu/dataset/gedi) |
| manning_channel | 0.035 | P | channel roughness; no source read; M8 tunes channel depth within a logged range |
| max_depth_m | 30.0 | P | cap on the solved depth |
| bank_band_m | [30.0, 120.0] | P | band beyond the half width read as bank |
| bank_window_nodes | 11 | P | running median over SWORD nodes (about 200 m apart) |
| bank_mean_nodes | 101 | P | running mean after the non-increasing fit, about 20 km: shorter windows leave flat steps where the uniform-flow depth runs to the cap |
| width_source | SWORD max_width | I | bank-to-bank width including bars and islands, nearer the bankfull channel of a sand-bed river than the wetted width at mean flow (SWORD width, also reported) |
| width_window_nodes | 25 | P | running median of the width, about 5 km |
| solve_every_nodes | 5 | P | energy equation solved about every 1 km |
| min_slope | 2e-05 | P | smallest bankfull surface slope kept |
| q2_rule | median of annual maxima of daily flow, hydrological year from 1 October | I | the 2-year flow is exceeded in half the years; wet season Nov to Mar |
| detector_window_px | 21 | P | white top-hat window, about 600 m |
| detector_rel_min_m | 1.0 | P | smallest relative elevation of a ridge pixel |
| detector_min_length_m | 1000.0 | P | shortest candidate |
| detector_min_elongation | 4.0 | P | least ratio of spreads along and across |
| reconcile_tol_px | 2.0 | P | about 60 m |
| reconcile_match_share | 0.5 | P | share of a line near a candidate to count as found by both |
| profile_step_m | 250.0 | P |  |
| crest_half_m | 45.0 | P | crest searched within this of the line |
| plain_band_m | [150.0, 400.0] | P | floodplain level band each side |
| dike_min_m | 0.5 | P | least height for a dike or canal bank to be carried |
| road_min_m | 1.0 | P | least height for a road or railway to be carried |
| fallback_dike_m | 2.0 | S | plan M5 fallback: a uniform 2 m dike |

## Notes

- Crest levels are read from GLO-30 after the correction (30 m pixels): every crest level is a placeholder, not a survey; narrow crests are averaged down.
- Widths are SWORD max_width (bars and islands included) smoothed over about 5 km; on much of the Limpopo they are close to the wetted width at mean flow, and many nodes carry exactly 42 m (numbers.channel.*.nodes_width_42), which the SWORD product description does not explain. With the GEOGLOWS 2-year flow in channels this narrow the gradually varied flow depths are large (numbers.channel); they are an upper estimate tied to the width and the placeholder roughness. M8 tunes channel depth within a logged range.
- GEOGLOWS v2 routes runoff without reservoirs: the Elefantes flow below Massingir is unregulated in the simulation.
- The structure table and the domain polygon derive from OpenStreetMap (ODbL) and the JRC maps (ODbL per the publisher README; CC BY 4.0 on the JRC catalogue): they are shared under ODbL with attribution.
- FABDEM (CC BY-NC-SA 4.0) is benchmark-only (requirements section 6): its comparison numbers are in this record, its figure stays in the cache. The M5 brief allowed FABDEM as the correction; requirements section 6 lists it as non-commercial and benchmark-only, so the requirements were followed and the correction is built from WorldCover and GLAD. Share-alike: any terrain or map adapted from FABDEM would have to be released under CC BY-NC-SA 4.0 (non-commercial, same licence), which is why no FABDEM-derived raster or figure is committed.
- Neal et al. 2021 was read at abstract level; the full text refused automated access (HTTP 403 on Wiley and the University of Bristol portal).

Run time 64.1 s, peak memory 2755.4 MB; steps {'benchmark': 3.2, 'channel': 1.0, 'domain': 3.3, 'figures': 13.1, 'flows': 0.1, 'structures': 24.9, 'terrain_correct': 5.3, 'terrain_read': 11.3}.
