# Tornado/Downburst Damage to Utility-Scale PV, and Field vs. Laboratory Hail Breakage (Q6 & Q7)

**Bottom line:** Neither question has a published dataset at the resolution your model needs. For Q6, no public forensic report breaks tornado or downburst damage at a US utility-scale PV plant down by component (modules / trackers / inverters / collection / substation), with MW affected and restoration time. The best quantitative anchors are NWS damage surveys (EF rating, peak wind, path width) plus owners' SEC impairment disclosures. For Q7, no source gives paired field/lab breakage numbers, or a field-to-lab ratio, for the same glass class and hail size. The closest comparisons differ systematically: lab tests use normal-incidence ice spheres, field events involve stow angle, MESH or report-based sizing, and multiple impacts.

**Provenance tags used throughout:** **[P]** = I read it in the primary document. **[P-sub]** = a research sub-agent read it in the primary document. **[S]** = seen only in a search-result snippet or a secondary/news source. **[I]** = my own inference or calculation.

**Pages that failed or were not opened (read this first):**
- OSTI full text of Perry, Jordan & Nguyen (2025), *Progress in Photovoltaics* 33:1012–1023 (https://www.osti.gov/pages/servlets/purl/2574727). The fetch was refused (robots.txt). Its numbers below come from search snippets of the Wiley version only [S].
- KETK (Lamar County, TX) article: the sub-agent's fetch was blocked, so it is snippet-only [S].
- NWS Chicago (LOT) Public Information Statement for the 10 Mar 2026 tornadoes: the live product URL now shows a later statement, so the EF1 / 110 mph / 900 yd figures were seen only as search text [S]. The LOT event summary page was read [P].
- NiSource Q2 2026 10-Q PDF: the sub-agent saw only the search excerpt [S]. The Q3 2026 10-Q was not checked.
- Not opened (search snippets only): the Ceferino et al. (2023) fragility paper, the Valentín et al. (2022) galloping failure paper, the FM 4478 standard text, the FEMP hail page, the RETC HDT news page, the GCube "Hail No!" report, the iScience "Hail as a damage vector" paper, and the 2026 review "Large hail impacts on PV systems". IEC 61215-2, FM Global DS 7-106, ASCE 7-22 Ch. 32 and SEAOC PV2 were not retrieved at all (paywalled or not found within budget).

## TL;DR
- **Q6:** Documented US convective-wind PV losses are tornado swaths or derecho/downburst corridors. Examples: Lake Placid FL, EF2, 130 mph, ≤300 yd wide; Dunns Bridge IN, EF1, 110 mph, ≤900 yd wide; Samson TX, straight-line wind, gust not estimated. In each, modules were torn off trackers inside the swath and the rest of the plant was largely intact. Lake Placid resumed generation four days after Milton (SACE, Dec 2024), Duke reported "more than half of the site was operable" within weeks (Highlands News-Sun), and full repair took about 8–9 months. Disclosed costs are modest relative to plant value: $16.2M impairment at Dunns Bridge I; $12.0M at WEC's Samson I / Delilah I. No component-level breakdown, MW-damaged figure or tornado/downburst-specific PV fragility curve is published. The only data-driven PV wind fragility curves (Ceferino et al. 2023) are hurricane-based.
- **Q7:** Lab breakage at 50 mm normal incidence: Kiwa PVEL 2024 reports 89% for 2.0 mm heat-strengthened glass//glass vs 40% for 3.2 mm tempered glass//backsheet (290 modules). RETC's aggregated Hail Durability Test data (kWh Analytics Solar Risk Assessment 2023) show 3.2 mm tempered front glass is "approximately twice as resilient" as 2.0 mm heat-strengthened glass, measured by kinetic energy at 50% breakage probability. Field outcomes span three orders of magnitude at nominally similar hail: 0% broken for 2.0/2.0 glass//glass stowed at 52° under MESH 40–100 mm (Fort Bend 2024); 30.4% broken plus 21.1% cell-cracked at about 44 mm with 47+ impacts per module (NC 2019); ≥58% damaged or destroyed at Midway 2019 (more than 400,000 of 685,000 modules, per pv magazine USA 2021). Stow state, not glass class, dominates the field variance.
- **For your model:** No same-class, same-size field/lab ratio exists. Treat lab curves as normal-incidence, single-impact conditional fragilities. Model stow as a separate, dominant switch, and calibrate MESH-to-damage empirically (e.g., Perry et al. 2025 Austin bins). Model tornado/downburst loss as swath-overlap × near-total module loss within the swath, not as an H3-cell-average gust fragility.

## Key Findings

### Q6 — Tornado and downburst damage at utility-scale PV

1. **Lake Placid Solar (Duke Energy Florida), Highlands Co., FL — 9 Oct 2024, EF2 (Hurricane Milton).**
   - NWS Tampa Bay final survey (2 Nov 2024): EF2, peak 130 mph, path 2.87 mi, max width 300 yd. The track crossed "a solar farm", and no separate rating was given at the plant [P-sub].\[1\]
   - Plant: 45 MW grid connection "supported by 63.2 MW of solar panels", with an 18 MW battery, built for about $60.6 million (pv magazine 2024) [S].
   - Damage was confined to the westernmost quadrant. Modules were "ripped from the single-axis trackers" and most trackers stayed standing [S, pv magazine; RenewEconomy].\[2\]\[3\]
   - "Thousands" of 180,000 panels were lost [S, Highlands News-Sun quoting Duke].\[4\]\[5\]
   - Duke's Audrey Stasko told the Highlands News-Sun that "more than half of the site was operable" (article date unconfirmed, roughly two weeks post-storm), and SACE reported that generation resumed four days after Milton [S]. Completion was targeted for summer 2025 [S].\[4\]
   - The May 2025 FPSC SoBRA report shows a 15.9% capacity factor, which implies near-normal output by spring 2025 [S snippet; I].\[6\]
   - Repair cost: not published. Share of plant damaged: not published (it can be inferred from the quadrant description as ≲25% [I]).
2. **Dunns Bridge I (265 MW) & II (435 MW + 75 MW storage), NIPSCO, Jasper Co., IN — 10 Mar 2026, EF1.**
   - NWS Chicago confirms an EF1 tracking "from southwest of Wheatfield to near Dunns Bridge, IN" [P]. It came from the same supercell family that produced 12 tornadoes and a 6.6-inch state-record hailstone in Kankakee [P].\[7\]\[8\]
   - PNS figures: peak 110 mph, path 10.45 mi, max width 900 yd; "the tornado continued to damage solar panel fields" [S].\[9\]\[10\]
   - NiSource Q2 2026 10-Q: **$16.2M impairment** on damaged Dunn's Bridge I assets, $3.5M cleanup/safety cost deferred, and a $19.7M insurance receivable. Only DB I is named [S, excerpt].\[11\]
   - MW/modules damaged and restoration date: not published.
   - Claims that "2.4 million modules were destroyed" (Report24/RedState/WUWT) treat the plant's total module count as damage.\[12\]\[13\]\[14\] They are advocacy claims and should not be used.
3. **Samson Solar Energy Center (Invenergy; 1,310 MW built in five phases across Lamar, Red River and Franklin counties, $1.6 billion, per Invenergy 2020), Lamar Co., TX — 4 Mar 2025, straight-line wind.**
   - SPC/NWS Fort Worth report at 8 SW Deport (33.44 N, 95.40 W), magnitude "UNK": "major wind damage occurred to a solar panel farm near Cunningham" [S].\[15\]\[16\] No gust estimate was published for the site.
   - Local news: rows turned over, panels torn from mounts, fences flattened by module debris [S, KETK].\[17\]\[18\]
   - WEC Energy (90% owner of Samson I, 250 MW, and Delilah I, 300 MW): storm impairment of **$8.8M in Q2 2025, raised to $12.0M in Q3 2025**, plus $1.7M more at Delilah in Q2 2026 [P-sub, SEC XBRL R75].\[19\]\[20\]\[21\]
   - MW damaged, ERCOT outage and restoration: not published.
   - This site is about 0.6° east of your focus box. It is the closest documented convective-wind PV loss to North-Central Texas that I found.
4. **Desert Sunlight (550 MWac, CdTe), Riverside Co., CA — April 2015 tornado.**
   - The Bureau of Land Management, via personal communication to a local watchdog site, said 154,843 modules were damaged [S].\[22\]
   - Against the plant's 8.8 million CdTe modules (NASA JPL PIA19268; pv magazine USA 2017), that is 1.76% of the plant [I].
   - EF rating, gust, cost and restoration: not published in what I found.
5. **Other events, all secondary only:**
   - Porth Wen 50 MW, Wales, Storm Darragh, Dec 2024: panels blown off mounts. This was a synoptic windstorm, not convective [S].\[23\]
   - Arapahoe Co., CO, EF1 on 18 May 2025: "destroyed multiple solar panels" [S].\[24\]
   - Old 300, Fort Bend TX, Mar 2024: minor damage from wind-blown objects with gusts ≤51 mph, plus hail on about 40 modules that failed to stow [P].\[25\]\[26\]\[27\]
   - Derecho of 10 Aug 2020: no documented utility-PV damage found despite measured gusts up to 126 mph [S].\[28\]
6. **Tracker aeroelastic failure (galloping / torsional divergence) is the main documented non-tornado wind failure mode.**
   - CPP (Rohr, Bourke & Banks 2015, 14th ICWE): field trackers were observed twisting by more than 20°. Unsheltered trackers "can expect issues with torsional galloping at wind speeds below 40 m/s if stowed flat" [S, PDF snippet].\[29\]
   - CPP (ICWE 2023): "A significant number of SAT failures in the field have been attributed to torsional instability" [S].\[30\]
   - Valentín et al. (2022), *Engineering Failure Analysis* 135:106137: forensic FEM of a collapsed tracker. The cause was torsional galloping at 0° tilt in high wind [S].\[31\]\[32\]
   - kWh Analytics (2025): "Severe winds cause losses through torsional galloping or liberated modules" [P].\[26\]
7. **Fragility / damage-state models.**
   - Only one data-driven PV wind fragility set exists: Ceferino, Lin & Xi (2023), *Reliability Engineering & System Safety* 108896. It uses lognormal curves fitted to 14 ground-mounted arrays and 46 rooftop systems after Irma, Maria and Dorian [S].\[33\]\[34\]
   - The ground-mount posterior median wind for 50% failure is about 10% higher than the prior, and panels "perform below the code requirements" [S].\[34\]\[35\]
   - PNNL-33587 compiles grid fragility functions, including the Ceferino PV curve [S].\[36\]
   - **No published fragility or damage-state model exists for PV under tornado or downburst loading.**

### Q7 — Field vs. laboratory hail breakage

1. **Laboratory (normal incidence, ice spheres).**
   - Kiwa PVEL 2024 Scorecard (290 modules): breakage at 50 mm was **89% for 2.0 mm heat-strengthened glass//glass vs 40% for 3.2 mm fully tempered glass//backsheet**. In 40% of broken glass//glass modules only the rear glass broke. Three 2.5/2.5 mm BOMs showed no breakage at 50 mm. No hail-related power loss exceeded 3% [P].\[37\]
   - Earlier PVEL statements: ">85%" vs "<35%" [S]\[38\] and "89% vs 34%" [S].\[39\]\[40\] These are different sample vintages.
   - RETC HDT (RETC news page "Module Glass Impacts Hail Resiliency", featured in kWh Analytics Solar Risk Assessment 2023): "PV modules with 3.2 mm tempered front glass over a polymer backsheet are approximately twice as resilient to impact as dual-glass modules with 2.0 mm heat-strengthened glass when considering the KE associated with a 50% probability of breakage" [S].
2. **Field, stowed.** Fort Bend Co., TX, 15–16 Mar 2024, Sites A/B/C = Cutlass I, Cutlass II, Old 300 [P]:\[25\]\[26\]\[27\]
   - All three sites used 2.0/2.0 mm glass//glass modules on Array trackers in **52° stow**.\[25\]\[26\]\[27\]
   - MESH-estimated hail: 40–50 mm (A), 50–75 mm (B), 75–100 mm (C).\[26\]
   - Result: zero breakage on stowed modules. Damage occurred only on about 40 modules left unstowed by a motor fault.\[25\]\[26\]\[27\]\[41\]
3. **Field, stow unknown or not stowed.**
   - NC 2019 (Core Energy Works for Duke Energy), 19,950 modules: **30.4% broken glass, 21.1% cell damage with intact glass, 48.5% undamaged**. Hail size was back-calculated from impact marks as mean 44 mm (range 26–56 mm), and 28–87 secondary impacts were counted per broken module (mean 47) [P].\[42\]
   - Midway, TX, May 2019: more than 400,000 modules damaged, with a reported $70M claim [P, VDE].\[27\] pv magazine USA (2021) gives the plant's total as 685,000 Hanwha Q cells modules, so at least 58.4% were damaged or destroyed [S].
4. **No paired numbers exist.** No source reports field and lab breakage for the same glass class and hail size, and no source gives a field/lab ratio. The DuraMAT Hail Forensics Database is the intended vehicle for this. kWh/VDE say it is crowd-sourced with NREL, FM and CAC Specialty, but I found no published breakage statistics from it.\[26\]

## Details

### Q6 — Event table (for each field, "not published" means not found in any source I or the sub-agent located)

| Plant (MW) | Location | Date | Hazard & intensity (source) | MW affected | Components | Share damaged | Cost / damage ratio | Restore time |
|---|---|---|---|---|---|---|---|---|
| Lake Placid Solar, 45 MWac / 63.2 MWdc | Highlands Co., FL | 9 Oct 2024 | EF2, 130 mph peak, 300 yd max width, 2.87 mi (NWS TBW PNS) [P-sub] | not published | Modules detached from trackers; trackers mostly standing; fence replaced; aluminum frames reinstalled [S] | "Thousands" of 180,000 panels [S]; westernmost quadrant [S] | not published | Generation resumed ~4 days after Milton (SACE); >50% operable within weeks (Duke via Highlands News-Sun); full repair targeted summer 2025 (~8–9 months) [S] |
| Dunns Bridge I (265) & II (435 + 75 MW BESS) | Jasper Co., IN | 10 Mar 2026 | EF1, 110 mph peak, 900 yd max width, 10.45 mi (NWS LOT PNS) [S]; EF1 confirmed [P]\[7\] | not published | "Solar panel fields" damaged (NWS) [S]; no component split | not published | $16.2M impairment + $3.5M cleanup deferred; $19.7M insurance receivable (DB I only, NiSource Q2 2026 10-Q) [S] | not published |
| Samson Solar (1,310 MW total; WEC's Samson I 250 + Delilah I 300) | Lamar Co., TX | 4 Mar 2025 | Straight-line wind, magnitude "UNK" (NWS FWD via SPC) [S]\[16\] | not published | Rows overturned, panels torn from mounts, fence down [S]\[17\] | not published | WEC impairment $8.8M → $12.0M (Q2→Q3 2025); +$1.7M Delilah Q2 2026 [P-sub] | not published; WEC "working… to fully restore the lost capacity" [S]\[43\] |
| Desert Sunlight, 550 MWac | Riverside Co., CA | Apr 2015 | Tornado; EF not published | not published | Modules (CdTe) broken; debris outside fence [S] | 154,843 modules = 1.76% of 8.8M [S; I] | not published | not published |
| Old 300 (Fort Bend) | Fort Bend Co., TX | 15–16 Mar 2024 | Gusts ≤51 mph with hail (MESH) [P] | not published | Minor wind-blown-object damage [P] | "minor" [P]\[26\] | not published | not published |

**How to read the cost numbers [I].** Impairment is a book-value write-down, not a replacement-cost loss, and both owners booked insurance receivables. Rough damage ratio for Dunns Bridge I: $16.2M against a plausible replacement cost of about $1.2–1.5/Wac × 265 MW ≈ $320–400M gives about 4–5%. Inside the tornado swath itself, damage was near total. The 900 yd max width over a 10.45 mi path implies at most about 5.3 km² of swath area. That is the right order of magnitude for a few percent of a 700 MW footprint. The same reasoning applies to Lake Placid (300 yd swath across a 380-acre site; "westernmost quadrant"). Practical consequence: for convective wind, plant-level loss ≈ (swath ∩ array area / array area) × in-swath damage ratio, where the in-swath ratio is about 0.5–1 for modules, with these two cases as anchors.

**Component-level evidence is qualitative only.** In every documented case the dominant failure is module liberation (clamps/frames pulling off torque tubes), followed by module debris impact on neighbouring rows and fences. Torque-tube or post failure appears only in the galloping literature. **No public source reports inverter, MV collection or substation damage from a tornado or downburst at a utility PV plant**, and I found no ERCOT, PUCT, NERC or EIA filing documenting PV outage or restoration for these events.

**Codes and standards.**
- FM Global DS 1-15 (April 2026) recommends a minimum safety factor of 2.0 on wind loads for panel anchors and 1.6 for other wind loads [S, earlier edition text].\[44\] It is a roof-mounted data sheet. DS 7-106 (ground-mounted) was not retrieved.
- ASCE 7-22 Chapter 32 (tornado loads) was not retrieved in this session. From general knowledge, it applies to Risk Category III/IV, so typical RC I/II PV plants are outside its scope. Treat this as unverified here.
- SEAOC PV2: not retrieved.

**Why tracker wind risk is not captured by gust fragility alone.**
- Galloping/torsional divergence is a threshold instability at low tilt. Its critical speed is below design wind speeds (<40 m/s flat-stowed per CPP 2015) and is not mitigated by moderate damping [S].\[29\]\[45\]
- Failure therefore depends on stow-angle logic and tracker model, not only on peak gust.
- A conflict to watch: VDE recommends **hail stow override wind stow** during active hail alerts. It notes that in Fort Bend a tracker would need to withstand 67 mph (with safety factor) in hail stow to resist 55–65 mm hail [P].\[27\] Hail-stow decisions shift wind exposure, and this matters for a joint hail–wind model.

### Q7 — Laboratory test definitions (impact energies)

| Test | Ice ball | Speed | Impacts | Pass criterion | Notes |
|---|---|---|---|---|---|
| IEC 61215-2 MQT 17 (standard) | 25 mm, 7.53–7.54 g | 23.0 m/s | 11 locations | No major visual defect; ≤5% Pmax loss | ≈2.0 J [I from FEMP table, S]\[46\]\[47\] |
| IEC optional sizes (FEMP table) | 35 / 45 / 55 / 65 / 76 mm; 20.7 / 43.9 / 80.2 / 132 / 203 g | 27.2 / 30.7 / 33.9 / 36.7 / 39.5 m/s\[47\] | — | — | KE ≈ 7.7 / 20.7 / 46.1 / 88.9 / 158 J [I] |
| Kiwa PVEL HSS | 35–55 mm lab ice | "precisely controlling hail shape, density and velocity" [P] | 2 modules per size step | Glass breakage (not counted as "failure") | 2.0/2.0 glass//glass starts at 40 mm; glass//backsheet starts at 50 mm [S] |
| FM 4478 (rigid PV) | Class 3 = 1.75 in (44 mm); Class 4 = 2 in (50 mm); VSH = Class 4 ball at higher speed | per ANSI/FM 4473 | — | No cracking/splitting under 10× magnification | FM DS 1-15: Class 3 or 4 for Severe Hail areas (hail 44–51 mm at 15-yr MRI) [S]\[44\]\[48\]\[49\]\[50\] |
| RETC HDT | Rising KE to threshold, just above it, and to failure | — | — | Probabilistic breakage vs KE | 3.2 mm tempered ≈ 2× KE at P50 vs 2.0 mm heat-strengthened [S]\[51\] |

**Lab-to-natural energy mapping, a key confounder.** PVEL is quoted as saying simulated strikes of 31.4 J are comparable to a 77 mm stone at terminal velocity at 30°. It also says "the impact energy of a lab-made 50mm ice ball is comparable to a natural hailstone as large as 100mm in diameter, depending on their density and impact angle" [S, secondary quoting PVEL].\[40\] CEW uses ρ_ice = 870 kg/m³, C_d = 0.5 and terminal velocity v = √(4ρ_ice·d·g / (3ρ_air·C_d)) [P].\[42\] Natural hail density is lower and more variable, which is why lab size and field size are not the same intensity measure.

### Q7 — Field evidence and how each source handled hail size, stow and age

| Event | Module / glass | Hail-size measure | Stow / tilt at impact | Age | Outcome | Source status |
|---|---|---|---|---|---|---|
| Fort Bend Sites A/B/C, TX, 15–16 Mar 2024 | 2.0/2.0 mm glass//glass, Array trackers | NOAA MESH: 30–75 mm (15 Mar), up to 100 mm (16 Mar); "radar does tend to overestimate ground-level hail size" | 52° hail stow (A likely west; B likely east, under construction; C stowed except one motor-fault row set) | B under construction; others not published | 0 breakage on stowed modules; about 40 unstowed modules damaged at C | [P] kWh SRA 2025; VDE/pv magazine 2025\[26\] |
| Fighting Jays, 350 MW, Fort Bend, TX, 16 Mar 2024 (~02:30 CDT) | not published | MESH 75–100 mm [P]; news said "golf ball" to "baseball" [S] | not published (VDE implies no effective stow) | COD July 2022 → ~1.7 yr [S] | "Thousands" of modules damaged; insurers anticipated paying the $50M hail sublimit [S] | Mostly [S]\[52\]\[53\]\[54\] |
| Duke-contracted site, rural NC, June 2019 | not published (EVA compatible with UVF); tracker sections of ~1,000 modules | Back-calculated from secondary impact marks with a lab correction: mean 44 mm (26–56); media 70–75 mm | not published | not published | 30.4% broken glass; 21.1% intact glass but cracked cells; 48.5% undamaged; 13–80% damaged per tracker section | [P] CEW/NREL PVRW 2020\[42\] |
| Midway Solar, ~178–182 MW, Pecos Co., TX, May 2019 | Hanwha Q cells modules (glass not published) [S] | not published in the sources read | not published | ~1 yr [S] | >400,000 of 685,000 modules damaged or destroyed (≥58.4%); claim $70M [P, VDE]; $70–85M elsewhere [S] | [P]/[S] |
| Austin metro, TX, 2023 (11,386 mostly distributed PV systems, satellite imagery) | mixed | MRMS MESH, average of max per damage bin | rooftop/fixed | mixed | No damage: 94.5% (mean max MESH 27 mm); <10%: 1.4% (48 mm); 10–40%: 2.6% (51 mm); 40–70%: 1.0% (52 mm); >70%: 0.5% (55 mm) | [S] Perry et al. 2025 (OSTI fetch failed)\[55\]\[56\] |
| Clearway West Texas, 452 MW, 2025–26 | not published | not published | Automated stow: 121 events in 2025, 40 in 2026\[57\] | not published | <200 of 1,097,778 modules damaged (<0.018%)\[57\] | [S] kWh Resilient Power Report 2026 via aggregator |

**Closest available "pairings" and why they are not true pairings [I]:**
- *2.0 mm glass//glass at about 50–100 mm hail:* lab 89% breakage at 50 mm normal incidence (PVEL) vs field 0% when stowed at 52° (Fort Bend A/B/C). The implied "field/lab ratio" of about 0 reflects stow, not glass. It shows that a lab curve without an angle term would badly overpredict stowed losses.
- *Mixed or unknown glass at about 44 mm:* field 30.4% glass breakage plus 21.1% cell-only damage (NC 2019, stow unknown, ≥47 impacts per broken module). Compare lab PVEL glass//backsheet, which starts at 50 mm, and FM Class 3 at 44 mm (pass/fail). Glass class is unknown, so no ratio can be formed.
- *Stow-adjusted lab model:* kWh/GroundWork estimate 2 mm glass breakage at 7.5 cm hail, 40 mph wind, 75° stow into the wind at 36% (elastic KE·cos²θ model) vs 84% after inelastic correction. The probabilities come from RETC (SRA 2023) [P].\[26\] This is model-on-lab, not field validation. It conflicts directionally with the Fort Bend zero-breakage outcome at 52° under MESH up to 100 mm. The likely reasons are MESH overestimation, stow-away-from-wind geometry, and lower natural-hail density.

**Reasons field and lab differ (each supported in at least one source read):**
1. Ice-sphere vs natural density and shape: lab 50 mm ≈ natural ~100 mm in energy [S, PVEL quote].\[40\]
2. Wind-driven component and impact angle: elastic cos²θ underestimates delivered energy by up to 69% at 75° [P, kWh/GroundWork].\[26\]
3. Number of impacts: 28–87 per broken module in the field vs 11 (IEC) or a handful per size step (PVEL) [P].\[42\]\[46\]
4. Cell cracking without glass breakage: 21.1% of the NC site [P]; lab cell-crack thresholds of 12–30 J vary widely by design, n=1 per type [P].\[42\]
5. MESH/report bias: VDE says radar overestimates ground hail [P]; NOAA reports carry population bias [P, VDE].\[26\]\[27\]
6. Edge vs centre impacts: edge impacts break at lower energy [S, 2026 review citing RETC].\[58\]
7. Manufacturing variability: PVEL notes multiple retests,\[37\] and Kiwa PI Berlin finds glass-to-frame deviations up to about 5% over tolerance [P].\[26\]

**Module age.** No source models age explicitly. Field events reported here involve young plants: Midway about 1 yr, Fighting Jays about 1.7 yr, Fort Bend Site B under construction.\[27\]\[59\]\[60\] Lab tests use new modules. I found no published age-stratified hail fragility.

## Recommendations (for the North-Central Texas screening model)

1. **Hail vulnerability.** Build it as P(break | D, glass class, θ_stow, wind), using lab curves (PVEL 2024 breakage by diameter and glass; RETC P50 KE ratio of ~2×) as the normal-incidence anchor.
   - Apply an explicit stow multiplier, and carry the elastic vs inelastic spread (36% vs 84% for 2 mm at 75 mm, 75°, into-wind) as epistemic uncertainty.
   - Make stow success a Bernoulli parameter per plant. Fort Bend and Clearway suggest high success, but Old 300's motor fault shows partial failures matter.
2. **Hazard calibration.** Do not equate MESH diameter with lab diameter. Use Perry et al. (2025) Austin MESH-binned damage fractions as the only public MESH-to-damage calibration, noting they are distributed PV. Treat the onset of material damage at MESH ≈ 48–55 mm as a soft empirical prior [S].
3. **Wind (tornado/downburst).** Do not use H3-res-5 cell-mean gust fragility for tornadoes.
   - Simulate swaths using SPC tornado path length and width statistics, intersect them with plant polygons, and apply an in-swath module loss ratio of about 0.5–1. Lake Placid and Dunns Bridge anchors suggest plant-level ratios of a few percent [I].
   - For downbursts and derechos, use the Ceferino (2023) lognormal hurricane curves only as a placeholder. Add a tracker galloping term conditioned on stow angle and tracker model (CPP: <40 m/s flat).
4. **Restoration time.** Use Lake Placid as the only datapoint: generation resumed about 4 days after the storm (SACE), more than half the site was operable within weeks (Duke via Highlands News-Sun), and full repair took about 8–9 months. Use NiSource/WEC impairment and insurance disclosures as cost anchors, and update them from the NiSource Q3 2026 and WEC 2026 10-Qs.

## Caveats
- Lake Placid restoration and damage counts come from local news quoting Duke [S]. NWS intensities are survey estimates, not measured gusts, and there are no anemometer records at any affected PV plant.
- Impairment ≠ repair cost. WEC figures cover only its ownership share of Samson I and Delilah I.
- Conflicting figures: Midway MW (178 vs 182), module total (680k vs 685k) and loss ($70M, $80M, $85M);\[61\]\[62\]\[63\]\[64\] PVEL glass//backsheet breakage at 50 mm (34%, <35%, 40%). The 2024 Scorecard (40%, n=290) is the most recent primary figure.
- Advocacy sources on Dunns Bridge ("2.4 million modules destroyed", ">$140M") are unreliable and excluded from all numbers.
- GCube statistics (average hail claim $58.4M; hail = 54.21% of incurred solar loss costs; hail ≈1.4% of claim count; high wind/hurricane <10% of claims and ~5% of cost) are [S].\[60\]\[65\]\[66\]\[67\] kWh Analytics' 73% of losses from 6% of incidents is [P].\[26\]\[41\]\[68\]

## Summary table

| Question | Short answer | Key numbers | Sources (year) | Confidence |
|---|---|---|---|---|
| Q6 — documented tornado/downburst events | Several US events. Damage is swath-confined module liberation; the rest of the plant is largely intact | Lake Placid EF2 130 mph, 300 yd, "thousands" of 180k panels, generation resumed ~4 days, >50% operable within weeks, full by ~summer 2025; Dunns Bridge EF1 110 mph, 900 yd, $16.2M impairment / $19.7M insurance receivable; Samson straight-line wind, WEC $12.0M impairment; Desert Sunlight 154,843 modules (1.76%) | NWS TBW PNS 2024; NWS LOT 2026; NiSource 10-Q 2026; WEC SEC filings 2025–26; pv magazine 2024; Highlands News-Sun 2024–25; SPC 2025 | Mixed: NWS intensity read in primary (TBW; LOT page); costs read in primary (WEC) / secondary only (NiSource); damage counts secondary only |
| Q6 — component split, MW affected, ERCOT/utility outage filings | Not published for any event | — | — | Not found |
| Q6 — fragility / damage-state models | Hurricane-based PV fragility only; galloping thresholds from wind-tunnel work; nothing tornado- or downburst-specific | Ceferino 2023: 14 ground-mount + 46 rooftop; ground-mount median +10%; CPP: galloping <40 m/s flat stow | Ceferino et al. RESS 2023; Rohr et al. ICWE 2015; CPP ICWE 2023; Valentín et al. EFA 2022 | Secondary only (abstracts/snippets) |
| Q7 — lab breakage by glass class and size | 2.0 mm heat-strengthened glass//glass ≫ 3.2 mm tempered glass//backsheet | 50 mm: 89% vs 40% (n=290); RETC ≈2× KE at P50; IEC 25 mm ≈2 J; 55 mm ≈46 J | Kiwa PVEL Scorecard 2024; RETC 2023; FEMP; FM 4478 | Read in primary (PVEL); secondary only (RETC, IEC, FM) |
| Q7 — field breakage | Ranges from 0% (stowed) to ~30% broken glass (+21% cell damage) to ≥58% damaged | Fort Bend 0% at MESH 40–100 mm, 52° stow, 2.0/2.0 mm; NC 2019 30.4% / 21.1% at ~44 mm, 47 impacts; Midway >400k of 685k modules, $70M | kWh SRA 2025; VDE 2025; CEW/NREL PVRW 2020 | Read in primary |
| Q7 — paired field/lab ratio, same glass and size | **None published** | Closest: PVEL 89% (2.0 mm, 50 mm, normal) vs Fort Bend 0% (2.0 mm, stowed 52°) — not comparable | — | Not found |
| Q7 — stow and age handling | Stow reported only in VDE Fort Bend and Clearway; age never modelled | 52° stow; elastic vs inelastic 36% vs 84% at 75° stow | kWh SRA 2025 | Read in primary (stow); not found (age) |

## What's missing / what to search for next
1. **DuraMAT Hail Forensics Database** (datahub.duramat.org/project/about/hail-forensics-database): check for released event records with glass, stow, MESH and broken fraction. This is the most likely source for the first true field fragility.
2. **Perry et al. 2025 full text and dataset** (DOI 10.21948/2562917, "Satellite Imagery of PV Site Storm Damage"): get the per-site MESH vs damage fraction to fit an empirical MESH fragility. Retry via the Wiley full text.
3. **NiSource Q3 2026 10-Q and FY2026 10-K; IURC dockets for NIPSCO Dunns Bridge**: updated impairment, insurance recovery and return-to-service date. **WEC 2026 10-Qs**: Samson/Delilah restoration.
4. **FPSC dockets 20250007-EI / storm-cost recovery for DEF (Milton)**: any Lake Placid repair cost. Also check DEF monthly SoBRA reports from Oct 2024 to Jun 2025 to date the full restoration.
5. **ERCOT**: outage-scheduler/forced-outage data and GIS reports for Samson phases in March 2025, and EIA-923 monthly generation for Samson units to estimate MW-months lost.
6. **NWS damage-assessment toolkit (DAT) polygons** for the Wheatfield EF1 and Lake Placid EF2 tracks, intersected with plant polygons from USPVDB. This gives the swath-overlap share directly.
7. **PVEL HSS impact count and per-size breakage table** (2025 Scorecard, including hail-hardened 3.2/2.0 and 2.5/2.5 designs), and **RETC HDT probability-vs-KE curves** (SRA 2023, RETC PV Module Index 2024/2025).
8. **Torsional galloping field-failure inventory**: search "tracker collapse wind" in NREL/Sandia reliability reports, DNV/RWDI papers, and GCube/kWh loss notes on "liberated modules".
9. **FM Global DS 7-106, ASCE 7-22 Ch. 32, SEAOC PV2-2017**: confirm tornado-load applicability and the ground-mount PV wind design basis.
10. **International events**: tornado or downburst damage at PV plants in China, India, Australia and Europe with numbers; and the Netherlands 2016 / Italy hail forensics with glass and stow data. None were retrieved within this budget.

## Sources

1. <https://www.weather.gov/media/tbw/TropicalEventSummary/PSHTBW_2024AL14_Milton_Tornadoes.pdf>
2. [Tornado rips through solar farm in Florida - pv magazine Global](https://www.pv-magazine.com/2024/10/17/tornado-rips-through-solar-farm-in-florida/)
3. [Tornadoes spawned by Hurricane Milton carve corridor of destruction through Florida solar farm](https://reneweconomy.com.au/tornadoes-spawned-by-hurricane-milton-carve-corridor-through-florida-solar-farm/)
4. [Lake Placid solar farm on the mend](https://www.midfloridanewspapers.com/highlands_news-sun/lake-placid-solar-farm-on-the-mend/article_6f3001ba-d83a-11ef-861f-9fee749b117a.html)
5. [Duke solar field could take months to fix](https://www.midfloridanewspapers.com/highlands_news-sun/duke-solar-field-could-take-months-to-fix/article_a556824c-9301-11ef-8e16-d704e6ec5b59.html)
6. [DUKE ENERGY® FLORIDA FILED 6/30/2025 DOCUMENT NO. 05292-2025](https://www.floridapsc.com/pscfiles/library/filings/2025/05292-2025/05292-2025.pdf)
7. [March 10, 2026: Several Tornadoes in the Kankakee River Valley and Record Large Hail](https://www.weather.gov/lot/2026_03_10_Severe_Weather)
8. [March 10, 2026: Several Tornadoes in the Kankakee River Valley and Record Large Hail](https://www.weather.gov/lot/2026_03_10_severe_weather)
9. [12 tornadoes were produced in Indiana, Illinois during severe storms in early March, weather service says - CBS Chicago](https://www.cbsnews.com/chicago/news/national-weather-service-confirms-12-tornadoes-on-march-10-2026/)
10. [Public Information Statement](https://forecast.weather.gov/product.php?issuedby=LOT&product=PNS&site=lot)
11. [UNITED STATES SECURITIES AND EXCHANGE COMMISSION Washington, D.C. 20549 FORM](https://s1.q4cdn.com/829981032/files/doc_financials/2026/q2/NiSource-2026-06-30-10Q-Final.pdf)
12. [Weak Tornado, Strong Message: Solar Panels Shredded in Indiana](https://redstate.com/wardclark/2026/04/03/weak-tornado-strong-message-solar-panels-shredded-in-indiana-n2200926)
13. [Solar Scattered, Coal Still Standing - Energy Bad Boys](https://energybadboys.substack.com/p/solar-scattered-coal-still-standing)
14. [Low Intensity Tornado Wrecks Major Solar Farm, Creating A Potential Toxic Dump - Watts Up With That?](https://wattsupwiththat.com/2026/04/02/low-intensity-tornado-wrecks-major-solar-farm-creating-a-potential-toxic-dump/)
15. [Storm Prediction Center 20250304's Storm Reports - NOAA](https://origin-west-www-spc.woc.noaa.gov/climo/reports/250304_rpts.html)
16. [Noaa](https://www.spc.noaa.gov/climo/reports/250304_rpts_filtered_wind.csv)
17. [Severe weather destroys solar panels in Lamar County](https://www.yahoo.com/news/severe-weather-destroys-solar-panels-023618665.html)
18. [Severe weather destroys solar panels in Lamar County](https://www.ketk.com/news/top-stories/severe-weather-destroys-solar-panels-in-lamar-county/)
19. [WEC Energy Group - 10-K annual report 2025](https://companiesmarketcap.com/sgd/wec-energy/sec-reports-10k/0000783325-26-000018)
20. [Sec](https://www.sec.gov/Archives/edgar/data/783325/000078332526000087/R75.htm)
21. [WEC Energy Group](https://s22.q4cdn.com/994559668/files/doc_presentations/2025/May/16/05-2025-May-Final.pdf)
22. [First Solar Desert Sunlight](https://www.basinandrangewatch.org/DesertSunlight.html)
23. [Newsletter Newsletters Events Events Podcasts Videos Africanews](https://euronews.com/green/2024/12/11/are-solar-farms-destroyed-during-storms-experts-debunk-reports-that-panels-cant-handle-the)
24. [List of tornadoes in the outbreak of May 18%E2%80%9321, 2025](https://en.wikipedia.org/wiki/List_of_tornadoes_in_the_outbreak_of_May_18%E2%80%9321,_2025)
25. [Texas storms show industry’s solar hail defenses work - pv magazine USA](https://pv-magazine-usa.com/2025/01/08/texas-storms-show-industrys-solar-hail-defenses-work/)
26. <https://kwhanalytics.com/wp-content/uploads/2025/06/Solar-Risk-Assessment-2025.pdf>
27. [From oversight to innovation: Hail stow protocols provide crucial solar project protection](https://www.vde.com/en/vde-americas/newsroom/250115-pvmagazine-two-part-hail-article)
28. [2020 Midwest derecho](https://en.wikipedia.org/wiki/2020_Midwest_derecho)
29. [1 14th International Conference on Wind Engineering](https://www.cppwind.com/wp-content/uploads/2020/12/Torsional-Instability-of-Single-Axis-Solar-Tracking-Systems-Rohr-Bourke-Banks-2015.pdf)
30. [Low-Tilt Torsional Instability of Single-Axis Solar Trackers](https://web.aimgroupinternational.com/2023/icwe/papers/ICWE2023_AbstractSubmission-367_2023-01-27%2006_38_06.pdf)
31. [Failure investigation of a solar tracker due to wind-induced torsional galloping](https://upcommons.upc.edu/handle/2117/363426)
32. [Failure investigation of a solar tracker due to wind-induced torsional galloping - ScienceDirect](https://www.sciencedirect.com/science/article/pii/S135063072200111X)
33. [Bayesian-Updating-of-Solar-Panel-Fragility-Curves-and- ...](https://www.researchgate.net/profile/Luis-Ceferino/publication/357870580_Bayesian_Updating_of_Solar_Panel_Fragility_Curves_and_Implications_of_Higher_Panel_Strength_for_Solar_Generation_Resilience/links/61e44ba8c5e31033759c2e86/Bayesian-Updating-of-Solar-Panel-Fragility-Curves-and-Implications-of-Higher-Panel-Strength-for-Solar-Generation-Resilience.pdf?origin=scientificContributions)
34. [Bayesian updating of solar panel fragility curves and implications of higher panel strength for solar generation resilience - ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0951832022005117)
35. [(PDF) Bayesian Updating of Solar Panel Fragility Curves and Implications of Higher Panel Strength for Solar Generation Resilience](https://www.researchgate.net/publication/357870580_Bayesian_Updating_of_Solar_Panel_Fragility_Curves_and_Implications_of_Higher_Panel_Strength_for_Solar_Generation_Resilience)
36. [Choose an item. PNNL-33587 Fragility Functions Resource Report Documented](https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-33587.pdf)
37. [HSS Test | Kiwa PVEL PV Module Reliability Scorecard](https://2024modulescorecard.pvel.com/hail-stress-sequence/)
38. [The Latest Improvements in Extended Module Reliability Testing: PVEL’s Updated PQP](https://careers.kiwa.com/us/en-us/about-kiwa/entities/pvel/contact/pqp-v11/)
39. [Hail risk mitigation in PV power plants: how to better protect modules?](https://www.pv-tech.org/hail-risk-pv-power-plants-project-modules/)
40. [3.2 mm tempered solar glass protects against hail - Commercial Solar Guy](https://commercialsolarguy.com/3-2-mm-tempered-solar-glass-protects-against-hail/)
41. [Three Texas solar farms kept 1,200 megawatts of panels nearly intact through the same hailstorm that wiped out thousands of panels at a neighboring site just miles away](https://www.ecoportal.net/en/three-texas-solar-farms-kept-200/39340/)
42. <https://coreenergyworks.com/wp-content/uploads/2021/06/COREEnergyWorks-NREL-PVRW-white-paper-20200529-1.pdf>
43. [WEC Energy Group (NYSE:WEC) Q2 2025 Earnings Call](https://6ix.com/event/wec-energy-group-inc-wec-q2-2025-earnings-call)
44. [DS 1-15 Roof Mounted Solar Photovoltaic Panels (Data Sheet)](https://hinarratives.com/wp-content/uploads/sites/176/2021/11/Roof-mounted-PV-Panels.pdf)
45. [Fixed Tilt vs Tracker Solar Systems: What the Yield Model Cannot Tell You - S.M.E.I. Renewables](https://www.smeirenewables.co.za/what-the-yield-model-cannot-tell-you/)
46. [Solar Module Hail Resistance: IEC 61215 Test Guide](https://econo-solar.com/blog/solar-module-hail-resistance-testing/)
47. [hail damage mitigation pv systems](https://www.energy.gov/cmei/femp/hail-damage-mitigation-pv-systems)
48. [Testing Roof-Installed PV Modules](https://www.electronicdesign.com/home/article/21202213/testing-roof-installed-pv-modules)
49. [April 2026 Page 1 of 33 ROOF-MOUNTED SOLAR PHOTOVOLTAIC PANELS](https://www.fm.com/FMAApi/data/ApprovalStandardsDownload?itemId=%7B16B61771-432C-456D-8859-A9713E5CD0CA%7D)
50. [Examination Standard for Roof-Mounted Rigid Photovoltaic ...](https://www.fmapprovals.com/-/media/Feature/Approval-Standards/4478-pdf.pdf)
51. [Module Glass Impacts Hail Resiliency — RETC, LLC](https://retc-ca.com/news/module-glass-impacts-hail-resiliency)
52. [Solar Farms Face Rising Storm Risks](https://www.insurancethoughtleadership.com/commercial-lines/solar-farms-face-rising-storm-risks)
53. [Largescale Solar Farms Proving Vulnerable, Pose Toxic Hazard To The Environment, Soil](https://notrickszone.com/2024/03/31/largescale-solar-farms-proving-vulnerable-pose-toxic-hazard-to-the-environment-soil/)
54. [Texas hailstorm damages thousands of solar panels at 350MW farm - Power Engineering International](https://www.powerengineeringint.com/solar/texas-hailstorm-damages-thousands-of-solar-panels-at-350-mw-farm/)
55. [Progress in Photovoltaics: Research and Applications, 2025; 33:1012–1023](https://www.osti.gov/pages/servlets/purl/2574727)
56. [Assessing the Impacts of Extreme Weather Events on Photovoltaic Installations Using Remote Sensing Imagery - Perry - 2025 - Progress in Photovoltaics: Research and Applications - Wiley Online Library](https://onlinelibrary.wiley.com/doi/full/10.1002/pip.70001)
57. [Automated hail stow limits solar module damage to less than 0.02% across 452 MW of US PV plants](https://now.solar/2026/12/07/automated-hail-stow-limits-solar-module-damage-to-less-than-0-02-across-452-mw-of-us-pv-plants-pv-magazine-global)
58. [Large hail impacts on photovoltaic systems: A review of damage, testing, and mitigation - ScienceDirect](https://www.sciencedirect.com/science/article/pii/S2352484726000259)
59. [Join Fox News for access to this content](https://www.foxnews.com/politics/hailstorm-destroys-massive-solar-farm-sparking-fears-of-chemical-contamination)
60. [Wind and solar are fragile](https://www.cfact.org/2024/12/06/wind-and-solar-are-fragile/)
61. [Utility-Scale Solar Can Withstand Severe Hailstorms. Here’s How - Inside Climate News](https://insideclimatenews.org/news/11092025/inside-clean-energy-utility-scale-solar-hailstorms/)
62. [Hail Durability Test — News — RETC, LLC](https://retc-ca.com/news/category/Hail+Durability+Test)
63. [Solar panels and climate: how extreme weather hits PV plants](https://www.rinnovabili.net/business/energy/solar-panels-and-climate-extreme-weather-pv/)
64. [The Solar Industry Weathers a Storm- Alesco Risk Management Services](https://www.alescorms.com/news/the-solar-industry-weathers-a-storm)
65. [GCube report says hail damage now accounts for 54% of solar loss claims](https://www.solarpowerworldonline.com/2023/12/gcube-report-says-hail-damage-now-accounts-for-54-of-solar-loss-claims/)
66. [Assessing the Impacts of Extreme Weather Events on Photovoltaic Installations Using Remote Sensing Imagery - Perry - 2025 - Progress in Photovoltaics: Research and Applications - Wiley Online Library](https://onlinelibrary.wiley.com/doi/10.1002/pip.70001)
67. [Flip your thinking — solar operators should stow for hail, not wind](https://www.solarpowerworldonline.com/2025/06/flip-your-thinking-solar-operators-should-stow-for-hail-not-wind/)
68. [Blog: Hail risk surges as solar expands: the pressing need for improved resilience — Renew Risk](https://www.renew-risk.com/resources/blog/hail-risk-surges)
