# Validation tier: summary of stages B1 to B4

Date: 2026-12-12 · branch `validation/all` (B2b, B1, B3 and B4 merged; CI passed) · awaiting review

This page puts the results of the [validation plan](../plan-validation-tier.md) in one place. Each stage
has its own report; the numbers below come from their records.

## Results by stage

| Stage | Report | What holds | What needs a decision |
| --- | --- | --- | --- |
| B1, source values | [V11](V11-validation-tier-sources.md) | JRC: crc-sdk's rows never decrease with return period. NEX (ACCESS-CM2, 2014 and 2050): every invariant holds | GHCNh: crc-sdk delivers a 2016 annual maximum of **61.0 °C** for USW00000230 (neighbours' median 39.7 °C; world record 56.7 °C). The report passes NOAA's quality code and crc-sdk's range rule. A candidate finding for the upstream review draft |
| B2a, citywide plausibility | [B2a](../../flood/reports/B2a-plausibility.md) | No rain loss without a mapped flood; no storm-tide loss outside the coastal area; rain loss per year recomputes exactly | Decided (rounding, data card) |
| B2b, sensitivity | [B2b](../../flood/reports/B2b-sensitivity.md) | Storm-tide onsets all between 500 and 1,000 years | The **10 m search radius** carries the city's rain loss: 5 m gives -63%, 0 m -97% |
| B3, Brooklyn F6 to F9 | [B3](../../flood/reports/B3-brooklyn.md) | All 24 invariants that could run flag nothing: losses only with water, measures, triggers and the emulator's scores recompute | 4 small questions in its report |
| B4, against observations | [B4](../../flood/reports/B4-outcomes.md) | Storm tide agrees with Sandy: 66.8% of buildings with a figure lie in the inundation zone, holding 90.2% of the dollars; rank agreement with Sandy claims 0.62 | Rain: the **number of buildings** per block group ranks the claims (0.30) and 311 requests (0.48) better than the modelled rain loss does (0.24 and 0.38) |

## What it means for the citywide rain figure

Three results point the same way:

- **The radius (B2b):** almost all of the rain loss comes from flooding mapped within 10 m of a
  building's point, not under it.
- **Observations (B4):** the model's ranking of where rain losses happen is weaker than a count of
  buildings. Radius 0 m ranks clearly worse; 5 m and 10 m rank alike.
- **Two tiers (B2b, B4):** the screening tier and Brooklyn's detailed tier disagree on which
  buildings get wet. Against claims neither is clearly better; against 311 in 2023 the screening tier
  does better.

The storm-tide figure stands on firmer ground (B4: Sandy). The rain figure is best read as an exposure
screen. It says where the City's maps put water near buildings. It is not yet a ranking of loss that
observations support.

## Decisions for Yuri

1. **Rain wording:** decided 2026-12-13: the citywide rain figure is "exposure to mapped stormwater
   flooding", and its dollars are an upper-range screening estimate, not an expected loss. Applied to
   the citywide map, the My building page and the release data card builder (the release itself is
   rebuilt under decision 7).
2. **Radius:** decided 2026-12-13: 10 m stays, as a stated placeholder [P]. It is measured from the
   point in the City's table (rule M-1), not from the footprint; a footprint-based search is a
   candidate for later.
3. **GHCNh 61.0 °C:** decided 2026-12-13: drafted as CRC-043-GHC (proposed) in
   `local/upstream-review.md` (git-ignored; backup `upstream-review.md.bak-20261213`), worded as
   documented, observed, consequence. The report of 2016-10-21T22:35 at USW00000230 (Austin Executive
   Airport) carries NOAA's quality code 5 and lies inside crc-sdk's range of −93.2 to 61.8 °C. Not
   entered in `findings.toml`, nothing sent; it waits for his review there.
4. **New outcome word:** decided 2026-12-13: `reported` is accepted into the record vocabulary,
   for the validation tier's screens and comparisons only. Stated in `method.md` §2 (outcome table),
   `core/records.py` (`OUTCOMES`), plan §7 and V11's reading notes; the validation page shows it
   like "not checked".
5. **Placeholders:** decided 2026-12-13: B1's GHCNh step thresholds (10 °C for temperature and dew
   point, 10 hPa for sea-level pressure, between reports at most 3 h apart) are reviewed and accepted as
   a start. They stay [P]. Noted in the plan's §4 table, in `validation_tier/checks.py` and in V11.
6. **B3:** decided 2026-12-13, all four as proposed (B3 report §7, check version 2):
   - FM8 now also avoids a sealed building's below-floor damage (main reading "zero"; CH-41,
     `algorithms.md` §20). F7 was rerun; F6 was not needed. Of the 2,409 buildings that gained nothing,
     all 2,409 now gain. Brooklyn's avoided EAL at 0.9 m went from $55.22 M to $77.69 M, and buildings
     with a benefit from 3,776 to 5,836. The citywide `dfp3ft` columns change with it (decision 7).
   - F8's day indices are printed with round-trip digits; 2025-08-13 is decided by the table itself.
   - F6's building event table is committed (`site/flood/data/f6/`, 4.8 MB), and B3 reads it there.
   - The robust z screen is dropped for Brooklyn; the record carries `check_version` 2.
7. **Release:** decided 2026-12-13: flood-nyc-v0.2 is built (rounding, data card sentences, the rain
   sentence of decision 1, FM8 of decision 6) into `data/release/flood-nyc-v0.2/` (git-ignored). The
   citywide map's data is made from it. City rain and storm-tide totals are unchanged; only the
   dry-floodproofing columns move. Not published: the command and the links to move afterwards are in
   `docs/flood/release-notes/flood-nyc-v0.2.md`.
