# Mozambique river flood: status at the pause of 15 December 2026

Written 2026-12-15 before travel. Everything below is on branch `flood/m0` (pushed to GitHub, not merged into
`main`) unless it says otherwise. Nothing is running: no downloads, builds, agents or local servers. The Texas
hail and wind work is separate, in worktree `wt-texas` on `hail/next`; its status is in `status-2026-12-15.md`.

## Where the work stands

Requirements and plan: `docs/flood/mozambique_requirements.md`, `docs/flood/mozambique_implementation_plan.md`
(reviewed and revised 15 Dec; PR #5 merged the first version into `main`, the revisions are on this branch).

| Stage | State | Where |
| --- | --- | --- |
| Review of requirements and plan | Done. Massingir release cases from the research report, checked at source: 10,000, 14,000 (central), 17,000 m³/s; 22,000 is combined flow, a plausibility check only | `docs/research/mozambique-massingir-releases-checked.md` |
| Check 0 | Done. crc-sdk 1.2.0 reads the JRC maps 2.1.2 (built on GloFAS v4.0) at Chókwè exactly as the independent reader does | M0 inventory §1 |
| M0 inventory | Pass. Both regressions pass (Brooklyn rain, JRC 39 of 39) | `docs/flood/mozambique_m0_inventory.md` |
| M1 JRC hazard | Pass, 11 checks. 8.16 million wet pixels in the country; the country read through crc-sdk extrapolates to 205 min, so the plan's fallback ran (Gaza and a sample, all agree) | `docs/flood/reports/MZ1-jrc-hazard.md`, record `site/flood/tests/records/m1.json` |
| Page | First version: JRC depth by return period, Chókwè at 90 m, permanent water, provinces, layer dates | `site/mozambique/`, `just flood-mozambique-page`, view with `just serve` → http://localhost:8000/mozambique/ |
| M2 exposure by province | Not started | plan M2 |

Also on this branch: the validation package opens HTTPS with the certifi bundle (the Mac's bundle lacks the
root the JRC servers use); the flood gallery sorts stages F, C, M by number.

## Decisions waiting for Yuri

| What | Where | Recommendation |
| --- | --- | --- |
| M1b, a GloFAS v5.0 check of the JRC maps (proposal written by another session) | plan, end | Decide after your own check of v5.0-based maps (Q12) |
| Q13, GloFAS version for the 2026 run | requirements §12 | Deferred; both considered; due before the M8 freeze |
| Request messages to ARA-Sul, DNGRH, Mathe and Persson | M0 inventory, Appendix A | Edit and send; they cover the Massingir log, water levels and the Chókwè gauge zero |
| EWDS account for GloFAS downloads | M0 inventory §6 | Needed by M7, not Scope A |
| Accept the staged JRC regression re-run on the validation page | `just validation-accept jrc-flood` | Optional; nothing changed |
| Upstream note: crc-sdk's own HTTPS fails on the macOS certificate bundle | MZ1 report | After review, through `local/upstream-review.md` |
| Merge `flood/m0` into `main` | GitHub | After you have looked at the page; `just regen` then `just ci` first |

## Next

1. Retry the population sources (WorldPop, GHSL), which were unreachable on 15 Dec (decided: retry before M2).
2. M2: exposure by province (population, Google Open Buildings, WorldCover). Large downloads: not on a phone
   hotspot.
3. Then M3 (Chókwè score against EMSR857; AOI 01 covers the box) and M4 (gallery, page, note), then the
   owner review that ends Scope A.
