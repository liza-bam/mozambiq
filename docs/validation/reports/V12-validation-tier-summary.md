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
3. **GHCNh 61.0 °C:** draft a finding for `local/upstream-review.md`?
4. **New outcome word:** B1 added `reported` to the record vocabulary, for screens and comparisons in
   the validation tier only. Accept it?
5. **Placeholders:** B1's step thresholds per GHCNh element were chosen before the first run and are
   [P]. Review them.
6. **B3:**
   - Should FM8 also avoid below-floor damage?
   - Print F8's day indices with more digits?
   - Commit F6's building event table (4.8 MB)?
   - Drop the robust z for Brooklyn?
7. **Release:** rebuild flood-nyc-v0.2 with the decided changes (rounding, data card sentences)?
