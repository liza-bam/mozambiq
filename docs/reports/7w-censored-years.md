# Gust regions and censored annual maxima (sensitivity to rule W-d)

Branch `hail/radar-north` · awaiting review. Every number is read from `docs/reports/7w-censored-years.data.json`, written by `python -m crc_lab.wind.censored_years` from the statewide wind build of 2026-12-13T22:14:02+00:00. Regions are rebuilt with the same code (`regions.build`: climate divisions, merges by H1, index flood) on three samples.

## In short

- **TX-05 Trans Pecos + NM-05 Central Valley + NM-08 Southern Desert + NM-07 Southeastern Plains**: as built H1 2.26, 50-year GEV 36.15 m/s; censored_as_missing: H1 -0.11, 35.23 m/s (TX-05 Trans Pecos + NM-07 Southeastern Plains); limit_0.25: H1 0.29, 35.52 m/s (TX-05 Trans Pecos).
- **TX-06 Edwards Plateau**: as built H1 10.79, 50-year GEV 38.26 m/s; censored_as_missing: H1 -0.61, 35.56 m/s (TX-06 Edwards Plateau); limit_0.25: H1 -0.63, 36.28 m/s (TX-06 Edwards Plateau).
- **AR-01 Northwest**: as built H1 3.65, 50-year GEV 33.73 m/s; censored_as_missing: H1 1.8, 33.21 m/s (AR-01 Northwest); limit_0.25: H1 3.65, 33.73 m/s (AR-01 Northwest).
- **NM-02 Northern Mountains**: as built H1 7.12, 50-year GEV 36.82 m/s; censored_as_missing: H1 0.28, 36.49 m/s (NM-02 Northern Mountains + NM-05 Central Valley + NM-08 Southern Desert + NM-03 Northeastern Plains); limit_0.25: H1 -0.9, 35.05 m/s (NM-02 Northern Mountains + NM-05 Central Valley + NM-08 Southern Desert).
- **NM-03 Northeastern Plains**: as built H1 8.04, 50-year GEV 39.55 m/s; censored_as_missing: H1 0.28, 36.49 m/s (NM-02 Northern Mountains + NM-05 Central Valley + NM-08 Southern Desert + NM-03 Northeastern Plains); limit_0.25: H1 0.86, 40.25 m/s (OK-01 Panhandle + NM-03 Northeastern Plains + OK-02 North Central + NM-07 Southeastern Plains).
- **Censored years are years without remarks, not calm years** (neighbour check below): in them the nearest station's median maximum is at least 24.2 m/s, far above the 13.25 m/s floor (for some stations lower than in their other years). At the floor these years pull a station's mean down and make its region look heterogeneous.
- **For Yuri**: (a) keep W-d as accepted (stations censored in more than half their years out, the floor kept otherwise); (b) treat censored years as missing (every station kept); (c) W-d at 0.25. My proposal: (b), as it keeps the stations' measured years and removes the floor's pull; (c) loses 4 stations.

## Stations with censored years

| Station | Name | Complete years | Share censored |
| --- | --- | --- | --- |
| USW00023051 | CLAYTON MUNI AIR PK | 26 | 0.50 |
| USW00022010 | DEL RIO INTL AP | 26 | 0.46 |
| USW00023052 | RATON MUNI CREWS FLD AP | 22 | 0.46 |
| USW00013973 | JUNCTION KIMBLE CO AP | 22 | 0.46 |
| USW00053954 | ROGERS MUNI AP | 18 | 0.22 |
| USW00023009 | ROSWELL IND AIR PK | 26 | 0.08 |
| USW00012959 | MCALLEN MILLER INTL AP | 26 | 0.08 |
| USW00023040 | WINK FAA AP | 24 | 0.04 |
| USW00093987 | LUFKIN ANGELINA CO AP | 25 | 0.04 |
| USW00012947 | COTULLA LA SALLE CO AP | 25 | 0.04 |
| USW00023048 | TUCUMCARI MUNI AP | 25 | 0.04 |
| USW00023023 | MIDLAND ODESSA | 26 | 0.04 |
| USW00023007 | CHILDRESS MUNI AP | 26 | 0.04 |
| USW00003971 | DALLAS REDBIRD AP | 26 | 0.04 |
| USW00012904 | HARLINGEN RIO GRANDE VLY INTL | 26 | 0.04 |

## Neighbour check

For each station censored in more than 0.25 of its years, the nearest qualifying station. If a censored year were a calm year, the neighbour's maximum in it would be low; if it is a year without peak-wind remarks, the neighbour's maximum is ordinary.

| Station | Neighbour | km | Years both measured | Median ratio (station / neighbour) | Years censored here only | Neighbour median then (m/s) | Neighbour median otherwise (m/s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| JUNCTION KIMBLE CO AP | SAN ANGELO | 118.1 | 12 | 0.79 | 10 | 24.2 | 30.1 |
| DEL RIO INTL AP | DEL RIO LAUGHLIN AFB | 14.0 | 13 | 0.9 | 6 | 30.4 | 32.7 |
| CLAYTON MUNI AIR PK | DALHART FAA AP | 71.8 | 13 | 0.97 | 12 | 27.8 | 30.2 |
| RATON MUNI CREWS FLD AP | CLAYTON MUNI AIR PK | 125.2 | 12 | 0.94 | 1 | 26.8 | 27.8 |

## Regions

`as_built`: censored years at the 25-kt floor (13.25 m/s). `censored_as_missing`: censored years dropped (stations with fewer than 10 left are dropped). `limit_0.25`: stations censored in more than 0.25 of their years dropped. Variants may merge divisions differently and number regions anew, so a region is compared with as built only where it holds the same divisions.

### as_built: 113 stations, 2,711 station-years

| Region | Stations | Years | H1 | Index (m/s) | 50-year GEV | 50-year Gumbel | GEV vs as built |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 TX-03 North Central | 15 | 361 | 1.58 | 26.26 | 35.75 | 38.72 | — |
| R2 TX-08 Upper Coast + LA-07 Southwest + LA-04 West Central | 13 | 320 | -0.45 | 23.93 | 33.84 | 34.45 | — |
| R3 TX-07 South Central | 12 | 281 | 1.41 | 24.89 | 34.25 | 34.7 | — |
| R4 OK-07 Southwest + OK-04 West Central + OK-02 North Central + OK-01 Panhandle | 9 | 201 | -1.13 | 28.7 | 39.17 | 39.65 | — |
| R5 TX-05 Trans Pecos + NM-05 Central Valley + NM-08 Southern Desert + NM-07 Southeastern Plains | 8 | 194 | 2.26 | 27.03 | 36.15 | 42.85 | — |
| R6 AR-07 Southwest + AR-05 Central + AR-04 West Central + OK-06 East Central | 7 | 169 | 0.8 | 24.31 | 31.7 | 34.61 | — |
| R7 TX-04 East Texas | 6 | 153 | 0.07 | 22.99 | 30.58 | 33.43 | — |
| R8 TX-01 High Plains | 5 | 128 | 1.05 | 28.71 | 40.31 | 44.48 | — |
| R9 TX-10 Lower Valley | 5 | 127 | 1.34 | 22.15 | 31.16 | 35.54 | — |
| R10 OK-05 Central | 5 | 117 | -0.63 | 28.3 | 36.3 | 38.36 | — |
| R11 TX-06 Edwards Plateau | 5 | 113 | 10.79 | 24.52 | 38.26 | 41.96 | — |
| R12 TX-02 Low Rolling Plains | 4 | 96 | 1.34 | 29.17 | 39.66 | 46.2 | — |
| R13 AR-01 Northwest | 4 | 92 | 3.65 | 23.31 | 33.73 | 35.52 | — |
| R14 OK-03 Northeast | 3 | 78 | 1.55 | 23.93 | 30.97 | 33.94 | — |
| R15 NM-02 Northern Mountains | 3 | 72 | 7.12 | 23.77 | 36.82 | 40.48 | — |
| R16 LA-01 Northwest | 3 | 70 | 0.71 | 25.08 | 33.61 | 34.29 | — |
| R17 NM-03 Northeastern Plains | 3 | 70 | 8.04 | 26.75 | 39.55 | 47.49 | — |
| R18 TX-09 Southern | 3 | 69 | -0.53 | 25.22 | 34.72 | 39.14 | — |

### censored_as_missing: 113 stations, 2,650 station-years

| Region | Stations | Years | H1 | Index (m/s) | 50-year GEV | 50-year Gumbel | GEV vs as built |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 TX-03 North Central | 15 | 360 | 1.13 | 26.3 | 35.88 | 38.24 | +0.13 |
| R2 TX-08 Upper Coast + LA-07 Southwest + LA-04 West Central | 13 | 320 | -0.45 | 23.93 | 33.84 | 34.45 | +0.00 |
| R3 TX-07 South Central | 12 | 281 | 1.41 | 24.89 | 34.25 | 34.7 | +0.00 |
| R4 OK-07 Southwest + OK-04 West Central + OK-02 North Central + OK-01 Panhandle | 9 | 201 | -1.13 | 28.7 | 39.17 | 39.65 | +0.00 |
| R5 AR-07 Southwest + AR-05 Central + AR-04 West Central + OK-06 East Central | 7 | 169 | 0.8 | 24.31 | 31.7 | 34.61 | +0.00 |
| R6 NM-02 Northern Mountains + NM-05 Central Valley + NM-08 Southern Desert + NM-03 Northeastern Plains | 8 | 163 | 0.28 | 27.89 | 36.49 | 38.72 | — |
| R7 TX-04 East Texas | 6 | 152 | -0.15 | 23.05 | 30.81 | 32.48 | +0.23 |
| R8 TX-05 Trans Pecos + NM-07 Southeastern Plains | 6 | 146 | -0.11 | 26.88 | 35.23 | 40.49 | — |
| R9 TX-01 High Plains | 5 | 127 | 0.36 | 28.83 | 40.49 | 40.66 | +0.18 |
| R10 TX-10 Lower Valley | 5 | 124 | 0.11 | 22.36 | 31.13 | 34.52 | -0.03 |
| R11 OK-05 Central | 5 | 117 | -0.63 | 28.3 | 36.3 | 38.36 | +0.00 |
| R12 TX-02 Low Rolling Plains | 4 | 95 | -0.05 | 29.34 | 39.11 | 40.68 | -0.55 |
| R13 TX-06 Edwards Plateau | 5 | 91 | -0.61 | 27.25 | 35.56 | 39.31 | -2.70 |
| R14 AR-01 Northwest | 4 | 88 | 1.8 | 23.77 | 33.21 | 33.06 | -0.52 |
| R15 OK-03 Northeast | 3 | 78 | 1.55 | 23.93 | 30.97 | 33.94 | +0.00 |
| R16 LA-01 Northwest | 3 | 70 | 0.71 | 25.08 | 33.61 | 34.29 | +0.00 |
| R17 TX-09 Southern | 3 | 68 | -1.62 | 25.4 | 34.82 | 36.74 | +0.10 |

### limit_0.25: 109 stations, 2,615 station-years

| Region | Stations | Years | H1 | Index (m/s) | 50-year GEV | 50-year Gumbel | GEV vs as built |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 TX-03 North Central | 15 | 361 | 1.58 | 26.26 | 35.75 | 38.72 | +0.00 |
| R2 TX-08 Upper Coast + LA-07 Southwest + LA-04 West Central | 13 | 320 | -0.45 | 23.93 | 33.84 | 34.45 | +0.00 |
| R3 TX-07 South Central | 12 | 281 | 1.41 | 24.89 | 34.25 | 34.7 | +0.00 |
| R4 OK-01 Panhandle + NM-03 Northeastern Plains + OK-02 North Central + NM-07 Southeastern Plains | 8 | 186 | 0.86 | 28.68 | 40.25 | 45.26 | — |
| R5 AR-07 Southwest + AR-05 Central + AR-04 West Central + OK-06 East Central | 7 | 169 | 0.8 | 24.31 | 31.7 | 34.61 | +0.00 |
| R6 TX-04 East Texas | 6 | 153 | 0.07 | 22.99 | 30.58 | 33.43 | +0.00 |
| R7 TX-01 High Plains | 5 | 128 | 1.05 | 28.71 | 40.31 | 44.48 | +0.00 |
| R8 TX-10 Lower Valley | 5 | 127 | 1.34 | 22.15 | 31.16 | 35.54 | +0.00 |
| R9 OK-05 Central | 5 | 117 | -0.63 | 28.3 | 36.3 | 38.36 | +0.00 |
| R10 OK-07 Southwest + OK-04 West Central | 5 | 110 | -1.72 | 28.16 | 36.43 | 38.75 | — |
| R11 TX-05 Trans Pecos | 4 | 98 | 0.29 | 26.97 | 35.52 | 42.56 | — |
| R12 TX-02 Low Rolling Plains | 4 | 96 | 1.34 | 29.17 | 39.66 | 46.2 | +0.00 |
| R13 NM-02 Northern Mountains + NM-05 Central Valley + NM-08 Southern Desert | 4 | 95 | -0.9 | 26.63 | 35.05 | 37.59 | — |
| R14 AR-01 Northwest | 4 | 92 | 3.65 | 23.31 | 33.73 | 35.52 | +0.00 |
| R15 OK-03 Northeast | 3 | 78 | 1.55 | 23.93 | 30.97 | 33.94 | +0.00 |
| R16 LA-01 Northwest | 3 | 70 | 0.71 | 25.08 | 33.61 | 34.29 | +0.00 |
| R17 TX-09 Southern | 3 | 69 | -0.53 | 25.22 | 34.72 | 39.14 | +0.00 |
| R18 TX-06 Edwards Plateau | 3 | 65 | -0.63 | 27.86 | 36.28 | 40.17 | -1.98 |

## Plants: 50-year GEV gust of the plant's region, change from as built (m/s)

| Variant / plants | Plants | Changed (> 0.05 m/s) | Min | Median | Max |
| --- | --- | --- | --- | --- | --- |
| censored_as_missing/all | 250 | 192 | -2.70 | +0.00 | +0.23 |
| censored_as_missing/study_area | 146 | 146 | -2.70 | +0.13 | +0.23 |
| limit_0.25/all | 250 | 55 | -1.98 | +0.00 | +0.00 |
| limit_0.25/study_area | 146 | 30 | -1.98 | +0.00 | +0.00 |

