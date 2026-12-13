# Texas Utility-Scale PV: Capital Cost Breakdown, Hail/Wind Restoration Times, Resilience-Measure Costs, and Hail Insurance Pricing (research update, 13 December 2026)

Bottom line: a Texas/ERCOT single-axis PV plant built in 2024–2025 cost roughly $1.26–1.45 million per MWac all-in, with modules about a third of a bottom-up estimate; no source publishes hail-specific restoration times or vendor prices for most resilience retrofits; and insurers currently price hail through severe-convective-storm (SCS) sublimits and deductibles in a softening market, crediting verified steep stow and hail-hardened modules.

## Pages that could not be opened (read this first)

Findings that depend on these pages are labelled "secondary only" (seen only in search-engine snippets or third-party summaries) wherever they appear below.

| Page / document | What happened | Findings affected |
|---|---|---|
| PUCT Project 55566 adopted order, ftp.puc.texas.gov/.../25.195/55566adt.pdf | Fetch returned a client error | Final allowance amounts, rulemaking record statistics (Q15) |
| PUCT 16 TAC §25.195 rule text, ftp.puc.texas.gov/.../25.195/25.195.pdf | Fetch returned a client error | Same (Q15); amounts taken from search snippets of this PDF and of the Texas Register |
| EIA / Sargent & Lundy capital cost report, eia.gov/.../capital_cost_AEO2025.pdf | Opened, but text truncated before Case 16 (Table 16-1, p. 98) and Appendix A (location factors) | Case 16 line items and Texas location factors (Q15) |
| EIA generator construction costs 2024, eia.gov/electricity/generatorcosts | Opened, but truncated before the "Solar PV by top five states" table | Texas solar-only 2024 cost (Q15) |
| DOE PV System Cost Benchmarks 2025Q1 Figure 1 and PVSCM ZIP ("UPV 2025Q1.txt") | Image and ZIP not machine-readable | Per-category $/Wdc values (Q15) |
| Gallagher (Australia) "Energy, Power & Renewables Insurance Market Update" PDF | Blocked by bot protection | Rate-trend statements (Q18) |

Not opened in this pass, because no direct PDF was located or the search budget ran out: the AXIS "Solar vs. Hail" report PDF, kWh Analytics Solar Risk Assessment (SRA) 2023/2025/2026 PDFs, GCube "Hail No!" (2023), FM 2026 Power & Renewables report, VDE Americas/Wells Fargo hail stow memorandum (2024), Marsh/WTW/Aon/Alliant market updates, and the LBNL 2026 Excel data file. Claims from these are labelled "secondary only" or "first pass, not re-verified".

## TL;DR

- **Cost (Q15):** LBNL's 2026 Edition puts 2025-COD ERCOT PV at $1.45/Wac ($1.13/Wdc) versus $1.69/Wac nationally; EIA-860 shows all 2024 Texas generator additions at $1,260/kW versus $1,865/kW for US solar; the S&L bottom-up case ($1,502/kWac, 2023$) implies modules ≈32%, racking/tracker/BOP equipment ≈20%, inverters ≈5%, substation ≈5%, labor+civil ≈18%, EPC indirects/fee/contingency ≈14%, owner's costs ≈5%, interconnection ≈1%. The PUCT generation interconnection allowance was adopted at $14M (≤138 kV) and $20M (>138 kV), not $22.5M.
- **Restoration (Q16):** The only published loss-duration statistic is the 240-day average ground-up downtime for nat-cat/extreme-weather solar claims (vs 136 days mechanical/electrical), from AXIS Capital's 9 July 2025 press release covering five years of its claims; case evidence ranges from about 3 months (Fighting Jays, which its owner said kept operating at reduced capacity) to about 6.5 months (Scottsbluff, near-total module loss; NPPD announced it repaired, re-commissioned and back in operation on 8 January 2024); nothing published relates downtime to damage extent, or gives utility-scale module, tracker or inverter lead times.
- **Mitigation and insurance (Q17–18):** Published cost signals are directional only (tracker 75° foundations +2.75–3.75 ¢/W per a vendor; hail-resistant modules +$0.01–0.02/W per DuraMAT; FM forum ~$5M vs ~$3M at 250 MW); benefits are better documented (75° vs 60° cuts modeled breakage probability 8%→1%; successful stow halves average claim). Insurers credit verified auto-stow, ≥70° stow and hail-hardened/tempered glass via lower SCS deductibles (a 50% deductible cut, conditional on auto-stow, in the kWh Analytics/Nextracker Arkansas case study of April 2025), lower rate loads (up to 50%, Alliant) and premium differentiation, but no Texas-specific rate-change series for 2023–2026 was found.

## Key Findings

1. ERCOT is the cheapest US region for utility-scale PV in LBNL's sample,\[1\] and Texas costs sit roughly 15–30% below US averages on every public dataset reviewed.
2. The first-pass interconnection conflict resolves to $20M above 138 kV: $22.5M was the proposed (2023-basis) figure; the adopted rule uses 2024-basis amounts of $14M/$20M, effective 7 March 2024, with allowances beginning 1 January 2026.\[2\]\[3\]
3. Downtime after hail is long relative to the physical repair: the binding constraint in published cases is claim adjustment, procurement and re-commissioning, but no source quantifies the split.
4. Resilience benefits (damage-probability reductions, claim-size reductions) are much better published than resilience costs; most retrofit, backup-power, alert-service and damper prices are simply not published.
5. Insurance has shifted from the 2020–2023 hard market (higher deductibles, hail sublimits, capacity withdrawal) to a softening market in 2025–2026, but SCS sublimits persist in high-hazard zones such as North-Central Texas, and brokers warn the credit for resilience is about future insurability rather than today's price.\[4\]\[5\]

---

## Q15. Cost breakdown of a Texas utility-scale PV plant, 2020–2026

### 15.1 EIA / Sargent & Lundy (January 2024), Case 16

Source: EIA, *Capital Cost and Performance Characteristics for Utility-Scale Electric Power Generating Technologies*, January 2024 (S&L report SL-018001 Final Rev A, 6 Dec 2023), https://www.eia.gov/analysis/studies/powerplants/capitalcost/pdf/capital_cost_AEO2025.pdf

- **Total overnight cost: $1,502/kW, 2023 USD, AC basis, 150 MWac single-axis tracking, bifacial mono modules; fixed O&M $20.23/kW-yr (excludes property tax and insurance).** Provenance: read in primary (Table 1-2).\[6\]\[7\]\[8\]
- **Scope conditions (read in primary):** costs are overnight (no financing); interconnection assumes a one-mile transmission line at 115–500 kV and no substation upgrades; owner's costs include development, permitting, land and interconnection; tax credits excluded.\[8\] This means S&L's $16/kW interconnection understates real Texas interconnection costs where network upgrades or TSP-built substations are charged to the generator.
- **Line items (2023 USD, $/kWac):**

| Line item | Value | Share of $1,502 | Provenance |
|---|---|---|---|
| Module supply | $481/kW ($72.15M) | 32.0% | Secondary only (search snippet of primary Table 16-1)\[8\] |
| Racking, tracker and BOP equipment supply | $299/kW | 19.9% | First pass, not re-verified |
| Inverter supply | $69.3/kW ($10.395M) | 4.6% | Secondary only (search snippet of primary)\[8\] |
| Main transformer and substation | $70/kW | 4.7% | First pass, not re-verified |
| Installation labor | $175.5/kW ($26.325M) | 11.7% | Secondary only (search snippet of primary)\[8\] |
| Civil | $91/kW | 6.1% | First pass, not re-verified |
| Indirects | $84.5/kW | 5.6% | First pass, not re-verified |
| EPC fee | $63.8/kW | 4.2% | First pass, not re-verified |
| EPC contingency | $67/kW (snippet shows $10,052,000 = $67.0/kW) | 4.5% | Secondary only; snippet attribution to Case 16 unconfirmed\[8\] |
| Owner's services | $70.4/kW (S&L: 5% of EPC cost) | 4.7% | Value first pass; 5% rule secondary only\[8\] |
| Electrical interconnection | $16/kW | 1.1% | First pass, not re-verified |
| Unallocated remainder (probably land) | ≈$14.5/kW | ≈1.0% | Researcher's arithmetic: listed items sum to $1,487.5/kW |

- **DC/AC ratio 1.3:** not verified; an EIA discussion slide cites an inverter loading ratio of 1.4 for the PV+storage case, so the Case 16 DC/AC ratio should be checked against p. 94–96.\[7\]
- **Texas location adjustment factors (Appendix A, Table 1-16):** not found in this pass; the only row seen was Huntsville, AL (factor 0.98, $1,480/kW). As a proxy, EIA's *Assumptions to AEO2025: Electricity Market Module* (April 2025) Table 4 gives **$1,326/kW (2024 USD) for solar PV with tracking in the TRE (ERCOT) region vs a $1,379/kW base**, an implied regional multiplier of ≈0.96 (researcher's arithmetic).\[8\]\[9\]\[10\] Provenance: read in primary (via a PUDL mirror of the EIA PDF, by the research subagent).

### 15.2 DOE / NREL (now NLR) PV System Cost Benchmark, Q1 2025

Source: DOE, *Solar Photovoltaic System Cost Benchmarks* (page updated 2 Sep 2026), https://www.energy.gov/cmei/systems/solar-photovoltaic-system-cost-benchmarks

- **Utility PV-only, 100 MWdc: MSP $1.07/Wdc, MMP $1.12/Wdc, O&M $20/kWdc-yr; 2024 USD; DC basis.** PV + 240 MWh ESS: MSP $1.71/Wdc, MMP $1.81/Wdc, O&M $33/kWdc-yr.\[11\] Provenance: read in primary.
- **Reference system (read in primary):** about 167,000 bifacial 600 W modules (21.9% efficiency) assembled in the US from Southeast Asian cells (45X credit $70/kWdc; AD/CVD duties on cells); domestic single-axis trackers on 155 ha; 19 European 4 MWac central inverters (76 MWac, ILR 1.34).\[11\]
- **Per-category values (module, inverter, SBOS, EBOS, fieldwork, office work, other): not found.** They exist only in Figure 1 (image) and the PVSCM ZIP file, neither of which could be read.\[11\]
- **Label conflict:** NLR's *Fall 2025 Solar Industry Update* (slide 30) labels the same bars "MMP/MSP" = 1,066/1,115 $/kWdc, i.e., MSP above MMP, and states that utility-scale PV "would be 5% more expensive" without market distortions; the DOE page reports MSP $1.07 below MMP $1.12.\[11\]\[12\] Treat the DOE page (newer) as authoritative, but this should be checked in "UPV 2025Q1.txt". Provenance: both read in primary (subagent).
- **Q1 2023 benchmark (MSP $0.97, MMP $1.16/Wdc, 2022 USD):** first pass, not re-verified.\[13\]

### 15.3 LBNL Utility-Scale Solar, 2026 Edition (October 2026)

Source: Seel, Mulvaney Kemp et al., LBNL, https://emp.lbl.gov/sites/default/files/2026-10/Utility%20Scale%20Solar%202026%20Edition%20Slides.pdf

All values are real dollars (LBNL deflates with the BEA GDP deflator), capacity-weighted unless stated, and preliminary for 2024–2025 COD. Provenance: read in primary unless noted.

| Metric | Value | Basis / conditions |
|---|---|---|
| US 2025 COD installed cost | $1.69/Wac ($1.31/Wdc) | 181 projects, 23.4 GWac; up 2% from 2024\[1\] |
| US 2024 COD (revised in 2026 Ed.) | $1.65/Wac | Earlier 2025 Edition said $1.61/Wac ($1.22/Wdc)\[1\]\[12\]\[14\] |
| US medians | $1.77/Wac (2025), $1.74/Wac (2024) | Typical project\[1\] |
| **ERCOT 2025 COD** | **$1.45/Wac ($1.13/Wdc)** | Lowest of all regions\[1\] |
| ERCOT 2024 COD (2025 Edition) | $1.38/Wac ($1.06/Wdc) | Secondary only (search snippet of LBNL 2025 slides)\[14\] |
| US 2023 COD (2024 Edition) | $1.43/Wac ($1.08/Wdc) | Secondary only (search snippet); ERCOT-specific 2020–2023 values not found (in the Excel data file, not opened)\[15\] |
| Size effect, 2025 | $1.65/Wdc (5–20 MW), $1.54 (20–100), $1.38 (100–250), $1.21 (250–800); >250 MW $1.53/Wac vs <20 MW $2.10/Wac\[1\] | |
| Tracking vs fixed, 2025 | $1.69 vs $1.72/Wac; $1.31 vs $1.30/Wdc | 96% of new capacity tracked\[1\] |
| O&M (FERC Form 1 utilities) | ≈$11/kWac-yr or ≈$7/MWh (median, 2025) | Excludes insurance, property tax, land royalties\[1\] |
| Deployment 2025 | ERCOT 8.7 GWac; Texas 8.9 GWac; average project 127 MWac; ILR ≈1.3\[1\] | |

- **Cost scope (read in primary):** aligned with EIA-860 Schedule 5B, including civil/structural, equipment, electrical, indirects, owner's costs including tie-in and possible network upgrades, and construction finance.\[1\] So LBNL totals are more inclusive than S&L's overnight figure.
- **Component breakdown:** LBNL publishes no module/BOS split for utility-scale PV; nothing published.

### 15.4 EIA-860 generator construction costs, 2024 installs (released 6 July 2026)

Source: https://www.eia.gov/electricity/generatorcosts (nominal USD, nameplate basis; PV nameplate is AC in EIA-860).

- **US solar PV, 2024 installs: $1,865/kW**, 30,265 MW at new plants; total $57.5 billion.\[16\] Provenance: read in primary.
- **Texas, all generator types installed 2024: $1,260/kW**, 13,078 MW at new plants (92 plants), $17.9 billion.\[16\] Provenance: read in primary. Because Texas 2024 additions were dominated by solar and batteries, this is a reasonable upper-context figure but not a solar-only number.
- **Texas solar-only 2024 ($1,331/kWac in the first pass): not verified** (page truncated before the solar-by-state table).
- Earlier US solar averages: $1,561/kW (2021), $1,588/kW (2022).\[17\]\[18\] Provenance: secondary only (EIA Today in Energy snippets).

### 15.5 Texas PUC generation interconnection allowance (Project 55566, 16 TAC §25.195)

- **Adopted amounts: $14,000,000 for interconnections at or below 138 kV and $20,000,000 above 138 kV, stated as "2024 amounts", with the allowance beginning 1 January 2026 and adjusted annually by the BLS Consumer Price Index.** The order was adopted 15 February 2024 (Item 90) and the rule took effect 7 March 2024 (Item 91).\[2\]\[19\] Provenance: secondary only (search snippets of the rule PDF, the adopted order, the Texas Register and the PUC filings list; PDFs could not be opened).
- **Resolution of the $20M vs $22.5M conflict:** the November 2023 proposal used 2023 amounts of $12M (≤138 kV) and $22.5M (>138 kV); TSPA argued for a single $22.5M allowance. The adopted order raised the lower tier to $14M and reduced the upper tier to $20M.\[3\]\[20\]\[21\] **$20M is final.**
- **Applicability:** SGIAs executed after 31 December 2025 (secondary only, from TSPA's summary of the proposed rule); a transmission-level generator becomes eligible for a new allowance ten years after initial energization for modifications (secondary only, rule-text snippet).\[2\]\[22\]
- **Historical cost statistics from the record:** the only figure found is CenterPoint's recommendation of a $17M allowance at 138 kV, described as approximately the 95th percentile of its historical project costs at that voltage (secondary only).\[21\] Averages, medians, other percentiles and substation share: not found.

---

## Q16. Repair and restoration times after hail or wind damage

### 16.1 Portfolio statistics

- **AXIS Capital press release (9 July 2025) on its report "Solar vs. Hail: Pivoting Away from Danger":** across five years of AXIS claims data, natural catastrophe and extreme weather claims average **240 days of ground-up downtime**, vs **136 days** for mechanical/electrical breakdown and **78 days** for theft/vandalism. Days are ground-up (before any waiting period). Provenance: AXIS press release and trade press; the report PDF itself was not opened.
- **Hail-specific or wind-specific downtime:** not found. AXIS does not break the 240 days out by peril in any accessible text.
- **kWh Analytics SRA 2024 (O&M logs, mostly utility-scale, average age 3.7 years):** inverters cause 59% of lost energy and 55% of O&M ticket duration; DC distribution issues account for 28% of O&M time/labor but 13% of lost energy.\[23\] Provenance: read in primary. Relevance: routine-failure durations, not storm restoration.

### 16.2 Case evidence

| Event | Plant / conditions | Damage extent | Restoration evidence | Provenance |
|---|---|---|---|---|
| Scottsbluff, NE, 23 Jun 2023 | 4.375 MWac community solar, Array trackers; hail stow apparently not achieved | ~13,650 of ~14,000 modules destroyed (softball-size hail) | NPPD news release of 8 Jan 2024: repaired, re-commissioned and returned to operation (≈6.5 months); APPA reports GenPro used a 17-person crew; adjusters on site 29 Jun | Secondary only (NPPD release and APPA/Star-Herald via search snippets) |
| Fighting Jays, Fort Bend Co., TX, 15–16 Mar 2024 | 350 MWac; 75–100 mm hail on 16 Mar | Large share of modules damaged; early media said 100% replacement; VDE: stowed sections had no direct damage | A CIP spokesperson said in March 2024 (via PV Tech) that the plant kept operating safely at reduced capacity; only CCR-Mag, a weak source, says it was operational again by June 2024 (≈3 months) | Secondary only |
| Midway Solar, Pecos Co., TX, May 2019 | 178 MW; Hanwha Q cells modules, owner 174 Power Global (pv magazine, 2021) | >400,000 of 685,000 modules | Restoration duration not found; Gallagher Specialty and Alesco (broker sources) put insurance losses at $85M, while pv magazine (2021) gave $70M and POWER $70–80M; the conflict is unresolved, with $85M the broker-sourced figure | Secondary only |
| Longroad Prospero I/II, West Texas, 1 Jun 2022 | 710 MWdc, thin-film, stowed at 60° 28 minutes before storm | ~1/3 of stowed modules damaged where hail exceeded 2 in; minimal below 2 in\[23\] | Not reported | Read in primary (SRA 2024) |

- **Module, tracker and inverter replacement lead times for utility-scale plants:** nothing published found. Search results returned only residential repair blogs (2–12 weeks), which are not applicable.
- **Restoration time vs damage extent:** nothing published found.
- **EIA-923 recovery analyses:** nothing published found; LBNL notes only that storm damage can depress first-year capacity factors.\[1\]
- **Partial-damage relevance (read in primary, SRA 2024, Kiwa PVEL):** after its hail stress sequence (ice balls up to 50 mm), no modern module lost more than 3% power; Kiwa recommends replacing only modules that develop hot spots.\[23\] This supports modelling cell-crack damage as a small output loss rather than a forced outage.

---

## Q17. Costs of resilience measures

| Measure | Published cost | Conditions | Provenance |
|---|---|---|---|
| 75°–78° tracker capability (new build) | ≈$5M | Illustrative 250 MW project, FM forum; described as directional, not a benchmark\[24\] | Secondary only (PV Tech, 2026) |
| Hail-resilient modules (new build) | ≈$3M at 250 MW; DuraMAT: +$0.01–0.02/W (≈1–2% of installed cost; $2.5–5M at 250 MW)\[24\] | Same source | Secondary only |
| Higher-tilt tracker foundations | 3.75 ¢/W at 55°, 4.8 ¢/W at 60°, 6.5–7.5 ¢/W at 75° (70–100% more) | Vendor (FlexRack) preliminary modelling\[25\] | Secondary only (vendor blog) |
| Steeper stow, VDE view | Trackers stowing at maximum tilt "may be slightly more expensive" (more steel); operational costs negligible\[26\] | Interview, 2025 | Secondary only (pv magazine USA) |
| Retrofitting a steeper stow on existing trackers | Not found (GameChange says HailStow can be retrofitted to Genius Tracker; no price)\[27\] | — | Not found |
| Backup stow power / UPS / per-row batteries | Not found (Nextracker states NX Horizon stows without grid power; no price) | — | Not found\[28\] |
| Hail alert / forecasting subscriptions (DTN, Xweather, others) | Not found | — | Not found |
| Hail sensors (e.g., GroundWork Eyewitness) | Not found | — | Not found |
| Thicker/tempered glass at repowering (2.0 HS vs 2.5/2.5 vs 3.2 mm tempered) | Only the DuraMAT +$0.01–0.02/W premium; no per-format price | — | Secondary only / not found |
| Wind dampers / torsional damper retrofits | Not found | — | Not found |

**Benefit parameters (for pairing with costs):**

- **75° vs 60° stow:** modeled module-damage probability fell from 8% to 1% (87% reduction) for 3.5-inch hail, no wind, thin-film (First Solar S6+) modules, Longroad/Nextracker with VDE and RETC data.\[23\]\[29\] Provenance: read in primary (SRA 2024). The 33% (50°) / 8% (60°) / 1% (75°) series is secondary only (pv magazine summary).\[30\] AXIS separately reports "nearly 50%" lower breakage probability from 60° to 75° (lab and modelling; secondary only).\[31\]\[32\]
- **Stow success vs failure (AXIS claims):** average hail claim $150,000/MW with successful stow vs $380,000/MW for trackers that failed to stow and $340,000/MW for fixed tilt; heat-strengthened-glass claims average $50,000/MW more than fully tempered.\[31\]\[33\]\[34\] Provenance: secondary only (AXIS press release; MW basis not stated).
- **Glass:** RETC data show 3.2 mm tempered glass/backsheet modules are roughly twice as resilient (kinetic energy at 50% breakage probability) as 2.0 mm heat-strengthened glass/glass.\[35\] Provenance: secondary only (RETC web summary of SRA 2023).\[36\] SRA 2026 defines hail-hardened modules as typically 2.5 mm/2.5 mm glass/glass.\[4\]
- **Caution on stow physics:** GroundWork testing found impact energy at 75° about 30–40% higher than the cosine-squared model predicts (secondary only, PV Tech);\[24\] the "48% overestimate for ~3-inch hail" figure from the first pass was not re-verified.
- **Revenue cost of stowing:** kWh Analytics modelled a 200 MW Texas single-axis site stowing at 60° during all NWS severe-thunderstorm watches, warnings and advisories: $12,000/yr production loss (0.1% of $9.75M revenue at a $22/MWh PPA) vs a $2M/yr property premium reduction.\[37\]\[38\] **Correction:** this appeared in SRA 2023 coverage (2023 trade press), not SRA 2024, which was read in full and does not contain it. Provenance: secondary only.

---

## Q18. How insurers price hail for PV in Texas

### 18.1 Market direction 2023–2026

- **Hard market legacy:** a broker quoted by Insurance Business described solar-farm deductibles moving from $25,000 to $250,000; insurers now say they will write Texas solar subject to "a certain deductible or sublimit".\[39\] Provenance: secondary only.
- **2025–2026 softening:** WTW reported a softening renewable market in 2025 with more capacity, lower rates and shorter DSU waiting periods (secondary only, Lexology summary); Gallagher's 2026 update says hail-stow and module testing are leading insurers to revise catastrophe loadings and expects rate reductions to continue in 2026 (secondary only, snippet; PDF blocked). kWh Analytics' 2026 broker council (AmWins, McGriff, WTW, Aon, CAC, Marsh, Brown & Brown, Renewable Guard) confirmed property rates for renewables "have been reducing" (read in kWh-authored pv magazine USA article, June 2026).\[4\]\[5\]\[40\]
- **Texas-specific rate changes, 2023–2026: not found.** No source gives percentage rate changes for Texas solar property. For the hard-market period, broker Alesco Risk Management (cited by GCube) reports convective-storm rates rose about 20–50%, and in some unusual cases by as much as 400% over 18 months (secondary only).
- **Loss context:** Gallagher Re (April 2026, with AXIS) reports SCS was at least 47% of global insured catastrophe losses in 2025 ($60B), and SCS/hail was 42% (>$200B) of US insured losses since 2020; AXIS closed claims 2019–2025 show hail at 27% of global nat-cat solar losses by amount, >1 million modules damaged, $342M gross; kWh SRA 2026 puts hail at 73% of insured solar losses by amount.\[4\]\[41\]\[42\] Provenance: secondary only (pv magazine summaries) except the 73% figure, read in the kWh-authored article.

### 18.2 Structure: sublimits, deductibles, definitions

- **SCS definition:** carriers often define SCS to include straight-line wind, tornado and lightning as well as hail, and frequently sublimit it in high-hazard zones; sponsors are pushing back against applying hail-driven sublimits to derecho, tornado and lightning.\[4\] Provenance: read (kWh-authored article, 2026). Implication: in North-Central Texas, convective wind losses usually sit inside the same sublimit as hail.
- **Sublimit examples:** Fighting Jays policy reportedly had a **$50M SCS/hail sublimit** on a 350 MW plant (≈$143,000/MW, researcher's arithmetic) (secondary only, Insurance Insider via POWER).\[43\] First-pass examples ($10–15M on a $100M farm, AM Best 2021; sublimits up to $50M, GCube 2022) were not re-verified.
- **Deductibles:** $500k+ in Texas/Midwest (HUB 2026) and percent-of-TIV SCS deductibles were first-pass findings, not re-verified; typical Texas SCS deductible percentages: not found.
- **Rates per $100 TIV:** the ~10 to ~30 cents per $100 TIV by 2021 figure is first pass, not re-verified.
- **Lender requirements:** nothing published found beyond commentary that hail-limit sizing causes friction with lenders and tax equity (secondary, opinion).\[44\]

### 18.3 Which resilience features earn credit, and how much

| Feature | Credit documented | Source and provenance |
|---|---|---|
| Automated hail stow (Nextracker Hail Pro + DTN forecasts, tailored thresholds, overnight full stow) | **50% reduction in SCS deductible**, contingent on auto-stow being enabled by the next hail season | kWh Analytics / Nextracker case study PDF (April 2025) and Business Wire release (23 April 2025); Arkansas municipal project commissioned in 2022; secondary only |
| Resilient design + operations + bespoke insurance | **Up to 50% reduction on rate loads** in highly exposed nat-cat zones\[23\] | Alliant Power, SRA 2024; read in primary |
| Verified 53° stow on a 140 MW North Central Texas project valued at $100M, stowing for over 90% of past hail events | **72% reduction in the nat-cat insurance rate** (a rate cut, not a cut to total premium) | kWh Analytics case study, 3 September 2024; secondary only |
| Hail stow programme | Premiums cut by **up to 35%**\[45\] | kWh Analytics (2023 trade press); secondary only |
| Real-time stow telemetry (Nextpower NX Horizon) | "Premium differentiation" pilot, April 2026; no % disclosed | kWh Analytics; secondary only\[29\] |
| Hail Stow and Risk Evaluation form (VDE + kWh) | Basis for crediting demonstrated stow, launched 17 April 2025\[46\] | VDE Americas; secondary only\[46\] |
| Hail-hardened modules (2.5/2.5 mm or ≥3.2 mm tempered) + ≥70° stow | Needed for 13% of contiguous US (mainly central/southern plains); standard 2 mm glass inadequate across 52% of US\[4\] | SRA 2026; read in kWh-authored article\[47\] |
| Equipment documentation (module make/model) | Brokers say lack of equipment data limits underwriting differentiation\[4\] | Read (kWh-authored article) |

Marsh's Luke Slemeck framed the point bluntly: "Resilience isn't really about cost savings. It's about continued insurability."\[4\] Swiss Re, Munich Re, FM, GCube, Aon, WTW, McGriff and Renewable Guard published no feature-specific credit percentages in the material reviewed.

---

## Implications for the screening model (researcher's inference, not published fact)

1. **Replacement value per plant.** Use a Texas TIV of about $1.26–1.45M/MWac (EIA-860 Texas all-generator 2024 and LBNL ERCOT 2025), or $1.06–1.13/Wdc where DC capacity is known. Apply S&L shares to split value: modules ≈32%, racking/tracker/BOP ≈20%, inverters ≈5%, substation/transformer ≈5%, labor ≈12%, civil ≈6%, EPC soft costs ≈14%, owner's costs ≈5%, interconnection ≈1%.
2. **Hail damage curve.** Hail primarily destroys modules (plus some labor, removal and disposal). A failed-stow AXIS average of $380k/MW is about 26–30% of a $1.26–1.45M/MW TIV, close to module supply plus installation labor (≈$0.48M + part of $0.18M per MWac). Cap module-only hail damage at about 40–45% of TIV unless trackers are structurally damaged. Model successful stow as roughly halving loss ($150k vs $380k/MW).
3. **Convective wind.** Wind damage hits trackers, racking and modules together, so its damage ratio can exceed the module share; no published Texas wind-loss ratios were found, so treat this as a sensitivity.
4. **Downtime tiers (H3 res-5 screening).** Minor (<10% of modules): 1–3 months, partial output. Moderate (10–50%): 3–6 months. Severe (>50%): 6–9 months, with AXIS's 240-day mean as the central case for catastrophic claims. Scottsbluff (≈6.5 months, small plant, near-total loss) and Fighting Jays (≈3 months to restored operation while partially generating) bracket these, but both are weakly sourced.
5. **Mitigation economics per 100 MWdc.** 75° capability costs about +$2.75–3.75M in foundations (vendor) or about $2M per 100 MW (FM forum scaled); hail-hardened modules cost about +$1–2M. Benefit: 50–87% lower breakage probability at 75° vs 60%; stow revenue loss ≈0.1%/yr.
6. **Insurance layer.** Net insured loss = min(max(ground-up − SCS deductible, 0), SCS sublimit). Use an SCS sublimit of about $100–150k/MW for exposed Texas sites (Fighting Jays implied $143k/MW). Treat the deductible as a scenario parameter ($250k–$500k+ or a percentage of TIV), with a 50% deductible reduction where verified auto-stow exists. Losses above the sublimit fall to the owner, which is the main reason to map tail hail hazard at plant level.

---

## Summary table

| Q | Short answer | Key numbers | Sources | Confidence |
|---|---|---|---|---|
| 15 | ERCOT PV is the cheapest US region; modules ≈1/3 of bottom-up cost; PUCT allowance $14M/$20M | LBNL ERCOT 2025 $1.45/Wac ($1.13/Wdc), US $1.69/Wac; EIA-860 2024 US solar $1,865/kW, TX all-gen $1,260/kW; S&L $1,502/kWac (2023$), modules $481/kW; DOE Q1 2025 $1.07/$1.12/Wdc (2024$); AEO2025 TRE PV $1,326/kW | LBNL 2026 Ed.; EIA-860 2024 (2026); EIA/S&L Jan 2024; DOE benchmark 2025Q1; PUCT 55566 (2024) | Read in primary (totals, LBNL, EIA-860, DOE totals); secondary only (S&L line items, PUCT amounts); not found (DOE categories, TX location factors, ERCOT 2020–23) |
| 16 | No hail-specific downtime published; nat-cat claims average 240 days; cases 3–6.5 months | 240 vs 136 vs 78 days (AXIS); Scottsbluff 23 Jun 2023 → 8 Jan 2024; Fighting Jays ≈3 months | AXIS 2025; NPPD 2024; POWER; Houston Chronicle; SRA 2024 | Secondary only (durations); not found (lead times, extent-to-duration relation) |
| 17 | Costs mostly unpublished; directional figures only | 75° foundations 3.75→6.5–7.5 ¢/W; DuraMAT +$0.01–0.02/W; FM $5M vs $3M at 250 MW; 75° vs 60°: 8%→1% | PV Tech 2026; FlexRack; SRA 2024; AXIS 2025 | Read in primary (benefit, SRA 2024); secondary only (costs); not found (retrofit, backup power, alerts, sensors, dampers) |
| 18 | SCS sublimits/deductibles in a softening market; credits for verified stow and hardened modules | 50% SCS deductible cut (kWh/Nextracker, Apr 2025); up to 50% rate-load cut (Alliant); 72% nat-cat rate cut on a 140 MW North Central Texas project with verified 53° stow (kWh, Sep 2024); $50M sublimit on 350 MW; hail 73% of losses | SRA 2024, 2026; kWh case study; Insurance Business; Gallagher Re 2026; POWER | Read in primary (Alliant, SRA 2026 article); secondary only (most); not found (Texas rate-change series, deductible %, lender rules) |

---

## What's missing / what to search for next

1. **S&L Table 16-1 and Appendix A Table 1-16:** download the EIA PDF offline and read pp. 94–99 (all line items, DC/AC ratio, module count) and Texas city factors (Dallas, Houston, Austin, San Antonio, Lubbock).
2. **DOE 2025Q1 per-category values:** unzip the PVSCM file (data.nlr.gov ... 2025Q1 PV System Cost Benchmark Model.zip) and read "UPV 2025Q1.txt"; resolve the MSP/MMP label conflict.
3. **LBNL ERCOT 2020–2024 series:** open "Utility Scale Solar 2026 Edition Datafile.xlsx" (CapEx by region tab) on emp.lbl.gov.
4. **EIA-860 Texas solar-only 2024:** download generator_costs.xlsx (2024 tables) and the 2020–2023 archives.
5. **PUCT 55566 record:** retrieve Items 48 and 90 and TSP comments (CenterPoint, Oncor, AEP Texas) via interchange.puc.texas.gov for interconnection cost distributions.
6. **Hail-specific downtime:** request the AXIS report PDF ("Solar vs Hail" on axiscapital.com) and GCube "Hail No!"; search "business interruption" plus "hail" in Insurance Insider; pull EIA-923 monthly generation for Fighting Jays and Midway to measure recovery.
7. **Resilience prices:** search Nextpower/Array/GameChange/FTC investor presentations and 10-Ks for software/retrofit pricing; DTN and Xweather enterprise pricing; VDE Americas/Wells Fargo hail stow memorandum (2024).
8. **Insurance terms:** obtain Marsh, WTW, Aon and Alliant renewable energy market updates (2023–2026), HUB 2026, kWh SRA 2025 and 2026 PDFs, and FM 2026 Power & Renewables report for deductible percentages, sublimit sizes and rate changes.

## Sources

1. <https://emp.lbl.gov/sites/default/files/2026-10/Utility%20Scale%20Solar%202026%20Edition%20Slides.pdf>
2. [CHAPTER 25. SUBSTANTIVE RULES RELATING TO ELECTRIC SERVICE PROVIDERS.](https://ftp.puc.texas.gov/public/puct-info/agency/rulesnlaws/subrules/electric/25.195/25.195.pdf)
3. [\~\* TEX\>\~ PUBL\~ 4 Filing Receipt Filing Date - 2023-11-30 04:25:47 PM](https://interchange.puc.texas.gov/Documents/55566_48_1349598.PDF)
4. [Fire, hail, and the hard lessons: Brokers weigh in on the 2026 Solar Risk Assessment - pv magazine USA](https://pv-magazine-usa.com/2026/06/09/fire-hail-and-the-hard-lessons-brokers-weigh-in-on-the-2026-solar-risk-assessment/)
5. [Energy and power - Lexology](https://www.lexology.com/library/detail.aspx?g=c085acec-cc0c-4f49-a99f-c11af96caa26)
6. [Power Plant Economics](https://usnuclearpowerplants.com/financials)
7. [EIA Electricity, Coal, and Renewables Long-Term Modeling Team](https://www.eia.gov/analysis/studies/powerplants/capitalcost/pdf/Capital_Cost_Study_Discussion_Slides.pdf)
8. <https://www.eia.gov/analysis/studies/powerplants/capitalcost/pdf/capital_cost_AEO2025.pdf>
9. <https://docs.catalyst.coop/pudl/en/stable/_downloads/fcef77222b0e504440dfa03fa3984d08/eiaaeo_2025_electricity_market_assumptions.pdf>
10. [Assumptions to the Annual Energy Outlook 2025: Electricity Market Module](https://docs.catalyst.coop/pudl/en/nightly/_downloads/fcef77222b0e504440dfa03fa3984d08/eiaaeo_2025_electricity_market_assumptions.pdf)
11. [Solar Photovoltaic System Cost Benchmarks](https://www.energy.gov/cmei/systems/solar-photovoltaic-system-cost-benchmarks)
12. [Fall 2025 Solar Industry Update](https://docs.nlr.gov/docs/fy26osti/96969.pdf)
13. [U.S. Solar Photovoltaic System and Energy Storage Cost Benchmarks, With Minimum Sustainable Price Analysis: Q1 2023](https://docs.nlr.gov/docs/fy23osti/87303.pdf)
14. [US Utility-Scale Solar - 2025 Data Update](https://emp.lbl.gov/sites/default/files/2025-10/Utility%20Scale%20Solar%202025%20Edition%20Slides.pdf)
15. [Utility-Scale Solar, 2024 Edition](https://eta-publications.lbl.gov/sites/default/files/2024-10/utility_scale_solar_2024_edition_slides.pdf)
16. [Electricity - Construction cost data for electric generators - U.S. Energy Information Administration (EIA)](https://www.eia.gov/electricity/generatorcosts)
17. [U.S. Energy Information Administration logo](https://www.eia.gov/todayinenergy/detail.php?id=63485)
18. [U.S. Energy Information Administration logo](https://www.eia.gov/todayinEnergy/detail.php?id=60562)
19. [Filings for 55566 - PUC Interchange](https://interchange.puc.texas.gov/Search/Filings?ControlNumber=55566)
20. [1 PROJECT NO. 55566 GENERATION INTERCONNECTION § PUBLIC UTILITY COMMISSION §](https://texas-solar-power-association.squarespace.com/s/TSPA-Reply-Comments-on-Proposed-Rule-1-18-23-P-55566.pdf)
21. [Adopted Rules Title 16](https://www.sos.state.tx.us/texreg/archive/March12024/Adopted%20Rules/16.ECONOMIC%20REGULATION.html)
22. [1 PROJECT NO. 55566 GENERATION INTERCONNECTION § PUBLIC UTILITY COMMISSION §](https://texas-solar-power-association.squarespace.com/s/TSPA-Comments-on-Proposed-Rule-1-4-24-P-55566.pdf)
23. <https://kwhanalytics.com/wp-content/uploads/2025/02/Solar-Risk-Assessment-2024-1.pdf>
24. [Hail-hardened modules](https://www.pv-tech.org/hail-resilience-pv-module-tracker-combination/)
25. [Rethinking Hail Resilience in Utility-scale Solar](https://www.flexrack.com/post/rethinking-hail-resilience)
26. [Addressing hail damage risks in utility-scale solar](https://pv-magazine-usa.com/2025/04/21/addressing-hail-damage-risks-in-utility-scale-solar/)
27. [Solar tracker repowering emerges as key to sustaining older arrays](https://www.pv-magazine.com/2025/10/20/solar-tracker-repowering-emerges-as-key-to-sustaining-older-arrays/)
28. [kWh Analytics and Nextracker Collaborate to Cut Municipal Solar Insurance Deductible by 50 Percent Through Innovative Hail Stow Technology](https://www.streetinsider.com/Business+Wire/kWh+Analytics+and+Nextracker+Collaborate+to+Cut+Municipal+Solar+Insurance+Deductible+by+50+Percent+Through+Innovative+Hail+Stow+Technology/24673565.html)
29. [New pilot program from kWH Analytics will reward hail-ready solar projects with lower insurance costs - pv magazine USA](https://pv-magazine-usa.com/2026/04/07/new-pilot-program-from-kwh-analytics-will-reward-hail-ready-solar-projects-with-lower-insurance-costs/)
30. [Weather-related damage to solar assets exceed modeling expectations by 300%](https://www.pv-magazine.com/2024/06/12/weather-related-damage-to-solar-assets-exceed-modeling-expectations-by-300/)
31. [AXIS Capital Holdings Limited - AXIS Global Energy Special Report Highlights Extent of Severe Weather Impact on Solar Technology](https://investor.axiscapital.com/investors/press-releases/news-details/2025/AXIS-Global-Energy-Special-Report-Highlights-Extent-of-Severe-Weather-Impact-on-Solar-Technology-2025-hbZw1R8iIJ/default.aspx)
32. [Hail causes more than half of solar panel weather claims, report reveals](https://www.insurancebusinessmag.com/us/news/breaking-news/hail-causes-more-than-half-of-solar-panel-weather-claims-report-reveals-542131.aspx)
33. [Hail behind over half of solar panel damage claims, Axis says](https://www.bermudareinsurancemagazine.com/hail-behind-over-half-of-solar-panel-damage-claims-axis-says)
34. [Hail responsible for 55% of solar PV weather claims in North America: AXIS Capital - Reinsurance News](https://www.reinsurancene.ws/hail-responsible-for-55-of-solar-pv-weather-claims-in-north-america-axis-capital/)
35. [Solar farm pelted by giant hail as severe storm ripped through Nebraska](https://www.renewableenergyworld.com/solar/community-solar/solar-farm-pelted-by-giant-hail-as-severe-storm-ripped-through-nebraska/)
36. [Module Glass Impacts Hail Resiliency — RETC, LLC](https://retc-ca.com/news/module-glass-impacts-hail-resiliency)
37. [Texas hailstorm damages thousands of solar panels at 350MW farm - Power Engineering International](https://www.powerengineeringint.com/solar/texas-hailstorm-damages-thousands-of-solar-panels-at-350-mw-farm/)
38. [FTC Solar's new automatic hail stow solution aims to protect solar panels from the elements](https://www.renewableenergyworld.com/solar/ftc-solars-new-automatic-hail-stow-solution-aims-to-protect-solar-panels-from-the-elements/)
39. [Renewable energy buyers gain leverage as insurer appetite surges](https://www.insurancebusinessmag.com/us/news/breaking-news/renewable-energy-buyers-gain-leverage-as-insurer-appetite-surges-579094.aspx)
40. [Energy, Power & Renewables Insurance Market Update](https://www.ajg.com/au/-/media/files/gallagher/au/news-and-insights/energy-power--renewables-insurance-market-update.pdf)
41. [Rising Hail Risk Poses Growing Threat to Solar Farm Insurability - Risk & Insurance : Risk & Insurance](https://riskandinsurance.com/rising-hail-risk-poses-growing-threat-to-solar-farm-insurability/)
42. [How hail is rewriting the solar insurance rulebook - pv magazine Global](https://www.pv-magazine.com/2026/05/12/how-hail-is-rewriting-the-solar-insurance-rulebook/)
43. [Best Practices for Mitigating Hail Damage to Solar Projects](https://www.powermag.com/best-practices-for-mitigating-hail-damage-to-solar-projects/)
44. [Carbon Rank](https://crudemacro.substack.com/p/implications-of-texas-hail-storm)
45. [Solar Farm Pelted by Giant Hail as Severe Storm Ripped Through Nebraska - World-Energy](https://www.world-energy.org/article/34074.html)
46. [Prepare for hail season—and reduce solar insurance premiums](https://www.vde.com/en/vde-americas/newsroom/prepare-for-hail-season)
47. [kWh Analytics reveals top risk management challenges for renewable energy generation and battery energy storage systems](https://www.solarplaza.com/resource/13473/press-release-kwh-analytics-reveals-top-risk-management-challenges-for-renewable-energy-generation-and-battery-energy-storage-systems-2026/)
