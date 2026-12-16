# Report 10: hail damage v1 for the solar plants (Stage V)

Branch `hail/next` · draft for review, 2026-12-15. Every number is read from `docs/reports/10-hail-damage-v1.data.json`, written by `python -m crc_lab.impacts.report10` from the Stage R band event sets of the study area (northern Texas study area 31-36.5 N 93.5-103.1 W; `CRC_RADAR_AREA=north python -m crc_lab.radar.stage_r`, which computes v0 and every v1 case on the same events) and the curve's parameter file `src/crc_lab/impacts/pv_hail_v1.json`, where each value carries its tag and source. Tags: [S] sourced, [L] literature review, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision.

## In short

- **Loss.** For the 146 plants ($30,257.8 M), the expected annual loss on the radar event set (bands of longitude, as report 8) is $1,165.2 M with v1 against $621.9 M with v0 (1.87×).
- **Wind first** (the tracker leaves hail stow at a 37.3 mph gust): $1,546.4 M (1.33× v1, hail first).
- **Stow chance** (V4, NWS warnings as the trigger [P]): 0.931 (alert) × 0.844 (lead time covers 10 min) × 0.98 (actuation) = 0.770; v0 used 0.8 [P].
- **Range over the v1 cases**: $528.3 M to $1,647.4 M (§5). The radar-to-size conversion (report 8 §8: ×0.3 to ×3.9) stays the larger uncertainty.
- **Stow direction** matters most among the cases: with every stow face turned away from the wind (VDE's advice) the loss is $528.3 M (0.85× v0); it is also the only case that matches the undamaged stowed arrays at Fort Bend (§6).
- What drives the change: wind drift raises the impact on faces turned toward the wind and lowers it on the others; the inelastic correction raises angled impacts; the stow chance moves with the alert trigger. Details §1-§5; checks §6.

## 1. What v1 changes

| Part | v0 | v1 | Tag |
| --- | --- | --- | --- |
| Glass classes | 2.0/2.0 glass-glass, 3.2 mm glass-backsheet (Kiwa PVEL) | + 3.2/2.0 glass-glass (1.7× the energy of 3.2 backsheet), 4.0 mm (3× [P]) | [S], [S] prelim., [P] |
| Impact | elastic, normal energy ∝ cos² of the stow tilt | normal speed with wind drift: v_n = v_t cos θ + u sin θ cos φ; energy (v_n/v_t)²; momentum as a sensitivity | [I] |
| Inelastic correction | none | × (1 + 0.69 s(ψ)), s = 1 at 75° | [S] at 75°, shape [P] |
| Wind | none | gust given hail from report 9 (MRMS era), direction to the stow face uniform | [D] J-b, [P] |
| Stow chance | 0.8 [P] | POD × P(lead ≥ time needed) × actuation = 0.770 | [S] vendor, [P] |
| Stow rule | hail first implied | hail first (main) and wind first as cases | [D] J-c |

Gust given hail (MRMS era, 3,801 joint events): 34.8% below the 25-kt floor (taken as uniform from 0 to 13.2 m/s [P]); peaks q10 14.4, q25 15.95, q50 18.55, q75 22.64, q90 26.38, q95 28.81, q99 33.86 m/s.

## 2. The curve

Damage ratio of plant value for a tracker (module share 0.4 [P]), by observed hail size:

**2.0/2.0 glass-glass**

| Case | 30 mm | 40 mm | 45 mm | 50 mm | 60 mm | 75 mm | 90 mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v0 | 0.007 | 0.051 | 0.079 | 0.121 | 0.243 | 0.366 | 0.400 |
| v1 | 0.025 | 0.112 | 0.161 | 0.211 | 0.269 | 0.315 | 0.337 |
| v1 wind first | 0.034 | 0.155 | 0.221 | 0.278 | 0.332 | 0.367 | 0.382 |
| v1 elastic | 0.017 | 0.090 | 0.124 | 0.176 | 0.237 | 0.291 | 0.322 |
| v1 calm | 0.008 | 0.077 | 0.108 | 0.200 | 0.294 | 0.391 | 0.400 |

**3.2 mm glass-backsheet**

| Case | 30 mm | 40 mm | 45 mm | 50 mm | 60 mm | 75 mm | 90 mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v0 | 0.000 | 0.000 | 0.003 | 0.030 | 0.058 | 0.203 | 0.313 |
| v1 | 0.000 | 0.006 | 0.035 | 0.081 | 0.163 | 0.253 | 0.300 |
| v1 wind first | 0.000 | 0.004 | 0.057 | 0.123 | 0.229 | 0.320 | 0.356 |
| v1 elastic | 0.000 | 0.002 | 0.013 | 0.059 | 0.126 | 0.214 | 0.270 |
| v1 calm | 0.000 | 0.000 | 0.003 | 0.035 | 0.093 | 0.280 | 0.370 |

Breakage at normal incidence by glass class (the lab base of each class):

| Glass | 30 mm | 40 mm | 45 mm | 50 mm | 60 mm | 75 mm | 90 mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.0/2.0 glass-glass | 9% | 50% | 61% | 89% | 100% | 100% | 100% |
| 3.2 mm glass-backsheet | 0% | 0% | 4% | 38% | 71% | 96% | 100% |
| 3.2/2.0 glass-glass | 0% | 0% | 0% | 2% | 43% | 85% | 98% |
| 4.0 mm glass | 0% | 0% | 0% | 0% | 3% | 54% | 88% |

## 3. Stow chance by trigger

| Trigger | Alert (POD) | Lead ≥ time needed | Actuation | p_stow |
| --- | ---: | ---: | ---: | ---: |
| nws warning | 0.931 | 0.844 | 0.98 | 0.770 |
| mrms mesh 1in | 0.833 | 0.815 | 0.98 | 0.665 |
| vendor alert | 0.992 | 0.973 | 0.98 | 0.946 |

POD and lead-time shares: Xweather's validation table of 9 Nov 2026 (3,659 SPC severe-hail reports, Jan-Jun 2026, 30-mile buffer) [S] vendor; time needed and actuation [P] (pv_hail_v1.json).

## 4. Loss: v0 and v1 on the same events

| | v0 | v1 | v1 ÷ v0 |
| --- | ---: | ---: | ---: |
| All 146 plants, expected annual loss | $621.9 M | $1,165.2 M | 1.87 |
| Sum of plants' 1-in-100-year loss | $6,989.6 M | $9,479.7 M | 1.36 |
| Band B1 | $323.3 M | $602.1 M | 1.86 |
| Band B2 | $226.6 M | $419.8 M | 1.85 |
| Band B3 | $72.1 M | $143.4 M | 1.99 |
| 3.2 mm glass-backsheet (45 plants) | $25.6 M | $70.8 M | 2.76 |
| 2.0/2.0 glass-glass (101 plants) | $596.3 M | $1,094.5 M | 1.84 |
| fixed (20 plants) | $18.3 M | $29.9 M | 1.63 |
| tracker (126 plants) | $603.6 M | $1,135.3 M | 1.88 |

## 5. v1 cases

| Case | Expected annual loss | ÷ v1 | ÷ v0 |
| --- | ---: | ---: | ---: |
| v1 | $1,165.2 M | 1.00 | 1.87 |
| v1, wind first (trigger 37.3 mph) | $1,546.4 M | 1.33 | 2.49 |
| v1, elastic (no inelastic correction) | $915.1 M | 0.79 | 1.47 |
| v1, inelastic read as x3.2 at 75° | $1,647.4 M | 1.41 | 2.65 |
| v1, calm (no wind) | $892.8 M | 0.77 | 1.44 |
| v1, stow faces away from the wind | $528.3 M | 0.45 | 0.85 |
| v1, stones drift at half the gust | $971.3 M | 0.83 | 1.56 |
| v1, momentum instead of energy | $1,074.9 M | 0.92 | 1.73 |
| v1, vendor alert (Xweather) | $966.9 M | 0.83 | 1.55 |
| v1, MRMS MESH alert | $1,283.9 M | 1.10 | 2.06 |
| v1, 18 min needed to stow | $1,306.4 M | 1.12 | 2.10 |
| v1, gusts of all eras | $1,146.2 M | 0.98 | 1.84 |
| v1, v0's stow chance 0.8 | $1,131.4 M | 0.97 | 1.82 |

## 6. Cross-checks (V6), not fits

- **Fort Bend** (2.0/2.0 glass-glass stowed at 52°, hail 75-100 mm (VDE), storm gusts to 51 mph [S]; field: undamaged where stowed): v1 breakage of 2.0/2.0 at 52°, no wind (inelastic correction on): 75 mm 100%, 100 mm 100%; with 51 mph, direction uniform: 70% and 81%; facing away from the wind: 0% and 0%. The field saw no breakage where stowed. v1 matches that only with the face turned away from the wind, as VDE recommends [S]; with no wind or an unknown direction it expects heavy breakage, so either the arrays faced away from the wind, or the reported sizes overstate what fell on them, or the lab tables are pessimistic for stowed glass [I]. The stow direction at Fort Bend is not known [S].
- **North Carolina 2019** (30.4% broken glass at a mean back-calculated 44 mm, stow and glass unknown [S]): v1 flat breakage at 44 mm: 2.0/2.0 glass-glass 59%, 3.2 mm glass-backsheet 3%, 3.2/2.0 glass-glass 0%, 4.0 mm glass 0%. The field value lies inside the classes' range [I].
- **AXIS claims** (AXIS gross claims, successful stow $150k/MW against $380k/MW with major tracker failure: 0.39 [S]; gross of PD, BI and DSU, an outcome check): v1 breakage stowed at 60° over flat, 2.0/2.0, no wind (inelastic correction on): 50 mm 0.43, 60 mm 0.655, 75 mm 0.97, against 0.395 in claims (gross, with BI and DSU; not like for like) [I].
- **Perry et al. 2025** (hail of 60 mm or more gives consistent damage to modern modules (Perry et al. 2025) [L]): v1 flat breakage at 60 mm: 2.0/2.0 glass-glass 100%, 3.2 mm glass-backsheet 71%, 3.2/2.0 glass-glass 43%, 4.0 mm glass 3%.

## 7. R6 (MYRORSS MESH and Witt)

Tested on 145 days of 2010-2011 held by MYRORSS and GridRad-Severe (145,718 cells): the exponent of MYRORSS MESH on GridRad's SHI lies between 0.376 (OLS, lower bound) and 0.819 (reverse regression, upper bound); Witt's formula gives 0.5, MESH75 0.206. The report proposes to keep the era map and record R6 as tested (`docs/reports/8r6-myrorss-witt.md`, `python -m crc_lab.radar.r6_witt`; drafted by a subagent; its cache check reproduces GridRad's own MESH75 coefficients, 15.096 SHI^0.206).

## 8. Limits

- Lab tables (Kiwa PVEL) stay the base; no field-over-lab factor exists for the same glass and size [S], so v1 is not scaled to the field.
- The inelastic correction comes from a lab sensor at 75°, read as ×1.69; its shape at other angles is [P]. The other reading is a case (§5).
- The gust is the station's (3-s, 10 m), taken as the stones' drift; the drift factor and the uniform direction are [P].
- The curve is an expectation over gust, direction and stow outcome at each size: the event set's year-to-year spread does not include the spread of these draws [P].
- Stow chance: vendor validation figures, the lead-time shares read as shares of detected reports [I], time needed and actuation [P].
- Regional screening: the event set is regional; plant values are not engineering assessments.

## 9. Decisions (Yuri, 2026-12-15)

- V-a, agreed: v1 (hail first, NWS trigger) is the main hail curve for the study area; v0 stays as the comparison.
- V-b, agreed: the 4.0 mm energy factor (3, range 2-5) stays a placeholder until a ratio is published; no plant is assigned 4.0 mm by the vintage rule.
- V-c, agreed: the direction stays uniform in the main case; "stow faces away from the wind" is a case here (§5) and becomes a measure in M (a control rule, no hardware cost).
- R6, agreed: the era map stays as it is; R6 is recorded as tested (§7).

## 10. Rebuild

`just joint` (gust given hail), then `CRC_RADAR_AREA=north python -m crc_lab.radar.stage_r` (writes `v1_loss.json`), then `python -m crc_lab.impacts.report10`.
