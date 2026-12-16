# Plan for review: statewide v1, composite and measures (Stage S)

Date: 2026-12-16. Branch `hail/next` (worktree `wt-texas`). Status: decisions S-a to S-e agreed by Yuri on 2026-12-16 as proposed; Stage S started the same day.

Open item from the status note of 16 December and plan v2: "v1 for the plants outside the study area (statewide radar
loss), after CA and M". Today reports 10 to 12 cover the 146 plants of the northern study area ($30.3 B); the other
104 plants ($15.0 B of $45.2 B, the south, the coast and the far west) have only the report-based v0 loss.

## What is already in place

- Radar caches are statewide: MYRORSS, the Iowa State year and AWS daily MRMS are cut to 25.5-37 N, 107-93 W; the
  statewide daytime MRMS and GridRad-Severe pulls (`just radar-r-pull-texas`, decision R2-pulls) are done
  (`data/cache/gridrad-severe-texas`: 2010, 2011, 2020-2023).
- Wind: gust regions and fits are statewide (Stage W, `--extent texas`); tornado crossing is statewide
  (`--extent texas --centred`, rebuilt for CA).
- Lightning (GLM, NLDN) is pulled for the north only; the MESH-to-size conversion is fitted on northern pairs.

## Steps

| Step | What | Done when |
| --- | --- | --- |
| S.1 | `CRC_RADAR_AREA=texas`: the whole state as the area, same caches | area module and paths; the north run unchanged |
| S.2 | Statewide bands (R2-domain): the northern three bands of longitude stay as they are for the 146 plants; bands for the rest from the same MRMS frequency profile (pixels ≥ 29 mm per km² per year), each with a 1° buffer | band table with edges, rates and plant counts; the north's numbers reproduce |
| S.3 | v0 and v1 (all report 10 cases and the M cases) on the statewide band event sets; per-year losses | `v1_loss.json` for 250 plants; the 146 reproduce report 10 to 1e-9 |
| S.4 | CA composite and M measures for the 250 plants | reports 11 and 12 regenerated with a statewide part; the north part unchanged |
| S.5 | Report 13: statewide loss, by region; limits; then (after review) the Risk tab's plant fields from v1 | report, data card, `just ci` |

## Decisions (agreed by Yuri, 2026-12-16, as proposed)

| ID | Question | Proposed |
| --- | --- | --- |
| S-a | MESH-to-size conversion for the south | keep the northern fit as the main case (one conversion statewide); as a check, the southern Storm Events pairs without lightning compared with it, not refitted |
| S-b | Bands outside the north | keep the north's three bands unchanged; add bands south of 31 N from the frequency profile (edges [P], 2-3 bands), so the published northern numbers stay |
| S-c | Tropical cyclones | not in the composite: the thunderstorm gust fits leave hurricane winds out (Lombardo separation), so coastal plants' wind loss is convective only, said on every table |
| S-d | Lightning south | no new pull: lightning only filters calibration pairs, which stay northern (S-a) |
| S-e | Risk tab | stays on v0 until report 13 is reviewed; then v1 with v0 as the comparison |

## Estimate and models

Stage R statewide: about 1 h of computing (north: 8 min base, 31 min with sensitivities; the state has 1.7 times the
plants and more swaths). One Opus agent for S.1-S.4 in this worktree; band edges (S.2) and the report reviewed by the
main session. Disk: 22 GB free; outputs add about 0.5 GB.
