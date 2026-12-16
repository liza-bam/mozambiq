# MZ4: Mozambique Scope A, note for the owner

Date: 16 December 2026. Stages M0 to M3 are merged into `main`; the page release (map-first page and story) is
in PR on `design/mozambique-map`. Every number below is copied from a record or a report named beside it.

## Headline numbers

| What | Number | Where |
| --- | --- | --- |
| Land flooded at 100 years, JRC maps 2.1.2 (GloFAS v4.0), permanent water excluded | 37,866 km² (63,043 km² with permanent water; permanent water is 39.9% of it) | `site/mozambique/data/meta.json`, MZ1 |
| People in flood water at 100 years | 1,534,148, 4.3% of GHSL's 35,744,249 | MZ2 |
| Buildings and cropland in flood water at 100 years | 608,567 buildings; 471,537 ha | MZ2 |
| Gaza at 100 years | 192,017 people; 157,646 buildings; 105,528 ha | MZ2 |
| Provinces with most people in water at 100 years | Sofala 525,021; Zambézia 352,660 | MZ2 |
| JRC map against the 18 Jan 2026 radar delineation at Chókwè (EMSR857, product 2216) | best match 10 years: CSI 0.657 (95% interval 0.628 to 0.685), hit rate 0.963, bias 1.43 | MZ3 |
| Terrain-fill baseline (uncorrected GLO-30) on the same footprint | CSI 0.589 (0.550 to 0.626); JRC higher by 0.068 (0.046 to 0.093), in every resample | MZ3 |

## Measured crc-sdk read time (M1)

- Check 0: the Chókwè and Guijá box (110,392 pixels with a depth) read through crc-sdk 1.2.0 in 46 s, peak 520 MB,
  every depth equal to the independent reader's (M0 inventory §1).
- The country in 351 pieces of 0.5°: three pieces took 105.11 s, which extrapolates to 205 minutes, over the plan's
  90-minute limit, so the plan's fallback ran: 51 pieces (Gaza and a sample) in 1,645.05 s (27.4 min), peak 793.5 MB,
  none failed, all agreeing with the independent reader on counts (MZ1).
- Exposure and scoring therefore read the publisher's files directly; MZ1 shows crc-sdk reads them identically.

## What surprised

1. The best-matching return period is the shortest one published (10 years), and every JRC map floods more than the
   radar saw (bias 1.43 to 1.54). The delineation is from 18 Jan, two to three days after the peak.
2. The EMS area of interest at Chókwè (AOI 01) covers 10.5% of the study box, the Limpopo corridor, not the whole
   box as M0 stated (corrected). Scores describe that corridor only.
3. The EMS dashboard's "flooded area" for 2216 (113,524.2 ha) equals the union of the observed flood and the
   service's modelled flood; the observed flood alone is 87,857.6 ha (M3 record, `area_against_api`). Only the
   observed layer is used as truth.
4. Permanent water is 39.9% of the 100-year flooded area; the page now leads with land only.
5. Open Buildings v3 has almost no buildings in Cabo Delgado (checked on the source cell, not a processing fault).
6. WorldPop's file server refused every connection from two networks; GHSL is used (Q4).
7. GHSL comes out 4.85% above INE's 2025 projection, just inside the 5% limit.
8. The spurious-depth mask hardly matters: under 0.5% of national exposure, no pixel at Chókwè.

## What Scope B should change (suggestions for decision)

1. Truth closer to the peak: rank the satellite sources by the §8 rule before scoring, and look for an image of
   15 to 16 Jan; the first estimate 2212 (16 Jan) scored CSI 0.238 at bias 4.0 and needs a look before use.
2. Score inside the mapped corridor explicitly, or add a truth source that covers the whole domain.
3. Terrain: the uncorrected baseline is already within 0.07 CSI of JRC; M5's vegetation and building correction and
   along-flow distance (instead of straight-line) should come before any claim against it.
4. River cells for terrain fill are all permanent-water pixels (canals and pans included); use a derived channel.
5. Data still missing: a rice map (owner to supply; requirements in MZ2), infrastructure (the Nirandjan cross-check
   was cut), WorldPop as a population cross-check, and primary licence pages for EMS, GLO-30, JRC and GHSL, whose
   wording differs between sources.
6. Q13 (GloFAS version for the 2026 run) is still open and due before the M8 freeze.

## Not done in Scope A

- FR-6 Nirandjan cross-check (cut first in M2).
- EMS flood-depth raster opened but not used.
- Province-level comparison with INE; only the national total was checked.
