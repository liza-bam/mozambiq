# Report 11: a solar plant as components (Stage CA)

Branch `hail/next` · **draft for review**, 2026-12-16 · **regional screening**. Every number is read from `docs/reports/11-components.data.json`, written by `python -m crc_lab.impacts.composite` from the Stage R band event sets (hail, v1 main case), the gust regions of Stage W and the tornado crossing rates of Stage T. Plan: `docs/plan-components-measures.md` (CA, decisions CA-a to CA-f agreed by Yuri on 2026-12-16). Tags: [S] sourced, [L] literature lead, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision. Every wind and tornado number here rests on placeholder curves [P] and is a placeholder result.

## In short

- **Expected annual loss** of the 146 plants ($30,257.8 M): $1,279.5 M a year (4.23% of value): hail $1,154.6 M, thunderstorm wind $108.9 M [P], tornado $16.0 M [P].
- **By component**: modules $1,242.5 M, racking $33.0 M, inverters, electrical BOS and substation $1.3 M each (tornado only); tie line and remainder carry none.
- **Hail-only check**: with Stage R's cap (the plant's value) the composite gives back report 10 exactly: v1 $1,165.2 M (`v1_loss.json` $1,165.2 M), v0 $621.9 M ($621.9 M). With the plan's cap at the modules' value it gives $1,155.0 M: $10.2 M lower, the hail loss above the modules' value in the 7,152 plant-years (of 1,460,000) with several hail events (§5).
- **Lost revenue** (a separate line, never added to the loss): $18.4 M a year at $23/MWh, $9.2 M to $27.6 M with days out ×0.5 and ×1.5 [P]; 800,941 MWh a year.
- **Sum of the plants' 1-in-100-year losses**: $9,721.5 M.

## 1. What CA is

Each plant is split into components with shares of its value (CA.1, from the Sargent & Lundy Case 16 cost structure, run 4 §4a). Each component carries only the hazards that reach it. In every simulated year, each hazard gives each exposed component a damage ratio of that component's value; the ratios of one component are added and capped at 1; the component's loss is ratio × share × plant value, and the plant's loss is the sum over its components. The years are the 10,000 simulated years of the Stage R band event sets (northern Texas study area 31-36.5 N 93.5-103.1 W), the same years for every plant.

## 2. Components and shares (CA.1)

| Component | Share | Range | Hazards | Tag | Evidence |
| --- | ---: | --- | --- | --- | --- |
| Modules, with installation | 0.40 | 0.36-0.44 | hail, wind, tornado | [I] | S&L supply 32.0% [S] + installation [I]; today's value (the module share of hail v0 and v1) |
| Tracker or fixed racking (structure, piers, drives) | 0.15 | 0.12-0.20 | wind, tornado | [I] | S&L bucket 19.9% [S], split [I] |
| Inverters | 0.06 | 0.05-0.07 | tornado | [I] | S&L supply 4.6% [S] + installation [I] |
| Electrical BOS (collection, combiners, SCADA) | 0.06 | 0.04-0.08 | tornado | [I] | remainder of the BOP bucket [I] |
| Substation and main transformer | 0.06 | 0.05-0.07 | tornado | [I] | S&L 4.7% [S] + installation [I] |
| Tie line | 0.01 | 0.01-0.05 | none | [S] | S&L 1.1% [S]; none in storm loss |
| Remainder (civil, indirects, fee, contingency, owner's) | 0.26 | - | none | [S] | S&L 26.7% [S]; folds in the O&M building (no source) |
| **Sum** | **1.00** | | | | |

Shares from `src/crc_lab/assets/components.json` (decision CA-a [D]). Batteries co-located (EIA-860) are not modelled (CA-d [D]); the insurance layer is not in CA (CA-e [D]).

## 3. Hazards on components (CA.2)

| Hazard | Input per simulated year | Curve | Components | Tag |
| --- | --- | --- | --- | --- |
| Hail | the year's v1 plant loss (Stage R, main case, capped at plant value) | v1 plant ratio ÷ 0.4 (the module share v1 already carries) | modules | [D] V-a; no new physics |
| Thunderstorm wind | annual-maximum 3-s gust drawn from the plant's gust region (GEV, index flood; Gumbel as the sensitivity) | v0 tracker or fixed c F(v), c = 0.55, split modules : racking = 0.4 : 0.15, so each carries F(v) | modules, racking | [P] curves, split [P]; CA-b [D] |
| Tornado | highest EF crossing the footprint (Poisson per EF class from the Stage T rates) | r(EF) = EF0 0.02, EF1 0.15, EF2 0.4, EF3 0.8, EF4 1 (EF4 or more), share 1 of the footprint | modules, racking, inverters, electrical BOS, substation (0.73 of value) | [P] (run 5 §4a) |

Wind and tornado are drawn independently of hail and of each other [P], with a fixed seed (20261216); a component's capped year is shared among hazards pro rata to their ratios [P]. A tracker plant uses v0's 1P tracker curve (stow chance 0.8 [P]); a plant with no mounting reported is a tracker, as in Stage R.

## 4. Expected annual loss by component and hazard

All 146 plants, $30,257.8 M of value:

| Component | Hail | Thunderstorm wind | Tornado | All | % of component value |
| --- | ---: | ---: | ---: | ---: | ---: |
| Modules, with installation | $1,154.6 M | $79.2 M | $8.7 M | $1,242.5 M | 10.27% |
| Tracker or fixed racking (structure, piers, drives) | - | $29.7 M | $3.3 M | $33.0 M | 0.73% |
| Inverters | - | - | $1.3 M | $1.3 M | 0.07% |
| Electrical BOS (collection, combiners, SCADA) | - | - | $1.3 M | $1.3 M | 0.07% |
| Substation and main transformer | - | - | $1.3 M | $1.3 M | 0.07% |
| Tie line | - | - | - | $0.0 M | 0.00% |
| Remainder (civil, indirects, fee, contingency, owner's) | - | - | - | $0.0 M | 0.00% |
| **Plant** | **$1,154.6 M** | **$108.9 M** | **$16.0 M** | **$1,279.5 M** | 4.23% |

By band of longitude (the Stage R bands) and by mounting:

| Group | Plants | Value | Hail | Thunderstorm wind | Tornado | All | % of value | Lost revenue |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Band B1 | 59 | $15,106.0 M | $595.4 M | $78.7 M | $4.4 M | $678.5 M | 4.49% | $9.8 M |
| Band B2 | 66 | $9,671.4 M | $416.3 M | $24.7 M | $5.5 M | $446.5 M | 4.62% | $6.6 M |
| Band B3 | 21 | $5,480.4 M | $142.9 M | $5.5 M | $6.1 M | $154.6 M | 2.82% | $2.1 M |
| Fixed | 20 | $911.2 M | $28.9 M | $0.0 M | $0.8 M | $29.8 M | 3.27% | $0.5 M |
| Tracker | 126 | $29,346.6 M | $1,125.7 M | $108.9 M | $15.2 M | $1,249.8 M | 4.26% | $18.0 M |

## 5. Hail-only check

With the hail curve on modules only (no wind, no tornado):

| | Composite | Stage R (`v1_loss.json`) |
| --- | ---: | ---: |
| v1, plant capped at its value (Stage R's rule) | $1,165.2 M | $1,165.2 M |
| v0, plant capped at its value | $621.9 M | $621.9 M |
| v1, modules capped at their value (CA.2, the main rule here) | $1,155.0 M | |

The first two agree to 1e-9 in every plant-year (the build stops otherwise); components sum to the plant to 4e-16 (relative). The third is lower by $10.2 M (0.9%): in 7,152 of 1,460,000 plant-years (140 plants) several hail events in one year add up to more than 0.4 of plant value. Stage R adds the events of a year and caps the sum at the plant's value, so its year loss can exceed the modules' value (modules replaced after one storm and broken again by the next); the plan's cap at each component's value removes that part. The build checks that the gap is exactly this excess. The component cap is the decided rule (CA-g [D], Yuri, 2026-12-16) and Stage R's plant cap is the check (§9). In the full composite hail is $1,154.6 M after sharing capped years with wind and tornado.

## 6. Wind and tornado against the expectation (crc_lab.wind.indicative)

- **Thunderstorm wind.** Expected plant loss from each plant's gust-region curve, E[c F(V)] × value by the formula of `crc_lab.wind.indicative` (`gust_expectation`): $107.6 M; mean of the draws: $109.0 M (1.013×); in the composite after the caps: $108.9 M. Gumbel instead of GEV: expected $149.4 M, composite $152.6 M. The region curve rebuilt as one distribution gives its 50-year gust to 2e-16.

| Gust region | Plants | Trackers | E[ratio], tracker | E[ratio], fixed |
| --- | ---: | ---: | ---: | ---: |
| R1 TX-03 North Central | 71 | 54 | 0.261% | 0.0021% |
| R12 TX-02 Low Rolling Plains | 15 | 15 | 0.691% | - |
| R13 TX-06 Edwards Plateau | 12 | 11 | 0.298% | 0.0011% |
| R7 TX-04 East Texas | 18 | 16 | 0.038% | 0.0001% |
| R8 TX-05 Trans Pecos + NM-07 Southeastern Plains | 18 | 18 | 0.278% | - |
| R9 TX-01 High Plains | 12 | 12 | 0.744% | - |

`crc_lab.wind.indicative` itself uses the statewide pooled curve: E[ratio] 0.324% (1P tracker) and 0.0054% (fixed) with GEV; the plants here take their gust region's curve (decision of 2026-12-13, report 7w §13), so the regional figures above differ from it by design.

- **Tornado.** Expected plant ratio by indicative's formula (Σ P(highest EF = k) r(k), share 1) agrees with `indicative_loss.json` per plant to 2e-16; median 0.035%, largest 0.253% a year. On the exposed components (0.73 of value) that is $17.1 M expected against $16.1 M drawn (0.937×; 5,170 plant-years with a crossing against 5,307 expected): sampling error, tornado crossings being rare. Indicative's plant ratio applied to the whole value would give $23.5 M; the composite applies r(EF) to the exposed components only, as CA.2 states.

## 7. Share ranges (sensitivity)

One component at a time at the ends of its range, the remainder taking up the difference; the component ratios stay as they are (so hail, a ratio of the modules' value, moves with the module share).

| Share | Hail | Thunderstorm wind | Tornado | All | ÷ main |
| --- | ---: | ---: | ---: | ---: | ---: |
| modules 0.36 | $1,039.1 M | $101.0 M | $15.1 M | $1,155.3 M | 0.903 |
| modules 0.44 | $1,270.0 M | $116.9 M | $16.9 M | $1,403.8 M | 1.097 |
| racking 0.12 | $1,154.6 M | $103.0 M | $15.3 M | $1,272.9 M | 0.995 |
| racking 0.2 | $1,154.6 M | $118.9 M | $17.1 M | $1,290.5 M | 1.009 |
| inverters 0.05 | $1,154.6 M | $108.9 M | $15.8 M | $1,279.3 M | 1.000 |
| inverters 0.07 | $1,154.6 M | $108.9 M | $16.2 M | $1,279.7 M | 1.000 |
| electrical_bos 0.04 | $1,154.6 M | $108.9 M | $15.5 M | $1,279.1 M | 1.000 |
| electrical_bos 0.08 | $1,154.6 M | $108.9 M | $16.4 M | $1,279.9 M | 1.000 |
| substation 0.05 | $1,154.6 M | $108.9 M | $15.8 M | $1,279.3 M | 1.000 |
| substation 0.07 | $1,154.6 M | $108.9 M | $16.2 M | $1,279.7 M | 1.000 |
| tie_line 0.01 | $1,154.6 M | $108.9 M | $16.0 M | $1,279.5 M | 1.000 |
| tie_line 0.05 | $1,154.6 M | $108.9 M | $16.0 M | $1,279.5 M | 1.000 |

## 8. Downtime and lost revenue (CA.3)

Days out by the year's plant damage ratio (all hazards, after the caps; one outage a year [P]):

| Damage ratio | Days out | Tag | Source | Plant-years |
| --- | ---: | --- | --- | ---: |
| 0 to 0.005 | 0 | [S] | cell cracks: Kiwa, no module over 3% power loss (run 4 claim 67) | 795,854 (54.5%) |
| 0.005 to 0.05 | 30 | [P] | no source | 361,305 (24.7%) |
| 0.05 to 0.15 | 90 | [L] | about 90 days for partial damage (Fighting Jays; run 4 claims 62, 64) | 163,208 (11.2%) |
| 0.15 to 0.3 | 200 | [S] | S in part: about 200 days for near-total module loss (Scottsbluff; run 4 claim 60) | 114,193 (7.8%) |
| 0.3 or more | 240 | [S] | 240 days mean of nat-cat solar claims, ground-up (AXIS; run 4 claim 57) | 25,440 (1.7%) |

Output lost at the start: min(1, damage ratio / 0.55) [P]; linear recovery over the days out [P], so lost MWh = AC MW × 0.25 × 24 × days × L0 ÷ 2 (capacity factor [S], run 4 claim 40 (new plants); EIA-923 generation per plant not built); price $23/MWh [S] (ERCOT standalone solar value $23/MWh (2025), run 4 claim 40; no hub average until sourced (CA-c [D])).

| | Lost revenue a year |
| --- | ---: |
| Main (23,265 MW AC, 800,941 MWh a year, mean 37.3 days out a year) | $18.4 M |
| Days out ×0.5 | $9.2 M |
| Days out ×1.5 | $27.6 M |
| Hail only (module cap) | $17.1 M |

Lost revenue is 1.4% of the expected annual loss: at $23/MWh a plant earns about $50k per MW AC a year, small beside the repair cost. It is a separate line, never added to the loss.

## 9. Limits and open questions

- **Wind and tornado curves are placeholders [P]** (`wind_v0.json`, `requirements-wind-impact-v0.md`): every critical wind speed, beta, stow chance and r(EF). So is the split of the wind curve over modules and racking (0.40 : 0.15) and the tracker type (1P for every tracker plant).
- **Independence [P]**: wind and tornado are drawn independently of hail. Hail and gust come from the same storms (report 9); a joint draw would change how often they fall in the same year, and so the caps' effect.
- **One thunderstorm gust a year** (the annual maximum, CA-b [D]): smaller gusts in the same year are ignored; a wind event set is a later stage.
- **Tornado on the whole footprint (share 1) [P]**: an upper bound for large plants; the crossing model's own placeholders apply (report 7w).
- **Downtime tiers [P]** anchored on few claims (run 4 §4b); one outage a year; linear recovery; no component-specific repair times (none found).
- **Cap rule** (decided, CA-g [D], Yuri, 2026-12-16): each component is capped at its value a year (CA.2), the main rule, since a component cannot lose more than its value without a second replacement, which the model does not track; Stage R's plant cap is kept as the check. The two differ by the hail loss above the modules' value in years of several events (§5).
- **Shares** from one cost study (S&L Case 16) [I]; the component ratios do not depend on the shares, so hail moves with the module share (§7).
- Regional screening: the event sets and gust regions are regional; plant values are not engineering assessments.

## 10. Rebuild

1. `CRC_RADAR_AREA=north uv run python -m crc_lab.radar.stage_r` (about 30 min with the sensitivities; writes `data/assets/radar_r_north/plant_year_loss.parquet` and `v1_loss.json`; needs `just joint` first).
2. `uv run python -m crc_lab.tornado.build --extent texas --centred` (cached SPC file) and `uv run python -m crc_lab.wind.indicative`.
3. `just components` (= `uv run python -m crc_lab.impacts.composite`; seconds): writes `data/assets/composite/`, the data card, this report and its data file.
