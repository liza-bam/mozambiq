# Mozambique story v2, "a story told with maps": design answers and layer spec

Date: 16 Dec 2026. From the design session (Claude Design), answering "Next pass: a story told with maps" in
`docs/flood/work-items/mozambique-page-redesign.md`. For Claude Code. Nothing here is built yet.

**Frames:** the design canvas "Mozambique flood story frames", page "v2 · a story told with maps"
(https://claude.ai/code/artifact/b5b014fe-861e-4612-b5c1-c6897d2266dd). It has eight desktop beats, two phone beats and a
colour-rules board. Every map in the frames is drawn from the real data: M2 `exposure_1km.tif`, the JRC 100-year
image and the M3 outcome image. The previews are at about 1 km; the page uses the resolutions below. `[P]` marks a
number the generator has not written yet. No hot-spot place is named: the rule picks them.

## 1. Findings from the data (check these first)

1. **`exposure_1km.tif` covers the whole bounding box, neighbouring countries included.** Summed unclipped, people in
   flooded land at 100 years comes to 1,921,894. Clipped to the Mozambique outline (`provinces.geojson`), it is
   1,527,292, against the M2 record's 1,529,361 (0.1%, border cells). **Every new layer and total is clipped to the
   country before drawing or summing.** G14's tests should catch an unclipped layer: the image totals must equal the
   M2 record.
2. **At country scale, people in flooded land is threads a pixel wide** along the rivers (49,613 cells at 100 years,
   of 797,403 in the country). Drawn as pixels, or by dimming everything else, it is barely visible. The design
   aggregates it (§3).
3. **M2 already has a rice screen**: band `rice_screen_ha_in_water_rp*` (376,311 ha at 100 years, clipped, design
   preview). Beat 6 can use it, labelled "a screen, not a field map". See the owner question in §8.
4. **The province table has two variants.** The work item's figures (Sofala 525,018, total 1,529,361) are
   `variant = spurious_masked`; `all_depths` gives 1,534,148. Use `spurious_masked` and name it in the caption.
5. **Colour clash in the current satellite step:** misses use `--report` (orange) and hits and false alarms use the
   depth blues. Orange becomes "people" in this design, so the outcome colours change (§2).

## 2. Colour: one colour, one meaning

| Meaning | Colour | Mark | Tokens (new unless noted) |
|---|---|---|---|
| The model's flood (depth, extent) | blues | raster | `--c0`..`--c4` (existing) |
| Faint model extent, as context under people or cropland | `--c0` at about 35% opacity | raster | existing |
| Observed by a satellite (outlines, misses) | ink | line and translucent fill | `--obs: #0b0b0b`; fill at about 27% opacity |
| People | orange ramp | pixels (density), **circles** (aggregated) | `--people-0..4: #fbe3c0 #f3b46f #df7d33 #b24a10 #6c2705`; circle `#c95c1a` at 72% opacity with a white 1.2 px edge |
| Cropland | green ramp | pixels, **squares** (aggregated) | `--crop-0..3: #e2ebc6 #b9ce83 #83a34a #4b6b21`; square `#4a6b21` at 78% opacity with a white edge |

- **Colour-blind check (simulated deuteranopia and protanopia, Machado 2009):** blue, ink and orange stay distinct.
  Orange and green both turn olive. So **people and cropland are never on one map**, and they keep different marks
  (circles and squares) in case a later view combines them.
- **Satellite comparison (beat 7) recoloured:** hit `--c3`, false alarm `--c0`, miss `--obs` (ink). Legend labels
  unchanged.
- **No bivariate scheme** (question 1). One variable at a time, over the faint blue extent when the variable is
  "in flooded land".

## 3. Layers to build (refines G9 to G13)

| Id | Beat | What | Resolution | Drawn as |
|---|---|---|---|---|
| `population` | 2 | GHSL people per km² | about 1 km, clipped | raster, classes 1 / 10 / 50 / 250 / 1,000+ per km², `--people-*` |
| `people_in_flood_cells_rp*` | 4 | people in flooded land, summed into 20 × 20 cells of the 1 km grid (about 20 km); cells under 200 people dropped | one GeoJSON point layer per return period, with `people` | MapLibre `circle`, radius `0.11 × sqrt(people)` px at the country fit (scale with zoom), sorted largest first |
| `province_people_rp100` | 4b | provinces shaded by people in flooded land | provinces | fill, classes 0 / 25k / 100k / 250k / 500k, `--people-*`, with bars and a "Read the values" table |
| `hotspot_<n>` | 5 | people in flooded land over depth | 90 m | depth at full colour, people pixels on top in `--people-*` |
| `crop_in_flood_cells_rp100` | 6 | cropland ha in flooded land, 20 km cells, cells under 40 ha dropped | GeoJSON points | MapLibre `symbol` or `fill` squares, side `0.36 × sqrt(ha)` px |
| `rice_screen_in_flood_rp100` | 6 (decided) | rice-screen ha in flooded land | 1 km or 90 m | raster, `--crop-*` |
| `observed_<event>` | 1 and 7 | observed water per event | the outline's own | fill `--obs` at about 27% opacity plus a 1.5 px outer line; **no smoothing** in production (the preview smoothed for readability; the page draws the native mask) |
| `coverage_<event>` | 1 | the edge of each image's footprint | the outline's own | dashed grey line `#9a988f`, labelled "Edge of the satellite image" |

- The 20 km cells keep every figure traceable: each circle is a sum the generator writes, with its value in the data, and
  the caption says "each circle adds up a square about 20 km across". Circle size encodes area (`sqrt`).
- **Hot spots:** the rule as in G12 (largest clusters of people in flooded land at 100 years, at most one per river
  basin), run on the 20 km cells. Write the rule and the result in `meta.json`. In the preview the largest cells sit on
  the lower Zambezi, near the Sofala coast and on the Limpopo; **name nothing until the generator has run.**

## 4. The beats (the canvas, page v2)

| Beat | Map shows | View | Camera |
|---|---|---|---|
| 0 | Animated title card, as now but shorter: one line and the headline figure | country, dark | none |
| 1 | 2026 observed water at Chókwè, then 2013, then 2000 as their outlines arrive (G15); event chips show each event's state | Chókwè | fly in from country (1.2 s) |
| 2 | Population | country | fly out |
| 3 | Model depth, 1 in 100 years | country | none (layer crossfade 400 ms) |
| 4 | People in flooded land (circles) over the faint extent; three sub-steps for 10, 100 and 500 years | country | none |
| 4b | Provinces shaded, bars in the card | country | none |
| 5 | Hot spots 1, 2, 3, then Chókwè, with place buttons | each hot spot | fly between them, out and in, 1.2 s; cut under reduced motion |
| 6 | Cropland in flooded land (squares); then Chókwè with the 2026 outline over cropland (or the rice screen) | country, then Chókwè | fly in for the second step |
| 7 | Satellite comparison, recoloured; one tab per event with an outline | Chókwè | none |
| 8 | Limits, method, the crc-sdk call, compressed | Chókwè | none |

- **The camera moves only when the place changes.** Within a place, the layer changes (crossfade 400 ms; instant under
  reduced motion). This answers the owner's "it zooms in and out, map does not change that much".
- The return-period chart moves into beat 4: bars of **people in flooded land** per return period
  (`people_in_water_rp*` from the M2 record), not area.
- Each card follows the chapter structure in `.claude/skills/scrolly-data-story`: kicker, a plain finding as the heading, two short
  paragraphs, a caption with "Source:", and a "Try this" line. Headlines used in the frames:
  1 "The Limpopo has flooded Chókwè three times since 2000"; 2 "Most people live along the coast, the rivers and the
  main roads"; 3 "Where the rivers flood, once in 100 years"; 4 "1,529,361 people live on land that floods once in 100
  years" (from the record); 4b "Four provinces hold more than four in five of them" (true for 100 years: 1,280,808 of
  1,529,361; the generator should write the share, not the page); 6 "The flooded valleys are also the farmed ones";
  7 "The map caught most of the 2026 flood, and drew more water than there was" (bias 1.429, CSI 0.657 at 10 years,
  from `meta.satellite`).

## 5. Answers to the five questions

1. **Colour:** no bivariate. People only inside flooded land, over a faint blue extent; ramps and tokens in §2.
2. **The fade in beat 4:** neither dimming nor flooded pixels only. Aggregate to about 20 km cells and draw circles
   (§3); the faint blue extent gives the context. The pixels appear at the hot spots (beat 5).
3. **Opening:** keep the animated title card, shortened to one line and the headline figure, then open the story on
   the real 2026 flood (beat 1). A cold open on beat 1 would lose the one-line answer a reader gets first.
4. **Hot-spot transitions:** fly, out and in, about 1.2 s, so the reader keeps a sense of where each place is; cut
   under reduced motion. Place buttons in the card let a reader jump.
5. **Phone layout for two-layer beats:** one layer per step; where a beat needs two (beat 6 at Chókwè: cropland, then
   the outline on top), the second layer is its own step. Legends go in the card, never over the map. Circles keep a
   minimum radius of 3 px. Cards stay under 75% of the screen (the skill's `qa-scrolly` check).

## 6. Beat 1 rules (with the work item's rules for the three floods)

- Event chips: solid border for an event shown, dashed for "outline in preparation", dotted for "no satellite
  outline found" (with its water level).
- Each outline's caption: sensor, date, days from the peak (`[P]` until G15 writes it), share of the Chókwè domain
  covered, source.
- The coverage edge is drawn, never filled in. The 2026 image's footprint ends at 33.5° E.
- "The town and the fields have changed since 2000" is in the caption.

## 7. Checks to add (with G14)

- Each beat's layer is the visible one at its step (smoke).
- The circle and square layers' sums equal the M2 record per return period, clipped to the country.
- Hot-spot numbers on the page equal `meta.json`.
- `qa-scrolly` at 1440, 390 and 320: no card over 75% of the screen; the copy linter on the new text.

## 8. Owner questions

- **Rice screen: DECIDED (owner, 16 Dec 2026): use it.** Beat 6 shows `rice_screen_in_flood_rp100` (cropland stays as
  the first step or the caption's context). Framing: rice is not the national staple (cassava and maize are; rice is
  about 7% of calories and largely imported), but the floodplains are where Mozambique grows its rice: the Chókwè and
  Baixo Limpopo schemes in the south and Zambézia in the centre. So the heading is about the floodplains' rice, never
  "the staple crop". The caption says "a screen, not a field map". These context facts need ledger entries with
  sources before they go on the page (skill: `references/research-ledger.md`); sources found in the design session:
  INE 2025 Statistical Yearbook (via Club of Mozambique), FAO food balance 2005-07 (AAMP Maputo paper), FEWS NET
  2019 market fundamentals, IRRI Rice Today on the Chókwè scheme. A later check: an ESA-supported rice map of the
  Chókwè scheme (about 18,000 ha classified) to compare with M2's screen.
- **Check the rice screen before it carries a headline.** At 100 years it flags 376,311 ha as possible rice, 80% of
  all cropland in flooded land (471,554 ha; both clipped to the country, design preview). That looks generous: it
  may count other floodplain crops. Compare it inside the Chókwè scheme with the published rice map, and report the
  agreement on the page (or in the caption) before the beat says how much rice is at risk. Until then the frame
  says "possible rice fields" and shows [P] for the total. Frame: canvas page v2, "Beat 6", redrawn 16 Dec 2026.
- **Map page switches** (open from the work item): the design recommends the story only for now, then one map-page
  switch, "People in flooded land" (the same circles), once the story ships.

## 9. Housekeeping

The design session left a scratch file in the cache:
`data/cache/flood/mozambique/m2/_design_preview_exp_sel.npz` (8 bands extracted for the previews). Delete it.
