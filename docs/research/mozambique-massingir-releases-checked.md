# Massingir releases, January 2026: statements of the Deep Research report checked at their sources

Date: 2026-12-15. Checked by: Opus (main session), for review.

Scope: the figures in `docs/research/deep-research/mozambique-massingir-releases-2026-12-15.md` (the report) that
set the Elefantes boundary cases in FR-13 and the plausibility checks in §6 of
`docs/flood/mozambique_requirements.md`. The report is kept unedited. Tags follow
`docs/research/tx-wind-run1-checked.md`:

- **[S]** read in the primary text; a quote of at most 25 words and the URL are given.
- **[L]** lead: only from search, secondary text or the report; not opened at its primary text.
- **[I]** the report's own calculation or inference.

The AIM pages returned HTTP 500 on 15 Dec 2026, from both a fetch agent and `curl`. They were read in the
Internet Archive copies named below, captured from 7 Mar 2026 (three) and 16 Oct 2026 (one). The CFBR paper
was read as text with `pdftotext`. Pages read are in the session scratch folder only.

## Checked statements

| # | Report's statement | Tag | Source and quote |
| --- | --- | --- | --- |
| 1 | DNGRH puts the Massingir release at about 15,000 m³/s and the combined Limpopo flow at about 22,000 m³/s; relayed by INGD president Luísa Meque, 15 Jan 2026 | [S] | AIM, 15 Jan 2026, archived `web.archive.org/web/20260307163444/https://aimnews.org/2026/01/15/descargas-de-massingir-forcam-evacuacao-no-vale-do-limpopo/`: "descargas na ordem dos 15 mil metros cúbicos de água por segundo, volume que, adicionado ao caudal natural do rio Limpopo, eleva o fluxo para cerca de 22 mil" |
| 2 | Minister Fernando Rafael, same day: about 10,000 m³/s, the first time discharges of this size were recorded | [S] | Same article: "A barragem está a libertar cerca de 10 mil metros cúbicos de água por segundo. É muita água e, pela primeira vez, registamos descargas deste volume" |
| 3 | 9,600 m³/s is a capacity given by AIM with no source named; reservoir at 127 m against a 131 m crest | [S] | AIM, 16 Jan 2026, archived `web.archive.org/web/20260307164510/https://aimnews.org/2026/01/16/drama-de-cheias-a-vista-chokwe-e-guija-submersos/`: "incluindo o descarregador principal, com uma capacidade de escoamento de 9.600 metros cúbicos por segundo"; "na cota 127 metros, quando o coroamento da barragem é de 131 metros". No source is named in the passage. |
| 4 | 17,000 m³/s rests on STV, relayed by AIM | [S] | AIM English, 16 Jan 2026, archived `web.archive.org/web/20260307172405/https://aimnews.org/2026/01/16/flooding-worsens-in-southern-mozambique/`: "According to reports on the independent television station STV, in a few hours the amounts of water discharged by the dam rose from 10,000 to 17,000" |
| 5 | About 14,000 m³/s "in the last eight days", cut to about 3,000; Chókwè water level about 8.5 m on 21 Jan against a peak of almost 10 m | [S] | AIM, 21 Jan 2026, archived `web.archive.org/web/20261016142918/https://aimnews.org/2026/01/21/ruptura-de-barragem-na-africa-do-sul-pode-agravar-cheias-em-maputo/`: "passando de cerca de 14 mil metros cúbicos por segundo, registados nos últimos oito dias, para aproximadamente três mil"; "actualmente com cerca de 8,5 metros, contra um pico que atingiu quase 10 metros". The article quotes DNGRH director Agostinho Vilanculos; the 14,000 sentence is the article's own wording, not a direct quote. |
| 6 | Main gated spillway: 6,830 m³/s at the normal retention level (125 m); 6 bays 18 m wide with 11 m sector gates | [S] | CFBR paper (Del Rey, Munguambe, Moquet), `barrages-cfbr.eu/IMG/pdf/3.04.2.securisation_barrage_massingir.pdf`: "d'une capacité de 6 830 m3/s sous la cote de Retenue Normale (RN)"; "6 passes de 18 m de large, chacune fermée par une vanne secteur de 11 m" |
| 7 | Bottom outlets about 1,560 m³/s at the normal retention level | [S] | Same: "La capacité d'évacuation de ces deux conduites est d'environ 1 560 m3/s sous la cote de RN" |
| 8 | Auxiliary spillway: 14 Fusegates, about 9,000 m³/s at the maximum flood level of 129.5 m; tipping in four groups at 127.00, 127.15, 127.30 and 127.45 m | [S] | Same: "évacuateur de crues auxiliaire d'une capacité de 9 000 m3/s environ sous la cote des PHE"; "Rehausse de la cote des PHE à 129,5 m"; tipping table at 127,00 / 127,15 / 127,30 / 127,45 |
| 9 | Design inflows (2002 hydrology): 1,000-year 14,260, 10,000-year 26,710 m³/s; routed 10,000-year outflow 21,000 m³/s; February 2000 peak 15,800 m³/s at the dam | [S] | Same: design-flood table; "Q max sortant: 21 000 m3/s"; "Un débit de pointe de 15 800 m3/s fut relevé au droit du barrage" |
| 10 | 9,600 m³/s fits the main spillway alone at about 127 m; total outflow possible at 127.0 to 127.5 m is about 11,500 to 17,000 m³/s; 22,000 m³/s as a release needs about 129.5 m | [I] | The report's weir calculation from items 6 to 8; not a published rating curve |
| 11 | 6,500 m³/s on about 19 Jan, after 5,000 m³/s on 18 Jan (Gaza governor) | [L] | AIM 19 Jan page not opened (report: server error); search text and O.Económico only |
| 12 | All 14 Fusegates tipped and are being replaced | [L] | O País, not opened |
| 13 | ARA-Sul: the bottom outlet ran at maximum capacity in January 2026; the auxiliary spillway had never operated before | [L] | allAfrica and O.Económico, not opened |

## What this changes

FR-13, §6, §7, §11, §14 and the M7 and M9 steps, on branch `docs/mozambique-review`:

- Three Elefantes release cases replace five: 10,000 (items 2), 14,000 (item 5, central) and 17,000 m³/s
  (item 4, at the edge of item 10), with 15,000 m³/s (item 1) as an optional sensitivity run.
- 22,000 m³/s is a combined flow below the confluence (item 1), used only as an upper plausibility check at
  Chókwè, never as a release.
- 9,600 m³/s is retagged as the main spillway's capacity at about 127 m (items 3, 10), not the dam's capacity.
- No case is held at its peak for days: 14,000 m³/s for eight days is about 9.7 km³ [I], more than three times
  the reservoir's capacity [L].
