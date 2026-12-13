# flood-nyc-v0.2: NYC flood cost per building (screening)

Second build of the citywide building table. Built 2026-12-13T05:28:52Z from commit `9a87303a89`
(branch `validation/v12-decisions`), crc-sdk 1.2.0 and crc-framework 1.2.0, with
`just flood-nyc-release` (`python -m flood_lab.citywide.table --tag flood-nyc-v0.2 --require-clean`).
The same 249,900 buildings and 117 columns as flood-nyc-v0.1, in the same order. Columns, sources,
licences and known biases: `DATA_CARD.md` (attached).

> Screening estimate from public data. Rain and storm tide only; no river flooding; still water, no
> waves. Not a quote, an appraisal or insurance advice.
>
> The rain figure is exposure to mapped stormwater flooding: where the City's maps put water near
> buildings. Its dollars are an upper-range screening estimate, not an expected loss.

## What changed since flood-nyc-v0.1

1. **Rain wording** (decision of 2026-12-13, report V12): the label above is new in `meta.json`
   (`labels`) and in the data card. No rain figure changed.
2. **Dry floodproofing below the floor** (decision of 2026-12-13, CH-41): a building dry-floodproofed to
   3 ft now also takes no damage below its first floor (basement or crawl space); before, the part of
   the damage curve below the floor was kept. Only the `measure_dfp3ft_*` columns change
   (non-residential buildings, 18,253 in scope):

   | | v0.1 | v0.2 |
   | --- | ---: | ---: |
   | Buildings whose rain loss a year falls (low end) | 3,328 | 4,853 |
   | Rain loss avoided a year, low end, sum | $12,827,737 | $14,298,449 |
   | Rain loss avoided a year, high end, sum | $37,670,603 | $38,101,912 |
   | Storm-tide loss avoided a year, sum | $97,279,950 | $101,953,713 |
   | Median break-even, low end (where positive) | $14,209 | $8,123 |
   | Buildings where the damage was carried forward over severity | 188 | 0 |

   1,525 more buildings now gain; the median is taken over them all.
3. **Rounding** (B2a decision of 2026-12-12): an avoided value below 0 by less than 1e-12 (float
   rounding of "before less after") is written as 0. v0.1 had 887, 227 and 20 such values in the
   dry-floodproofing rain-low, rain-high and storm-tide columns (the lowest −1.3e-18); v0.2 has none.
4. **Data card sentences** (B2a and B2b decisions of 2026-12-12): the per-storm columns keep the
   classes as mapped, and only the per-year figure carries a class forward; the per-year storm-tide
   figure counts still-water levels up to 1,000 years.

Unchanged: every rain and storm-tide figure, values, basement fill. City totals a year (the same in
both releases): rain $331,978,885 to $506,683,117 (Atlas 14 sensitivity $228,495,171 to
$348,206,251); storm tide $544,207,746 (bathtub upper bound; do not add to rain); Brooklyn detailed
tier $82,416,619.

## Publishing (Yuri; not done by the agent)

The release files are in `data/release/flood-nyc-v0.2/` of the worktree `wt-v12dec` (git-ignored).
First merge `validation/v12-decisions` into `main` and push, so the build commit is on GitHub. Then:

```sh
cd /Users/yuri/work/crc/wt-v12dec
gh release create flood-nyc-v0.2 \
  data/release/flood-nyc-v0.2/flood_nyc_buildings.parquet \
  data/release/flood-nyc-v0.2/flood_nyc_buildings.csv \
  data/release/flood-nyc-v0.2/meta.json \
  data/release/flood-nyc-v0.2/measures.csv \
  data/release/flood-nyc-v0.2/detailed_unjoined.csv \
  data/release/flood-nyc-v0.2/DATA_CARD.md \
  --target 9a87303a899413f28d93e7fa814d87a61068297e \
  --title 'flood-nyc-v0.2: NYC flood cost per building (screening)' \
  --notes-file docs/flood/release-notes/flood-nyc-v0.2.md
```

## When it is published

Published on GitHub on 2026-12-13 (https://github.com/shlyakh/crc-lab/releases/tag/flood-nyc-v0.2); the links below moved to v0.2 the same day. Before that, they pointed at flood-nyc-v0.1 on purpose, so that the live links work until v0.2 exists; move
them to v0.2 in one commit after `gh release create`:

- `site/citywide/citywide.js`: `RELEASE` and `CARD` (download links of the map page);
- `site/shared/site-header.js`: "Building table" in the header;
- `site/index.html`: "The building table and its data card";
- `docs/flood/notebooks/flood_nyc_start.ipynb`: `TAG` in step 1 and the two mentions in the first
  cell (the Colab route downloads by tag; checked against the local v0.2 build on 2026-12-13 with
  `FLOOD_NYC_RELEASE_BASE`, every cell ran).

Already on v0.2: the builder (`TAG`), `just flood-nyc-release`, the map page's data
(`site/citywide/data/`, `python -m flood_lab.page_citywide`; the building files are unchanged, the
labels gain the rain sentence), the map's attribution (read from the data), and the skill
`.agents/skills/nyc-flood-building-cost`. Reports that describe v0.1 (W4, W5, B2a, B2b, B4, the demo
script) keep naming it.
