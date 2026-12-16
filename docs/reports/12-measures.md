# Report 12: resilience measures for solar plants (Stage M)

Branch `hail/next` · **draft for review**, 2026-12-16 · **regional screening**. Every number is read from `docs/reports/12-measures.data.json`, written by `python -m crc_lab.impacts.measures` from the Stage R band event sets (each measure a hail case of `pv_hail_v1_loss.CASES`, on the same events) inside the Stage CA composite (report 11), with the same wind and tornado draws as the base. Plan: `docs/plan-components-measures.md` (M; decisions M-a to M-f and CA-g agreed by Yuri on 2026-12-16). Parameters with tags and sources: `src/crc_lab/impacts/measures.json`. Tags: [S] sourced, [L] literature lead, [I] inferred, [P] placeholder or proposal, [D] Yuri's decision. Wind and tornado curves are placeholders [P]; the measures change hail only.

## In short

- **Base**: v1 (hail first, NWS trigger, direction uniform) in the composite of the 146 plants ($30,257.8 M, 23,265 MW AC): expected annual loss $1,279.5 M (hail $1,154.6 M, thunderstorm wind [P] $108.9 M, tornado [P] $16.0 M).
- **M1**, stow with the wind behind it: avoided $534.8 M a year (41.8% of the base); break-even 25.11 c/W AC at 7% (FEMA) over 20 years on the 126 plants it applies to.
- **M2**, steeper hail stow 60° to 75° (new build): avoided $266.8 M a year (20.9% of the base); break-even 12.53 c/W AC at 7% (FEMA) over 20 years on the 126 plants it applies to; sourced cost 2.21-3.62 [S] vendor; 2.60-2.68 [L] c/W AC.
- **M3**, more reliable stow: vendor alert: avoided $192.0 M a year (15.0% of the base); break-even 9.02 c/W AC at 7% (FEMA) over 20 years on the 126 plants it applies to.
- **M4**, thicker glass at repowering: 3.2/2.0 glass-glass: avoided $968.3 M a year (75.7% of the base); break-even 52.86 c/W AC at 7% (FEMA) over 20 years on the 101 plants it applies to; sourced cost 1.30-2.68 [L] c/W AC.
- **M5**, keep the hail-first rule (against wind first): avoided $351.8 M a year (21.6% of the base); break-even 16.52 c/W AC at 7% (FEMA) over 20 years on the 126 plants it applies to.
- **Combinations** (computed, not summed): M1+M2 $658.7 M against $801.6 M for the sum of its parts; M1+M3 $857.1 M against $726.9 M for the sum of its parts; M2+M4 $1,014.7 M against $1,235.0 M for the sum of its parts; M1+M2+M3+M4 $1,129.1 M against $1,961.9 M for the sum of its parts.
- **No negative avoided loss**: no measure and no plant has one on these events (decision M-c: it would be reported, not clipped).
- **What moves the answer most** (§7): the radar-to-size conversion (report 8 §8) moves the hail loss by ×0.29 to ×3.87; the largest single measure avoids $968.3 M a year; report 10's v1 cases move the hail loss by −$637.0 M to $482.2 M.
- Break-even is the largest cost at which the present value of the avoided loss covers the cost; it is shown beside a sourced cost where one exists (M2, M4) and is not a recommendation.

## 1. Measures

| ID | Measure | What changes | Applies to | Tag | Cost found |
| --- | --- | --- | --- | --- | --- |
| M1 | Stow with the wind behind it | control rule: the single-axis tracker stows on the east or west face, whichever has the wind behind it (direction 'sheltered_side'); fixed plants unchanged | trackers (126) | [D] M-a; the direction model [P] | none: break-even only |
| M1 bound | M1 upper bound: every stow face fully away from the wind | report 10's case 'away' (VDE advice): every face, fixed plants included, turned fully away from the wind; not reachable by a single-axis tracker | all plants (146) | [D] M-a (upper bound) | none: break-even only |
| M2 | Steeper hail stow 60° to 75° (new build) | tracker hail-stow tilt 75° instead of 60°; new build only (no retrofit cost found) | trackers (126) | [D] M-b | 1.70-2.70 c/W [S] vendor, modelled, basis unstated; 2.00 c/W [L] |
| M3 | More reliable stow: vendor alert | stow trigger: the vendor's hail alert instead of NWS warnings (report 10 case) | trackers (126) | [S] vendor (Xweather validation, run 3 #92) | none: break-even only |
| M3 p0.95 | More reliable stow: stow chance 0.95 | trackers reach stow with probability 0.95 (backup power, alerts, sensors together) | trackers (126) | [P] plan M | none: break-even only |
| M4 | Thicker glass at repowering: 3.2/2.0 glass-glass | plants with 2.0/2.0 glass-glass modules get 3.2/2.0 glass-glass (energy x1.7 of 3.2 mm backsheet) at repowering; fixed and trackers | 2.0/2.0 glass-glass plants (101) | [S] preliminary (pv_hail_v1.json); [D] M-b, V-b | 1.00-2.00 c/W [L] |
| M4 4.0 | Thicker glass at repowering: 4.0 mm (sensitivity) | as M4 with 4.0 mm glass (energy x3 [P], range 2-5); a sensitivity only (decision V-b) | 2.0/2.0 glass-glass plants (101) | [P]; [D] V-b | none: break-even only |
| M5 | Keep the hail-first rule (against wind first) | value of the rule = loss with wind first (the tracker leaves hail stow at a 37.3 mph gust) minus loss with hail first | trackers (126) | [D] J-c | none: break-even only |
| M1+M2 | M1 + M2 | computed on the same events, not summed | trackers (126) | as the parts | none: break-even only |
| M1+M3 | M1 + M3 (vendor alert) | computed on the same events, not summed | trackers (126) | as the parts | none: break-even only |
| M2+M4 | M2 + M4 | computed on the same events, not summed | trackers or 2.0/2.0 glass-glass plants (132) | as the parts | none: break-even only |
| M1+M2+M3+M4 | M1 + M2 + M3 (vendor alert) + M4 | computed on the same events, not summed | trackers or 2.0/2.0 glass-glass plants (132) | as the parts | none: break-even only |

Base of every measure: v1's main case (stow chance 0.770 with NWS warnings); M5's base is the wind-first case, so its avoided loss is the value of keeping the hail-first rule. M3 with the vendor alert has a stow chance of 0.946 [S] vendor; M3 at 0.95 is the plan's round number [P]. The combinations use M3 with the vendor alert. Fixed-tilt plants: M1, M2, M3 and M5 do not apply; the build checks that their hail years are identical in base and measure, so their avoided loss is exactly 0. M1's upper bound is report 10's case with every face turned fully away from the wind, fixed plants included (decision M-a).

## 2. Study area: avoided loss and break-even cost

Present value of the avoided expected annual loss at 7% (FEMA) over 15, 20, 30 years [P lives]; c/W AC over the AC capacity of the plants the measure applies to. Annuity factors at 7% (FEMA): 15 y 9.108, 20 y 10.594, 30 y 12.409.

| ID | Base EAL | Avoided EAL | % of base | Avoided 1-in-100 (sum of plants) | Avoided lost revenue (separate) | Break-even 15 y / 20 y / 30 y | c/W AC 15 y / 20 y / 30 y | Sourced cost, c/W AC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| M1 | $1,279.5 M | $534.8 M | 41.8% | $3,838.7 M | $11.0 M | $4,871.3 M / $5,666.1 M / $6,636.8 M | 21.59 / 25.11 / 29.41 | none found |
| M1 bound | $1,279.5 M | $627.1 M | 49.0% | $5,056.6 M | $13.0 M | $5,711.7 M / $6,643.7 M / $7,781.9 M | 24.55 / 28.56 / 33.45 | none found |
| M2 | $1,279.5 M | $266.8 M | 20.9% | $2,194.7 M | $5.9 M | $2,429.9 M / $2,826.4 M / $3,310.6 M | 10.77 / 12.53 / 14.67 | 2.21-3.62 [S] vendor; 2.60-2.68 [L] |
| M3 | $1,279.5 M | $192.0 M | 15.0% | $1,305.1 M | $4.1 M | $1,748.9 M / $2,034.2 M / $2,382.7 M | 7.75 / 9.02 / 10.56 | none found |
| M3 p0.95 | $1,279.5 M | $196.9 M | 15.4% | $1,337.2 M | $4.2 M | $1,793.3 M / $2,086.0 M / $2,443.3 M | 7.95 / 9.24 / 10.83 | none found |
| M4 | $1,279.5 M | $968.3 M | 75.7% | $5,693.5 M | $15.9 M | $8,818.8 M / $10,257.8 M / $12,015.2 M | 45.45 / 52.86 / 61.92 | 1.30-2.68 [L] |
| M4 4.0 | $1,279.5 M | $1,055.5 M | 82.5% | $7,024.3 M | $16.7 M | $9,613.3 M / $11,181.9 M / $13,097.6 M | 49.54 / 57.62 / 67.49 | none found |
| M5 | $1,631.3 M | $351.8 M | 21.6% | $1,440.6 M | $8.3 M | $3,204.0 M / $3,726.8 M / $4,365.3 M | 14.20 / 16.52 / 19.35 | none found |
| M1+M2 | $1,279.5 M | $658.7 M | 51.5% | $5,441.3 M | $13.5 M | $5,999.7 M / $6,978.7 M / $8,174.3 M | 26.59 / 30.93 / 36.23 | none found |
| M1+M3 | $1,279.5 M | $857.1 M | 67.0% | $5,775.0 M | $15.2 M | $7,806.5 M / $9,080.3 M / $10,636.0 M | 34.60 / 40.24 / 47.14 | none found |
| M2+M4 | $1,279.5 M | $1,014.7 M | 79.3% | $6,484.7 M | $16.6 M | $9,241.8 M / $10,749.7 M / $12,591.4 M | 39.86 / 46.37 / 54.31 | none found |
| M1+M2+M3+M4 | $1,279.5 M | $1,129.1 M | 88.2% | $8,084.5 M | $17.6 M | $10,283.4 M / $11,961.3 M / $14,010.6 M | 44.36 / 51.59 / 60.43 | none found |

At 3.1% (not a FEMA rate), a sensitivity only:

| ID | Break-even 15 y / 20 y / 30 y | c/W AC 15 y / 20 y / 30 y |
| --- | ---: | ---: |
| M1 | $6,338.9 M / $7,884.0 M / $10,348.9 M | 28.09 / 34.94 / 45.86 |
| M1 bound | $7,432.6 M / $9,244.2 M / $12,134.4 M | 31.95 / 39.73 / 52.16 |
| M2 | $3,162.0 M / $3,932.7 M / $5,162.2 M | 14.01 / 17.43 / 22.88 |
| M3 | $2,275.8 M / $2,830.5 M / $3,715.4 M | 10.09 / 12.54 / 16.47 |
| M3 p0.95 | $2,333.7 M / $2,902.5 M / $3,809.9 M | 10.34 / 12.86 / 16.88 |
| M4 | $11,475.9 M / $14,273.0 M / $18,735.4 M | 59.14 / 73.55 / 96.55 |
| M4 4.0 | $12,509.7 M / $15,558.9 M / $20,423.2 M | 64.47 / 80.18 / 105.25 |
| M5 | $4,169.4 M / $5,185.6 M / $6,806.8 M | 18.48 / 22.98 / 30.17 |
| M1+M2 | $7,807.4 M / $9,710.4 M / $12,746.3 M | 34.60 / 43.03 / 56.49 |
| M1+M3 | $10,158.6 M / $12,634.6 M / $16,584.7 M | 45.02 / 55.99 / 73.50 |
| M2+M4 | $12,026.2 M / $14,957.5 M / $19,633.9 M | 51.87 / 64.52 / 84.69 |
| M1+M2+M3+M4 | $13,381.7 M / $16,643.4 M / $21,846.8 M | 57.72 / 71.79 / 94.23 |

**Costs** (decision M-f [D]: sourced ranges beside the break-even for M2 and M4 only). Each source's c/W is taken as DC [P] and converted to AC with the ILR 1.3 to 1.34 [S] (run 4 §3a: LBNL Utility-Scale Solar 2026, 'ILR ... steady around 1.3' (claim 37); NREL PV benchmark Q1 2025 reference system ILR 1.34 (claim 22)): c/W AC = c/W DC × ILR.

| ID | Source | Tag | c/W as given (DC) | c/W AC | Break-even c/W AC at 7% (FEMA), 15 y / 20 y / 30 y |
| --- | --- | --- | ---: | ---: | ---: |
| M2 | FLEX foundation cost by tracker max tilt: 4.8 c/W at 60°, 6.5-7.5 c/W at 75° (preliminary engineering modelling), so +1.7 to +2.7 c/W against 60° (run 4 claims 71-72, §4c) | [S] vendor, modelled, basis unstated | 1.70-2.70 | 2.21-3.62 | 10.77 / 12.53 / 14.67 |
| M2 | FM forum, about $5M at 250 MW for 75-78° tracker capability, about 2 c/W; 'directional rather than market benchmarks' (run 4 claim 69, §4c) | [L] | 2.00 | 2.60-2.68 | 10.77 / 12.53 / 14.67 |
| M4 | DuraMAT via PV Tech: +$0.01 to 0.02/W, 1-2% of installed cost, for more hail-resistant modules (run 4 claim 70, §4c) | [L] | 1.00-2.00 | 1.30-2.68 | 45.45 / 52.86 / 61.92 |

M2 is new build only (decision M-b): no retrofit cost was found, so no retrofit case. **M4 is valued as if the plants had the glass now** (the same expected loss avoided every year); its benefit starts only at repowering, and its cost is the incremental cost of the thicker glass at that time, not a retrofit. M4 with 4.0 mm glass is a sensitivity (decision V-b): its energy factor is a placeholder [P].

## 3. By band, mounting and glass class

Avoided expected annual loss (and, in brackets, break-even c/W AC at 7% (FEMA) over 20 years on the group's plants the measure applies to):

| ID | Band B1 (59) | Band B2 (66) | Band B3 (21) | Fixed (20) | Tracker (126) | 3.2 mm glass-backsheet (45) | 2.0/2.0 glass-glass (101) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Base EAL | $678.5 M | $446.5 M | $154.6 M | $29.8 M | $1,249.8 M | $93.6 M | $1,185.9 M |
| M1 | $276.5 M (25.46) | $196.3 M (28.27) | $62.0 M (17.75) | $0.0 M | $534.8 M (25.11) | $34.9 M (9.77) | $500.0 M (28.19) |
| M1 bound | $316.8 M (28.89) | $226.6 M (32.29) | $83.7 M (21.05) | $14.1 M (21.33) | $613.0 M (28.78) | $37.0 M (10.16) | $590.1 M (32.22) |
| M2 | $138.2 M (12.72) | $97.8 M (14.09) | $30.8 M (8.80) | $0.0 M | $266.8 M (12.53) | $17.1 M (4.80) | $249.7 M (14.08) |
| M3 | $100.1 M (9.21) | $69.5 M (10.01) | $22.4 M (6.41) | $0.0 M | $192.0 M (9.02) | $15.7 M (4.41) | $176.3 M (9.94) |
| M3 p0.95 | $102.6 M (9.45) | $71.3 M (10.27) | $23.0 M (6.58) | $0.0 M | $196.9 M (9.24) | $16.1 M (4.52) | $180.8 M (10.19) |
| M4 | $470.8 M (60.79) | $369.9 M (54.01) | $127.6 M (34.26) | $23.8 M (40.71) | $944.5 M (53.26) | $0.0 M | $968.3 M (52.86) |
| M4 4.0 | $515.9 M (66.62) | $402.2 M (58.73) | $137.4 M (36.89) | $26.0 M (44.53) | $1,029.5 M (58.05) | $0.0 M | $1,055.5 M (57.62) |
| M5 | $182.7 M (16.83) | $127.2 M (18.32) | $41.8 M (11.97) | $0.0 M | $351.8 M (16.52) | $29.4 M (8.25) | $322.4 M (18.18) |
| M1+M2 | $340.3 M (31.34) | $243.0 M (35.00) | $75.4 M (21.57) | $0.0 M | $658.7 M (30.93) | $36.9 M (10.34) | $621.9 M (35.07) |
| M1+M3 | $444.5 M (40.93) | $313.6 M (45.16) | $99.0 M (28.32) | $0.0 M | $857.1 M (40.24) | $58.6 M (16.42) | $798.5 M (45.03) |
| M2+M4 | $502.0 M (45.79) | $381.4 M (54.87) | $131.3 M (33.08) | $23.8 M (40.71) | $990.9 M (46.52) | $17.1 M (4.80) | $997.6 M (54.46) |
| M1+M2+M3+M4 | $579.9 M (52.90) | $409.1 M (58.85) | $140.0 M (35.29) | $23.8 M (40.71) | $1,105.3 M (51.89) | $61.0 M (17.12) | $1,068.0 M (58.31) |

## 4. Combinations against the sum of the singles

Each combination is its own case on the same events; effects do not add. They overlap where two measures stop the same stones (computed below the sum), and they can reinforce each other where one measure makes the other act more often (computed above the sum; for example a better stow face is worth more when the tracker reaches stow more often).

| Combination | Computed avoided EAL | Sum of the parts | Computed ÷ sum | Break-even c/W AC, 7% (FEMA), 20 y |
| --- | ---: | ---: | ---: | ---: |
| M1+M2 | $658.7 M | $801.6 M (M1 + M2) | 0.82 | 30.93 |
| M1+M3 | $857.1 M | $726.9 M (M1 + M3) | 1.18 | 40.24 |
| M2+M4 | $1,014.7 M | $1,235.0 M (M2 + M4) | 0.82 | 46.37 |
| M1+M2+M3+M4 | $1,129.1 M | $1,961.9 M (M1 + M2 + M3 + M4) | 0.58 | 51.59 |

## 5. Per-plant spread

Break-even c/W AC per plant at 7% (FEMA), over the plants the measure applies to:

| ID | Plants | With negative avoided loss | p10 / median / p90, 15 y | p10 / median / p90, 20 y | p10 / median / p90, 30 y |
| --- | ---: | ---: | ---: | ---: | ---: |
| M1 | 126 | 0 | 8.53 / 24.35 / 27.57 | 9.92 / 28.32 / 32.07 | 11.62 / 33.17 / 37.56 |
| M1 bound | 146 | 0 | 8.83 / 27.59 / 31.91 | 10.27 / 32.09 / 37.12 | 12.02 / 37.59 / 43.48 |
| M2 | 126 | 0 | 4.20 / 12.10 / 13.77 | 4.88 / 14.08 / 16.02 | 5.72 / 16.49 / 18.76 |
| M3 | 126 | 0 | 3.84 / 8.60 / 9.64 | 4.47 / 10.00 / 11.21 | 5.24 / 11.71 / 13.13 |
| M3 p0.95 | 126 | 0 | 3.94 / 8.82 / 9.88 | 4.58 / 10.26 / 11.49 | 5.37 / 12.01 / 13.46 |
| M4 | 101 | 0 | 30.22 / 46.90 / 52.57 | 35.15 / 54.55 / 61.14 | 41.18 / 63.89 / 71.62 |
| M4 4.0 | 101 | 0 | 32.62 / 50.90 / 57.57 | 37.94 / 59.21 / 66.96 | 44.44 / 69.35 / 78.44 |
| M5 | 126 | 0 | 7.16 / 15.64 / 17.46 | 8.33 / 18.19 / 20.31 | 9.76 / 21.30 / 23.79 |
| M1+M2 | 126 | 0 | 9.06 / 30.10 / 34.56 | 10.54 / 35.02 / 40.20 | 12.34 / 41.02 / 47.09 |
| M1+M3 | 126 | 0 | 14.32 / 38.86 / 44.10 | 16.65 / 45.20 / 51.30 | 19.51 / 52.94 / 60.08 |
| M2+M4 | 132 | 0 | 4.20 / 47.47 / 54.12 | 4.89 / 55.22 / 62.96 | 5.72 / 64.68 / 73.74 |
| M1+M2+M3+M4 | 132 | 0 | 15.00 / 50.77 / 58.22 | 17.45 / 59.05 / 67.72 | 20.44 / 69.17 / 79.32 |

## 6. The ratio across simulated lives (FM4)

A life of 20 years is drawn 10,000 times from the 10,000 simulated years (with replacement, equal mass; seed 20261216); the present value at 7% of the study area's avoided losses in the drawn years, divided by the break-even cost, is the ratio the measure would have returned at a cost equal to its break-even (mean 1). Its spread shows how much one plant owner's lifetime can differ from the expectation. Quantiles from crc-framework (`Distribution.empirical`).

| ID | q05 | q25 | median | q75 | q95 | Share of lives below 1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| M1 | 0.90 | 0.96 | 1.00 | 1.04 | 1.11 | 50% |
| M1 bound | 0.89 | 0.95 | 1.00 | 1.05 | 1.11 | 50% |
| M2 | 0.89 | 0.95 | 1.00 | 1.05 | 1.11 | 50% |
| M3 | 0.90 | 0.96 | 1.00 | 1.04 | 1.10 | 50% |
| M3 p0.95 | 0.90 | 0.96 | 1.00 | 1.04 | 1.10 | 50% |
| M4 | 0.90 | 0.96 | 1.00 | 1.04 | 1.11 | 50% |
| M4 4.0 | 0.89 | 0.96 | 1.00 | 1.05 | 1.11 | 50% |
| M5 | 0.90 | 0.96 | 1.00 | 1.04 | 1.10 | 50% |
| M1+M2 | 0.89 | 0.95 | 1.00 | 1.05 | 1.12 | 50% |
| M1+M3 | 0.90 | 0.96 | 1.00 | 1.04 | 1.11 | 50% |
| M2+M4 | 0.90 | 0.96 | 1.00 | 1.04 | 1.11 | 50% |
| M1+M2+M3+M4 | 0.89 | 0.95 | 1.00 | 1.05 | 1.11 | 50% |

## 7. What moves the answer most

Hail loss of the base (v1, Stage R, plant cap): $1,165.2 M a year. Beside it, on the same scale:

| What | Change in expected annual loss | Source |
| --- | ---: | --- |
| Radar-to-size conversion: Conversion at the median (u = 0.5) (×0.295) | −$821.5 M | report 8 §8 ratio on v0, applied to v1 [I] |
| Radar-to-size conversion: Conversion at u = 0.9 (×3.869) | $3,343.1 M | report 8 §8 ratio on v0, applied to v1 [I] |
| Report 10 case: v1, wind first (trigger 37.3 mph) | $381.1 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, elastic (no inelastic correction) | −$250.1 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, inelastic read as x3.2 at 75° | $482.2 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, calm (no wind) | −$272.5 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, stow faces away from the wind | −$637.0 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, stones drift at half the gust | −$193.9 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, momentum instead of energy | −$90.3 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, vendor alert (Xweather) | −$198.3 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, MRMS MESH alert | $118.6 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, 18 min needed to stow | $141.2 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, gusts of all eras | −$19.1 M | report 10 §5 (Stage R, hail only) |
| Report 10 case: v1, v0's stow chance 0.8 | −$33.8 M | report 10 §5 (Stage R, hail only) |
| Measure M1 (Stow with the wind behind it) | −$534.8 M | composite, this report |
| Measure M1 bound (M1 upper bound: every stow face fully away from the wind) | −$627.1 M | composite, this report |
| Measure M2 (Steeper hail stow 60° to 75° (new build)) | −$266.8 M | composite, this report |
| Measure M3 (More reliable stow: vendor alert) | −$192.0 M | composite, this report |
| Measure M3 p0.95 (More reliable stow: stow chance 0.95) | −$196.9 M | composite, this report |
| Measure M4 (Thicker glass at repowering: 3.2/2.0 glass-glass) | −$968.3 M | composite, this report |
| Measure M4 4.0 (Thicker glass at repowering: 4.0 mm (sensitivity)) | −$1,055.5 M | composite, this report |
| Measure M5 (Keep the hail-first rule (against wind first)) | −$351.8 M | composite, this report |
| Measure M1+M2 (M1 + M2) | −$658.7 M | composite, this report |
| Measure M1+M3 (M1 + M3 (vendor alert)) | −$857.1 M | composite, this report |
| Measure M2+M4 (M2 + M4) | −$1,014.7 M | composite, this report |
| Measure M1+M2+M3+M4 (M1 + M2 + M3 (vendor alert) + M4) | −$1,129.1 M | composite, this report |

The size conversion is the largest uncertainty by far: its range is wider than any measure's effect. A measure's avoided loss scales roughly with the hail loss it acts on, so if the conversion moved the hail loss, the avoided losses and break-even costs would move with it [I]; report 8's ratios are for v0 on the one-domain event set.

## 8. Not valued

| ID | Measure | Why not | Reference cost |
| --- | --- | --- | --- |
| M6 | Wind dampers | decision M-d [D]: no source gives their effect on a fragility, and the wind curves are placeholders [P] | 0.65 c/W DC new-build [S] with arithmetic (NREL PVSCM new-build tracker bill: dampers $1.419/m2 (pre-tariff), about 0.65 c/W DC at 21.9% module efficiency (run 4 claim 75); a new-build cost basis, not a retrofit price; shown for reference only) |
| M7 | Spare module stock | decision M-e [D]: left out of the first pass; it would shorten days out (CA.3) by a placeholder number of days, and no price was found (run 4 §4c) | none found |

## 9. Limits

- **Hail physics v1 [P] in parts** (report 10): the direction model, the inelastic correction's shape and the time needed to stow are placeholders. M1's rule (decision M-a) models a control rule that picks the sheltered face of a single-axis tracker; whether controllers can do so is not checked.
- **A steeper stow need not help under v1** (plan M): the inelastic correction grows with the angle of incidence, and wind drives stones into a face turned toward it. Avoided losses are reported as computed, negative included (decision M-c).
- **Wind and tornado [P]** enter only through the component cap (decision CA-g: each component capped at its value a year); base and measure use the same draws, so their wind and tornado parts cancel except where a year is capped.
- **Break-even, not a verdict**: costs exist only for M2 (vendor, modelled, basis unstated; FM forum directional) and M4 (literature lead); both read as DC [P]. Project lives [P]; 3.1% is not a FEMA rate. Lost revenue is a separate line and is not in the break-even.
- **M4 at repowering**: valued as if in place now; the timing of repowering and the glass then on the market are not modelled.
- **1-in-100-year loss**: the 99% quantile of each plant's simulated years; the avoided value is a difference of quantiles, summed over plants.
- Regional screening: the event sets and gust regions are regional; plant values are not engineering assessments.

## 10. Rebuild

1. `CRC_RADAR_AREA=north uv run python -m crc_lab.radar.stage_r` (computes every case of `pv_hail_v1_loss.CASES`, the measures included, and writes `data/assets/radar_r_north/plant_year_loss.parquet` and `v1_loss.json`; `--quick` skips the sensitivities of report 8 and so drops them from its data file).
2. `just components` (Stage CA, report 11).
3. `just measures` (= `uv run python -m crc_lab.impacts.measures`; about a minute): writes `data/assets/measures/`, the data card `docs/data-cards/measures/plant-measures.md`, this report and its data file.
