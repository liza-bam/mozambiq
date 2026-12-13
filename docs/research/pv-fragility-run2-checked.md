# PV wind and hail fragility (questions 5-9): statements of Deep Research run 2 checked at their sources

Date: 2026-12-13. Checked by: Opus agent, for review.

Scope: the claims of `docs/research/deep-research/pv-wind-hail-fragility-q5-q9.md` (the report) that carry a number,
a date or a definition, sections 5 to 9 and the summary table. The report is kept unedited. Format and tags follow
`docs/research/tx-wind-run1-checked.md` (note 2) and `docs/research/tx-hail-wind-checked.md` (note 1).

Tags per claim:

- **[S]** read in the primary text; a quote of at most 25 words and the URL are given (or the figure is given from the page read).
- **[L]** lead: only from search, a secondary source or an abstract.
- **not confirmed** / **contradicted**: with what the source says. "Not confirmed" includes pages that could not be reached; the reason is given.
- **[I]** arithmetic or inference of mine, not printed in a source.

How the sources were read. PDFs under 20 MB were downloaded to the session scratch folder (nothing is kept in the
repository) and read as text: Rohr et al. 2015, Zaracho 2025 thesis (8 MB, second copy `.../89345/7/...`; the
`/1/` copy in the report returns 404), IEA PVPS T13-33 full report (8 MB), Sandia PVPMC 2024 slides, VDE hail-stow
memo, VDE/Sandia 2025 poster, kWh Analytics SRA 2025, Nextracker e-book, FM 4478 and FM 4480, IEC TS 63397 preview,
Erthos white paper. Pages read through the fetch tool, which summarises, are marked "fetch". Not reachable: NREL
host (`nrel.gov` did not resolve from this machine, so Elsworth 2024 was not opened), Wiley (Perry 2025, HTTP 403),
CORE (Teule 2019, 403), pv magazine deck (GameChange, 403), SEPA (403). Elsevier DOIs give only the abstract.
Where a source is paywalled or blocked the claim is [L] if a search snippet supports it, otherwise not confirmed.

## Counts

**74 numbered claims checked: 37 [S] and 5 more [S] in part (rows 17, 18, 31, 40, 57), 9 [L], 18 not confirmed, 5 [I] (arithmetic or absence), 0 contradicted.**
Three of the nine [L] rows also hold a not-confirmed part (rows 24, 27, 60), and row 31 mixes [S] and not confirmed;
the count follows the first tag in each row. Nothing is contradicted outright: the nearest are the "released" wording
for Array (row 18), the 11-shot method for the Kiwa figures (row 57) and the Fighting Jays hail sizes (row 40), each
held in part.

The report's own labels "[P] primary document opened (read through an automatic summary)" held for Rohr, Zaracho
(except the reduced-velocity values), the Sandia slides, the VDE memo and poster, FM 4478 and FM 4480, IEC TS 63397
(preview only, as it said), IEA T13-33 and Erthos; they did not hold for Elsworth 2024, Teule 2019, GameChange,
and the Kiwa PVEL percentages at 35 mm and 40 mm (2023), for which no text could be found.

## 1. Claims, tagged

### 1a. Question 5: wind fragility of trackers and fixed tilt

| # | Claim in the report | Tag | What the source says |
| --- | --- | --- | --- |
| 1 | Rohr, Bourke, Banks (CPP, 2015): unsheltered trackers stowed flat can expect torsional galloping below 40 m/s | [S] | "most trackers which are not sheltered from the wind can expect issues with torsional galloping at wind speeds below 40 m/s if stowed flat". The paper adds that the critical speed "should be considered as gust speeds (at panel height) of a duration of 3 seconds". URL http://www.cppwind.com/wp-content/uploads/2014/01/Torsional-Instability-of-Single-Axis-Solar-Tracking-Systems-Rohr-Bourke-Banks-2015.pdf. It is an upper bound for a CFD section model with participation fraction unknown, at panel height, not a 10 m gust |
| 2 | Chords near 2 m and twist frequencies near 1 Hz | [S] | "twist at natural frequencies near 1 Hz, and have chords of around 2 m" (same paper, introduction) |
| 3 | Tilting is the simplest fix at the cost of higher static load | [S] | "The simplest way to avoid this instability is to stow the trackers at an angle. However, high tilt angles introduce greater static loads" |
| 4 | Zaracho 2025 (JCU thesis): no instability above 25 degrees at achievable tunnel speeds; tilts 5-20 lower | [S] | "For α > 25°, the wind speeds achievable in the wind tunnel did not enable any of the models to become unstable" (section 4.2). URL https://researchonline.jcu.edu.au/89345/7/JCU_89345_Zaracho_2025_thesis.pdf. Also: "The traditional stow position (α = 0°), while becoming unstable at higher wind speeds, is not exempt from torsional galloping" |
| 5 | Same onset on all rows of a three-row array | [S] | Abstract: "critical wind speed triggering torsional flutter simultaneously across rows" |
| 6 | Proposed check U/(f b) <= 4 | [S] | "For reliable stability Ured ≤ 4"; "Ured ≤ 4 indicate that the fluid-structure interaction provides a stable structural response" |
| 7 | Onset reduced velocity about 3.1-3.8 (stiffer) and 5.9-6.7 (softer) at 5-20 degrees | not confirmed | The values are only in Fig. 4.10 (a plot of Ured against tilt); no table of Ured. Table 4.2 gives model-scale experimental critical speeds of 9.0-11.3 m/s (models I-b, I-c). The report itself said these were computed by the reading tool |
| 8 | Cardenas-Rondon 2023: damping zero near reduced velocity 3.2 at 10 degrees, H/B 0.5; a row stowed at 0 degrees can go unstable after static twist | [L] | Abstract only (fetch of the Elsevier redirect page, https://doi.org/10.1016/j.jweia.2023.105606): damping reaches zero near 3.2 at 10 degrees, H/B = 0.5; static twist at 0 degrees "could lead to instability". Paper not opened. Zaracho cites it as observing "critical wind speeds ... at higher tilts (α > 25)" |
| 9 | Arithmetic: chord 2.3 m, f = 1-2 Hz, Ured 3-6.5 gives onset of 7-30 m/s at row height | [I] | 3 x 2.3 x 1 = 6.9 and 6.5 x 2.3 x 2 = 29.9 m/s: arithmetic holds. With Zaracho's Ured <= 4: 9.2 m/s (1 Hz) to 18.4 m/s (2 Hz) for the same chord. Speeds are at row height, not 10 m |
| 10 | Valentin 2022: one 45 m, 90-module tracker in Andalusia destroyed at 0 degrees under a gust of about 60 km/h (16.7 m/s); axis bar yielded near the motor post; three posts bent; rotated about 300 degrees | [L] | Abstract only (fetch of https://doi.org/10.1016/j.engfailanal.2022.106137): 45 m, 90 modules, 0 degrees, about 60 km/h, rotated roughly 300 degrees, bar gave way near the motor post, three posts bent. "Module supports separated, frames bent" not in the abstract. 60 km/h = 16.7 m/s is correct |
| 11 | IEA PVPS T13-33 lists Oakey 2, Queensland, Oct 2018, about 2,000 modules, gusts about 21 m/s | [S] | "damaged single-axis trackers supporting approximately 2,000 solar modules at the 55 MW-rated Oakey 2"; "peaked at only 74 km/h (≃ 21 m/s)". URL https://iea-pvps.org/wp-content/uploads/2025/12/IEA-PVPS-T13-33-2025-REPORT-Extreme-Weather-Impacts.pdf (p. 25-26). The report text says "two-up, module-in-portrait-orientation trackers", that is 2P |
| 12 | Lamar County, Texas, March 2023, gusts about 22 m/s, USD 30 million | [S] | "the site experienced maximum wind gusts in the 80 km/h (≃ 22 m/s) range, well below the project design wind speed, resulting in damages estimated at $30 million". Source is "insurance industry stakeholders"; "also the same module design as Darling Downs", so also 2P. The report called the events [S] only; the IEA text is itself secondary for the event |
| 13 | IEA attributes such losses to torsional instability plus badly designed or torqued hardware, starting at end-of-row modules | [S] | "wind engineers posit that torsional instability in single-axis trackers, combined with improperly designed or torqued hardware, could be the root cause"; "end-of-row modules begin to flutter" (section on tracker damage). A hypothesis, not a finding |
| 14 | A restoration contractor: 233 of 1,600 trackers (15%) damaged at 60-80 mph gusts, a quarter of rows could not stow (SEPA) | not confirmed | https://sepapower.org/... returned HTTP 403. 233/1,600 = 14.6%: arithmetic holds [I] |
| 15 | Sandia PVPMC 2024: passive clutch, 52 degrees, exterior rows release at 36-150 mph peak; 58 mph observed at NREL | [S] | Slide 11: "Exterior rows: Peak wind speed > 36-150mph" with stow angle 52; slide 10: "Exterior row (Row 1) stowed at 58mph. Rows 2-8 did not stow". URL https://www.sandia.gov/app/uploads/sites/243/dlm_uploads/2024/05/PVPMC-2024-Energy-Impact-of-Different-Solar-Tracker-Wind-Stow-Strategies.pdf. The 36-150 range is the model's assumed range for a function of design, not a measured spread; 17% of interior rows stow is an assumption |
| 16 | Three sensor strategies: 25 degrees at peak > 37.3 mph or average 26.1 mph; 60 degrees at 3 m normal average > 21-25 mph; 60 degrees at peak 30-35 mph | [S] | Slide 11 table, cases B, C, D: "All rows: Peak wind speed > 37.3mph or Average wind speed > 26.1mph"; "Normal component of average wind vector @ 3m > 21mph"; "> 25mph"; "25% rows: Peak wind speed > 30mph"; "All rows: Peak wind speed > 35mph". Peak is the 5-min maximum of 3 s samples |
| 17 | The talk is by an Array Technologies engineer | [S] in part | Author Kendra Conrad; the only link to Array is her address "kendra.conrad@arraytechinc.com" on the last slide. Cases are modelling cases, not named vendor settings |
| 18 | Array's Colorado test rows released at 68-80 mph | [S] in part | https://arraytechinc.com/windxp/ (fetch): an exterior row "moves toward a stow position at a recorded wind speed of 68 mph"; again at 80 mph and 78 mph; wind recorded 33-80 mph over six hours. The page does not use "released" and does not say the speeds are design thresholds |
| 19 | GameChange progressive table: window narrows from 27 mph (3 s gust at 10 m), full stow at 72 mph | not confirmed | pv magazine deck returned HTTP 403 |
| 20 | Nextracker: +/-60 degrees, 75 degrees with Hail Pro-75, up to 40 degrees/min, stow in 2 minutes or less, no wind threshold | [S] | "increasing the maximum stow angle from 60° to 75°"; "in 2 minutes or less"; "Up to 40°/minute rotation speed". URL https://www.ampacity.com/wp-content/uploads/2023/12/nxt-weather-ebook-r7-2.pdf. No wind speed threshold in the e-book |
| 21 | Nextracker datasheet rating up to 140 mph 3 s gust | not confirmed | Not in the e-book; the datasheet was not opened. The report also marked it secondary. 140 mph = 62.6 m/s [I] |
| 22 | Critical gust by stow state from any vendor: nothing published | [I] | Absence. None found in the sources read here either |
| 23 | NREL Typhoon Mawar survey: 30 systems | [L] | Search result for NREL/TP-5R00-89629: "The team visited 30 systems"; PDF not reachable from this machine |
| 24 | Ground mounts about 0.18% module damage against 18% for rooftops (median 2%) | [L] for rooftops, not confirmed for 0.18% | Search snippet: rooftop average 18%, median 2%; "all ground-mounted systems suffered less than 0.5% damage, aside from a carport that lost 16%". 0.18% not seen. Not contradicted: it would sit under 0.5% |
| 25 | Sustained winds about 140 mph; gust speed did not predict damage; clamps rotating out of T-bolt rails | not confirmed | Not in the snippets; PDF unreachable |
| 26 | RMI "Solar Under Storm" names top-down clamp failure, undersized racking, under-torqued bolts | not confirmed | Not opened |
| 27 | Perry 2025: about 17% of 1,500 systems damaged after Irma and Maria; weak gust-damage correlation | [L] for "over 1500 systems" and weak correlation; 17% not confirmed | Search result (NREL/JA-5K00-92873, Prog. Photovolt. 33(9) 1012-1023): "over 1500 systems across Puerto Rico and the US Virgin Islands"; "weak correlation between hurricane wind gust speed and percent site damage". The 17% was not found. Wiley page 403 |

### 1b. Question 6: tornado and downburst

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 28 | No component-level damage ratio or repair cost published for a tornado or downburst on a utility PV plant | [I] | Absence; nothing found in the sources read |
| 29 | Lake Placid (Duke), EF-2, 111-135 mph; modules stripped from trackers in the western quadrant, rest intact | [S] (fetch) | https://www.pv-magazine.com/2024/10/17/tornado-rips-through-solar-farm-in-florida/ : "EF-2, with winds of 111 to 135 mph" (local weather reports); damage "limited to the westernmost quadrant"; modules "ripped from single-axis trackers". The report said the pv magazine pages would not open; this one did |
| 30 | Date 9 October 2024 | not confirmed | The page gives its own date (17 October 2024) and says the tornado came before Milton's landfall; no 9 October date there |
| 31 | 45 MWac, about 180,000 modules, built for about USD 60.6 million | [S] for 45 MW and USD 60.6 million; not confirmed for 180,000 | "45 MW grid connection capacity, supported by 63.2 MW of solar panels"; cost "approximately $60.6 million" (2019 documents). The 180,000 count is not on the page (a blog gave it in search) |
| 32 | SynMax: 74 plants (5,098.5 MW) in Milton's footprint; visible damage at two, Lake Placid and FPL Cavendish (74.5 MW), both tornadoes | [S] (fetch) | https://blog.synmax.com/vulcan-exclusive/hurricane-milton-impact-solar-analysis : "A total of 74 solar plants (5,098.5 MW) were located in areas impacted by Hurricane Milton"; "Both instances of damage were attributed to direct impacts from tornadoes" |
| 33 | IEA: tornado winds destroy any PV in the path; straight-line winds of 80-100 km/h have damaged fixed and tracker plants | [S] | "will destroy any PV systems in their path"; "straight-line winds in the 80 to 100 km/h (22 to 28 m/s) range ... have inflicted damage on multiple fixed-tilt and single-axis tracker systems". It also gives tornado wind speeds "160 to 480 km/h (ca. 44 to 133 m/s)" |
| 34 | Texas derecho above 100 mph: 20% of modules shattered, USD 30 million on USD 150 million insured value, output down 40% for three months; undated and unnamed | [S] (fetch) | https://descartesunderwriting.com/case-studies/how-texas-solar-plant-used-parametric-insurance-protect-against-straight-line-wind : "straight-line winds exceeding 100 mph"; "shattered 20% of the solar panels"; "$30 million"; "$150 million total insured value"; "40% for three months". Page says only "a spring derecho" and "a Nextpower client". 30/150 = 0.20 [I] |
| 35 | Only published inverter or collection item: one transformer oil gauge broken by debris at Old 300 | [S] | Poster: "Oil gauge damaged on one MVT, causing inverter skid shutdown". URL https://www.sandia.gov/app/uploads/sites/243/dlm_uploads/2025/05/52_PVPMC_Poster_Weaver_VDEAmericas.pdf. "Only published item" is an absence claim |

### 1c. Question 7: hail on stowed modules in wind

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 36 | Fort Bend, 15 March 2024 about 5 pm, gusts to 51 mph, radar hail 30-75 mm; 16 March about 2:30 am, gusts to 31 mph, hail to 100 mm | [S] | Poster: storm 5:00-6:30 pm CDT, "Max wind speed at site 51 mph"; 2:30-3:30 am, 31 mph. VDE article (fetch, https://www.vde.com/en/vde-americas/newsroom/250115-pvmagazine-two-part-hail-article): "gusts up to 51 mph" and "gusts up to 31 mph", hail "exceeding 100 mm in some areas" |
| 37 | Cutlass I (40-50 then 50-75 mm), Cutlass II (50-75 mm), Old 300 (75-100 mm); no damage at the first two | [S] | Poster table: Old 300 30-40 mm then 75-100 mm; Cutlass I 40-50 then 50-75; Cutlass II 50-75 then 30-40. Cutlass I "No hail damage reported"; Cutlass II same |
| 38 | Old 300 lost about 40 modules on a row kept from stowing by a pre-existing motor fault; fewer than 10 to debris | [S] | Poster: "Hail damage limited to ~40 modules on a non-stowed tracker (motor fault predated storm)"; "<10 modules damaged due to wind-blown objects" |
| 39 | All three had 2.0/2.0 mm glass on Array trackers | [S] (fetch) | VDE article: "2-mm glass-on-2-mm glass modules" on Array Technologies trackers in 52 degree hail stow. kWh SRA p. 10 agrees (note 1 #7) |
| 40 | Fighting Jays 75 to over 100 mm, severe damage, no public detail on stow or loss | [S] in part | Poster: Fighting Jays 50-75 mm on 15 March and ">100 mm" on 16 March; "Severe hail damage (no public details available)". The report's "75 to over 100" differs from the poster's 50-75 and >100 |
| 41 | VDE notes radar tends to overestimate hail size at the ground | [S] | kWh SRA 2025 (https://kwhanalytics.com/wp-content/uploads/2025/06/Solar-Risk-Assessment-2025.pdf): "to overestimate ground-level hail size". The VDE article does not say it |
| 42 | No field measurement of hail impact angle on stowed modules | [I] | Absence. The poster states "Tracker stow direction relative to wind direction unknown" for all four sites [S] |
| 43 | kWh/GroundWork: elastic model underestimates delivered energy by up to 69% at 75 degrees | [S] | kWh SRA p. 11: "up to 69% at 75°" (as in note 1 #7) |
| 44 | 2 mm glass into a 40 mph wind at 75 degrees, 7.5 cm hail: about 36% breakage elastic, about 84% corrected | [S] | "a 2mm glass module has approximately a 36% chance of breakage at 7.5cm hail under 40mph winds when stowing at 75°"; "84%"; "this analysis uses an into-the-wind" stow |
| 45 | Arithmetic: 50 mm hail at 32 m/s in a 51 mph gust falls 35 degrees off vertical; normal fraction cos2(tilt - 35) = 0.91 at 52, 0.59 at 75; away 0.003 at 52 | [I] | Checked: 51 mph = 22.8 m/s, atan(22.8/32) = 35.4 degrees; cos2(17) = 0.914; cos2(40) = 0.587; cos2(87) = 0.003. Arithmetic holds; the 32 m/s fall speed is the report's assumption (terminal speed was not looked up) |
| 46 | VDE memo: stow at maximum tilt (50-75 degrees), facing away from wind if possible, avoid passing through flat, hail stow over wind stow where the maker allows; maker's wind rules may take precedence | [S] | https://vde.com/resource/blob/2302740/4deff2e307bc9e60c300db76ec070b51/hail-stow-tech-memo-pdf-data.pdf : "maximum tilt angle (i.e., 50–75°)"; "hail stow should take precedence over wind stow" "Where the tracker manufacturer allows"; "the tracker manufacturer's wind stow guidelines may take precedence". The memo also says: if away from the wind is impractical, "stow PV modules at a maximum tilt angle facing into the wind" |
| 47 | VDE's Fort Bend guidance: tracker must hold 67 mph in hail stow | [S] (fetch) | VDE article: "a tracker must be able to withstand 67-mph winds, after applying a safety factor, in hail stow position to resist 55- to 65-mm hail" (agrees with note 1 #8; a county co-probability example) |
| 48 | GameChange and CPP state a tracker cannot be nose-down into wind and turned away from hail at once | not confirmed | GameChange deck blocked (403); the CPP document was not identified; Rohr 2015 does not say it |
| 49 | Array now offers 77 degree stow | not confirmed | Not in the VDE article (it says 52 degrees); the Nextracker e-book gives 75 degrees (Nextracker, not Array). No trade-press source cited |
| 50 | West Texas case under 0.02% damage across 452 MW with automated stow | not confirmed | Not in kWh SRA 2025 (no "452" in the text); no source cited |

### 1d. Question 8: lab against field breakage

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 51 | Kiwa PVEL 2.0/2.0 mm: 61% at 45 mm, 43% at 40 mm (2026) | [S] (fetch) | https://www.scorecard.pvel.com/hail-stress-sequence (2026): "43% of modules with this glass thickness break from 40 mm hail"; 61% at 45 mm |
| 52 | 2.0/2.0 mm: 89% at 50 mm | [S] (fetch) | https://2024modulescorecard.pvel.com/hail-stress-sequence/ : "a breakage rate of 89% with 50 mm hail" (2024 edition, different sample from 2026) |
| 53 | 2.0/2.0 mm: 18% at 35 mm; 57% at 40 mm (2023) | not confirmed | Neither page states a 35 mm rate; the 40 mm rate on the pages is 43% (2026). The 2023 value was not found. The page values at 35, 40 and 45 mm are in a chart image |
| 54 | 3.2 mm tempered/backsheet 39-40% at 50 mm | [S] (fetch) | 2024 scorecard: "compared to 40% for glass//backsheet modules". The "39" was not seen |
| 55 | Thicker pooled (3.2/BS, 2.5/2.5, 3.2/2.0): 7% at 45 mm, some breakage at 50 mm | [S] (fetch) | 2026: "7% of thicker glass modules break from 45 mm hail"; "all three alternative designs did have some modules experiencing breakage with 50 mm hail" |
| 56 | 2.5/2.5 mm: 0 of 3 BOMs at 50 mm (2024) | [S] (fetch) | 2024 scorecard: three BOMs "showed no glass breakage with 50 mm hail" |
| 57 | Lab method: 11 shots at normal incidence aimed at corners and edges | [S] in part | PV Tech (fetch, https://www.pv-tech.org/breaking-it-down-kiwa-pvel-expands-test-to-failure-methods-for-assessing-module-breakage-risk/): the 11 locations belong to the earlier HSS (IEC 61215-2); the newer Hail-TTF uses "six hail shots per module" at each diameter, aimed at edge, corner and junction-box areas. Which method produced the 2023-2026 percentages was not established. "Normal incidence" is not stated |
| 58 | DuraMAT Hail Forensics Database announced, no numbers released | [S] | kWh SRA: "crowd-sourced hail data repository, the NREL DuraMAT Hail Forensics Database". "No numbers released" is an absence claim |
| 59 | Dutch data, 23 June 2016: 249 claims, damage near 3 cm, 19.8% of panels per claim at 3 cm, 22% at 4-5 cm, flat roofs 18.1% against pitched 12.6% (Teule 2019) | not confirmed | https://core.ac.uk/download/387931501.pdf returned HTTP 403; search found no secondary text. Open on CORE in a browser, probably; try from another machine |
| 60 | Austin, September 2023: about 5.5% of 11,300 sites damaged, consistent damage at 60 mm and above (Perry 2025) | [L] for 11,300 and 60 mm; 5.5% not confirmed | Search result: "over 11,300 systems following a catastrophic hailstorm in Austin"; "for hail of 60 mm or larger, consistent hail damage" "regardless of system configuration". 5.5% not seen |
| 61 | Midway 2019: over 400,000 of about 685,000 modules | [L] | Search: "more than 400,000 of the plant's 685,000" modules (another source says about 680,000); event is May 2019, Midland, 178 MW. Not opened |

### 1e. Question 9: hail classes and breakage by diameter

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 62 | IEC 61215-2 MQT 17: 11 impacts of a 25 mm ball at 23 m/s (about 2 J) | [L] | Secondary pages (sinovoltaics fetch: "25 mm diameter ice balls launched at 23.0 m/s"; SUPSI listing 23 m/s, 7.53 g; Meyer Burger "11 standardized locations"). The standard was not opened. 0.5 x 0.00753 x 23^2 = 1.99 J [I] |
| 63 | Optional sizes to 75 mm at 39.5 m/s; energies 7.7, 20.7, 46, 89, 158 J at 35-75 mm | not confirmed | The table is an image on the pages found; 39.5 m/s not seen. With ice at 0.9 g/cm3, 75 mm at 39.5 m/s gives 155 J [I], close to 158 J; the intermediate speeds were not checked |
| 64 | IEC TS 63397:2022: hail after 200 h damp heat, before cyclic load, thermal cycling, humidity freeze; at least two samples per diameter plus a reference; diameter table not visible | [S] | Preview (https://cdn.standards.iteh.ai/samples/105290/4027ca2e86b043dd8b9241f2c711d20b/IEC-TS-63397-2022.pdf): "modules are initially exposed to 200 h of damp heat ... before the first hail exposure"; "at least two samples shall be tested"; post-hail MQT 20, 11, 12 listed in the contents. The preview does not show the diameter table, as the report said |
| 65 | FM 4478 (March 2025): Class 2, 3, 4 and VSH; VSH at 72-79 J per impact with a Class 4 ice ball | [S] | https://www.fmapprovals.com/-/media/Feature/Approval-Standards/4478-pdf.pdf : "Hail Damage Rating, Class 2, 3, 4 or VSH"; "Class 4 size ice ball ... between 53 – 58 ft-lb (72 – 79 J) for each impact". Date line "March 2025". Standard covers roof-mounted rigid modules |
| 66 | A Class 4 ball is 2 in (51 mm) | not confirmed | Not in FM 4478; defined in ANSI/FM 4473, not opened. The report said "from memory" |
| 67 | FM 4480 (February 2025, ground mount): floor of 6 ft-lb (about 8 J), impacts equal to 15% of cell count | [S] | https://www.fmapprovals.com/-/media/Feature/Approval-Standards/4480-pdf.pdf : "minimum rating required for certification is a kinetic energy of 6 ft-lbs (+10% allowable)"; "number of hail impact shall be 15% of the number cells". 6 ft-lb = 8.1 J [I] |
| 68 | FM 4480 requires three modules | not confirmed | No sample count of three in the hail section; sample numbers are left to the certification agency (section 2.3) |
| 69 | UL 2218 is a steel-ball roofing standard, not used for PV modules | not confirmed | Not opened |
| 70 | Sandia (Digregorio 2024): negligible damage at or below 20 J, glass-glass cracking near 25 J, glass-backsheet near 40 J | [L] | Sandia publication listing (abstract): impacts of 20 J or less "negligible damage"; thinner glass in glass/glass cracked at lower energy; 25 J and 40 J per a secondary article. Full paper not opened; both module types cracked at lower energy at edges |
| 71 | RETC and VDE: 3.2 mm tempered over backsheet about twice as resilient as 2.0/2.0 at 50% breakage | not confirmed | Not found in text; chart values |
| 72 | Erthos/VDE: at 112 J, 100% for 2.0/2.0, 57% for 3.2/backsheet, about 10% for 4.0/2.0 (30 modules) | [S] (vendor) | Erthos white paper (https://projectbravo.erthos.com/whitepapers/wp-hail): "approximately 10% probability of glass breakage at 112 joules"; "57% ... 3.2 mm front glass / backsheet"; "100% ... 2.0 mm / 2.0 mm"; "Thirty samples of Erthos 4.0 mm/2.0 mm". Vendor paper; VDE/RETC method |
| 73 | kWh: 3.2/2.0 glass-glass withstands up to 1.7 times the front-glass energy of 3.2/backsheet | [S] | kWh SRA p. 11: "withstanding around 1.7x more impact energy than a 3.2mm glass/polymer backsheet module" (preliminary, GroundWork; note 1 #7) |
| 74 | A 2026 review: 2.8 and 3 mm glass break at 45 mm, 4 mm survives | not confirmed | The report could not open it either; no source named |

## 2. Against the two earlier notes

- **Agrees.** kWh/GroundWork 69%, 36% to 84% (note 1 #7, also now in the report as 36% against 84%, correctly not a "48% relative rise"); the 67 mph hail-stow example (note 1 #8); Fort Bend 52 degrees, Old 300 motor fault and debris (note 1 #7). Rohr 2015 appears in the wind spec as [L]; it is [S] here.
- **Adds.** (a) IEA T13-33 gives two field failures of 2P trackers at gusts of 21-22 m/s; (b) Zaracho 2025 is the only source of onset against tilt with a numeric check (Ured <= 4) and the result that onset is simultaneous across rows; (c) sensor-based stow thresholds (Sandia), Array's recorded rows (68-80 mph), Nextracker's 40 degrees/min and 2-minute stow; (d) Kiwa PVEL breakage points (45 mm 61%, 40 mm 43%, 50 mm 89%); (e) FM 4478/4480 energies; (f) Lake Placid and SynMax tornado facts; (g) the Descartes whole-plant ratio 0.20.
- **Contradicts.** Nothing in either note. Note 2 (tornado paths) is not touched. One refinement for note 1 #7: the report says "VDE notes radar overestimates hail", but the statement is in the kWh SRA, not in the VDE article.
- **Report's wording against its sources.** "Released" for Array (row 18); the 2.0/2.0 numbers at 35 mm (row 53); "11 shots" for the test behind the figures (row 57); Fighting Jays sizes (row 40); the report says pv magazine pages would not open (they did).

## 3. Proposed changes (proposals only; no requirement or spec is edited)

### 3a. Wind spec placeholders (`requirements-wind-impact-v0.md` on branch wind)

| Placeholder (v0 value) | Replacement from the report | Source, tag | Note |
| --- | --- | --- | --- |
| `theta` stowed 1P 55 (45-70) m/s | none | none exists: critical gust at a stowed tilt is not published (row 22). Context only: Zaracho, no instability above 25 degrees in the tunnel [S] (row 4); VDE 67 mph = 30 m/s must be survivable in hail stow (a design check, not a median) [S] (row 47) | Keep [P]. Optionally say the range's lower bound (45) is above the 30 m/s check |
| `theta` stowed 2P 50 (40-65) | none | as above | Keep [P] |
| `theta` flat 1P 40 (30-50) | 40 becomes an upper bound for unsheltered flat trackers, not a median; no 1P-specific value | Rohr 2015 [S] (rows 1-3) | Upgrade the spec's tag from [L] to [S]; word as "below 40 m/s at panel height, 3 s". Valentin 16.7 m/s at 0 degrees [L] (row 10, tracker type not known) is one more low case |
| `theta` flat 2P 36 (28-45) | extend the low end to about 21 m/s, or add a field-failure marker at 21-22 m/s | IEA T13-33, Oakey 2 (21 m/s) and Lamar County (22 m/s), both 2P [S] (rows 11-12) | Two failures below the range's lower bound of 28 (v0 gives D = 0.000-0.001 at 22 m/s [I]). Single events, no denominators, gust height not stated in IEA. A median cannot be set from them; the range and a sensitivity can |
| Height of `theta` | state that Rohr's 40 m/s is a gust at panel height (the spec's input is 3 s, 10 m, open terrain) | Rohr 2015 [S] (row 1) | A conversion is not computed here; do not apply one without a stated profile |
| `beta` 0.15 ("spread across rows") | none; and the reason given is not supported for flat stow | Zaracho: onset "simultaneously across rows" [S] (row 5) | Spread from array position is not what the lab sees; the spread comes from design, hardware and site. Keep 0.15 [P]; change the stated reason |
| `p_stow` 0.8 | none | Sandia: only exterior row 1 stowed at 58 mph, rows 2-8 did not (a passive design) [S] (row 15); SEPA "a quarter of rows could not stow" not confirmed (row 14) | Not a value for sensor-based trackers. Nextracker 2-minute stow [S] (row 20) bears on lead time (hail V4 below) |
| `c` consequence share 0.55 | none | Descartes: 20% of modules shattered, loss/insured value = 0.20 [S, vendor] (row 34) | Cross-check, not a value: with defaults at 100 mph (44.7 m/s) the v0 curves give D = 0.13 (1P) and 0.21 (2P) [I]. Same order as 0.20 (one undated, unnamed vendor case, "exceeding 100 mph") |
| Fixed tilt `theta` 60 (50-70) | none | IEA: 80-100 km/h (22-28 m/s) winds damaged fixed-tilt plants [S] (row 33); Elsworth gust-not-predictive [not confirmed] | Cross-check only; the low-speed damage is again below the range. Keep [P] |
| Tornado `r(EF)` 0.02/0.15/0.4/0.8/1/1 | none | none exists (row 28). Lake Placid EF-2: stripped modules in the western quadrant only, plant otherwise intact, no cost [S] (row 29); 2 of 74 plants damaged in Milton, both by tornadoes [S] (row 32); IEA: tornado winds "will destroy any PV systems in their path" [S] (row 33) | Supports r high for EF3+ and a swath-only effect (spec's `share`); does not check 0.4 at EF2 |

Other wind proposals:

- Add the 2P field failures (rows 11-12) to the "what the review adds" paragraph as the two lowest-speed observations, with the caveat above.
- J3 and Stage J: add Zaracho's check Ured = U/(f b) <= 4 as an optional screening test (needs natural frequency and chord per tracker, not available for the plants), [S] (row 6).
- The spec's remark that studies "disagree whether 0 degrees is weakest or strongest": in Zaracho and Cardenas-Rondon, 0 degrees goes unstable at a higher speed than 5-20 degrees but "is not exempt" [S] (row 4), [L] (row 8). Say so; do not call it a conflict until the SJTU and ISES papers are opened.

### 3b. Hail v1 requirements V1-V7 (`requirements-hail-wind-v2.md`)

| ID | Proposal | Reason | Evidence |
| --- | --- | --- | --- |
| V1 | Anchor the lab classes with Kiwa PVEL points: 2.0/2.0 mm 43% at 40 mm and 61% at 45 mm (2026), 89% at 50 mm (2024); 3.2/backsheet 40% at 50 mm; pooled thicker glass 7% at 45 mm; 2.5/2.5 0 of 3 BOMs at 50 mm. Add a second basis in energy: Erthos/VDE at 112 J, 100/57/10% for 2.0/2.0, 3.2/backsheet, 4.0/2.0 | The classes get measured points, not only the v0 tables | [S] rows 51, 52, 54-56, 72. Do not use 18% at 35 mm or 57% at 40 mm (2023): not confirmed (row 53). Different editions and samples; Erthos is a vendor paper |
| V1 | Add FM 4478 VSH (72-79 J, Class 4 ball) and FM 4480 (floor of 8 J) as energy references only | Standards give rating energies, not breakage | [S] rows 65, 67; ball diameter not confirmed (row 66) |
| V2 | Keep "up to 69% at 75 degrees" and 36% to 84% in percentage points; add: the example is into-the-wind stow, 40 mph, 7.5 cm, from sensor tests, not module tests | Report restates the point correctly | [S] rows 43, 44 |
| V3 | Wind-driven impact angle: add the elastic-rule geometry as an illustration, not a parameter, and state that no field impact-angle measurement exists and that stow direction relative to wind was unknown at all four Fort Bend sites | Arithmetic checks, but fall speed of the stones was assumed | [I] row 45; [S] row 42 (poster) |
| V4 | `p_stow` factors: lead time: Nextracker stow in 2 minutes or less at up to 40 degrees/min [S] (row 20); Fort Bend warning about 1.5 h (note 1 #7); sensor strategies stow within minutes of 21-37 mph winds [S] (rows 15-16); actuation failure: one motor fault in about 3 sites, Old 300 (about 40 modules unstowed) [S] (row 38). Nothing gives a probability | Ranges for the factors, no values | none for a numeric `p_stow`; keep [P] |
| V5 | Keep 1.7x; mark it preliminary (GroundWork) | Already so in V5 | [S] row 73 |
| V6 | Cross-check list: Fort Bend sites A-C [S]; 2.0/2.0 stowed at 52 degrees took radar-estimated 40-100 mm with no hail breakage against 61-89% lab breakage at 45-50 mm [S] rows 36-39, 52, 51; Perry "consistent damage at 60 mm and above" stays [L] (row 60). Remove "Austin 5.5%" and Teule figures until read | Lab-field gap is the point of the cross-check | [S]/[L]/not confirmed as stated |
| V6 | Add Midway 2019 (400,000 of 685,000 modules) as an unstowed extreme [L] (row 61), when source is read | A high-damage anchor | [L] |
| V7 | No change | | |
| hail v0 `stow_tilt_deg` 60 ([P]; vendors 50-75) | keep 60; cite the range: 52 (Array passive/Fort Bend), 60 and 75 (Nextracker), "50-75" (VDE memo) | Gives the range a source | [S] rows 15, 20, 39, 46 |
| hail v0 `p_stow` 0.8, `module_cost_share` 0.40 | none | none in the report | |

### 3c. Stow requirements J1-J4, CA1, M1

| ID | Proposal | Reason | Evidence |
| --- | --- | --- | --- |
| J1 | No change | Report is silent on the joint event | |
| J2 | Add the VDE memo's rules: away from wind when possible, otherwise into the wind at maximum tilt; avoid crossing flat ahead of a fast front; hail stow over wind stow only where the maker allows. Note VDE gives no wind speed above which wind stow must win | Rule wording | [S] row 46 |
| J3 | Critical speed by tilt and tracker type stays [P]. Add: lowest onset at 5-20 degrees, 0 degrees "not exempt", stable above 25 degrees in the tunnel; stow trigger speeds exist for sensor strategies (peak 30-37 mph, average 21-26 mph) and passive clutch (36-150 mph exterior, observed 58 mph) | These fix the stow trigger side of the joint damage rule | [S] rows 4, 15, 16 |
| J4 | Keep 67 mph as a check. Add: it is for 55-65 mm hail and a county-level co-probability, and 30 m/s is far below the wind spec's stowed median (55 / 50 m/s) | Consistency check | [S] row 47 |
| CA1 | No change | No component value shares published | none |
| M1 | Measures: add stow to 75 degrees (Nextracker Hail Pro-75: "in lab tests, 75° stowing achieved >90% panel glass survivability against 3” ice balls", vendor claim), and thicker front glass (Kiwa, Erthos). Do not add "Array 77 degrees" (not confirmed). Measure costs stay absent | Measures with a source | [S] vendor rows 20, 55, 72; row 49 not confirmed |

## 4. Not covered

Elsworth 2024 (NREL host unreachable from this machine), Teule 2019, GameChange deck, SEPA, RMI, Perry 2025 body,
Martinez-Garcia 2021, Enshaei 2023, the 2026 hail review, ANSI/FM 4473, IEC 61215-2 itself, the Kiwa PVEL 2023 edition,
and the Nextracker datasheet: these should be read by someone with access. The report's absence claims ("no fragility
curve", "no tornado damage ratio", "no impact-angle measurement") cannot be proved by a check; none of the sources read
here contradicts them.
