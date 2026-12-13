# Tornado and downburst damage to PV, and field against laboratory hail breakage: statements of Deep Research run 5 checked at their sources

Date: 2026-12-13. Checked by: Sonnet agent, for review.

Scope: the claims of `docs/research/deep-research/tx-tornado-fieldhail-run5-2026-12-13.md` (the report) that carry a
number, a date or a definition, in its TL;DR, Key Findings, event table, Q7 tables, caveats and summary table (follow-ups
to questions 6 to 8 of `docs/plan-wind-radar-components.md`). Format and tags follow `tx-costs-insurance-run4-checked.md`,
`pv-fragility-run2-checked.md` (run 2) and `tx-radar-run3-checked.md`. The report is kept unedited. Its own tags (P, P-sub,
S, I) are not used here; where the report said "read in primary" this note says whether that held.

Tags used per claim:

- **[S]** read in the primary text; a quote of at most 25 words (or the figure as read) and the URL are given.
- **[S] in part**: some of the claim is in the primary text, the rest is not; the row says which.
- **[L]** lead: not confirmed at its primary text. "Article read" means a trade-press or news article reporting someone else's figure was read; "blocked" means the site refused the fetch.
- **not confirmed** / **contradicted**: with what the source says.
- **[I]** inference: arithmetic or a reading of mine from [S] figures, shown with its inputs.

Method: PDFs were downloaded and read with `pdftotext` (NWS Tampa Bay summary, kWh SRA 2025 6.8 MB, Core Energy Works white
paper 2.3 MB, Rohr et al. 2015, Duke Energy Florida filing, NiSource 10-Q, FM 4478 03/2025, PNNL-33587); nothing over 20 MB,
nothing kept in the repository. Pages read through the fetch tool (which summarises) are marked "fetch". Blocked or failed:
Wiley and ScienceDirect (Perry 2025, Ceferino 2023: HTTP 403), the NWS Chicago final PNS (returns HTML, not the statement),
the NWS Chicago PNS product page (shows a later, unrelated statement), Basin and Range Watch (403), pv magazine USA 2025/01/08
(403 or timeout), the Highlands News-Sun article of Oct 2024 (429), S&P Global (403), KETK (403), SolarPower World GCube
article (403), NOAA Storm Events (redirect, not followed). Not opened at all: SPC tornado climatology, ASCE 7-22 Ch. 32,
SEAOC PV2, FM DS 7-106, IEC 61215-2 text, ANSI/FM 4473.

## Counts

**81 numbered claims checked: 35 [S], 10 [S] in part, 19 [L], 4 not confirmed, 4 contradicted, 5 [I] (mine), 4 not tested (absence claims).**

Contradicted: Lake Placid restoration "full repair took about 8-9 months" (the source gives a target, #8); the FPSC capacity factor of 15.9% as "near-normal output" (the fleet runs 28.8%, #9); "Desert Sunlight EF rating not published" (NWS Phoenix rated it preliminary EF0, #26); the Arapahoe County "EF1" that destroyed solar panels (the line is under the EF2 tornado, #28). Not confirmed: Duke "more than half of the site operable" (#6), SACE "generation resumed four days after Milton" (#7), the 14 ground-mount and 46 rooftop arrays in Ceferino 2023 (#37), the Austin MESH damage bins and 11,386 systems from Perry 2025 (#69). The report's own labels "read in primary" held for the NWS Tampa Bay survey, the SPC report, the WEC filing, Kiwa PVEL 2024, the CEW white paper, kWh SRA 2025 and the FEMP table; they did not hold for the NiSource 10-Q (it opens and was read here, upgrading it from an excerpt) and for the NWS Chicago statement (not readable). No claim was found in the report's own absence statements that a source read contradicts.

## Sources (short names used in the tables)

| Ref | Document and URL |
| --- | --- |
| TBW | NWS Tampa Bay, Hurricane Milton tornadoes summary: https://www.weather.gov/media/tbw/TropicalEventSummary/PSHTBW_2024AL14_Milton_Tornadoes.pdf |
| PVM-LP | pv magazine, 17 Oct 2024: https://www.pv-magazine.com/2024/10/17/tornado-rips-through-solar-farm-in-florida/ (fetch) |
| HNS | Highlands News-Sun, "Lake Placid solar farm on the mend", 29 Jan 2025: https://www.midfloridanewspapers.com/highlands_news-sun/lake-placid-solar-farm-on-the-mend/article_6f3001ba-d83a-11ef-861f-9fee749b117a.html (fetch) |
| FPSC | Duke Energy Florida SoBRA report, May 2025, filed 30 Jun 2025: https://www.floridapsc.com/pscfiles/library/filings/2025/05292-2025/05292-2025.pdf |
| LOT | NWS Chicago event page: https://www.weather.gov/lot/2026_03_10_Severe_Weather (fetch) |
| CBS | CBS Chicago: https://www.cbsnews.com/chicago/news/national-weather-service-confirms-12-tornadoes-on-march-10-2026/ (fetch) |
| NIS | NiSource 10-Q, 30 Jun 2026: https://s1.q4cdn.com/829981032/files/doc_financials/2026/q2/NiSource-2026-06-30-10Q-Final.pdf |
| SPC | SPC filtered wind reports 4 Mar 2025: https://www.spc.noaa.gov/climo/reports/250304_rpts_filtered_wind.csv |
| WEC | WEC Energy Group XBRL R75: https://www.sec.gov/Archives/edgar/data/783325/000078332526000087/R75.htm (fetch) |
| PSR | NWS Phoenix, 21 Apr 2015: https://www.weather.gov/psr/Apr212015 (fetch) |
| WIKI-OB | List of tornadoes in the outbreak of May 18-21, 2025: https://en.wikipedia.org/wiki/List_of_tornadoes_in_the_outbreak_of_May_18%E2%80%9321,_2025 (fetch) |
| ROHR | Rohr, Bourke, Banks, 14th ICWE 2015: https://www.cppwind.com/wp-content/uploads/2020/12/Torsional-Instability-of-Single-Axis-Solar-Tracking-Systems-Rohr-Bourke-Banks-2015.pdf |
| VAL | Valentin et al., Eng. Failure Analysis 135 (2022), abstract: https://upcommons.upc.edu/handle/2117/363426 (fetch) |
| PNNL | PNNL-33587 Fragility Functions Resource Report: https://www.pnnl.gov/main/publications/external/technical_reports/PNNL-33587.pdf |
| SRA25 | kWh Analytics Solar Risk Assessment 2025: https://kwhanalytics.com/wp-content/uploads/2025/06/Solar-Risk-Assessment-2025.pdf |
| VDE | VDE Americas, hail stow article: https://www.vde.com/en/vde-americas/newsroom/250115-pvmagazine-two-part-hail-article (fetch) |
| CEW | Core Energy Works, NREL PVRW 2020 white paper: https://coreenergyworks.com/wp-content/uploads/2021/06/COREEnergyWorks-NREL-PVRW-white-paper-20200529-1.pdf |
| PVEL | Kiwa PVEL 2024 scorecard, hail stress sequence: https://2024modulescorecard.pvel.com/hail-stress-sequence/ (fetch) |
| RETC | https://retc-ca.com/news/module-glass-impacts-hail-resiliency (fetch) |
| FEMP | https://www.energy.gov/cmei/femp/hail-damage-mitigation-pv-systems |
| FM4478 | FM Approvals 4478, 03/2025: https://www.fmapprovals.com/-/media/Feature/Approval-Standards/4478-pdf.pdf |
| PVU1202 | pv magazine USA, 2 Dec 2026 (Clearway): https://pv-magazine-usa.com/2026/12/02/automated-hail-stow-keeps-solar-damage-under-0-02-across-452-mw-in-west-texas-project/ (fetch) |
| OSTI | OSTI record of the Perry dataset: https://www.osti.gov/biblio/2562917 (fetch) |
| PERRY | Perry et al. 2025, via the search-result abstract (Wiley, NLR hub blocked): https://onlinelibrary.wiley.com/doi/full/10.1002/pip.70001 |

## 1. Claims, tagged

### 1a. Q6 Lake Placid, Highlands County, Florida

| # | Claim in the report | Tag | What the source says |
| --- | --- | --- | --- |
| 1 | NWS Tampa Bay: EF2, peak 130 mph, path 2.87 mi, max width 300 yd; the track crossed "a solar farm"; no separate rating at the plant | [S] | TBW: "Rating: EF2", "Estimated Peak Wind: 130 mph", "Path Length /statute/: 2.87 miles", "Path Width /maximum/: 300 yards"; path "across a solar farm". (Run 2 row 29 had "111-135 mph" from pv magazine, which is the EF2 class range; 130 mph is the survey's estimate.) The report's "2 Nov 2024" survey date was not checked |
| 2 | Date 9 Oct 2024 | [S] in part | TBW lists the Milton tornadoes; run 2 row 30 found no 9 October on the pv magazine page. The survey PDF is for Milton (landfall 9 Oct); the day is not stated for this tornado in the text read |
| 3 | 45 MW grid connection "supported by 63.2 MW of solar panels"; 18 MW battery; built for about $60.6 million | [S] | PVM-LP (fetch): "45 MW grid connection capacity, supported by 63.2 MW of solar panels"; "$60.6 million" (2019 documents); 18 MW battery added 2022 |
| 4 | Damage limited to the westernmost quadrant; modules "ripped from the single-axis trackers"; most trackers stayed standing | [S] in part | PVM-LP (fetch): damage "limited to the westernmost quadrant", modules ripped from trackers, "most of the plant appears intact". "Most trackers stayed standing" is the report's reading of footage |
| 5 | "Thousands" of 180,000 panels lost | [S] | HNS (fetch): "thousands of the plant's 180,000 solar panels". The 180,000 is not on the pv magazine page (run 2 row 31) |
| 6 | Duke: "more than half of the site was operable" within about two weeks | not confirmed | The phrase is not in HNS of 29 Jan 2025 (fetch). The second article (Oct 2024) returned HTTP 429 |
| 7 | SACE: generation resumed four days after Milton | not confirmed | Not found. A search for it returned only an S&P Global piece ("fleet largely bounces back", blocked) and nothing on a four-day restart for Lake Placid |
| 8 | Completion targeted for summer 2025; "full repair took about 8-9 months" | contradicted | HNS (fetch): crews "aiming for completion this summer", site "to be restored to 45 megawatts". That is a target stated in January 2025, not a completed repair. The 8-9 months is the report's arithmetic from the target |
| 9 | FPSC May 2025: 15.9% capacity factor "implies near-normal output by spring 2025" | contradicted | FPSC (May 2025 report): "LAKE PLACID 45.0 MW, 5,330 MWh, 15.9%". The nine other Duke solar plants read 19.9% to 33.3%, fleet total 28.8%. Lake Placid ran at about 55% of the fleet capacity factor 7 months after the storm, so output was not near normal (curtailment is possible; the filing does not say) |
| 10 | Share damaged "at most about 25%" from the quadrant description | [I] | The report's own inference; "westernmost quadrant" is in PVM-LP. It is an upper bound, not a measurement |

### 1b. Q6 Dunns Bridge, Indiana (10 March 2026)

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 11 | NWS Chicago confirms an EF1 tracking "from southwest of Wheatfield to near Dunns Bridge, IN" | [S] | LOT (fetch): "An EF-1 tornado that tracked from southwest of Wheatfield to near Dunns Bridge, IN" |
| 12 | Same supercell family: 12 tornadoes and a 6.6 inch hailstone in Kankakee | [S] | LOT (fetch): "family of 12 tornadoes"; "6.6 inches ... later confirmed as the Illinois state record" |
| 13 | PNS figures: peak 110 mph, path 10.45 mi, max width 900 yd; "continued to damage solar panel fields" | [L] | The NWS final PNS could not be read. CBS (fetch) gives 110 mph, 10.46 miles, 900 yards (10.46, not 10.45); CBS does not mention solar. The LOT page does not mention solar for this tornado either |
| 14 | NiSource Q2 2026 10-Q: $16.2M impairment on damaged Dunn's Bridge I assets, $3.5M cleanup deferred, $19.7M insurance receivable; only DB I named | [S] | NIS, notes to the statements: "we deferred $3.5 million of costs related to site cleanup and safety, and recorded a loss of $16.2 million to impair the assets damaged"; "insurance receivable of $19.7 million, inclusive of anticipated reimbursement for incurred cleanup costs". The report had only an excerpt |
| 15 | Dunns Bridge I is 265 MW | [S] | NIS: "Dunn's Bridge I, which have a nameplate capacity of ... 265 MW". Dunns Bridge II 435 MW plus 75 MW storage not checked |
| 16 | Damage ratio about 4-5% of $1.2-1.5/Wac x 265 MW = $320-400M | [I] | 16.2 / (265 MW x $1,300.56/kW, the code's value, = $344.7M) = 4.7%; / (x $1,450, LBNL ERCOT 2025) = 4.2%. With the receivable $19.7M: 5.7% and 5.1%. An impairment is a write-down of carrying value, not replacement cost, and the fraction of the plant inside the swath is not published |
| 17 | MW or modules damaged, restoration date not published | [S] | Not in NIS, LOT or CBS. (Absence; nothing found) |
| 18 | "2.4 million modules destroyed" (Report24, RedState, WUWT) is advocacy | not tested | Not opened; the report excludes it. Nothing here uses it |

### 1c. Q6 Samson, Desert Sunlight, others

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 19 | SPC report 4 Mar 2025 at 8 SW Deport (33.44 N, 95.40 W), magnitude "UNK": "major wind damage occurred to a solar panel farm near Cunningham" | [S] | SPC: "1200,UNK,8 SW Deport,Lamar,TX,33.44,-95.4,Social media video showed major wind damage occurred to a solar panel farm near Cunningham. (FWD)". 1200 is UTC. The report is a social-media video report, not a survey |
| 20 | Samson: 1,310 MW in five phases, $1.6 billion (Invenergy 2020) | [L] | Not opened |
| 21 | Local news: rows turned over, panels torn from mounts, fences flattened | [L] | KETK blocked (403); Yahoo copy not opened |
| 22 | WEC: impairment $8.8M in Q2 2025, raised to $12.0M in Q3 2025, plus $1.7M at Delilah in Q2 2026 | [S] | WEC (fetch): "Samson I and Delilah (combined)" $8.8 for the 3 months to 30 Jun 2025 and $12.0 to 30 Sep 2025; "Delilah Solar Energy LLC $1.7" to 30 Jun 2026. Also: Samson I alone shows a $2.8M impairment and a $2.8M insurance receivable (Jun 2025). The period mapping is from table layout |
| 23 | WEC owns 90% of Samson I (250 MW) and Delilah I (300 MW) | [L] | Neither share nor MW is on R75 (fetch); not opened elsewhere |
| 24 | This site is about 0.6 degrees east of the focus box | [S] | 95.40 W against the box edge at 96 W (`implementation-plan-hail-wind-v2.md`: 32-34.5 N, 96-101 W): 0.6 degrees |
| 25 | Desert Sunlight tornado April 2015; BLM said 154,843 modules damaged (personal communication to a watchdog site) | [L] | The watchdog page is blocked (403); the count was not seen |
| 26 | Desert Sunlight tornado: "EF rating, gust, cost, restoration not published in what I found" | contradicted | PSR (fetch): "WE HAVE SET A PRELIMINARY STRENGTH OF EF0 TO THIS TORNADO"; "caused minor damage at a nearby solar facility"; the site "REPORTED NUMEROUS INSTANCES OF BROKEN WINDOWS AND DESTROYED SOLAR PANELS DUE TO ROCKS BEING BLOWN INSIDE OF THE TORNADO". Date 21 April 2015, NWS Phoenix. Not published there: wind speed, path size |
| 27 | 154,843 is 1.76% of 8.8 million modules | [I] | 154,843 / 8,800,000 = 1.76%. The 8.8 million (NASA JPL, pv magazine USA 2017) was not opened; a search summary says only "more than eight million" modules |
| 28 | Arapahoe Co., CO, EF1, 18 May 2025: "destroyed multiple solar panels" | contradicted | WIKI-OB (fetch): the line "This tornado destroyed multiple solar panels and lifted and rolled a pickup truck over 100 yards" belongs to the EF2 tornado west of Bennett (Arapahoe and Adams counties, 19:30-19:46 UTC). The EF1 southwest of Bennett has barn and tree damage only |
| 29 | Old 300, Fort Bend, March 2024: minor damage from wind-blown objects, gusts to 51 mph, hail on about 40 modules that failed to stow | [S] | VDE (fetch): "minor damage from wind-blown objects and a tracker motor issue that left about 40 modules unstowed". 51 mph is a storm figure for "the project areas", not Old 300 alone. Run 2 rows 36 and 38 (poster): "~40 modules ... motor fault", "<10 modules" to debris |
| 30 | Derecho of 10 Aug 2020: gusts up to 126 mph, no documented utility PV damage found | [S] in part | Wikipedia: measured peak gust 126 mph at Atkins, Iowa. The absence of PV damage is not testable here |
| 31 | Porth Wen 50 MW, Storm Darragh Dec 2024 (synoptic) | [L] | Not opened |
| 32 | No public source reports inverter, collection or substation damage from a tornado or downburst at a utility plant; no ERCOT, PUCT, NERC or EIA filing found | not tested | Absence. Run 2 row 35 found one MV transformer oil gauge broken by debris at Old 300 (hail event, not a tornado); the claim stands as stated |

### 1d. Q6 Tracker aeroelastic failure, fragility models, codes

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 33 | CPP (Rohr, Bourke, Banks 2015): trackers twisted more than 20 degrees in the field; unsheltered trackers "can expect issues with torsional galloping at wind speeds below 40 m/s if stowed flat" | [S] | ROHR: "the tracker was twisting back and forth more than 20°"; "most trackers which are not sheltered from the wind can expect issues with torsional galloping at wind speeds below 40 m/s if stowed flat"; the speed "should be considered as gust speeds (at panel height) of a duration of 3 seconds". Agrees with run 2 rows 1-3 |
| 34 | CPP ICWE 2023: "A significant number of SAT failures in the field have been attributed to torsional instability" | [L] | Not opened |
| 35 | Valentin et al. 2022: forensic FEM of a collapsed tracker; torsional galloping at 0 degrees tilt in high wind | [S] | VAL (fetch, abstract): "cause of the failure was torsional galloping", "high speed winds and with a tilt angle ... of 0 degrees" |
| 36 | kWh 2025: "Severe winds cause losses through torsional galloping or liberated modules" | [S] | SRA25 p. 5-6 bullet: "Severe winds cause losses through torsional galloping or liberated modules" |
| 37 | Ceferino, Lin and Xi 2023: lognormal curves fitted to 14 ground-mounted arrays and 46 rooftop systems after Irma, Maria, Dorian | not confirmed | Abstract (search result): fragility for "rooftop and ground-mounted panels" calibrated on Irma, Maria and Dorian; the counts 14 and 46 are not in it. Paper blocked |
| 38 | Ground-mount posterior median about 10% above the prior; panels "perform below the code requirements" | [S] in part | Search-result abstract: "panels perform below the code requirements"; strength increase by a factor of two "still cannot meet" the code reliability. The 10% is not in it [L] |
| 39 | PNNL-33587 compiles grid fragility functions including the Ceferino PV curve | [S] | PNNL section 4.3: "Ceferino et al. ... lognormal shape"; "fragility function was developed for rooftop solar panels but can be applied to ground-mounted panels"; "intensity measure used is wind speed expressed in 3-second gust speed" |
| 40 | No published fragility or damage-state model exists for PV under tornado or downburst loading | not tested | Absence; nothing in the sources read contradicts it (run 2 row 28 says the same) |
| 41 | FM DS 1-15 (April 2026): safety factors 2.0 and 1.6 | [L] | Not opened (roof-mounted data sheet in any case) |
| 42 | ASCE 7-22 Chapter 32 applies to Risk Category III and IV only | [L] | Not retrieved; the report itself marks it unverified |
| 43 | VDE: hail stow should override wind stow during active alerts; Fort Bend tracker needs 67 mph with safety factor in hail stow for 55-65 mm hail | [S] | VDE (fetch): "hail stow override wind stow during active hail alerts"; "withstand 67-mph winds, after applying a safety factor ... to resist 55- to 65-mm hail". Run 2 rows 46-47 |

### 1e. Q7 Laboratory

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 44 | Kiwa PVEL 2024: breakage at 50 mm 89% for 2.0 mm heat-strengthened glass//glass against 40% for 3.2 mm tempered glass//backsheet; 290 modules | [S] | PVEL (fetch): "89% for 2.0 mm heat-strengthened glass//glass ... versus 40% for 3.2 mm fully tempered glass//backsheet"; "290 modules". Run 2 rows 52 and 54 |
| 45 | In 40% of broken glass//glass modules only the rear glass broke; three 2.5/2.5 BOMs showed no breakage at 50 mm; no hail-related power loss above 3% | [S] | PVEL (fetch): "Only the rear glass broke on 40%"; "Three BOMs showed no glass breakage with 50 mm hail"; "No hail-related power degradation > 3%". SRA 2024 (run 4 note) also: no module lost over 3% |
| 46 | Earlier PVEL statements ">85%" vs "<35%" and "89% vs 34%" | [L] | Not opened (careers.kiwa.com, pv-tech, commercialsolarguy). Different editions |
| 47 | RETC HDT: 3.2 mm tempered front glass over a backsheet is "approximately twice as resilient" as dual-glass 2.0 mm heat-strengthened, at the kinetic energy of 50% breakage probability | [S] | RETC (fetch): "PV modules with 3.2 mm tempered front glass over a polymer backsheet are approximately twice as resilient to impact", compared at the kinetic energy where breakage odds reach 50%. Run 4 note claim 80 (was [L]) is now [S] |
| 48 | IEC 61215-2: 25 mm ice ball, 7.53-7.54 g, 23.0 m/s, 11 locations, 5% Pmax; about 2.0 J | [S] | FEMP: "11 ice-ball strikes at 51 mph of 25 mm diameter"; table 25 mm 7.54 g 23 m/s. 0.5 x 0.00754 x 23^2 = 2.0 J [I] |
| 49 | IEC optional sizes 35/45/55/65/76 mm: 20.7/43.9/80.2/132/203 g at 27.2/30.7/33.9/36.7/39.5 m/s; KE 7.7/20.7/46.1/88.9/158 J | [S] | FEMP table gives masses and speeds exactly as listed; the energies are arithmetic and check [I] (7.7, 20.7, 46.1, 88.9, 158 J) |
| 50 | Kiwa PVEL HSS: 2 modules per size step; 2.0/2.0 starts at 40 mm and glass//backsheet at 50 mm; 35-55 mm | [S] in part | PVEL (fetch): hail range "35 to 55 mm"; the start sizes and the 2 modules per step were not on the page (run 2 note: 11 shots) |
| 51 | FM 4478 VSH: Class 4 ball at higher speed, KE 72-79 J; no cracking under 10x magnification | [S] | FM4478 4.4.1: "VSH ... Class 4 size ice ball with an increased speed ... between 53-58 ft-lb (72-79 J)"; "no signs of cracking or splitting ... under 10X magnification" |
| 52 | FM 4478 Class 3 = 1.75 in (44 mm), Class 4 = 2 in (50 mm); DS 1-15 Class 3 or 4 for severe-hail areas | [L] | Diameters belong to ANSI/FM 4473, not opened; 4478 sets "Class 2 minimum" for certification |
| 53 | PVEL quoted: 31.4 J comparable to a 77 mm stone at 30 degrees; "a lab-made 50 mm ice ball is comparable to a natural hailstone as large as 100 mm" | [L] | Secondary (commercialsolarguy), not opened |
| 54 | CEW uses ice density 870 kg/m3, C_d 0.5 | [S] | CEW: "density of ice (870 kg/m3)"; "drag coefficient, for a slightly rough sphere 0.5" |

### 1f. Q7 Field

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 55 | Fort Bend 15-16 Mar 2024, sites A, B, C: all 2.0/2.0 mm glass-glass on Array trackers, 52 degree stow | [S] | SRA25 p. 9: "All hail stow angles were 52° and all projects have 2.0-mm/2.0-mm dual glass panels"; "Array Technologies" thanked in the footnote |
| 56 | MESH: 40-50 mm (A), 50-75 mm (B), 75-100 mm (C) | [S] | SRA25: Site A "radar-estimated 40-50 mm hailstones without damage"; Site B "50-75 mm ... no damage"; Site C "75-100 mm ... minor damage due to flying debris and a known tracker motor issue" |
| 57 | Sites A/B/C are Cutlass I, Cutlass II, Old 300 | [S] in part | VDE names those three as the stowed sites; SRA25 uses A/B/C; run 2 row 37 (poster) gives Cutlass I and II 50-75 mm and Old 300 75-100 mm, which matches C = Old 300. The A/B mapping to Cutlass I and II is not stated in either |
| 58 | Zero breakage on stowed modules; damage only on about 40 modules left unstowed by a motor fault | [S] | SRA25: "unstowed modules sustained hail damage, while stowed modules did not"; VDE: about 40 modules unstowed. The number of stowed modules is not given in any source read, so no denominator |
| 59 | VDE says radar overestimates ground hail [P] | [S] in part | The statement is in SRA25: "radar does tend to overestimate ground-level hail size". The VDE article says the opposite emphasis (radar corrects population bias in claims maps). Run 2 row 41 made the same correction |
| 60 | NC 2019 (Core Energy Works for Duke Energy): 19,950 modules, 30.4% broken glass, 21.1% cell damage with intact glass, 48.5% undamaged | [S] | CEW Table 2: "Undamaged 48.5%", "Storm Damaged - Broken Glass 30.4%", "Internal Cell Damage (glass intact) 21.1%"; "100% of the 19,950 modules were counted" |
| 61 | Hail size back-calculated from impact marks: mean 44 mm (26-56); 28-87 secondary impacts per broken module, mean 47 | [S] | CEW: "diameter was found to be 44mm (1.7") with a range of 26mm to 56mm for the small sample of panels evaluated"; "ranged from 28 to 87, with an average of 47 impacts per panel". Social media said 75 mm; photos show 70 mm baseball. Sample of panels is small |
| 62 | Damage 13% to 80% per tracker section of about 1,000 modules | [S] | CEW: "as little as 13% damaged to as much as 80%"; "approximately 1000 modules in each tracker section" |
| 63 | Lab cell-crack thresholds 12-30 J vary widely, n=1 per type | [S] in part | CEW: "cell damage threshold ranged widely, from 12J to 30J". "n=1 per type" not seen |
| 64 | Date of the NC event June 2019; modules and stow not published | [S] | CEW: storm in 2019, news dated 5 June 2019; no glass or stow statement. Glass class is unknown, so no field/lab ratio can be formed |
| 65 | Midway, TX, May 2019: more than 400,000 modules damaged, claim $70M | [S] | VDE (fetch): "damaged over 400,000 modules, with a reported $70 million insurance claim" |
| 66 | Midway total 685,000 modules (pv magazine USA 2021), so at least 58.4% damaged | [L] | The total was not opened (run 2 row 61 is [L] too). 400,000/685,000 = 58.4% [I] |
| 67 | Midway about 1 year old, Fighting Jays about 1.7 years old | [L] | Not opened |
| 68 | Fighting Jays: MESH 75-100 mm, insurers expected to pay the $50M sublimit | [L] | Not opened here (run 4 note claim 98: relayed by POWER, from Insurance Insider) |
| 69 | Austin 2023, 11,386 systems: 94.5% no damage (mean max MESH 27 mm), <10% 1.4% (48 mm), 10-40% 2.6% (51 mm), 40-70% 1.0% (52 mm), >70% 0.5% (55 mm) | not confirmed | Not in the abstract or record read (OSTI, search summary): "over 11,300 systems"; a 24 Sep 2023 storm "over $600 million"; "hail of 60 mm or larger ... consistent damage regardless of system configuration". The bins and 11,386 are not found |
| 70 | Perry et al.: treat onset of material damage at MESH 48-55 mm as a soft prior | [I] | The paper's stated threshold in the abstract is 60 mm for consistent damage ([L], search summary), not 48-55 mm. The report's bins were not found (claim 69) |
| 71 | Clearway 452 MW West Texas: 121 automatic stows in 2025, 40 in 2026; fewer than 200 of 1,097,778 modules damaged (<0.018%) | [L] | PVU1202 (fetch): "fewer than 200 modules were damaged out of 1,097,778", 121 stows in 2025, 40 more in 2026; stow to 60 degrees; hail "up to 5 inches" in public reports; zero claims. Article read; the report cited an aggregator of the kWh Resilient Power Report |
| 72 | DuraMAT Hail Forensics Database: crowd-sourced with NREL, FM and CAC Specialty; no statistics published | [S] in part | SRA25: "collaborated with NREL, FM, and CAC Specialty to create a crowd-sourced hail data repository, the NREL DuraMAT Hail Forensics Database". That no statistics are published was not tested |

### 1g. Q7 Stow-adjusted model and reasons field and lab differ

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 73 | kWh/GroundWork: 2 mm glass breakage at 7.5 cm hail, 40 mph wind, 75 degree stow into the wind: 36% (elastic) against 84% (inelastic); probabilities from RETC (SRA 2023) | [S] | SRA25: "approximately a 36% chance of breakage ... when stowing at 75°"; "jumps to approximately 84%"; "into-the-wind assumption"; "courtesy of RETC Solar Risk Assessment 2023". The section title says "overestimating the benefit of hail stow by 48%": 84 - 36 = 48 percentage points [I] |
| 74 | Elastic cos^2 model underestimates delivered energy by up to 69% at 75 degrees | [S] | SRA25: "underestimates the energy delivered to a sensor ... under angled impacts by up to 69% at 75°"; the sensor is a lab hail sensor, "impact dynamics with a sensor differ from those with a PV module" |
| 75 | Impact angle effect "conflicts directionally" with the Fort Bend zero breakage | [I] | The report's reading; no source says so. The 36-84% figure is a model at 75 degrees into the wind with 7.5 cm hail; Fort Bend was 52 degrees (stow direction unknown, run 2 row 42) |
| 76 | 28-87 impacts per broken module in the field against 11 (IEC) or a handful (PVEL) | [S] in part | CEW 28-87 (claim 61); IEC 11 strikes (FEMP). PVEL's number per module not on the page |
| 77 | Edge impacts break at lower energy (2026 review citing RETC) | [L] | Review not opened |
| 78 | Kiwa PI Berlin: glass-to-frame deviations up to about 5% over tolerance | [L] | Not opened; the report attributes it to kWh SRA 2025, and no such figure turned up in the SRA text read |
| 79 | No source models module age; Field events involve young plants; lab uses new modules | not tested | Absence. Perry's abstract says newer module designs appear more vulnerable to hail ([L], search summary), which bears on "age" differently from what the report states |
| 80 | GCube: average hail claim $58.4M, hail 54.21% of incurred cost, about 1.4% of count; high wind/hurricane under 10% of claims and about 5% of cost | [L] | Article read in run 4 (PVU25): "1.4% of filed ... claims ... 54% of total solar losses". The $58.4M and the wind shares were not seen |
| 81 | kWh: 73% of losses from 6% of incidents | [S] | SRA25 section 1: "Hail Accounts for 73% of Total Losses by Damage Amount, Despite Representing Only 6% of Loss Incidents". This also settles the run 4 note's open question: the 73% is in SRA 2025 (as run 3 row 109 had it), not only SRA 2026 |

## 2. What the checks did to the report's conclusions

1. **Lake Placid restoration is weaker than the report states.** The two restoration facts it leans on (generation back after four days, more than half operable after two weeks) were not found at their sources (claims 6, 7). The only dated source says completion was a target for summer 2025 (claim 8), and the filing shows output at about 55% of the Duke fleet's capacity factor in May 2025 (claim 9), the opposite of "near normal". The report's recommendation 4 should read: partial output for at least seven months, full restoration not confirmed.
2. **Desert Sunlight has a rating.** NWS Phoenix calls it a preliminary EF0 landspout with debris damage (claim 26). If the 154,843 modules (1.76% of the plant) are right (blocked, claim 25), an EF0 destroyed a larger share of the plant than an EF1 did at Dunns Bridge (about 4-5% of value), which is hard to square with a swath share times a rating ratio. Treat the count as unconfirmed until it is read.
3. **Dunns Bridge is better sourced than the report said.** The 10-Q is read in full (claim 14). The NWS figures stay [L].
4. **The tornado that destroyed solar panels in Arapahoe County was an EF2, not an EF1** (claim 28).
5. **The 48% stow physics figure is a difference of 48 percentage points** (36% to 84%), a point run 2 made; it also corrects claim 83 of the run 4 note, which had not found it (claim 73 here, SRA 2025 p. 10).
6. **Perry's Austin bins are not at any source read.** Only the 60 mm statement is (claims 69, 70), so the "soft prior at 48-55 mm" in the report's recommendation 2 should not be used.
7. **No paired field and lab breakage exists** (report claim, not contradicted). This note adds the one bracketing check in section 4b.

## 3. Comparison with the earlier notes and the specs

| Item | Run 2 and specs | This report | Result |
| --- | --- | --- | --- |
| Lake Placid EF2 | Run 2 row 29: EF-2, "111 to 135 mph", western quadrant | EF2, 130 mph peak, 300 yd, 2.87 mi (NWS) | Agree; the NWS survey is now the primary source for rating and size |
| Lake Placid size and cost | Row 31: 45 MW, $60.6M, 180,000 not on the page | 63.2 MW, 180,000 panels | Agree; 180,000 now confirmed in the Highlands article |
| SynMax, 74 plants, 2 damaged, both tornadoes | Run 2 row 32 [S] | not in the report | Report omits it; it is the only denominator for tornado damage frequency (2 of 74 plants in Milton's footprint) |
| IEA T13-33 | Run 2 rows 11, 33: 21-22 m/s tracker failures, "tornado winds will destroy any PV in their path" | not in the report | Report omits it |
| Descartes derecho | Run 2 row 34: 20% of modules shattered, loss 0.20 of insured value, output down 40% for 3 months | not in the report | Report omits it; the only whole-plant ratio for convective wind |
| Kiwa PVEL | Rows 51-54: 89% at 50 mm; 40% for 3.2 mm; 43% at 40 mm, 61% at 45 mm (2026) | 89% and 40% at 50 mm | Agree; the report has no 45 mm point |
| Fort Bend | Rows 36-39, 41: three sites 2.0/2.0, 52 degrees, Old 300 motor fault; radar overestimate is in SRA | Same | Agree; report repeats the radar attribution to VDE (claim 59) |
| kWh/GroundWork 36 to 84% and 69% | Rows 43-44 | Same | Agree |
| Tornado `r(EF)` 0.02/0.15/0.4/0.8/1/1 | Spec placeholders [P]; run 2 proposal: keep, no source | "in-swath module loss ratio about 0.5-1" for modules | Not a check of the spec's values; see 4a |
| Rohr 2015 (<40 m/s flat) | Rows 1-3 [S]; spec had [L] | same quote | Agree |
| Midway | Run 2 row 61 [L] | VDE gives 400,000 and $70M | Upgrades run 2 row 61 in part: "over 400,000 modules" and "$70 million" are at VDE; the 685,000 total is still [L] |
| Perry 2025 | Run 2 rows 27, 60: [L] | bins not confirmed | No change; 60 mm statement stays [L] |

## 4. Proposals

All proposals are for review; requirements and the spec are not edited. Tags give the evidence under each proposal.

### 4a. Tornado damage ratios `r(EF)` (`requirements-wind-impact-v0.md`, `pv_plant_tornado_v0`, `D = r(EF) x share`)

**Plainly: no published in-swath damage ratio by EF rating exists for a utility PV plant.** The five documented events give
plant-level figures with no swath share, so none can fix or check `r(EF)`. The v0 values stay placeholders.

| EF | v0 `r(EF)` | Proposed | Evidence |
| --- | --- | --- | --- |
| 0 | 0.02 | keep [P], no range | NWS Phoenix: Desert Sunlight, preliminary EF0, "numerous instances of ... destroyed solar panels due to rocks" [S] (claim 26). Plant-level 1.76% [L] (claims 25, 27): not usable until the count is read. It points to debris damage that a footprint-share rule at EF0 would miss |
| 1 | 0.15 | keep [P], no range | Dunns Bridge I, EF1 peak 110 mph: plant-level loss about 4.2-5.7% of value (impairment 16.2, receivable 19.7, over $345-384M) [I] (claim 16). The swath share of the 265 MW footprint is not published, so `r(EF1)` cannot be tested. For `r` = 0.15 the implied share would be 28-38%; for `r` = 0.4 it would be 11-14% [I] |
| 2 | 0.40 | keep [P], no range | Lake Placid EF2 130 mph, 300 yd wide, 2.87 mi: modules stripped in the westernmost quadrant only; "thousands" of 180,000 modules [S] (claims 1, 4, 5), which is 1-5% if "thousands" is 2,000-9,999 [I]; the report's upper bound is 25% [I]. No cost |
| 3-5 | 0.80, 1.00, 1.00 | keep [P] | No event. Run 2 row 33 (IEA): tornado winds "will destroy any PV systems in their path" [S] |
| Whole-plant check | - | add as a cross-check beside the Descartes case | Descartes (run 2 row 34, vendor): straight-line wind over 100 mph, 20% of modules shattered, loss 0.20 of insured value [S]. Samson I and Delilah I: WEC impairment $12.0M for about 550 MW [L, capacity not confirmed], which is 1.5-1.7% of $715-798M [I] |

Structure: the report's recommendation to simulate swaths and intersect them with plant polygons is already the spec's
`share` and Stage T (T2, T3). The measurable next step is the NWS damage-assessment polygons for the Lake Placid and
Wheatfield tracks overlaid on USPVDB plant footprints. That would give the swath share and so an implied in-swath ratio at
EF2 (Lake Placid, if the module count is read) and EF1 (Dunns Bridge, if the damaged-asset share is read). Until then, no
change.

Additions for Stage T and CA (not values):

| Item | Proposal | Evidence |
| --- | --- | --- |
| T2 swath sizes | Add two measured paths to the width check: EF2 300 yd x 2.87 mi (NWS TBW); EF1 about 900 yd x 10.46 mi (CBS, relaying NWS) | [S] claim 1; [L] claim 13 |
| T3 and tornado frequency | Add SynMax from run 2: 2 of 74 plants (5,098.5 MW) in Milton's footprint were damaged, both by tornadoes | run 2 row 32 [S] |
| CA1 restoration | A tornado-damaged plant ran at about 55% of the fleet capacity factor 7 months after the event | [S] claim 9; completion target "this summer" [S] claim 8 |
| Downburst or derecho | No tornado-specific curve; Ceferino's hurricane curves stay a placeholder only if used; PNNL says the intensity measure is the 3-second gust and the curve was built for rooftop panels | [S] claim 39; [L] claim 38 |
| Tracker galloping | Keep the flat-stow note: unsheltered trackers "below 40 m/s if stowed flat" | [S] claim 33 (already in run 2) |

### 4b. Field against laboratory hail breakage (`requirements-hail-wind-v2.md` V1, V6)

**Plainly: no field-to-lab ratio, and no paired breakage figure for the same glass class and hail size, exists in any source
read. No multiplicative field-over-lab adjustment is supportable.** The evidence supports keeping the lab curve as a
normal-incidence conditional fragility and treating stow state as a separate switch.

| Item | Proposal | Reason | Evidence |
| --- | --- | --- | --- |
| Lab anchor (V1) | No change. Add RETC "about 2x kinetic energy at 50% breakage, 3.2 mm tempered/backsheet against 2.0 mm heat-strengthened glass-glass" as an energy-basis anchor | Upgrades run 4 claim 80 and fits V1's energy basis | [S] claim 47; Kiwa 89% and 40% at 50 mm [S] claim 44 |
| Field-over-lab factor | None. Keep `p_break` from the lab class; no scaling | No pair exists | none exists |
| Stowed, 2.0/2.0 at 52 degrees (V6 cross-check) | Keep: Fort Bend sites A-C took radar-estimated 40-100 mm with no breakage on stowed modules, against 89% lab breakage at 50 mm normal incidence | Shows a lab curve without a stow and angle term would overpredict stowed loss; no denominator in any source | [S] claims 44, 55-58; the implied ratio of about 0 reflects stow, not glass |
| Unstowed or unknown (new V6 cross-check) | Add NC 2019: 30.4% broken glass plus 21.1% cell damage, mean back-calculated hail 44 mm, 19,950 modules, stow and glass unknown | Only field breakage fraction for a full plant at a stated size | [S] claims 60-64 |
| Bracket check [I] | At 45 mm the lab gives 61% for 2.0/2.0 (run 2 row 51, 2026) and 7% for pooled thicker glass (run 2 V1); NC 2019 at a mean of 44 mm gave 30.4%. The field value lies inside the lab bracket | A field/lab ratio would be 0.5 if the glass were 2.0/2.0 and about 4 if it were thick; with unknown glass the ratio is undefined | [I] from [S] |
| Cell cracks | Carry 21.1% extra cell damage as the field share of cracked-but-intact modules; keep output loss small (Kiwa: no module over 3% power loss) | Field cell damage exists without glass breakage | [S] claim 60; claim 45 |
| Stow spread (V2, V5) | Keep 36% to 84% as an epistemic spread for 2 mm at 7.5 cm, 75 degrees into the wind, as percentage points | Already in V2 | [S] claim 73 |
| Lab-to-natural size mapping | Do not convert MESH to lab diameter; no source sets the factor ("lab 50 mm about natural 100 mm" is a secondary quote) | | [L] claim 53 |
| MESH calibration | Do not use the report's Austin bins; keep Perry "consistent damage at 60 mm or larger" as a cross-check only | Bins not found; the 60 mm statement is a search summary | not confirmed claim 69; [L] claim 70 |
| Midway (V6) | Add "over 400,000 modules damaged, $70M claim" as an unstowed extreme; leave the 685,000 total [L] | VDE states it | [S] claim 65; [L] claim 66 |
| Clearway (V4 `p_stow` evidence) | 121 automatic stows in 2025 and fewer than 200 of 1,097,778 modules damaged at 60 degrees; one data point on stow success, not a probability | | [L] claim 71 |
| Age | No age term; none published | | not tested claim 79 |

### 4c. Items for V1, V6 and T in `requirements-hail-wind-v2.md`

| ID | Proposal | Evidence |
| --- | --- | --- |
| V1 | Add the RETC energy ratio (about 2x) beside the Kiwa points; add FM 4478 VSH 72-79 J (already proposed in run 2) | [S] claims 47, 51 |
| V6 | Add NC 2019 and Midway as unstowed or unknown anchors; keep Fort Bend sites A-C; mark Perry as [L] | [S] claims 58-65 |
| T1-T3 | No change to method; add the two measured swath sizes and the SynMax denominator as checks (4a) | [S]/[L] as shown |
| T2 | Keep the "outer zones at lower rating" idea; the Lake Placid report (damage only in the westernmost quadrant of a 300 yd path) is consistent with it but does not measure it | [S] claims 1, 4 |

## 5. Not obtained, for the next pass

1. NWS Chicago final PNS for the Wheatfield EF1 (wind, length, width, solar mention): `031026_Final_PNS.pdf` returns HTML to the downloader.
2. The Highlands News-Sun article of October 2024 and any Duke or FPSC statement on return to service of Lake Placid; the FPSC monthly SoBRA reports from October 2024 to mid 2025 would date the recovery.
3. Perry et al. 2025 body and the DuraMAT dataset (DOI 10.21948/2562917): the per-site MESH and damage fraction.
4. The BLM source for Desert Sunlight's 154,843 modules and the NOAA Storm Events record (id 566125).
5. NWS damage-assessment polygons for the Lake Placid and Wheatfield tracks, overlaid on plant footprints (4a).
6. Ceferino et al. 2023 full text (counts, median wind speeds); Samson ownership and capacity; ERCOT outage data for Samson in March 2025.
