# Report B4: outcomes analysis of the citywide flood release

Date: 2026-12-12 · branch `validation/stage-b4` · release flood-nyc-v0.1 (commit 092007bd) · awaiting review

This is stage B4 of the [validation plan](../../validation/plan-validation-tier.md) (§5.6). It compares
the release's ranking of places with what was observed. **Nothing was retuned.** The rule was stated in
advance: a disagreement is reported and explained, never fitted away. The 10 m radius and the two tiers
are compared with the observations as information for Yuri; no default of the release changes.

- **Record:** `site/flood/tests/records/v-outcomes.json` (every number below comes from it).
- **Per block group table, hit/miss GeoJSON, summary:** `data/cache/flood/validation/b4/` (git-ignored).
- **Downloads:** `data/cache/flood/b4/` (git-ignored, 112 MB).
- **Rebuild:** `just flood-validate-b4 --release <folder> --fetch --maps-cache <cache>/flood --bes-cache
  <cache>/flood`. The run takes about 100 s and peaks at 1.5 GB.
- **Code and tests:** `src/flood_lab/checks/v_outcomes.py`, `tests/flood/test_v_outcomes.py`.

## 1. Sources

| Source | What was asked | Rows | Bytes | Licence |
| --- | --- | ---: | ---: | --- |
| OpenFEMA NFIP Redacted Claims v3 | the five counties, `dateOfLoss` 2010-01-01 to 2026-12-12, 13 fields | 23,361 | 7,979,715 | OpenFEMA terms (facts `nfip-redacted-claims`) |
| TIGERweb block groups 2010 and 2020 | the five counties | 6,494 and 6,807 polygons | 14,692,002 | Census Bureau (facts `census-block-groups`) |
| NYC 311 (`erm2-nwe9`) | flooding types of F5, citywide, 1-3 Sep 2021 and 29-30 Sep 2023 | 5,609 and 4,785 | 1,484,036 and 1,238,569 | NYC Open Data terms (facts `nyc-311`) |
| Sandy Inundation Zone (`5xsi-dfpx`, new) | all features | 492 | 91,393,030 | no licence field; NYC Open Data terms (new facts `nyc-sandy-inundation-zone`) |
| Building elevation and subgrade (the page's citywide table) | read from the main checkout's cache | 861,873 buildings with a point | not fetched | facts `nyc-building-elevation-subgrade` |

- The claims run from 2010-01-01 to 2026-11-12 (latest day of loss); `asOfDate` 2026-11-16.
- 16,506 claims fall in the Sandy window (28 Oct to 10 Nov 2012) [P]; 6,855 fall outside it.
- The NY State count for the same window is 57,425. The five counties' 16,506 is well below it; the
  rest are likely on Long Island and in Westchester (not checked).

**The unit is the 2020 block group** that holds at least one building of the page's table [P]: 6,587 of
6,807. Claims are placed by `censusGeoid`, 2020 vintage first, as `sources.nfip` does:

- 19,693 claims are placed through a 2020 geoid.
- 3,632 claims have a 2010-only geoid. Each goes to the 2020 block group holding its 2010 polygon's
  representative point [P].
- 36 claims have no geoid.
- 18,011 claims carry a geoid that exists in both vintages. For 2,396 of them the 2010 polygon's point
  lies in another 2020 block group. If those claims were coded in 2010, they may sit one block group off.

Release buildings are placed by their point. 9 of 249,900 fall in no block group, and 22,716 have no
rain figure, which counts as 0 here.

## 2. Rain against NFIP claims (comparison 1)

Modelled: the release's rain loss per year, summed per block group. Observed: claims outside the Sandy
window. Spearman's rho is a rank correlation over the 6,587 block groups.

The hit/miss columns use the top fifth of block groups by modelled loss [P]:

- **Hit:** a top block group with at least one claim.
- **False alarm:** a top block group with none.
- **Miss:** a block group outside the top that has a claim.
- **Lift:** the share of top block groups with a claim, divided by the same share in the rest.

| Modelled | Observed | rho | rho per building | top | hit | false alarm | miss | lift |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| rain high | claims (6,675 placed) | 0.239 | 0.170 | 1,318 | 398 | 920 | 805 | 1.98 |
| rain low | claims | 0.246 | 0.178 | 1,318 | 410 | 908 | 793 | 2.07 |
| rain high | claims, cause not tidal (5,246) | 0.241 | 0.171 | 1,318 | 392 | 926 | 787 | 1.99 |
| rain high | paid, building + contents ($94,075,263 placed) | 0.236 | 0.175 | 1,318 | 331 | 987 | 587 | 2.25 |

What these numbers say:

- **Weak but positive.** Top block groups have a claim 30.2% of the time, the rest 15.3%. Those top
  block groups hold 42.6% of the claims.
- **The model does not see some places with claims.**
  - 2,435 block groups have no modelled rain loss at all. 193 of them have claims (710 claims, 11% of
    the total).
  - Of the 4,152 block groups with rain loss, 1,010 have a claim.
- **The count of buildings alone ranks claims better than the model.** This is a reference that knows
  nothing of rain:
  - Buildings per block group give rho 0.299, against 0.239 for the model. The difference, model minus
    buildings, is -0.059 (95% paired bootstrap, 1,000 resamples [P]: -0.084 to -0.037).
  - The number of buildings in FEMA's coastal area gives 0.433. Claims follow FEMA's zones, where
    insurance is required and taken up.
- **Per building, the model still carries signal.** Modelled loss per building against claims per
  building gives rho 0.170 (high) and 0.178 (low).

**Limits.** Claims count insured buildings only. NFIP take-up is low and uneven: policies cluster in
FEMA's mapped flood zones, mostly on the coast. So a block group without a claim is not a dry block
group. 1,523 claims outside the Sandy window give "tidal water overflow" as their cause, among them
2011 (Irene, 2,770 claims that year). The "not tidal" row removes them. Locations are block groups, not
buildings. The counties are as coded by FEMA, and the field text says the code "may not reflect" the
property's county.

## 3. Rain against 311 flooding requests (comparison 2)

The flooding types are F5's (`nyc_311.FLOOD_TYPES`, both naming schemes), each storm in its F5 window.
F5's twin rule removes the second row of a request filed under both schemes:

- 2023: 2,198 twins removed, 2,587 requests left.
- 2021: no twins (5,608 of 5,609 rows use the legacy scheme), 5,609 requests.

| Modelled | Observed | rho | rho per building | hit | false alarm | miss | lift |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| rain high | Ida, 1-3 Sep 2021 (5,579 placed) | 0.356 | 0.274 | 684 | 634 | 1,503 | 1.82 |
| rain high | 29-30 Sep 2023 (2,546 placed) | 0.227 | 0.181 | 397 | 921 | 866 | 1.83 |
| rain high | both storms | 0.383 | 0.280 | 806 | 512 | 1,984 | 1.62 |
| rain low | both storms | 0.387 | 0.286 | 816 | 502 | 1,974 | 1.65 |

- **Better than against claims, and still below the count of buildings.**
  - Buildings alone give rho 0.480 against both storms. The difference is -0.098 (-0.118 to -0.076).
  - For 2023 alone the gap is -0.034 (-0.056 to -0.014).
- **The coastal reference does poorly here:**
  - Buildings in FEMA's coastal area give rho 0.127 against both storms and 0.039 against Ida.
  - 311 requests follow rain more than the coast, which is what one would expect.
- **Requests where the model has no rain loss:** 462 of Ida's requests (8%) and 316 of 2023's (12%)
  fall in block groups without any modelled rain loss.
- **What kind of request:**
  - Ida: "sewer backup" 3,993 of the 5,609 requests.
  - 2023: 1,234 of the 2,587 requests.
  - A sewer backup reaches a building through its drains. The City's maps model surface water, so they
    may not show it (likely, not verified).

**Limits.** 311 reflects who calls. Requests depend on residents' habit of calling and on traffic. A
request reports water at an address; it is not a depth or a building's damage. Only two storms, three
and two days each. Rows without a location are not placed: 27 in 2021 and 40 in 2023.

## 4. The search radius (comparison 3; B2b §1)

Rain loss was redone at 0 and 5 m through the page's own rule (`v_sensitivity.run_radius`). At 10 m the
route reproduces the records' classes, with 0 class and 0 tidal mismatches. City totals at the high
end: 10 m $506,675,339; 5 m $184,755,148; 0 m $12,919,073.

| Observed | rho 0 m | rho 5 m | rho 10 m | 5 m − 10 m (95%) | 0 m − 10 m (95%) |
| --- | ---: | ---: | ---: | --- | --- |
| claims | 0.137 | 0.241 | 0.239 | 0.001 (-0.012 to 0.013) | -0.102 (-0.137 to -0.068) |
| 311, Ida | 0.159 | 0.374 | 0.356 | 0.018 (0.006 to 0.029) | -0.198 (-0.226 to -0.167) |
| 311, 2023 | 0.098 | 0.223 | 0.227 | -0.004 (-0.016 to 0.008) | -0.130 (-0.160 to -0.099) |
| 311, both | 0.162 | 0.395 | 0.383 | 0.012 (0.001 to 0.023) | -0.221 (-0.249 to -0.191) |

All values are for the high end; the low end gives the same picture (record, `radius.table`).

- **0 m ranks clearly worse** against every observation. This fits B2b's likely cause: the City's maps
  leave footprints dry, so a building needs a radius.
- **5 m and 10 m rank alike.**
  - Against claims and 2023 the bounds of their difference include zero.
  - Against Ida, and both storms together, 5 m is ahead by about 0.01 to 0.02, with bounds just above
    zero.
- **Rank says nothing about size.** The observations cannot tell 5 m from 10 m on rank, so they do not
  settle the 2.7-fold difference in city total. That needs a test of level (for example dollars of
  claims against modelled dollars in places with high take-up), which this stage did not do.
- **Larger radii were not run.** 15 and 20 m would wet buildings that have no page record, so those
  buildings have no curve inputs (as in B2b).

This is information for Yuri, not a retuning: 10 m stays the release's stated placeholder.

## 5. Two tiers in the Brooklyn study area (comparison 4; B2b §5)

The units are the 184 block groups whose representative point lies in the study area (`sources.nfip`
rule step 4). In them, 15,396 "both" buildings are 94.8% of the page table's buildings. Each tier is
summed over the same buildings:

- Detailed: $79,384,857.
- Screening: $31,042,496 at the high end, $21,139,000 at the low end.
- Rank correlation of the two tiers per block group: 0.352.

| Observed | total | block groups with ≥1 | rho detailed | rho screening high | detailed − high (95%) |
| --- | ---: | ---: | ---: | ---: | --- |
| claims | 97 | 29 | 0.293 | 0.219 | 0.073 (-0.099 to 0.236) |
| paid ($4,278,224) | | 23 | 0.224 | 0.238 | -0.014 (-0.184 to 0.148) |
| 311, Ida | 76 | 49 | 0.222 | 0.296 | -0.074 (-0.245 to 0.097) |
| 311, 2023 | 118 | 58 | 0.145 | 0.343 | -0.198 (-0.357 to -0.044) |
| 311, both | 194 | 82 | 0.197 | 0.321 | -0.124 (-0.286 to 0.037) |

- **No clear referee from claims.**
  - Only 97 claims in 29 block groups.
  - The detailed tier ranks them a little better, and the screening tier ranks the paid amounts a
    little better.
  - Neither difference is distinguishable from zero.
- **Against 311 the screening tier agrees better.** The difference is clear only for 29-30 Sep 2023,
  where the bounds exclude zero.
- **Possible causes (not verified):**
  - The detailed tier is a 2D model of 150 catalogue storms. The storms of 2021 and 2023 are not in its
    catalogue as such.
  - Both observations are dominated by sewer backup, which neither tier models.
  - The screening tier reads the City's maps, whose drainage assumptions may track where 311 calls come
    from.
- **Limits.** Few block groups, so the bounds are wide. A block group's observations include all its
  buildings. 311 reflects who calls.

## 6. Storm tide against Sandy (comparison 5)

The City's Sandy Inundation Zone covers 121.8 km² (union, EPSG:32618). Every row is "Final
Field-Verified High Resolution": FEMA MOTF extent from USGS marks and sensors to 14 Feb 2013 on OEM's
1 m DEM. Every row is also "clipped to 1000ft HSIP buffer", which the publisher does not explain further
(facts). A building is inside when its point is.

**Buildings with a storm-tide figure** (`coast_eal_usd > 0`), and how many lie inside the zone:

| Borough | with a figure | inside the zone | share |
| --- | ---: | ---: | ---: |
| Bronx | 2,854 | 907 | 31.8% |
| Brooklyn | 36,921 | 24,014 | 65.0% |
| Manhattan | 2,891 | 1,338 | 46.3% |
| Queens | 19,844 | 14,897 | 75.1% |
| Staten Island | 11,851 | 8,506 | 71.8% |
| City | 74,361 | 49,662 | 66.8% |

- Measured in dollars, 90.2% of the city's storm-tide loss per year lies inside the zone.
- A third of the buildings with a figure lie outside the zone. This is expected in part: the figure is
  a loss per year over all storms up to the 1,000-year level (a bathtub upper bound), and Sandy was one
  storm.

**Buildings in the zone without a figure:** 9,877 of the 59,539 inside the zone (16.6%). By borough:

- Bronx: 478 of 1,385.
- Brooklyn: 4,100 of 28,114.
- Manhattan: 625 of 1,963.
- Queens: 2,936 of 17,833.
- Staten Island: 1,738 of 10,244.

Where those 9,877 buildings stand in the release:

- 9,226 are in FEMA's coastal area (rule MC-1):
  - 7,659 carry no figure. Their reasons: "ground elevation not measured" 2,352, "number of floors not
    known" 436, "occupancy not known" 450, and no reason given for 5,988.
  - 1,567 carry a figure of 0.
- 525 are in the release but outside the coastal area: Sandy wetted them, and FEMA's preliminary 1% and
  0.2% areas do not reach them.
- 126 are not in the release at all.

So most zone buildings without a figure fall within the model's reach but lack inputs. Few are out of
its reach.

**NFIP claims in the Sandy window** (15,894 placed) against storm-tide loss per block group:

- rho 0.620.
- Only 917 block groups carry any storm-tide loss, fewer than a fifth, so all of them form the "top".
  They hold 496 hits and 421 false alarms; there are 171 misses.
- Lift 17.9. These 917 block groups hold 89.6% of Sandy's claims.

**Limits.** Sandy is one storm, not a frequency. The zone is what one storm wetted, and the figure is a
loss per year over all storms. Claims count insured buildings only. "HSIP buffer" clipping may leave
wetted land out of the zone.

## 7. What could not be done, and why

- **Radii of 15 and 20 m:** no page records beyond 10 m (§4).
- **FloodNet events** (plan §5.6) were not compared. The sensors cover a few dozen places, too few for
  a block-group ranking. F5 already compares them in Brooklyn.
- **Maps of hits and misses:** written as data only. `data/cache/flood/validation/b4/block_groups.geojson`
  carries a category per block group for rain high against claims and against 311, and for storm tide
  against Sandy's claims. No figure was drawn.
- **A test of the loss level** (dollars against dollars) was not attempted. Claims' take-up is unknown
  per block group.
- **Two placement questions stay open:**
  - Whether every claim of a city building carries a city county code.
  - Which vintage the 18,011 geoids in both vintages were coded in.

## 8. For Yuri

- **Judgement per output:**
  - Rain (screening): its rank agreement with claims and 311 is positive but below that of a plain
    building count.
  - Storm tide against Sandy: it agrees much more strongly.
- **Radius:** keep 10 m as the stated placeholder, or note that 5 m ranks the same and carries a
  2.7 times smaller total?
- **Tiers:** the observations do not referee them on claims. On 311 they favour the screening tier,
  clearly only for 2023.
- **Next check:** whether to add the level test of §7 for a few places with known take-up.
