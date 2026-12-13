# Plant cost, restoration time, resilience cost and hail insurance: statements of Deep Research run 4 checked at their sources

Date: 2026-12-13. Checked by: Sonnet agent, for review.

Scope: the claims of `docs/research/deep-research/tx-costs-insurance-run4-2026-12-13.md` (the report) that carry a
number, a date or a definition, in its TL;DR, Key Findings, Q15 to Q18 and summary table (questions 15 to 18 of
`docs/plan-wind-radar-components.md`). Format and tags follow `tx-wind-run1-checked.md`, `pv-fragility-run2-checked.md`
and `tx-radar-run3-checked.md`. The report is kept unedited. Its "Pages that could not be opened" table is the report's
own list; this note says where it did open them.

Tags used per claim:

- **[S]** read in the primary text; a quote of at most 25 words (or the figure as read) and the URL are given.
- **[S] in part**: some of the claim is in the primary text, the rest is not; the row says which.
- **[L]** lead: not confirmed at its primary text. Where a trade-press article reporting someone else's figure was read, the row says "article read": the figure is in the article, not at the originator. Where a site blocked the fetch, the row says so.
- **not confirmed** / **contradicted**: with what the source says.
- **[I]** inference: arithmetic or a reading of mine from [S] figures, shown with its inputs.

The primary rule for [S] is the document of the party that owns the number (S&L, EIA, LBNL, PUCT, AXIS, kWh Analytics, a
vendor for its own price). A broker's or a journalist's text counts as primary only for what the broker said (a direct quote).

Method: PDFs were downloaded and read with `pdftotext` (S&L report 5.9 MB, LBNL 2026 slides 9.3 MB, LBNL 2025 slides 13 MB,
PUCT rule and order, kWh SRA 2024 7.3 MB, NREL PVSCM zip 0.5 MB); nothing over 20 MB, nothing kept in the repository.
Pages read through the fetch tool (which summarises) are marked "fetch". Blocked or failed (HTTP 403 or 503, or no text): PV Tech
direct page (fetched through the fetch tool instead), Business Wire and nacleanenergy (kWh/Nextracker release), HUB International,
Gallagher AU PDF (not tried again), NLR Fall 2025 Solar Industry Update (the docs.nlr.gov address in the report returns an error page),
Power Engineering article on Fighting Jays (503), the kWh case-study page (404). Insurance Insider, Houston Chronicle
and AM Best are paywalled and were not tried.

## Counts

**111 numbered claims checked (the report's claims, including 9 rows marked "addition" that the reading turned up): 61 [S], 12 [S] in part, 29 [L], 5 not confirmed, 1 contradicted, 2 [I] (mine), 1 not tested (absence claim).**

The one contradicted item is a reading: the "unallocated remainder, probably land" in the S&L table is SCADA plus owner's contingency (#15). Not confirmed: TSPA's single-allowance position (#51), the "VDE: stowed sections had no direct damage" at Fighting Jays (#63), the Alesco 20-50% and 400% rate changes (#93), HUB's $500k+ deductibles (#100), the 10-30 cents per $100 rate (#101). The report's own labels "read in primary" held for S&L totals, LBNL, EIA-860 totals, SRA 2024 and AXIS; its "secondary only" labels on the S&L line items, the PUCT amounts, the EIA solar-only Texas figure and LBNL ERCOT 2024 were all upgraded to [S] by this check. The NREL per-category split was not obtained.

## Sources (short names used in the tables)

| Ref | Document and URL |
| --- | --- |
| SL | EIA / Sargent & Lundy, Capital Cost and Performance Characteristic Estimates, SL-018001 Final Rev A, 6 Dec 2023: https://www.eia.gov/analysis/studies/powerplants/capitalcost/pdf/capital_cost_AEO2025.pdf |
| AEO | EIA, Assumptions to AEO2025, Electricity Market Module (mirror): https://docs.catalyst.coop/pudl/en/stable/_downloads/fcef77222b0e504440dfa03fa3984d08/eiaaeo_2025_electricity_market_assumptions.pdf |
| DOE | https://www.energy.gov/cmei/systems/solar-photovoltaic-system-cost-benchmarks (fetch) |
| PVSCM | NREL/NLR 2025Q1 PV System Cost Benchmark Model zip, file `UPV 2025Q1.txt`: https://data.nlr.gov/system/files/304/1767739491-2025Q1%20PV%20System%20Cost%20Benchmark%20Model.zip |
| LBNL26 | Utility-Scale Solar 2026 Edition slides: https://emp.lbl.gov/sites/default/files/2026-10/Utility%20Scale%20Solar%202026%20Edition%20Slides.pdf |
| LBNL25 | Utility-Scale Solar 2025 Edition slides: https://emp.lbl.gov/sites/default/files/2025-10/Utility%20Scale%20Solar%202025%20Edition%20Slides.pdf |
| EIA860 | https://www.eia.gov/electricity/generatorcosts (fetch) |
| TIE21, TIE22 | https://www.eia.gov/todayinEnergy/detail.php?id=60562 (2021 data), https://www.eia.gov/todayinenergy/detail.php?id=63485 (2022 data) |
| RULE | 16 TAC §25.195 as adopted, effective 03/07/24: https://ftp.puc.texas.gov/public/puct-info/agency/rulesnlaws/subrules/electric/25.195/25.195.pdf |
| ORDER | PUCT Project 55566 adopted order: https://ftp.puc.texas.gov/public/puct-info/agency/rulesnlaws/subrules/electric/25.195/55566adt.pdf (the report said it could not open this one; it opens with a plain download) |
| PROP | Proposal text, Item 48: https://interchange.puc.texas.gov/Documents/55566_48_1349598.PDF |
| AXIS | AXIS press release, 9 July 2025: https://investor.axiscapital.com/investors/press-releases/news-details/2025/AXIS-Global-Energy-Special-Report-Highlights-Extent-of-Severe-Weather-Impact-on-Solar-Technology-2025-hbZw1R8iIJ/default.aspx |
| SRA24 | kWh Analytics Solar Risk Assessment 2024: https://kwhanalytics.com/wp-content/uploads/2025/02/Solar-Risk-Assessment-2024-1.pdf |
| NPPD | https://www.nppd.com/press-releases/scottsbluff-community-solar-array-is-back-online-damaged-panels-to-be-recycled (fetch) |
| FLEX | FlexRack, "Rethinking Hail Resilience": https://www.flexrack.com/post/rethinking-hail-resilience |
| PVT | PV Tech, hail-hardened modules and trackers: https://www.pv-tech.org/hail-resilience-pv-module-tracker-combination/ (fetch) |
| PVM24 | pv magazine, 12 June 2024: https://www.pv-magazine.com/2024/06/12/weather-related-damage-to-solar-assets-exceed-modeling-expectations-by-300/ (fetch) |
| PVM72 | pv magazine, 11 Nov 2024: https://www.pv-magazine.com/2024/11/11/hail-prone-texas-solar-project-cuts-insurance-costs-72/ (fetch) |
| PVM26 | pv magazine, 12 May 2026: https://www.pv-magazine.com/2026/05/12/how-hail-is-rewriting-the-solar-insurance-rulebook/ (fetch) |
| PVU26 | pv magazine USA, 9 June 2026 (SRA 2026 brokers): https://pv-magazine-usa.com/2026/06/09/fire-hail-and-the-hard-lessons-brokers-weigh-in-on-the-2026-solar-risk-assessment/ (fetch) |
| PVU25 | pv magazine USA, 18 Sep 2025: https://pv-magazine-usa.com/2025/09/18/hail-damage-to-solar-projects-accounts-for-about-1-of-filed-claims-but-over-50-of-total-losses/ (fetch) |
| PVU1202 | pv magazine USA, 2 Dec 2026: https://pv-magazine-usa.com/2026/12/02/automated-hail-stow-keeps-solar-damage-under-0-02-across-452-mw-in-west-texas-project/ (fetch) |
| IB | Insurance Business, 16 June 2026: https://www.insurancebusinessmag.com/us/news/breaking-news/renewable-energy-buyers-gain-leverage-as-insurer-appetite-surges-579094.aspx (fetch) |
| PEI | Power Engineering, SRA 2023 coverage: https://www.power-eng.com/operations-maintenance/extreme-weather-underperformance-and-labor-shortages-top-solar-risk-assessment/ (fetch) |
| POWER | https://www.powermag.com/best-practices-for-mitigating-hail-damage-to-solar-projects/ |
| VDE17 | VDE Americas, 17 Apr 2025: https://www.vde.com/en/vde-americas/newsroom/prepare-for-hail-season |
| VDEFJ | VDE Americas, 14 Jan 2025: https://www.vde.com/en/vde-americas/newsroom/250114-reevaluating-fighting-jays |
| REINS | Reinsurance News on AXIS: https://www.reinsurancene.ws/hail-responsible-for-55-of-solar-pv-weather-claims-in-north-america-axis-capital/ (fetch) |

## 1. Claims, tagged

### 1a. Q15.1 EIA / Sargent & Lundy Case 16 (report section 15.1; the report said it read Table 16-1 only in search snippets)

The PDF text is complete in the downloaded copy: Table 16-1 is on pp. 97-98 of the report, Table 1-2 near its start, Table 1-16 in Appendix A.

| # | Claim in the report | Tag | What the source says |
| --- | --- | --- | --- |
| 1 | Total overnight cost $1,502/kW, 2023 USD, 150 MWac single-axis tracking, bifacial mono | [S] | SL Table 16-1: "Total Capital Cost $225,348,000 ... $/kW net 1,502"; "EIA - Capital Cost Estimates - 2023 $ USD"; "150 MW AC" |
| 2 | Fixed O&M $20.23/kW-yr, excluding property tax and insurance | [S] | SL Table 1-2 row 16: "150 MWAC ... $1,502 $20.23". Text: "Property taxes and insurance ... are excluded from our estimates" |
| 3 | Scope: overnight (no financing); one-mile line at 115-500 kV; no substation upgrades; owner's costs include development, permitting, land, interconnection | [S] in part | SL: "overnight capital costs in 2023 price levels ... excluding financing costs"; "one-mile transmission line ... 115 kV to 500 kV"; "no substation upgrades". Land: note 1 says land is "typically leased"; lease cost is in fixed O&M and minor costs are in owner's services, so "land" is not a capital line |
| 4 | Module supply $481/kW ($72.15M), 32.0% | [S] | "Module Supply $72,150,000"; /150,000 kW = $481; /$225.348M = 32.0% |
| 5 | Racking, tracker and BOP equipment $299/kW, 19.9% | [S] | "Racking, Tracker, and Balance-of-Plant (BOP) Equipment Supply $44,850,000" = $299/kW |
| 6 | Inverter supply $69.3/kW ($10.395M), 4.6% | [S] | "Inverter Supply $10,395,000" |
| 7 | Main transformer and substation $70/kW | [S] | "Main Power Transformer and Substation $10,500,000" |
| 8 | Installation labor $175.5/kW ($26.325M), 11.7% | [S] | "Construction / Installation Labor $26,325,000" |
| 9 | Civil $91/kW | [S] | "Civil/Structural/Architectural Subcontract $13,650,000" |
| 10 | Indirects $84.5/kW | [S] | "Indirect Costs $12,675,000". Definition in note 2: distributable labour and material, cranes, engineering, construction management, commissioning, overhead, freight, duties |
| 11 | EPC fee $63.8/kW (5% of direct plus indirect) | [S] | "EPC Contracting Fee $9,573,000"; assumption "5% of Direct and Indirect Costs" |
| 12 | EPC contingency $67/kW ($10.052M), attribution to Case 16 unconfirmed in the report | [S] | "EPC Contingency $10,052,000" on the Case 16 page; EPC subtotal $211,085,000 |
| 13 | Owner's services $70.4/kW, 5% of EPC cost | [S] | "Owner's Services $10,554,000"; assumption "5% of EPC Costs" (10.554/211.085 = 5.0%) |
| 14 | Electrical interconnection $16/kW | [S] | "Electrical Interconnection $2,412,000" = $16.1/kW (one mile at $2,412,000 per mile) |
| 15 | "Unallocated remainder (probably land) about $14.5/kW" | contradicted | Not land. The two lines the report missed are "Supervisory, Control, and Data Acquisition Subcontract $915,000" ($6.1/kW) and "Owner's Contingency $1,297,000" ($8.6/kW, 10% of owner's costs): together $14.7/kW. All 13 lines sum to $225.348M exactly |
| 16 | DC/AC ratio 1.3 "not verified" | [S] | SL: "This estimate assumes a DC/AC ratio of 1.3" and table row "DC / AC Ratio 1.3". The 1.4 in the EIA slide is for PV plus storage |
| 17 | Texas location factor not found; AEO2025 TRE proxy $1,326/kW against $1,379/kW (2024 USD), ratio about 0.96 | [S] | AEO Table 4, column "1 TRE": "Solar PV with tracking $1,326"; text: "for solar PV with tracking, it is $1,379/kW". Table header "2024 dollars per kilowatt". Ratio 1,326/1,379 = 0.962 [I] |
| 18 | (addition) SL Appendix A, Table 1-16, Texas | [S] | "Texas Houston 1,502 0.96 (58) 1444": a $1,444/kW (2023 USD) overnight cost for Houston. Dallas, Fort Worth, Austin and Lubbock are not listed; Houston is the only Texas city in the table |
| 19 | S&L's $16/kW interconnection "understates real Texas interconnection costs" | [I] | SL assumes a one-mile line and no upgrades (claim 3). The PUCT order gives real TSP interconnection costs far above $2.4M (claims 53-56) |

### 1b. Q15.2 DOE / NREL (NLR) PV System Cost Benchmark Q1 2025

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 20 | Utility PV-only 100 MWdc: MSP $1.07, MMP $1.12 per Wdc, O&M $20/kWdc-yr, 2024 USD | [S] | DOE page (fetch): "UPV 100 MWdc $1.07/Wdc $1.12/Wdc $20/kWdc-yr"; PVSCM text file "2024 USD (CPI-U=313.7)" |
| 21 | PV plus 240 MWh storage: MSP $1.71, MMP $1.81, O&M $33 | [S] | DOE page (fetch), same table |
| 22 | Reference system: about 167,000 bifacial 600 W modules, 21.9%, 19 central inverters of 4 MWac, 76 MWac, ILR 1.34 | [S] | DOE page (fetch); PVSCM: "ILR=1.34", "ModuleEfficiency 0.219", "600 Wdc bifacial c-Si module assembled in the USA from imported components", "4 MWac central inverter imported from Europe" |
| 23 | 45X credit $70/kWdc | [S] in part | PVSCM: "Module.Subsidy ... -68.88" per kWdc, "45X MPTC tax credit". $68.88, not $70 |
| 24 | Per-category values (module, inverter, SBOS, EBOS, fieldwork, office work, other) not found | [S] | Still not obtainable. The zip opens (0.5 MB). `UPV 2025Q1.txt` holds formulas, unit costs and "benchmark ranges" only; `PVSCM 2025.xlsm` has no cached values (every result cell reads `#NAME?`, it needs the Excel macros); the DOE description PDF shows the split only as a figure. This note therefore has no NREL per-category $/Wdc |
| 25 | (addition) NREL tracker and BOS sub-lines | [S] | PVSCM lists what sits in each category. Structural BOS: torque tubes, driven piers, module rails, fasteners, drive system, actuators, controllers ("inclinometer, backup battery"), "Dampers" at $1.419/m2 (pre-tariff), pads. Electrical BOS: transformers, switches, breakers, conductors, combiner boxes, grounding, substation, "Transmission ... 2.4 mile line", "Network Upgrade $51.26/kWac". Fieldwork includes "maintenance buildings" in site prep. The model puts a network-upgrade line inside EBOS; S&L has none |
| 26 | MSP/MMP label conflict (Fall 2025 deck has MSP above MMP) | [S] in part | PVSCM comments: "MSP ... PV-Only Range: $976 - $1103", "MMP ... PV-Only Range: $981 - $1115" per kWdc, and the DOE page has MSP 1.07 below MMP 1.12: the DOE ordering is the model's. The NLR Fall 2025 deck was not opened (error page), so the deck's own labelling stays [L] |
| 27 | Q1 2023 benchmark MSP $0.97, MMP $1.16/Wdc (2022 USD) | [L] | Not opened; a search summary of the 2023 report mentions an MMP of $1.17 and a $1.07 for Q1 2022, which does not match the report's numbers. Not used |

### 1c. Q15.3 LBNL Utility-Scale Solar 2026 Edition (slides read in full)

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 28 | US 2025 COD $1.69/Wac ($1.31/Wdc), 181 projects, 23.4 GWac, up 2% | [S] | "increased slightly to $1.69/WAC ($1.31/WDC), up 2% from 2024"; "181 projects ... 23.4 GWAC" |
| 29 | US 2024 COD revised $1.65/Wac; 2025 Edition said $1.61 ($1.22/Wdc) | [S] | LBNL26: "increased from $1.65/WAC in 2024 to $1.69/WAC in 2025"; LBNL25: "$1.61/WAC ($1.22/WDC)" |
| 30 | Medians $1.77 (2025), $1.74 (2024) per Wac | [S] | "Medians ... increased from $1.74/WAC in 2024 to $1.77/WAC in 2025" |
| 31 | ERCOT 2025 COD $1.45/Wac ($1.13/Wdc), lowest of all regions | [S] | "Projects in ERCOT ($1.45/WAC or $1.13/WDC) have lower costs than all other regions" |
| 32 | ERCOT 2024 COD (2025 Edition) $1.38/Wac ($1.06/Wdc) | [S] | LBNL25: "Projects in ERCOT ($1.38/WAC or $1.06/WDC)" (the report had it from a snippet) |
| 33 | US 2023 COD $1.43/Wac ($1.08/Wdc) from the 2024 Edition | [L] | 2024 Edition not opened. The 2025 Edition says 2024 was "up 1% from 2023" |
| 34 | Size effect 2025: $1.65/$1.54/$1.38/$1.21 per Wdc by class; >250 MW $1.53/Wac, <20 MW $2.10/Wac | [S] | Slide 33: the four Wdc values as listed; "Projects larger than 250 MWAC at $1.53/WAC ... smaller than 20MWAC at $2.10/WAC" |
| 35 | Tracking $1.69 against fixed $1.72/Wac; $1.31 against $1.30/Wdc; 96% tracked | [S] | "(1.69 vs 1.72) ... (1.31 vs 1.30)"; "96% of all new capacity used trackers" |
| 36 | O&M (FERC Form 1) about $11/kWac-yr or $7/MWh, excluding insurance and property tax | [S] | "about $11/kWAC-year or $7/MWh in 2025"; scope "Excludes payments for property taxes, insurance, land royalties" |
| 37 | Deployment 2025: ERCOT 8.7 GWac; Texas 8.9 GWac; average project 127 MWac; ILR about 1.3 | [S] | "ERCOT (8.7 GWAC)"; Texas "the most with 8.9 GWAC"; "now 127 MWAC on average"; "ILR ... steady around 1.3" |
| 38 | Cost scope aligned with EIA-860 Schedule 5B, including tie-in, network upgrades and construction finance | [S] | "in close alignment with EIA's 860 Schedule 5B ... (network upgrades)) ... construction finance costs" |
| 39 | LBNL publishes no module/BOS split for utility-scale PV | [L] | No split in the slides; "Detailed statistics ... accompanying data workbook" was not opened |
| 40 | (addition) ERCOT standalone solar market value 2025 | [S] | "ERCOT had the lowest standalone solar value at $23/MWh"; national $41/MWh. First-year capacity factor "from 24% to 25%" |

### 1d. Q15.4 EIA-860 construction costs

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 41 | US solar PV 2024 installs $1,865/kW | [S] | EIA860 (fetch): "US solar PV (2024): $1,865/kW (capacity-weighted average)"; 30,265 MW and $57.5B were not re-read |
| 42 | Texas, all generator types 2024: $1,260/kW | [S] | EIA860 (fetch): "Texas, all generators (2024): $1,260/kW". 13,078 MW, 92 plants, $17.9B not re-read: [L] |
| 43 | Texas solar-only 2024 $1,331/kW ("not verified") | [S] | EIA860 (fetch), solar PV by top five states: Texas 1,331; Florida 1,561; California 1,569; Illinois 2,029; Ohio 1,680 |
| 44 | Release 6 July 2026 | [S] | "Release Date: July 6, 2026" (next release September 2027). The fetch noted the page's intro paragraph still refers to 2021 data |
| 45 | US solar $1,561/kW (2021), $1,588/kW (2022) | [S] | TIE21: "fell 6% to $1,561 per kilowatt"; TIE22: "increased 1.7% to $1,588". The report's footnotes 17 and 18 are swapped; the values are right |

### 1e. Q15.5 Texas PUC interconnection allowance (the report: "secondary only")

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 46 | Adopted $14,000,000 (138 kV or less) and $20,000,000 (above 138 kV), "2024 amounts", beginning 1 Jan 2026 | [S] | RULE (f)(3)(A)(i): "the allowance beginning on January 1, 2026, is based on the 2024 amount of $14,000,000"; "$20,000,000" above 138 kV |
| 47 | Adjusted annually by CPI | [S] | RULE: adjustment "proportional to the third quarter to third quarter percentage change in the national Consumer Price Index ... Bureau of Labor Statistics". The order summary says the index is from the Bureau of Economic Analysis; the rule text says BLS |
| 48 | Rule effective 7 March 2024 | [S] | Page footer "Effective 03/07/24 (P-55566)" |
| 49 | Order adopted 15 Feb 2024 (Item 90) | [L] | The copy of the order opened carries a blank signing date ("the ___ day of ___ 2024"); the adoption date is not in the text read |
| 50 | Proposal (30 Nov 2023) was $12M and $22.5M; $22.5M was the proposed figure, the adopted upper tier is $20M | [S] | PROP: "2023 amount of $12,000,000" and "2023 amount of $22,500,000"; ORDER: "raising ... to $14,000,000 and lowering ... from $22,500,000 to $20,000,000". The "$20M vs $22.5M" conflict is closed: $20M is final |
| 51 | TSPA argued for a single $22.5M allowance | not confirmed | The order lists WattBridge, CenterPoint and others for $22.5M and says "Sharyland, TSPA, and ACE and CCR also expressed that a two-tier allowance ... would be a reasonable alternative". TSPA's own filings were not opened |
| 52 | Applies to SGIAs executed after 31 Dec 2025 | [S] | RULE (f)(3): "If the SGIA ... is executed after December 31, 2025" (generator pays costs above the allowance; TSP pays "transmission system upgrades") |
| 53 | New allowance for modifications ten years after initial energization | [S] | RULE (f)(3)(E): "For the ten calendar years following the date of energization for the initial ..." and "After ten calendar years from the date of energization" |
| 54 | CenterPoint recommended $17M at 138 kV, about the 95th percentile of its historical costs | [S] | ORDER p. 30: "$17 million because ... that amount is approximately the 95th percentile of CenterPoint's project costs at that voltage" |
| 55 | (addition) Where the adopted amounts sit | [S] | ORDER p. 31: low-voltage allowance "approximately the 89th percentile of all interconnections at that voltage level" and high-voltage "approximately the 80th percentile"; basis: interconnections energized 1 Sep 2019 to 11 Oct 2023, from 12 TSPs; "high-voltage interconnections have historically cost an average of approximately $4,500,000 more" |
| 56 | "Averages, medians and substation share: not found" | [S] in part | The order gives the percentile positions and the $4.5M average difference (claim 55), not the cost distribution itself |

### 1f. Q16 Restoration times

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 57 | AXIS, 9 July 2025: nat-cat and extreme weather claims average 240 days ground-up downtime; 136 days mechanical/electrical; 78 days theft and vandalism | [S] | AXIS: "NatCat and extreme weather contribute the greatest ground-up downtime to Solar PV claims at an average of 240 days ... 136 days ... 78 days". No peril split; REINS: "doesn't give a separate downtime figure for hail alone" |
| 58 | The 240 days come from "five years of AXIS claims data" | [S] in part | AXIS: "reviewed five years of the Company's hail damage claims data" (the whole report's data); the 55% share is for "the US and Canada", the downtime sentence has no region |
| 59 | kWh SRA 2024: inverters 59% of lost energy and 55% of ticket duration; DC distribution 28% of O&M time, 13% of lost energy; average age 3.7 years | [S] | SRA24: "highest time to resolution (55% of O&M ticket duration) and the highest energy lost (59%)"; "O&M time and labor (28%) ... lower energy loss (13%)"; "average age 3.7 years" |
| 60 | Scottsbluff: hail on 23 Jun 2023, 4.375 MWac; repaired, re-commissioned and returned to operation by 8 Jan 2024 | [S] in part | NPPD (fetch): "repaired, re-commissioned, and returned to operation"; release dated 8 Jan 2024; capacity 4.375 MW AC; storm "June 2023", no day. The day 23 Jun is from press search results [L]. 23 Jun to 8 Jan is 199 days [I]; the release may be later than the return to service |
| 61 | Scottsbluff: about 13,650 of about 14,000 modules destroyed; GenPro 17-person crew; adjusters on site 29 Jun | [S] in part | NPPD: "17-person crew, 12 of whom were from Scottsbluff"; module count not in the release (it is in press headlines) [L]; adjusters 29 Jun [L] |
| 62 | Fighting Jays: 350 MWac, 15-16 Mar 2024, owner said the plant kept operating at reduced capacity | [L] | Seen only in search results quoting the CIP statement ("continues to safely operate at a reduced capacity", "350 MW project"); the pages themselves were blocked. Hail size 75-100 mm and "100% replacement" not opened |
| 63 | "VDE: stowed sections [of Fighting Jays] had no direct damage" | not confirmed | VDEFJ says "hail stow protocols successfully prevented widespread physical damage at several utility-scale solar farms" near Fighting Jays, not at Fighting Jays; its own stow performance is not stated |
| 64 | Fighting Jays operational again by June 2024 (about 3 months), CCR-Mag only | [L] | Not opened; the report itself calls the source weak |
| 65 | Midway Solar, 178 MW, May 2019, over 400,000 of 685,000 modules; losses $85M against $70M | [L] | Not opened |
| 66 | Prospero I/II: 710 MWdc thin-film, stowed 28 min before the storm; about one third of stowed modules damaged where hail exceeded 2 in; minimal below | [S] | SRA24: "stowing the modules 28 minutes ahead of the storm. Module damage was minimal ... under two inches ... around one-third of the stowed modules experienced damage". Stow was "the maximum tilt: 60 degrees" |
| 67 | Kiwa PVEL hail stress sequence (ice balls to 50 mm): no module lost over 3% power; replace only hot-spot modules | [S] | SRA24: "No module experienced power loss >3% following Kiwa PVEL's hail stress sequence"; "11 freezer ice balls with diameters ranging up to 50mm"; "modules that have developed hot spots ... should be replaced" |
| 68 | No published lead times for utility-scale module, tracker or inverter replacement; no downtime-against-damage relation | not tested | Absence claims. The searches made for this note found none either; not proof |

### 1g. Q17 Costs of resilience measures

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 69 | FM forum, 250 MW: about $5M for 75-78 degree tracker capability, about $3M for more resilient modules | [L] | PVT (fetch): "approximately US$3 million for more resilient modules and approximately US$5 million for 75° to 78° tracker capability"; described as "directional rather than market benchmarks". FM's own text not opened |
| 70 | DuraMAT: +$0.01-0.02/W, 1-2% of installed cost | [L] | PVT (fetch): "may cost approximately US$0.01 to US$0.02/W more, or roughly 1% to 2% of installed project cost". DuraMAT's text not opened. $2.5-5M at 250 MW is arithmetic [I] and depends on whether 250 MW is AC or DC |
| 71 | Foundations by tilt: 3.75 c/W at 55, 4.8 at 60, 6.5-7.5 at 75 degrees; 70-100% more | [S] | FLEX: "Tracker Max Tilt Foundation Cost 55° 3.75¢/W 60° 4.8¢/W 75° 6.5-7.5¢/W"; "approximately 70-100% more foundation cost ... under the modeled design conditions", "preliminary engineering modeling" |
| 72 | "+2.75-3.75 c/W for 75 degrees" | [I] | Arithmetic from claim 71 against the 55 degree base (7.5-3.75 = 3.75; 6.5-3.75 = 2.75). Against a 60 degree base, the usual present case, it is +1.7 to +2.7 c/W. Basis (DC or AC) is not stated by the vendor |
| 73 | VDE view: steeper stow "may be slightly more expensive", operating costs negligible | [L] | pv magazine USA 21 Apr 2025 not opened |
| 74 | GameChange says HailStow can be retrofitted to Genius Tracker, no price | [L] | pv magazine 20 Oct 2025 not opened |
| 75 | Costs for backup stow power, hail alerts, sensors, wind dampers, thicker glass per format: not found | [S] in part | Not found here either, except one new line: PVSCM carries "Dampers" at $1.419/m2 (pre-tariff) in the new-build tracker bill, which is about $6.5/kWdc or 0.65 c/W [I: 1.419 x 1/0.219 m2 per kWdc]. A new-build cost basis, not a retrofit price. Controllers include a "backup battery" |
| 76 | 75 against 60 degree stow: module damage probability 8% to 1% (87%), 3.5 in hail, no wind, thin-film | [S] | SRA24: "reduced the probability of module damage at Prospero from 8% to 1% (an 87% risk reduction)"; "3.5" hail size, no wind, and thin-film modules" |
| 77 | The 33% (50 degrees) / 8% / 1% series | [S] | PVM24 (fetch): "a 50-degree stow led to a 33% estimated module breakage probability", 60: 8%, 75: "only a 1% risk". Conditions not stated there |
| 78 | AXIS: 60 to 75 degrees cuts breakage probability by "nearly 50%" | [S] | AXIS: "can reduce the breakage probability by nearly 50% based on lab and modelling tests". Different basis from the 87% (claim 76) |
| 79 | AXIS: average hail claim $150,000/MW with successful stow; $380,000/MW failed stow; $340,000/MW fixed tilt; heat-strengthened glass $50,000/MW more than tempered | [S] | AXIS: "$380,000/MW, higher than fixed-tilt systems at $340,000/MW ... successful stow deployments reduced average claims to $150,000/MW"; "(gross) $50,000/MW greater". MW basis (AC or DC) not stated |
| 80 | RETC: 3.2 mm tempered about twice as resilient as 2.0 mm heat-strengthened glass-glass | [S] | RETC (fetch, run 5 check): "PV modules with 3.2 mm tempered front glass over a polymer backsheet are approximately twice as resilient to impact", at the kinetic energy of 50% breakage probability |
| 81 | SRA 2026 defines hail-hardened modules as typically 2.5/2.5 mm glass-glass | [L] | PVU26 (fetch) says "hail-hardened modules" and that "standard 2mm glass modules are not enough"; the 2.5 mm definition was not in what was read |
| 82 | GroundWork: impact energy at 75 degrees 30-40% higher than the cosine-squared model | [L] | PVT (fetch): "measured impact energy at 75° was approximately 30% to 40% higher than the conventional model predicted". GroundWork's own text not opened |
| 83 | "48% overestimate for about 3 in hail" | [S] | SRA25 section 6: "overestimating the benefit of hail stow by 48% for ~3in hail"; the text derives it from 36% against 84% breakage for 2 mm glass at 7.5 cm, 75 degrees, into the wind, so 48 is percentage points (found in the run 5 check; the run 4 pass had searched the SRA 2024) |
| 84 | kWh model, 200 MW Texas single-axis site: stowing costs $12,000/yr, 0.1% of $9.75M revenue at $22/MWh, against $2M/yr premium reduction | [S] in part | PEI (fetch, SRA 2023 coverage): "about $12,000 in production, or 0.1% of ... $9.75 million"; "$2 million per year". The 60 degree angle and the "all NWS watches, warnings and advisories" rule are not in the article. The report's correction (not in SRA 2024) holds: grep of SRA24 finds no $12,000 |
| 85 | (addition) 452 MW Solar Nova, Lubbock, 5 Jun 2025 | [L] | PVU1202 (fetch): trackers stowed to 60 degrees; "fewer than 200 modules were damaged out of 1,097,778"; zero insurance claims; "hail up to 5 inches" from public reports. No costs. Article read only |
| 86 | (addition) VDE: an effective stow protocol can cut losses of a typical utility-scale project from at least $50M to below $5M | [L] | PVU25 (fetch), a VDE statement; no basis given |

### 1h. Q18 How insurers price hail

| # | Claim | Tag | What the source says |
| --- | --- | --- | --- |
| 87 | Broker: deductibles moved from $25,000 to $250,000; insurers will write Texas solar "subject to a certain deductible or sublimit" | [S] | IB (fetch), George Fine, McGill and Partners, 16 Jun 2026: "from about $25,000 to about $250,000"; "We'll write it, but we need a certain deductible or sublimit in place" |
| 88 | (addition) Same article: rates | [S] | IB: "Double-digit rate reductions are now common"; he expects rate cuts to slow, competition to move to structure. No Texas-only figure |
| 89 | WTW: softening market 2025, shorter waiting periods | [L] | Lexology not opened |
| 90 | Gallagher 2026 update: hail stow and testing lead insurers to revise catastrophe loadings | [L] | PDF blocked, as the report says |
| 91 | kWh broker council confirmed property rates "have been reducing" | [L] | PVU26 (fetch) lists the council and says "falling property rates" but the quoted words were not seen |
| 92 | Marsh: "Resilience isn't really about cost savings. It's about continued insurability" | [S] in part | PVU26 (fetch): Slemeck's point is "continued insurability" not short-term pricing; the full sentence was not in the summary |
| 93 | Alesco: convective storm rates up 20-50%, in some cases 400% over 18 months (via GCube) | not confirmed | A search on GCube "Hail No" coverage finds no such figures; GCube's published figures are hail 1.4% of claims and 54% of loss cost, "sublimits of up to $50 million" exceeded |
| 94 | Gallagher Re (Apr 2026): SCS at least 47% of 2025 global insured cat losses ($60B); 42% of US insured losses since 2020 | [L] | PVM26 (fetch) states both and attributes them to Gallagher Re; the Gallagher Re text was not opened |
| 95 | AXIS closed claims 2019-2025: hail 27% of nat-cat solar losses, over 1 million modules, $342M | [L] | PVM26 (fetch). PVU25 says open and closed hail claims touched 1.3 million modules and 2.7 GW, same $342M. Different from the AXIS press release's 55% (US and Canada, five years): scope differs |
| 96 | kWh SRA 2026: hail 73% of insured solar losses by amount | [S] in part | PVU26 (fetch): "Hail accounts for 73% of insured solar losses by damage amount". The same figure is in SRA 2025 itself ("Hail Accounts for 73% of Total Losses by Damage Amount, Despite Representing Only 6% of Loss Incidents", read in the run 5 check), as run 3 row 109 had it. Its attribution to SRA 2026 was not seen at the SRA 2026 PDF |
| 97 | SCS often defined to include straight-line wind, tornado and lightning; sublimited in high-hazard zones; owners push back | [L] | PVU26 (fetch): owners want these "removed from the broad Severe Convective Storm definition, since these perils are often sublimited alongside hail in high-hazard zones". Brokers' view; no policy wording |
| 98 | Fighting Jays policy had a $50M SCS/hail sublimit (about $143,000/MW) | [L] | POWER: "Insurance Insider recently reported that the policy ... included a $50M sub-limit". Relayed; "SCS" scope not stated; the $143k/MW is 50/350 [I] |
| 99 | Sublimits $10-15M on $100M (AM Best 2021); up to $50M (GCube 2022) | [L] | Not opened. A GCube coverage summary says losses exceeded "sublimits of up to $50 million" |
| 100 | Deductibles $500k+ in Texas/Midwest (HUB 2026); SCS deductible percentages | not confirmed | HUB page blocked (403) |
| 101 | Rates about 10 to 30 cents per $100 TIV by 2021 | not confirmed | No source found |
| 102 | Nextracker Hail Pro with DTN: 50% cut in the SCS deductible, contingent on auto-stow; Arkansas municipal project; 23 Apr 2025 | [L] | Release blocked. Search results show its headline "Cut Municipal Solar Insurance Deductible by 50 Percent" and describe "a 50% reduction in the severe convective storm deductible" and retrofit of Hail Pro, DTN forecasts. Commissioned 2022 and the condition about the next hail season not seen |
| 103 | Alliant: up to 50% off rate loads for resilient sites with bespoke insurance in highly exposed zones | [S] | SRA24: "achieve up to a 50% reduction on rate loads for highly exposed natural catastrophe zones" |
| 104 | kWh case study, 140 MW North Central Texas, $100M, verified 53 degree stow for over 90% of past events: 72% cut in the nat-cat rate (a rate, not total premium), dated 3 Sep 2024 | [S] in part | PVM72 (fetch, 11 Nov 2024): "cut its insurance costs by 72%", 140 MW, $100 million, 53 degrees, over 90%; "high-risk hail region" in Texas. The article says "insurance costs", not rate: the report's "rate cut, not premium" is not confirmed. "North Central Texas" is from a search summary of the kWh page (404 when opened). 3 Sep 2024 not confirmed |
| 105 | Hail stow programme: premiums cut by up to 35% (SRA 2023) | [S] | PEI (fetch): "hail stow can reduce property insurance premiums by up to 35%" |
| 106 | NX Horizon telemetry pilot (April 2026), no percentage disclosed | [L] | Search results only |
| 107 | VDE and kWh Hail Stow and Risk Evaluation form launched 17 Apr 2025 | [S] | VDE17: dated "2025-04-17"; "Hail Stow and Risk Evaluation Form" |
| 108 | Hail-hardened modules plus 70 degree stow needed in 13% of the contiguous US; standard 2 mm glass inadequate across 52% | [L] | PVU26 (fetch), brokers' reading of SRA 2026 |
| 109 | Lack of equipment data limits underwriting differentiation | [L] | PVU26 (fetch): "sharing operational data, such as stow and inspection records, to differentiate" |
| 110 | (addition) GCube: hail 1.4% of US solar claims, 54% of loss cost | [L] | PVU25 (fetch) |
| 111 | (addition) kWh excess nat-cat layer, up to $20M extra capacity for SCS and named windstorm | [L] | PV Tech article (fetch): "up to US$20 million in additional capacity" |

## 2. What the checks did to the report's conclusions

1. The S&L Case 16 line items are now read at the source. Every line the report had from snippets or the first pass is right. One reading is wrong: the "unallocated remainder, probably land" ($14.5/kW) is SCADA plus owner's contingency (claim 15). Land is leased and sits in O&M.
2. The $20M against $22.5M conflict is closed at the rule text and the order (claims 46, 50). The new fact is where the amounts sit: the adopted $14M and $20M are about the 89th and 80th percentiles of TSP interconnection costs since 2019 (claim 55). The generator pays above the allowance, so for a 200 to 400 MW plant the interconnection line in the plant's own cost can exceed S&L's $16/kW many times over.
3. Texas solar-only 2024 is $1,331/kW (claim 43), so the report's "TX all-generator $1,260/kW as a reasonable upper-context figure" can be dropped for the solar figure.
4. The NREL per-category split is still unavailable (claim 24). Downstream work should use S&L's split.
5. The insurance rows split three ways: [S] (AXIS, SRA 2024, Alliant, McGill, VDE form), [L] with the article read (PVU26, PVM26, PVM72, PEI), and not confirmed (Alesco, HUB, 10-30 cents).

## 3. Comparison with the earlier notes and the code

### 3a. Plant value

| Source | $/kW (AC) | Year and basis | Tag |
| --- | --- | --- | --- |
| Code: `assets/value.py`, ATB 2025 OCC, Moderate, year 2024 | 1,300.56 | ATB 2025 file; its dollar year "not given in the data file" (the code says so) | the code's input |
| ATB 2025, 2023 and 2025 in the same file | 1,493.85 (2023), 1,246.74 (2025 Moderate) | same | from `reference/atb_utility_pv_occ.json` |
| EIA-860, Texas solar, 2024 installs | 1,331 | nominal, nameplate AC, built cost | [S] |
| EIA AEO2025 EMM, TRE | 1,326 | 2024 USD, overnight | [S] |
| S&L Case 16, national | 1,502 | 2023 USD, overnight | [S] |
| S&L Case 16, Houston factor 0.96 | 1,444 | 2023 USD, overnight | [S] |
| LBNL, ERCOT 2025 COD | 1,450 | real dollars, includes tie-in, network upgrades and construction finance | [S] |
| LBNL, ERCOT 2024 COD (2025 Edition) | 1,380 | same | [S] |

- **Agreement**: the code's 1,300.56 lies 2% below EIA-860 Texas solar 2024 (1,331) and 2% below AEO TRE (1,326), and 10% below LBNL ERCOT 2025 (1,450), which is the broader scope. Replacement value as "today's cost to rebuild" would run from 1,300 (overnight) to 1,450 (all-in) per kWac in Texas.
- **Addition**: S&L's Houston figure and the LBNL scope note show that the ATB number is an overnight figure with no network upgrades. Neither the ATB nor S&L includes the TX interconnection that the PUCT allowance now covers only up to $14-20M per plant.
- **Conflict**: none large. The ATB file does not state its dollar year; AEO and S&L say 2023 and 2024. No value change is needed on this evidence (see 4c).
- **Basis check**: the code multiplies AC capacity by $/kW AC. LBNL and EIA are on AC as well; NREL's benchmark is per Wdc, so it must not be mixed in without the ILR (1.3 to 1.34).

### 3b. Consequence share c = 0.55 and the module share 0.40

- Today: c = 0.55 is modules 0.40 (`module_cost_share`, [P]) plus structure and drives 0.15 [P] (`requirements-wind-impact-v0.md`).
- S&L: modules are 32.0% of overnight cost (supply only). Adding all installation labor (11.7%) gives 43.7%, an upper bound for module replacement without soft costs. So 0.40 sits inside the supported range 0.32 to 0.44 [I]. It is slightly high for supply alone and consistent with supply plus a share of installation.
- S&L: racking, tracker and BOP equipment together are 19.9%. This includes electrical BOP, so structure and drives of 0.15 is a plausible share of that bucket (0.75 of it) [I]. NREL names the tracker sub-lines (torque tubes, piers, rails, drive, actuators, controllers, dampers) but its totals could not be read.
- Together, supply of modules plus the full racking bucket is 51.9%, and with all labor and civil 0.52 + 0.18 = 0.70 as a ceiling [I]. So c = 0.55 is neither contradicted nor pinned; a sensible range is 0.45 to 0.65.
- Cross-check against insurer claims [I]: AXIS's $380,000/MW failed-stow average is 26 to 30% of a $1.26 to 1.45M/MW value, if the MW basis is AC; it is a claim average over partial damage, not a total-loss ratio.
- Earlier notes: run 2 (`pv-fragility-run2-checked.md`, rows 28 and 34) found no component-level tornado or downburst damage ratio and one vendor case (Descartes, undated Texas derecho above 100 mph: 20% of modules shattered, loss about 0.20 of insured value, output down 40% for three months [S, vendor]). This run adds no wind damage ratio, so that cross-check of c = 0.55 stands and nothing here conflicts with it. A loss of 0.20 with 20% of modules broken is consistent with modules carrying most of the loss at that damage level [I].

### 3c. Hail and wind restoration

- Agreement with earlier work: the code has no downtime. Run 2 row 34 (Descartes: output down 40% for three months after 20% of modules shattered) is a second partial-damage case beside Fighting Jays and fits the 90-day partial-output tier [L-class: vendor case study]. Run 3 (its list of points, number 9) already names the AXIS ratio 150k/380k = 0.39 as the only primary figure tied to stow outcome; claim 79 confirms it at the AXIS text. The plan's "days out by damage state [P]" stays [P] except for two anchors (claims 57, 60).
- Addition: ERCOT standalone solar value $23/MWh (claim 40) is a lower price for lost revenue than a hub average; the plan names "ERCOT hub average".

### 3d. Insurance

- Run 3 (`tx-radar-run3-checked.md`) covered some of the same insurance statements. Agreement: the AXIS 150k/380k per MW (claim 79 here); kWh's stow cost of 0.1% of revenue (run 3 row 90 found it, with the NWS watch and warning rule, in a kWh memo, so the rule in claim 84 holds there). Conflict, since resolved: this report attributes the 73% hail share to SRA 2026; run 3 row 109 read it as SRA 2025 (hail 73% of loss dollars, 6% of incidents). Settled in the run 5 check: the 73% and 6% are in SRA 2025's own text (claim 96); the SRA 2026 PDF was not opened. Run 3 also notes the 72% and 90% figures are not independently sourced, as found here (claim 104).
- Addition to run 3: the Lubbock case (claim 85) is a 60 degree stow with under 0.02% module damage in one event with large reported hail: one data point, not a rate.

## 4. Proposals for CA1, M1, plant value and c

All proposals are for review; requirements, plan and code are not edited. Tags give the evidence under each proposal.

### 4a. CA1: plant as components, share of value

Principle: shares are replacement-cost shares of plant value at the S&L cost structure, with a remainder component for what a storm does not reach (grading, civil works, indirect, owner's costs, fees, contingency). The shares sum to 1 so the test "component losses sum to the asset loss" holds.

| Component | Proposed share | Range | Evidence |
| --- | --- | --- | --- |
| Modules, replaced with their installation | 0.40 | 0.36-0.44 | Supply 32.0% [S] (claim 4), plus 4 to 12 points for installation [I] (labor 11.7% for the whole plant [S] claim 8). Keeps today's value |
| Tracker or racking: structure, piers, drives | 0.15 | 0.12-0.20 | S&L bucket "racking, tracker and BOP equipment" 19.9% [S]; structure and drives are most of it [I]; not split at the source |
| Inverters | 0.06 | 0.05-0.07 | Supply 4.6% [S]; plus installation [I] |
| Electrical BOS: collection cables, combiners, grounding, SCADA | 0.06 | 0.04-0.08 | Remainder of the BOP bucket (about 0.05) plus SCADA 0.4% [S] and part of installation [I] |
| Substation and main transformer | 0.06 | 0.05-0.07 | Supply 4.7% [S] (claim 7); plus installation [I] |
| Interconnection (tie line) | 0.01 | 0.01-0.05 | S&L 1.1% [S] with a one-mile line; the TSP interconnection cost is often higher (claim 55) but is TSP-side to $14-20M; keep out of storm loss |
| O&M building | 0.00 | 0.00-0.01 | No source: S&L has no line; NREL puts "maintenance buildings" in site prep [S] claim 25. Fold into the remainder |
| Remainder (civil, indirects, EPC fee, contingency, owner's costs, land-related) | 0.26 | - | 1 minus the rows above [I]. S&L shows these as civil 6.1%, indirects 5.6%, fee 4.2%, EPC contingency 4.5%, owner's 6.3% = 26.7% [S] |

Check: 0.40 + 0.15 + 0.06 + 0.06 + 0.06 + 0.01 = 0.74; remainder 0.26. All the central shares are [I] built on S&L [S]; none is a published damage share. The hazard column of plan §C stays as drafted (modules: hail, wind, tornado; trackers: wind, tornado; inverters, cabling, substation: tornado, flood later).

### 4b. CA1: repair time (days out) and lost revenue

| Item | Proposal | Evidence |
| --- | --- | --- |
| Anchor, mean of nat-cat claims | 240 days ground-up, as the central case for severe damage | [S] claim 57 (all nat-cat and extreme-weather solar claims, not hail only) |
| Anchor, near-total module loss at a small plant | about 200 days (199 from 23 Jun 2023 to the 8 Jan 2024 release) | [S] in part, claim 60; upper bound of the return date |
| Partial-damage cases | 90 days or less to restoration at partial output | [L] (Fighting Jays about 3 months; weak, claims 62, 64) |
| Lower tiers (minor, moderate) | keep as [P]; the report's 1-3, 3-6 and 6-9 months are its inference, not published | no source |
| Component-specific repair times (tracker, inverter, transformer lead times) | none; keep [P] | claim 68: nothing found |
| Partial output during repair | model as linear recovery to full output over the days out, a simplification [P] | none |
| Lost revenue price | ERCOT standalone solar value $23/MWh (2025) as the lower case, hub average as the upper; capacity factor 25% for new plants | [S] claim 40 |
| Cell-crack damage | treat as a small output loss, not an outage: no modern module lost over 3% power in the Kiwa sequence | [S] claim 67 |

### 4c. M1: measures and their costs

| Measure | Cost evidence | Benefit evidence | Proposal |
| --- | --- | --- | --- |
| Steeper stow 60 to 75 degrees, new build | +1.7 to +2.7 c/W foundations against 60 degrees (vendor, modelled, basis unstated) [S] claims 71-72; FM forum about $5M at 250 MW (about 2 c/W) [L] claim 69 | 8% to 1% breakage probability, 3.5 in, no wind, thin-film [S] claim 76; "nearly 50%" [S] claim 78; 83% for 2.0 mm front glass in PVM26 [L] | Carry cost as a range 1.7 to 2.7 c/W, new build only, tagged [S] vendor and [L] FM. Retrofit cost: none found, so no retrofit case |
| More reliable stow (backup power, alerts, sensors) | no price found (claim 75) | Successful stow $150,000/MW against $380,000/MW failed [S] claim 79; 60 degree stow with under 0.02% module damage at Lubbock [L] claim 85 | `p_stow` 0.8 to 0.95 as in plan §M; cost stays break-even only |
| Hail-hardened or thicker glass at repowering | +$0.01 to 0.02/W [L] claim 70; FM about $3M at 250 MW [L] | HS glass claims $50,000/MW higher than tempered [S] claim 79 | `glass_class` case; cost as a range 1 to 2 c/W, tagged [L] |
| Wind dampers and wind stow | New-build dampers about 0.65 c/W [S, with arithmetic] claim 75; no retrofit price | none found in this run | Keep as a case in the tracker wind curve; cost break-even only |
| Joint hail and wind stow rule | no cost: a control rule | none published here | As plan §M |
| Spare module stock | no price found | restoration days (claim 68) | As plan §M; no cost |
| Deductible credit (insurance side) | - | 50% SCS deductible cut with automatic stow [L] claim 102; up to 50% rate-load cut [S] claim 103; 72% cost cut in one Texas case [S] in part claim 104 | Not a loss measure; carry as a scenario on the insurance layer, not on avoided physical loss |

Decision 2 of plan §M (break-even only, or add sourced ranges): the evidence supports ranges only for steeper stow and thicker glass (new build) and nothing else. Proposal: keep "break-even only" as the default and show the two sourced ranges beside the break-even for those two measures.

### 4d. Insurance layer (for the client)

- Net insured loss as in the report's inference: min(max(loss - deductible, 0), sublimit). Parameters as scenarios, not as findings: sublimit $100k to $150k/MW is one case (Fighting Jays, $50M on 350 MW [L]); deductible $250,000 per the broker's "about $250,000" [S] claim 87 is a typical-level scenario, not Texas-specific.
- The market is softening ("double-digit rate reductions are now common" [S]) but insurers still "need a certain deductible or sublimit" in Texas [S]. In North-Central Texas convective wind is likely sublimited together with hail [L] claim 97, so wind and hail share one cap.
- Credits for verified stow and glass are documented but thin: one release (50% deductible, [L]), one trade-press case (72% of cost, [S] in part), Alliant's "up to 50%" rate loads [S]. No Texas rate series exists in the sources read.

### 4e. Plant value and c

- Plant value: keep the ATB 2024 Moderate value ($1,300.56/kW). It agrees within 2% with EIA-860 Texas solar 2024 ($1,331/kW [S]) and AEO TRE ($1,326/kW [S]). Show LBNL ERCOT 2025 ($1,450/kWac [S], all-in) as the upper sensitivity (+11%). Record the dollar year question: the ATB file does not state it (AEO and S&L state 2023 and 2024). Evidence tag: [S] for the comparison figures.
- c = 0.55: no change. It is consistent with the S&L shares (modules 0.32 to 0.44 with installation, structure about 0.15 of a 0.20 bucket). Offer 0.45 to 0.65 as the sensitivity range [I]. A change is not supported until a published damage ratio by component exists; run 2 and this run found none.
- Module share 0.40: keep, with range 0.36 to 0.44 [I].

## 5. Not obtained, for the next pass

1. NREL per-category $/Wdc: needs the Excel model run (macros), or the Fall 2025 Solar Industry Update (NLR) deck.
2. LBNL data workbook (ERCOT 2020-2023 series, component split if any).
3. The kWh/Nextracker release and case-study pages (blocked), SRA 2026 PDF, AXIS "Solar vs Hail" PDF, GCube "Hail No!" PDF.
4. HUB 2026 and the Gallagher, Marsh, WTW and Aon market updates for deductible percentages, sublimit sizes and Texas rate changes.
5. PUCT Items 48 and 90 for the date of adoption and TSPA's own position.
6. Replacement lead times (modules, trackers, inverters, transformers): ask vendors or EPCs; no public source was found by two research passes.
