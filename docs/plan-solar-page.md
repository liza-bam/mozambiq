# Plan: a results page for the Texas hail and wind study

Date: 2026-12-18 · draft for Yuri · branch `solar/page` (worktree `wt-texas`)

## Why

The site's "Texas hail risk" page still reads like the first version (storm reports, v0, data sources). The work
of plan v2 (radar hail, wind and tornado, hail curve v1, components, measures, statewide, the night check; reports
7-13) shows only inside its Risk and Methods tabs. Results need to be shared soon. A new project page shows what the
study found, how far it has come and what a next version (V2 of the page's own study: "what could be done next")
would add.

## Proposed shape

A new project in the site header, `data-project="solar"`, at `site/solar/`. Working title
**"Texas solar storm risk"** (decision P-a).

| Page | Layer (design guide §1) | Holds |
| --- | --- | --- |
| P1 `site/solar/` "Results" | Analyse, lead with the answer | the question; the answer in one line; three figures (expected annual loss statewide, composite, avoided by the best measure); one chart (loss by region or band); the measures with break-even; ranges beside the figures (v0 comparison, night check R13); a "What was done" timeline, one row per stage with its one result and a link to its report; "Where we stand" (what is solid, what is placeholder); "What could come next" (V2 list) |
| P2 `site/solar/plant/` "A plant" (later) | Analyse | pick a plant: loss by component and hazard, the measures' break-even for that plant, the plant's hail curve |
| Method | – | no new page: links to the hail page's Methods tab, reports 7-13 and `docs/algorithms.md` |

The existing "Texas hail risk" page stays as the map and evidence page (decision P-c).

## Data

A generator `crc_lab.page_solar` writes `site/solar/data/results.json` from the committed report data files
(`docs/reports/10..13-*.data.json`, `9-joint-hail-wind.data.json`, `8-radar-hail-texas.data.json`) and
`site/data/assets/plants.json`. It reads nothing under `data/`, so the page builds on any clone (another computer,
CI). The page types no number. Registered in `check_site`, `just regen`, offline tests and a smoke test
(design guide §4, §6).

## Steps

| Step | What | Done when |
| --- | --- | --- |
| P1 | Results page, generator, header entry, landing card | page at 1440 and 390, CI, smoke test |
| P2 | Plant page | after Yuri's review of P1 |
| P3 | Relabel the hail page's card and header text so the two projects read as one study: evidence and map vs results | after P1 |

## Status (2026-12-18)

P1 built (commit on `solar/page`, not on main): page, generator `crc_lab.page_solar` (`--check` in `tools/ci.sh`),
`tests/test_page_solar.py`, `tools/smoke-solar.mjs` (17/17). CI passes. **Settled 2026-12-18:** the hail page's smoke test passes once its two hard-coded project lists include the new project. Originally: re-run
`node tools/smoke.mjs` for the hail page on a stable network. On 18 Dec it failed both with and without this branch's
`site-header.js` change, while the CDN dropped connections, so it was not settled whether the header's link fix
(links keep their fragment) breaks a hail-page check. Then Yuri's review of P1 and of P-a..P-e.

## Beyond solar (added 2026-12-18 at Yuri's request; not started)

The hazard side (radar hail event sets statewide, gust and tornado curves) does not depend on the asset. New asset
classes need their own asset table, value and damage curves. Candidates:

| Asset class | What exists | What it needs |
| --- | --- | --- |
| Real estate: buildings | Fort Bend County building sources compared (NSI against USA Structures, report `4-real-estate-fort-bend.md`); building curves v0 (Swiss claims, roof) shown on Methods only; Track B of `docs/plan-radar-loss-and-buildings.md` (county asset table, hail at a building per H3 cell, loss as a range) | v1-style radar hail at buildings; wind curves for roofs; a county first, then metro areas |
| Large managed communities (master-planned communities, apartment portfolios) | nothing found in the repo, the research notes or memory: not yet looked for | a list with locations and unit counts; a research prompt (Claude Research, per AGENTS.md) for sources of community boundaries and portfolios; then the building path above per community |
| Large plants other than solar (wind farms, gas plants, substations, battery storage) | EIA plant list already read for solar (PUDL); substations as components in the flood lab | asset table from the same EIA list; damage curves per type (wind turbines: blade and tower; battery and substation equipment); a research run for curves and costs |

Order to propose: buildings in one county first (data in hand), then a research run for communities and other plant
types. Each would be its own stage with a plan and decisions; the results page would grow one section per class.

## Decisions for Yuri

| ID | Question | Proposed |
| --- | --- | --- |
| P-a (agreed 2026-12-18, Yuri) | Name | "Texas solar storm risk" (short, says asset and hazards); alternatives "Hail and wind risk to Texas solar", "Texas solar: hail and wind" |
| P-b | Audience of P1 | someone outside the project who reads one page: a client, a colleague, the CRC team; technical terms explained once |
| P-c | The old page | keep "Texas hail risk" as the map and evidence page, linked from P1; no content moved in P1 |
| P-d | Figures in the lead | v1 statewide expected annual loss, the composite, and the avoided loss of all four measures together; the night-check mix and v0 shown as ranges under them |
| P-e | "What could come next" | the weakest links of the pause note: wind and tornado damage curves (research first), hurricane wind for coastal plants, a southern size conversion, band edges and stow inputs [P], phone layout; plus the plant page (P2) |
