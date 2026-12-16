# Plan for review: CA (plant as components) and M (resilience measures)

Date: 2026-12-16. Branch `hail/next` (worktree `wt-texas`). Status: decisions CA-a to CA-f and M-a to M-f agreed by Yuri
on 2026-12-16 as proposed; CA started the same day.

Builds on: report 10 (`pv_plant_hail_v1` is the main hail curve, V-a; "stow faces away from the wind" becomes a measure,
V-c), `docs/plan-wind-radar-components.md` §C and §M, the checked research of run 4
(`docs/research/tx-costs-insurance-run4-checked.md` §4) and run 5 (`docs/research/tx-tornado-fieldhail-run5-checked.md` §4).
Scope: the 146 plants of the northern Texas study area ($30,257.8 M), the Stage R band event set, as in report 10.
Tags as elsewhere: [S] sourced, [L] literature lead, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision.

## In short

- **CA** splits each plant into components with value shares from the S&L Case 16 cost structure (run 4 §4a) and gives each
  component the hazards that reach it. With the hail curve on modules only, the composite must reproduce report 10's
  $1,165.2 M to rounding; that is the first test. Downtime (days out by damage level) and lost revenue are a separate line,
  never mixed into the value-based loss.
- **M** values each measure as avoided expected annual loss against v1 (hail first, NWS trigger) and its break-even cost at
  7% over 15, 20 and 30 years (the flood lab's `benefit_cost.py`). Costs are shown beside the break-even only where run 4
  found a source (steeper stow, thicker glass); otherwise break-even only.
- Two things to know before building. (1) Under v1 physics, a steeper stow does not have to help: the inelastic
  correction grows with the angle of incidence and the wind drives stones into a face turned toward it (report 10 §1-§2).
  SRA 2025 itself says the cos² model overstates stow benefit by 48 points for about 3 in hail. M will report what v1
  gives, including a negative avoided loss, instead of forcing it to be non-negative (decision M-c). (2) Wind and tornado
  curves are all [P] (`requirements-wind-impact-v0.md`), so every wind-side number in CA and M is a placeholder result
  and is labelled so.

## CA · Plant as components

### CA.1 Components and shares (run 4 §4a)

| Component | Share | Range | Hazards | Evidence |
| --- | ---: | --- | --- | --- |
| Modules, with installation | 0.40 | 0.36-0.44 | hail, wind, tornado | S&L supply 32.0% [S] + installation [I]; today's value |
| Tracker or fixed racking (structure, piers, drives) | 0.15 | 0.12-0.20 | wind, tornado | S&L bucket 19.9% [S], split [I] |
| Inverters | 0.06 | 0.05-0.07 | tornado | S&L supply 4.6% [S] + installation [I] |
| Electrical BOS (collection, combiners, SCADA) | 0.06 | 0.04-0.08 | tornado | remainder of the BOP bucket [I] |
| Substation and main transformer | 0.06 | 0.05-0.07 | tornado | S&L 4.7% [S] + installation [I] |
| Tie line | 0.01 | 0.01-0.05 | none in storm loss | S&L 1.1% [S] |
| Remainder (civil, indirects, fee, contingency, owner's) | 0.26 | - | none | S&L 26.7% [S]; folds in the O&M building (no source) |

Shares sum to 1. Batteries co-located (EIA-860) are recorded on the plant, not modelled.

### CA.2 Curves per component

- **Hail → modules**: the module curve is v1's plant damage ratio ÷ the module share (v1 already carries 0.4). No new physics.
- **Thunderstorm wind → modules and racking**: v0's plant curve `c·F(v)` with c = 0.55 = 0.40 + 0.15, split in the
  same ratio [P]. Only an annual-maximum gust exists per plant today (`crc_lab.wind.indicative`), not a wind event set.
- **Tornado → every storm-exposed component**: `r(EF)` (v0, kept [P] by run 5 §4a) on modules, racking, inverters, BOS,
  substation; per-plant P(highest EF) from Stage T.
- Hail and wind in the same year: added and capped at each component's share (as `annual.py` caps the year).
- Per year: the hail loss of each simulated year comes from the Stage R band event set (v1, main case); the year's
  thunderstorm annual-maximum gust is drawn from the plant's regional fit and the tornado crossing from its Stage T
  rates, independently of hail [P], with a fixed seed. The expected values must match `crc_lab.wind.indicative`.

### CA.3 Downtime and lost revenue (run 4 §4b)

- Days out by the year's plant damage ratio in tiers [P]: below 0.005 none (cell cracks: Kiwa, no module over 3% power
  loss [S]); 0.005-0.05 30 days [P]; 0.05-0.15 90 days [L]; 0.15-0.30 200 days [S in part]; 0.30 or more 240 days [S];
  days ×0.5 and ×1.5 as the sensitivity. Output lost at the start: min(1, damage ratio ÷ 0.55) [P]. Anchored on: 240 days mean of nat-cat solar claims, ground-up
  (AXIS) [S]; about 200 days for near-total module loss (Scottsbluff) [S in part]; about 90 days for partial damage
  (Fighting Jays) [L]. Linear recovery to full output over the days out [P].
- MWh lost = AC capacity × capacity factor × effective days out; capacity factor 25% [S claim 40] unless a plant's EIA-923
  generation is used (not built).
- Price: ERCOT standalone solar value $23/MWh (2025) [S]. A hub average is named in the old plan but no source has been
  read for it.

### CA.4 Tests

- Component losses sum to the plant loss for every event, to 1e-9.
- Modules-only hail: the composite equals report 10's v1 loss per plant (and v0 with v0's curve).
- Shares sum to 1; a component with no hazard carries zero loss.

Code: `src/crc_lab/assets/components.py` (shares, reusing `flood_lab.risk.components` only if `tests/test_projects.py`
allows it; otherwise a copy of the dataclass in `crc_lab`, see CA-f), `src/crc_lab/impacts/composite.py`. Report 11.

## M · Measures

Base: v1, hail first, NWS trigger, direction uniform (report 10 §5 "v1"). Each measure is a change of `pv_hail_v1.Case`
(most already exist as report 10 cases) or of the CA inputs, run on the same events.

| ID | Measure | How it is modelled | Report 10 already has | Cost shown |
| --- | --- | --- | --- | --- |
| M1 | Stow faces away from the wind (control rule) | see M-a: a single-axis tracker can only pick east or west | "away" case $528.3 M (upper bound) | none: a control rule; break-even |
| M2 | Steeper hail stow 60° → 75° (new build) | `stow_tilt_deg` 75 for trackers | no | +1.7 to +2.7 c/W foundations against 60° [S vendor, modelled, basis unstated]; FM forum about 2 c/W [L] |
| M3 | More reliable stow | trigger: vendor alert (0.946); also p_stow 0.95 | vendor alert $966.9 M | none found; break-even |
| M4 | Thicker glass at repowering | 2.0/2.0 plants → 3.2/2.0 glass-glass (energy ×1.7 [S prelim.]); 4.0 mm only as a sensitivity (V-b) | no | +1 to 2 c/W [L] |
| M5 | Hail-first rule kept (against wind first) | value of the rule = wind-first loss − hail-first loss on the hail side | $1,546.4 M vs $1,165.2 M | none: a control rule |
| M6 | Wind dampers | not valued (M-d) | - | dampers about 0.65 c/W new-build [S with arithmetic] shown for reference only |
| M7 | Spare module stock | days out in CA.3 shortened (M-e) | - | none |

Combinations: M1+M2, M1+M3, M2+M4 and all of M1-M4, since effects do not add.

Economics (from `flood_lab/risk/benefit_cost.py`, imported or copied per CA-f): break-even = present value of the avoided
expected annual loss at 7% over 15, 20, 30 years [P lives]; the ratio across synthetic years (FM4). Cost per W in the sources
is taken as DC: converted to AC with ILR 1.3 to 1.34 [S, run 4 §3a] and shown as a range.

Outputs: per-plant table, study-area and band summary, "what moves the answer most" (the size conversion ×0.3 to ×3.9 of
report 8 §8 next to each measure's effect), plant panel fields for the Risk tab only after review.

Checks: a measure that changes nothing gives exactly zero; combinations are computed, never summed; the break-even falls
linearly with the avoided loss.

## Decisions (agreed by Yuri, 2026-12-16, as proposed)

| ID | Question | Proposed |
| --- | --- | --- |
| CA-a | Component list and shares as CA.1 (run 4 §4a), ranges as the sensitivity | yes |
| CA-b | Thunderstorm wind in CA from the annual-maximum gust (indicative, [P]) rather than building a wind event set now | yes; a wind event set is a later stage |
| CA-c | Lost revenue: separate line, $23/MWh ERCOT solar value, 25% capacity factor, day tiers [P] anchored as CA.3 | yes; no hub average until sourced |
| CA-d | Batteries recorded only | yes |
| CA-e | Insurance layer (deductible, sublimit, run 4 §4d) | not in CA/M; later, as scenarios |
| CA-f | Reuse of flood-lab code: `crc_lab` may not import `flood_lab` today. Copy `Component` and the present-value functions into `crc_lab` (small, with a note), or move them to `lab_common` | copy now; move to `lab_common` when a third user appears |
| CA-g (2026-12-16, after report 11) | Cap a year's damage at each component's value (modules at 0.40 of plant value), not at the plant's value as Stage R does: 0.9% less hail loss | yes (agreed) |
| M-a | M1 for a single-axis tracker: the tracker picks the east or west face, whichever has the wind behind it; "fully away" (report 10's $528.3 M) stays as the upper bound | yes |
| M-b | M2 new build only (no retrofit cost found); M4 at repowering only | yes |
| M-c | Drop the old check "avoided loss is never negative": v1 can make a steeper stow worse into the wind; report it | yes |
| M-d | Wind dampers (M6) not valued: no source gives their effect on a fragility, and the wind curves are [P] | yes, listed as not valued |
| M-e | Spare module stock (M7): days out shortened by a [P] number of days, or left out of the first pass | leave out |
| M-f | Costs: break-even for all; sourced ranges beside it for M2 and M4 only (old plan §M decision 2) | yes |

## Order, models and estimate

1. CA.1-CA.4 (Opus agent, well specified), report 11 part 1; check by the main session.
2. M1-M7 and combinations (Opus agent), report 11 part 2; M-a's two-face rule written by the main session first
   (it is physics in `pv_hail_v1.py`).
3. Stop for review. Risk-tab fields and a map layer only after review.

Estimate 4-6 hours of agent time, as plan v2. Rebuild needs `data/assets/radar_r_north/` and `data/joint/` in this worktree
(present).
