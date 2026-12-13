# Requirements v2: Texas hail and convective wind for solar plants

Date: 2026-12-13 · draft for Yuri's review · builds on `docs/requirements.md` (phases 0–5, built),
`docs/requirements-hail-impact-v0.md` (hail damage v0, built) and `docs/plan-wind-radar-components.md`
(stages R, W, C and M; updated by Yuri on 2026-12-13 with the environmental filter and the GridRad check).
The plan to build these is `docs/implementation-plan-hail-wind-v2.md`.

New input: the Deep Research review `docs/research/deep-research/tx-hail-wind-methods-review-2026-12-13.md`
(called "the review" below; its section numbers are given as §A1 to §B7). It answers research questions
1–14 of the plan. Questions 15–18 (plant cost breakdown, repair times, measure costs, insurance pricing) are
answered only in part, so stages C and M keep their placeholders.

## Tags

Every number and rule carries one tag, as in the hail impact spec v0:

| Tag | Meaning |
| --- | --- |
| [S] | Sourced: read at its primary source and cited |
| [L] | Lead: from the review, not yet read at its source. The repo's rule for Deep Research (see `docs/research/deep-research/README.md`) is that a lead counts only once checked. Stage 0 checks every [L] that sets a parameter |
| [P] | Placeholder: a chosen value, stated as such |
| [I] | Inferred by us from other facts |
| [D] | Decided by Yuri (with date) |

## Scope

- Area: statewide hazard; every new stage runs first in the **focus box 32–34.5°N, 96–101°W** (50 plants,
  $8.36 B, 32% of the bias-corrected hail loss), then statewide [D 2026-12-12].
- Hazards: hail; convective wind (thunderstorm gusts); tornado [D 2026-12-12]. Synoptic wind is a separate
  curve, later. Tropical-cyclone wind is out of scope.
- Assets: the 250 utility-scale plants of the asset table (USPVDB, NREL ATB values).
- Climate change: out of scope for v2. The review (§1, §B4) reports fewer small-hail days but more ≥4–4.5 cm
  hail in the southern Plains [L]; that matters for PV and is noted for a later stage.

## R · Radar hail hazard

| ID | Requirement | Tag and source |
| --- | --- | --- |
| R1 | Treat MRMS `MESH` as the Witt et al. (1998) formula, an upper-quantile index of hail size, not as observed size: in use as of Wendt & Jirak 2021, and no change found since in the NSSL code-update pages v11.5.4–v12.3.1 (builds v12.2.1–v12.2.5 not read). If a change turns up, the era table (R6) records it | [S] in part, `docs/research/tx-hail-wind-checked.md` #1 |
| R2 | Fit the MESH-to-observed-size conversion only in **populated cells**: population >100 inhabitants per 1 km cell, a 3 km dilation, contiguous areas ≥ a minimum size, after Kopp et al. 2024 (AMT 17, 4529–4552). The minimum area (200 km² in Switzerland) is a placeholder for Texas | rule [S] checked #3; area [P] |
| R3 | Pair radar and reports only within a time window and a 4 km max-upscaled neighbourhood; cap MESH at 127 mm; confirm with lightning within 40 km and 1 h where lightning data exist | [S] checked #2, #3. Lightning source: see decision R-d |
| R4 | The conversion is a **conditional distribution** (quantiles of observed size given MESH), not a mean fit. Its skill is reported as CSI, HSS and FAR by size class, with counts | [L] review §A1, §B7 |
| R5 | In rural cells, reports never tune radar frequency; they only check that the converted size distribution is plausible | [L] review §A1 |
| R6 | Keep three eras apart: MYRORSS 1998–2011 (single-polarisation, RUC environments); a 2012–2019 gap; MRMS from 2020 (AWS archive from 2020-10-14, the day MRMS v12.0 began; Iowa State `MESH_Max_1440min` from 2019-09-28, checked #9). Quantile-map each era to MRMS before pooling. Event **frequency** comes from MRMS only; MYRORSS and GridRad enlarge the swath **library** (shapes, sizes, orientations) | [L] review §A3; archive start dates [L], to verify |
| R7 | Estimate era offsets from overlaps with GridRad-Severe MESH (event days 2010–2023): with MYRORSS in 2010–2011 and with MRMS in 2020–2023, at 25 mm and 50 mm. GridRad-Severe keeps only report-selected severe days, so it is used for offsets, never for frequency | [L] review §A3 |
| R8 | Environmental filter (plan R4, Yuri 2026-12-13): a discriminant on precipitable water and 0–6 km shear, refitted at swath scale in populated cells, applied to every swath as a weight, never a hard drop | [D 2026-12-13] as a proposal; supporting evidence [L] review §A1 (Ridder et al. 2024: MESH bias depends on environment) |
| R9 | Stochastic event set by **transposing measured daily swaths** within a domain that is homogeneous in MRMS severe-MESH frequency. Keep the observed orientation distribution (mostly SW→NE); add within-swath random perturbation of MESH. Test sensitivity to the domain's extent | [L] review §A4. The review found no published hail transposition, so the method is ours and is validated by R10 |
| R10 | Validate the event set's exceedance curves at plant points against (a) MRMS-only empirical rates, (b) Das & Allen (2024) areal return levels, (c) report-based curves in populated cells | [L] review §A4 |
| R11 | Range from the nearest radar and beam height are columns of every swath cell | plan item 8 [I] |
| R12 | Every radar product carries a data card: era, formulation, archive, retrieval date, licence, known biases | AGENTS.md rule |

## V · Hail damage to PV, `pv_plant_hail_v1`

v1 replaces `pv_plant_hail_v0` (`docs/requirements-hail-impact-v0.md`); v0 stays for comparison.

| ID | Requirement | Tag and source |
| --- | --- | --- |
| V1 | Breakage probability is a function of the **effective normal impact** (energy, with momentum as a sensitivity) for each glass class: 2.0/2.0 mm glass-glass, 3.2 mm glass-backsheet, 3.2/2.0 mm glass-glass, 4.0 mm | classes [L] review §A5; the v0 Kiwa PVEL tables stay as the lab base |
| V2 | An **inelastic correction** on stowed modules: the elastic ½mv²cos²θ model underestimates delivered energy (up to 69% at 75°), and breakage for 7.5 cm hail rises by up to 48 **percentage points** (36% to 84% in their example) | [S] checked #7 (kWh / GroundWork, SRA 2025; non-peer-reviewed) |
| V3 | **Wind-driven impact angle**: hail drifts with the gust, so the angle on a stowed module depends on the gust and on the wind direction relative to the stow face. Needs the joint hail–gust event (J1) | [L] review §A5, §A6 |
| V4 | `p_stow` = P(alert issued) × P(lead time ≥ rotation time) × P(actuation succeeds). Each factor is [P] with a range; actuation failure gets a prior, not 1.0 | structure [L] review §A5; values [P]. Fort Bend: warning ~1.5 h ahead; rows left flat by a motor fault broke [L] |
| V5 | Default glass class by plant vintage, as in v0; 3.2/2.0 glass-glass withstands ~1.7× the energy of 3.2 mm glass-backsheet | rule [I]; ratio [L] review §A5 |
| V6 | Cross-checks, not fits: hail ≥60 mm gives "consistent" damage to modern modules (Perry et al. 2025, [L]); Fort Bend sites A and B at 52° stow with 2.0/2.0 glass-glass were undamaged up to 75 mm MESH; site C (75–100 mm) had minor damage from flying debris and a known tracker motor issue | Fort Bend [S] checked #7 |
| V7 | Test vectors as in v0, for v1, including: v1 equals v0 when the inelastic correction is off, the wind is calm and `p_stow` is 0.8 | [I] |

## W · Convective wind

| ID | Requirement | Tag and source |
| --- | --- | --- |
| W1 | Gust **intensity** comes from measured station gusts (ASOS through GHCNh, validated in the source project), separated into thunderstorm and non-thunderstorm peaks as in the NIST extreme wind database (thunderstorm flags; independence ≥0.5 day thunderstorm, ≥4 days synoptic). Lombardo et al. 2009 give the method but call their windows examples, not recommendations. QC test: ASOS quality control has removed some peak gusts since 2013 (Cook 2023: 0.23–0.76% of events affected; the NWS primer gives 0.33% of good data lost, Cook 0.033%, unresolved); compare years before 2014 with years after 2017, and run Cook's floor (a station's 50-year gust not below its neighbours' mean) as a sensitivity only | [S] in part, checked #6: the values are on the NIST database page; QC test [S] Cook 2023, run 1 (`docs/research/tx-wind-run1-checked.md`) |
| W2 | Common basis: 3-second gust at 10 m in open terrain (ASCE 7). ASOS 5-second gusts are converted with the Durst curve (factor 1.03 in open terrain, NIST page; not 1.065, which is a theoretical factor on the same page). Each station has a break at its sonic sensor install (NWS TIN 02-30A, from 10 March 2003: 5-second discrete to 3-second running gust); the date per station comes from station metadata, as the notice lists none, and the factor applies only before it. Exposure and height corrections are recorded per station; no exposure correction for thunderstorm gusts beyond about 5% shelter (Cook 2024: no established procedure) | basis [D] decision W-a (2026-12-13); method [S] checked #6; break and exposure [S] run 1, install dates [P] until read from metadata |
| W3 | Storm Events gusts: measured gusts (MG) check the spatial pattern; estimated gusts (EG, ~90% of reports) give **occurrence only**, with magnitude scaled by 1/1.25 (×0.8) when a magnitude is needed. Sensitivity: drop estimated gusts below 73 mph (Edwards et al. 2018). Both are national, 2006–2015 rules; estimated and measured gusts barely agree (R² 0.02–0.05, Lincoln 2024, Midwest), so the Texas ratio of estimated to measured gusts is computed from our own data | [S] checked #4 (135,240 of 150,423 estimated; 1.25 from Agdas et al. 2012); 73 mph and R² [S] run 1 |
| W4 | Fit GEV and Gumbel to the separated thunderstorm series and report both; the review cites shape ≈ −0.1, so Gumbel is conservative | [L] review §A6 |
| W5 | Check the station-based curves against the NIST extreme wind database where its stations overlap, and against Simiu et al. 2003 as a rough check (50-year 3-s gusts: San Angelo 44, Midland 43, Big Spring 48 m/s; commingled 1990s data, mixed anemometer heights; San Angelo also has a second, 11-year record of 28 m/s). The design anchor per plant is the ASCE 7-22 Hazard Tool; Cook 2024 finds separated ASOS 700-year gusts about 10% below ASCE 7-22 nationally, with no Texas figure | NIST [L] review §B6; Simiu and Cook [S] run 1; Hazard Tool values [P] until queried |

## T · Tornado

| ID | Requirement | Tag and source |
| --- | --- | --- |
| T1 | Tracks from the SPC database, EF era (2007 onward) for the fit; 1995–2006 only as a sensitivity. Widths rose 40–68% by rating at the F→EF switch, so earlier years are not pooled | [S] checked #5 (widths also kept growing within the EF era); period [D] decision T-a (2026-12-13) |
| T2 | Path width and length are drawn from rating-conditional Weibull distributions; each path is split into EF sub-swaths across its width (inner core at the maximum rating, outer zones lower). Sensitivity: radar-measured diameters of the strongest-wind region (Wurman et al. 2021, median 449–504 m, several times recorded widths) as an upper bound. NIST TN 2242's within-path intensity tables are not used until read | [L] review §A6; sub-swath widths [P]: no North-Central Texas climatology exists; Wurman [S] run 1; TN 2242 [L] |
| T3 | Per plant: yearly probability that a path crosses the array footprint, by EF | [I] |

## J · Hail and wind together, and the stow conflict

| ID | Requirement | Tag and source |
| --- | --- | --- |
| J1 | Joint (MESH, gust) events: MRMS swaths matched to ASOS gusts within ±30 min and ~20 km | [L] review §A6 |
| J2 | Stow rule as a case: hail first (VDE memo: stow to the nearest maximum tilt, avoid crossing 0° ahead of a fast front) or wind first | [L] review §A6 |
| J3 | Damage given (hail, gust, stow angle, wind direction, critical wind speed at that tilt). Tracker critical wind speeds are design-specific and the studies conflict on flat stow, so the tracker curve is [P] with a range, by tracker type | [L] review §A6 |
| J4 | Check, not a parameter: in a Fort Bend County co-probability example, a tracker in hail stow needs to withstand 67 mph (with a safety factor) to resist 55–65 mm hail | [S] checked #8 (Previtali, VDE Americas, 22 Jan 2025) |

## CA · Plant as components, and M · measures

Unchanged from `docs/plan-wind-radar-components.md` §C and §M until research run 4 (questions 15–18)
returns. The review adds only:
- kWh Analytics SRA 2025: hail is 6% of loss incidents and 73% of loss dollars; insurer histories average
  ~4 years [L];
- conflicting claim-share figures in the press (not to be mixed) [L].

| ID | Requirement | Tag and source |
| --- | --- | --- |
| CA1 | Component value shares, repair times by damage state and lost-revenue pricing stay [P] until run 4 | [P] |
| M1 | Measures: steeper stow, more reliable stow (now through the three factors of V4), thicker glass at repowering, wind dampers, joint stow rule. Output is avoided loss and break-even cost; measure costs only once sourced | plan §M; [P] |

## Rules carried over

- Label cell-level results "regional screening".
- Every dataset gets a data card; every curve built from reports says an empty cell may be unobserved.
- Outputs are written atomically and are reproducible from `just` recipes.
- Nothing goes upstream before Yuri's review of `local/upstream-review.md`.
