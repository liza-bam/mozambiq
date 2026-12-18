# Report 14: the story of Texas hail and wind risk (plan Stage T)

Built 2026-12-18 on branch `solar/story` (close-ups of two plants added the same day), after Stage J. Draft, awaiting Yuri's review. Plan:
`docs/plan-solar-page.md`, "One project and a story".

## What was built

- **Page** `site/solar/story/` (`index.html`, `story-text.html` with the words, `story.js`, `story.css`), on the shared
  engine `site/shared/scrolly/` (not edited). A dark title card (the question, the headline figure, the 250 plants as
  dots sized by value), then nine chapters over 15 steps, then "Where to go from here" with the three parts.
- **Numbers** `site/solar/data/story.json`, written by `python -m crc_lab.page_solar` (function `story`) from the same
  committed inputs as `results.json` plus `site/data/assets/curves.json`. Each block carries a `source` field; the
  page shows [P] for a figure whose block has none or whose value is missing. `--check` now compares both files and
  checks the story's four page files. Six new tests in `tests/test_page_solar.py`; the "types no figure" test also
  covers the story's three files.
- **Header and links**: "Story" after Results in the project's pages (`site/shared/site-header.js`); a link near the top
  of Results ("New to the project? A short story shows how to read it"); a line on the landing card under Analyse.
- **Checks**: `tools/smoke-solar-story.mjs`; `tools/smoke-solar.mjs` gained two checks (the header's four pages, the
  story link). `just solar-checks` runs the copy linter, the scroll QA and both smoke tests, like `mozambique-checks`.
  Neither smoke test is in `tools/ci.sh` (needs a browser and a server, as for `smoke-solar` before).
- Not built: the illustrated version (T-e), `sources.json` (no outside context, so no ledger).

## Chapters, stage and the figures shown

The page computes no figure. Arithmetic done in the generator, named here: the north's share of the loss
(`where.top_region_share` = region loss / state loss), the ratios of radar to report loss in the north
(`north.ratio_radar_to_reports`, `north.ratio_radar_to_corrected`), the placeholder share (wind + tornado shares),
and which plant, band and single measure are largest. The page's only arithmetic is layout (bar lengths, circle sizes,
axis ticks, the title card's projection) and the colour class of a plant against `plants.json`'s own breaks.

| Ch. | Step(s) | Stage | Figures (story.json field) | Goes to |
|---|---|---|---|---|
| title | – | dots of the plants | `headline.value` (composite, from report 13), `portfolio.plants` | – |
| 1 | value, loss | map: plants sized by value, then coloured by v1 hail loss | `portfolio.plants`, `portfolio.value_usd`, `portfolio.mw`, `lead.figures.0.value`, `answer.text`, `plants.breaks_musd` | – |
| 2 | lead | chart: three lead figures with their ranges | `lead.figures[*].value`, `.ranges[*].value` | Results |
| 3 | plant | map: the plant with the largest v1 loss, ringed | `pick.*` (name, county, mw, value_usd, v1_usd, v1_ratio, v1_100_usd, comp_usd) | Risk tab, `#tab=risk&plant=<id>` |
| 3 (close-ups, added 18 Dec at Yuri's request) | close-high, close-south | map at plant scale (about zoom 14 to 15): one plant's USPVDB array outline (yellow) over USGS The National Map aerial imagery; the plant circles hidden | `closeups.high.*`, `closeups.south.*` (name, county, band, mw, year, mount, glass, value_usd, v1_usd, v1_ratio, outline, rings, focus), `closeups.outline_tolerance_m` | Risk tab, `#tab=risk&plant=<id>` |
| 4 | north-reports, north-radar | map: the 146 northern plants coloured by report loss, then by radar loss (curve v0), same classes | `north.reports_eal_usd`, `.reports_corrected_eal_usd`, `.radar_v0_eal_usd`, `.ratio_*`, `.synthetic_years`, `.report_years` | Hail evidence tab |
| 5 | curve main, stow, glass | chart: damage curve v1; hail-size slider; stow chances; glass classes | `curves.plant`, `.d_mm`, `.stow_chances`, `.module_cost_share`, `.stow_tilt_deg` | Methods tab |
| 6 | bands, hazards | map: band boxes labelled with their loss; chart: loss by hazard and by region | `where.top_region_share`, `.top_band`, `.bands[*].eal_usd`, `.hazards[*]`, `.hail_share`, `.placeholder_share` | Results #where |
| 7 | measures | chart: break-even of the main measures at 15, 20, 30 years with sourced costs | `measures.rows[*].break_even_c_per_w_ac`, `.costs`, `.paying`, `.top_single`, `.rate` | Results #measures |
| 8 | past | placeholder panel [P] | none | – |
| 9 | standing, next | tags and their meanings; the inputs by tag; the next steps | `tags.meanings`, `standing`, `next.items` | Results #stand, #next, status note |

Values as built (data of 2026-12-18): composite $1,652.6 M a year; v1 hail $1,511.8 M; north from storm reports
$68.8 M, corrected $271.6 M, radar (v0) $621.9 M; largest plant Hornet Solar (TX), $37.9 M a year; 77% of the loss in
the north study area, band B1 the largest; hail 91%, wind and tornado 9.3% [P]; M2 and M4 cost less than their
break-even over 15 years; M4 has the highest single-measure break-even.

## Close-ups of two plants (added 2026-12-18)

Two map steps after chapter 3 at Yuri's request ("a couple of zoomed in views of solar plants with panel outlines").

- **Which plants, by rule** (`CLOSEUP_RULES` in `page_solar.py`): (1) the largest expected hail loss a year (v1) among
  plants with a USPVDB array outline: Hecate Energy Frye Solar LLC (Swisher County, band B1, 500 MW, online 2024,
  $32.0 M a year, 4.9% of value); (2) the largest plant by capacity in a southern band (S1 to S3) with an outline: Aktina
  Solar (Wharton County, band S3, 500 MW, online 2023, $11.2 M a year, 1.7% of value). Chapter 3's own plant, Hornet Solar
  (TX), could not be used: its outline in `plants_detail.json` is empty (65 of the 250 plants have none).
- **Outlines** are copied from `site/data/assets/plants_detail.json` (USPVDB, simplified in `risk_layer.py` by
  `OUTLINE_TOLERANCE_DEG`, shown as about 40 m, the degrees times 111,320 m rounded to 10 m). The view frames the
  largest outlined part (largest ring by shoelace area in degrees, arithmetic in the generator).
- **Imagery**: USGS The National Map, `USGSImageryOnly` tiles (public domain), credited "Imagery: USGS The National Map";
  tiles load (HTTP 200 to zoom 16, 404 at 17, so the source's maxzoom is 16). The service's text says "Data refreshed
  June, 2024"; it gives no acquisition date for these tiles, and the page states none. **What the imagery shows (read
  from screenshots):** at both plants the ground inside the outline is bare or prepared land, with access tracks at
  Aktina, and no panels are visible. The captions say so and say the picture probably shows the site before or while it
  was built. Two older plants that the same rules would pick if limited to plants online by 2021 (2W Permian, Taygete)
  were looked at as tiles and showed no clear panel rows either, so the rules were kept.
- Checks: six new smoke checks (outline over imagery, plants hidden, tiles loaded, the plant's centre in the top half at
  390 px, the links), one new test (`test_story_closeups_follow_their_rules`).

## [P] still visible

- Chapter 8 "Past storms": the whole chapter, until a research run gives checked context (decision T-b).
- Tags carried over from the data: the composite headline [P] (wind and tornado curves), module cost share [P], stow
  tilt [P], band edges [P], wind and tornado [P] in chapter 6, the placeholder inputs listed in chapter 9.
- No figure on the page shows [P] for a missing field (the smoke test checks all 39 `data-n` are filled).

## QA

- Copy linter (`check-copy.mjs`): clean on the three story files.
- `qa-scrolly.mjs` (18 screenshots per width since the close-ups: 17 steps and the chart): 1440 x 1000, 390 x 844 and 320 x 780 each with
  no sideways scroll, no console errors, every card fits (the first run failed at 320 px on chapter 1's second card,
  605 px; shortened).
- `tools/smoke-solar-story.mjs`: 47 checks passed (39 before the close-ups), map and imagery loaded. `tools/smoke-solar.mjs`: 19 checks passed.
- Checked only by reading screenshots: the map framing and colours of each map step, legibility of the band labels,
  the curve and bar charts at each width, the title card at 1440 and 390. Fixed from them: a class clash that
  stacked the measure labels, chart labels too small on phones (the curve is now drawn at the box's width), the
  map's zoom buttons over the charts, a heading that claimed more than the data show (chapter 9).
- Not verified: the story against the live site (not pushed); screen readers; the "Try this" actions on the hail page
  beyond the link landing (the plant address is checked by `tools/smoke.mjs`).

## Open questions for Yuri

- T-e: an illustrated version, as for Mozambique, after this review.
- Chapter 8: the research prompt for past storms (which storms, which plants, what counts as a checked fact).
- Chapter 3 picks the plant with the largest v1 hail loss; another rule (largest value, a named plant) is a one-line
  change in the generator.
