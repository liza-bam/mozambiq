# MZ6. Satellite inventory, truth set and depth from extents at Chókwè (stage M6)

Generated from `site/flood/tests/records/m6.json` (2026-12-17T00:47:57Z); do not edit.

> Independent screening study using public data. Not an official flood hazard map and not endorsed by any Mozambican authority.

**Verdict: pass.** Requirements FR-11, FR-12 and FR-16; plan M6 steps 1 to 9.

> **Hold-out (FR-16).** Every 2026 layer, outline, table, figure and depth raster lies under a `holdout_2026` folder; this report and the record name 2026 numbers because they are not tuning code. Tuning code (M8) may not read them: `tests/flood/test_m6_holdout.py`.

## Checks

| Check | Verdict | Value | Threshold | Note |
| --- | --- | --- | --- | --- |
| synthetic_tests | pass | 0 tests failed | 0 | 25 passed, 1 skipped in 5.73s |
| extent_in_domain_2000 | pass | 1 layers | >= 1 | 92 acquisition rows; judged (cover 20% of the domain or more): landsat7_20000301 32%; not judged: none |
| extent_in_domain_2013 | pass | 4 layers | >= 1 | 180 acquisition rows; judged (cover 20% of the domain or more): landsat7_20130123 26%, unosat_sp_20130124 48%, unosat_tx_20130124 76%, gfd_dfo4023 100%; not judged: none |
| extent_in_domain_2026 | pass | 14 layers | >= 1 | 152 acquisition rows; judged (cover 20% of the domain or more): ems_2275 21%, gfm_20260116t1622 59%, gfm_20260117t0318 44%, unosat_s1_20260123 78%, unosat_s1_20260124 100%; not judged: ems_2212 13%, ems_2216 18%, ems_2243 18%, ems_2270 18%, ems_2278 18%, ems_2285 18%, ems_2213 10%, ems_2221 10%, ems |
| depth_raster_per_extent | pass | 0 extents | 0 | DEM: $FLOOD_CACHE/mozambique/m5/out/m5_terrain_corrected.tif |
| permanent_water_published | pass | 11,034 bytes | > 0 | site/flood/data/mozambique/m6/m6_permanent_water.geojson, 67.07 km², 1.1% of the domain |
| holdout_2026_layout | pass | 0 files | 0 |  |
| benchmark_not_shipped | pass | 0 files | 0 |  |
| outlines_small | pass | 416,628 bytes | 1,500,000 |  |

## 1. Reported peaks

| Event | Peak window | Reference (UTC) | Tag | Source |
| --- | --- | --- | --- | --- |
| 2000 | 2000-02-26 to 2000-02-27 | 2000-02-27T00:00:00Z | I | OCHA, Mozambique floods situation report (ReliefWeb, March 2000): the Limpopo 'peaked on February 26'; USAID Southern Africa floods fact sheet (FY 2000): water levels 'peaked in most areas late on Sunday, February 27', Chókwè flooded on 27 Feb. Both read second-hand through search summaries (ReliefWeb refused automated reads). |
| 2013 | 2013-01-23 | 2013-01-23T12:00:00Z | I | Lusa via RTP, 24 Jan 2013: the Limpopo at Chókwè reached 9.8 m 'on Wednesday' (23 Jan; the 2000 record is given as 10 m); AIM, 24 Jan 2013: 'the main flood wave hit Chokwe at about 11.00 on Wednesday morning'. Neither names the peak. |
| 2026 | 2026-01-15 to 2026-01-16 | 2026-01-16T00:00:00Z | I | Requirements section 14: Chókwè and Guijá submerged on 15 to 16 January 2026; AIM, 21 Jan 2026: peak of 'quase 10 metros' at Chókwè, date not given. |

## 2. Acquisition tables (FR-11, plan steps 1 and 2)

- **2000**: 92 rows, 1 of them (scenes or products) used in an extent; table `site/flood/data/mozambique/m6/2000/m6_acquisitions_2000.csv`. Sources: Dartmouth Flood Observatory archive 2000-3, Global Flood Database v1, International Charter, MODIS MOD09Q1/MYD09Q1 8-day 250 m (Planetary Computer), MODIS Terra daily surface reflectance MOD09GQ (LP DAAC), Spaliviero et al. 2014, figure 3 (source: INGC et al. 2003), Spaliviero, De Dapper and Maló 2014 (NHESS 14, 2027-2039), figure 2, USGS Landsat C2 L2 (Planetary Computer), WFP, Limpopo basin area of flood inundation (1 Mar 2000).
  - Not open without an account: needs an account: NASA Earthdata Login.
- **2013**: 180 rows, 5 of them (scenes or products) used in an extent; table `site/flood/data/mozambique/m6/2013/m6_acquisitions_2013.csv`. Sources: ASTER L1T (LP DAAC), Global Flood Database v1 (Tellman et al. 2021), event DFO 4023, International Charter activation 'Floods in Mozambique' (21 Jan 2013), MODIS Aqua daily surface reflectance MYD09GQ (LP DAAC), MODIS MOD09Q1/MYD09Q1 8-day 250 m (Planetary Computer), MODIS Terra daily surface reflectance MOD09GQ (LP DAAC), NASA Earth Observatory, 'Close-up of flooding in Mozambique', UNITAR/UNOSAT FL20130121MOZ, layer UNOSAT_SP_20130124_Crisis, UNITAR/UNOSAT FL20130121MOZ, layer UNOSAT_SP_20130129_Crisis, UNITAR/UNOSAT FL20130121MOZ, layer UNOSAT_TX_20130124_Crisis, USGS Landsat C2 L2 (Planetary Computer).
  - Not open without an account: needs an account: NASA Earthdata Login.
- **2026**: 152 rows, 18 of them (scenes or products) used in an extent; table `site/flood/data/mozambique/m6/holdout_2026/m6_acquisitions_2026.csv`. Sources: ALOS-2 and other L-band archives, Copernicus EMS Global Flood Monitoring (EODC), Copernicus EMS rapid mapping EMSR857 (no login), International Charter activation 1015 (25 Jan 2026), MODIS Aqua daily surface reflectance MYD09GQ (LP DAAC), MODIS Terra daily surface reflectance MOD09GQ (LP DAAC), NASA LANCE MODIS and VIIRS near-real-time flood products (MCDWD, VCDWD), NISAR L2 GCOV beta (ASF DAAC), NOAA VIIRS flood maps (noaa-nesdis-n20-pds, VIIRS_VFM_MWS_MOSAIC), SWOT L2 HR RiverSP (PO.DAAC), Sentinel-1 GRD (Copernicus Data Space), Sentinel-2 L2A (Copernicus Data Space), UNITAR/UNOSAT FL20251229MOZ, layer S1_20260123_WaterExtent_Maputo, UNITAR/UNOSAT FL20251229MOZ, layer S1_20260124_WaterExtent_Maputo_Gaza, USGS Landsat C2 L2 (Planetary Computer), WFP ADAM flood event FL-20260120-MOZ-00 (HDX).
  - Not open without an account: needs an account: NASA Earthdata Login; search open; download needs an account: Copernicus Data Space Ecosystem; search open; download needs an account: Copernicus Data Space Ecosystem (also open on Planetary Computer).

![m6_acquisitions_2000](../figures/m6/m6_acquisitions_2000.png)

![m6_acquisitions_2013](../figures/m6/m6_acquisitions_2013.png)

![m6_acquisitions_2026](../figures/m6/holdout_2026/m6_acquisitions_2026.png)

## 3. Extents (one layer per source and acquisition; never merged)

| Event | Layer | Source | Sensor | Acquired (UTC) | Days from peak | Domain seen | Judged | Flood km² (no permanent water) | Kind | Licence | Outline committed |
| --- | --- | --- | --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| 2000 | landsat7_20000301 | Lab water map from USGS Landsat Collection 2 Level-2 (MNDWI above 0.0), via Microsoft Planetary Computer | Landsat 7 ETM+ | 2000-03-01T07:35:37Z | 3.32 | 0.32 | yes | 1,369.17 | lab-made | Landsat: public domain (USGS EROS); this lab's water map is released with the repository | `site/flood/data/mozambique/m6/2000/m6_2000_landsat7_20000301.geojson` (140,606 B) |
| 2013 | landsat7_20130123 | Lab water map from USGS Landsat Collection 2 Level-2 (MNDWI above 0.0), via Microsoft Planetary Computer | Landsat 7 ETM+ | 2013-01-23T07:45:21Z | -0.18 | 0.27 | yes | 359.03 | lab-made | Landsat: public domain (USGS EROS); this lab's water map is released with the repository | `site/flood/data/mozambique/m6/2013/m6_2013_landsat7_20130123.geojson` (162,747 B) |
| 2013 | unosat_sp_20130124 | UNITAR/UNOSAT FL20130121MOZ, layer UNOSAT_SP_20130124_Crisis | SPOT-5 | 2013-01-24T12:00:00Z | 1.00 | 0.48 | yes | 819.01 | published | CC BY-SA 3.0 (UNOSAT map footer of FL20130121MOZ); source imagery copyright as stated on the maps (TerraSAR-X: DLR) | `site/flood/data/mozambique/m6/2013/m6_2013_unosat_sp_20130124.geojson` (92,561 B) |
| 2013 | unosat_sp_20130129 | UNITAR/UNOSAT FL20130121MOZ, layer UNOSAT_SP_20130129_Crisis | SPOT-5 | 2013-01-29T12:00:00Z | 6.00 | 0.00 | no | 0.00 | published | CC BY-SA 3.0 (UNOSAT map footer of FL20130121MOZ); source imagery copyright as stated on the maps (TerraSAR-X: DLR) | no: nothing to draw: no flood and no coverage patch of display size in the domain |
| 2013 | unosat_tx_20130124 | UNITAR/UNOSAT FL20130121MOZ, layer UNOSAT_TX_20130124_Crisis | TerraSAR-X | 2013-01-24T12:00:00Z | 1.00 | 0.76 | yes | 973.31 | published | CC BY-SA 3.0 (UNOSAT map footer of FL20130121MOZ); source imagery copyright as stated on the maps (TerraSAR-X: DLR) | `site/flood/data/mozambique/m6/2013/m6_2013_unosat_tx_20130124.geojson` (206,400 B) |
| 2013 | gfd_dfo4023 | Global Flood Database v1 (Tellman et al. 2021), event DFO 4023 | MODIS Terra and Aqua, 3-day composites, 250 m | 2013-01-17 to 2013-03-04 | – | 1.00 | yes | 576.43 | benchmark | CC BY-NC 4.0 (LICENSE.txt in the archive): benchmark-only here | no: licence does not allow redistribution (benchmark-only): not written under site/ |
| 2026 | ems_2212 | Copernicus EMS rapid mapping EMSR857, product 2212 AOI 01 first estimate | Sentinel-1 | 2026-01-16T16:22:00Z | 0.68 | 0.13 | no | 171.16 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2212.geojson` (51,621 B) |
| 2026 | ems_2216 | Copernicus EMS rapid mapping EMSR857, product 2216 AOI 01 delineation | COSMO-SkyMed Second Generation | 2026-01-18T14:55:00Z | 2.62 | 0.18 | no | 606.57 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2216.geojson` (123,516 B) |
| 2026 | ems_2243 | Copernicus EMS rapid mapping EMSR857, product 2243 AOI 01 delineation monitoring 1 | COSMO-SkyMed Second Generation | 2026-01-20T03:56:00Z | 4.16 | 0.18 | no | 655.90 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2243.geojson` (88,826 B) |
| 2026 | ems_2270 | Copernicus EMS rapid mapping EMSR857, product 2270 AOI 01 delineation monitoring 2 | COSMO-SkyMed Second Generation | 2026-01-23T14:49:00Z | 7.62 | 0.18 | no | 347.00 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2270.geojson` (99,792 B) |
| 2026 | ems_2278 | Copernicus EMS rapid mapping EMSR857, product 2278 AOI 01 delineation monitoring 3 | Sentinel-1 | 2026-01-24T03:10:00Z | 8.13 | 0.18 | no | 274.70 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2278.geojson` (100,265 B) |
| 2026 | ems_2285 | Copernicus EMS rapid mapping EMSR857, product 2285 AOI 01 delineation monitoring 4 | ICEYE | 2026-01-25T10:49:00Z | 9.45 | 0.18 | no | 163.70 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2285.geojson` (77,351 B) |
| 2026 | ems_2213 | Copernicus EMS rapid mapping EMSR857, product 2213 AOI 05 first estimate | Sentinel-1 | 2026-01-16T16:23:00Z | 0.68 | 0.10 | no | 115.47 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2213.geojson` (37,525 B) |
| 2026 | ems_2221 | Copernicus EMS rapid mapping EMSR857, product 2221 AOI 05 delineation | Sentinel-1 | 2026-01-17T03:18:00Z | 1.14 | 0.10 | no | 96.09 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2221.geojson` (39,928 B) |
| 2026 | ems_2223 | Copernicus EMS rapid mapping EMSR857, product 2223 AOI 05 delineation monitoring 1 | COSMO-SkyMed Second Generation | 2026-01-19T15:13:00Z | 3.63 | 0.10 | no | 72.71 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2223.geojson` (40,060 B) |
| 2026 | ems_2275 | Copernicus EMS rapid mapping EMSR857, product 2275 AOI 06 delineation monitoring 3 | Sentinel-1 | 2026-01-23T03:17:00Z | 7.14 | 0.21 | yes | 260.35 | published | CEMS On-Demand Mapping terms: free reproduction, distribution and adaptation with a source notice ('Copernicus Emergency Management Service (© European Union)') | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_ems_2275.geojson` (64,004 B) |
| 2026 | gfm_20260116t1622 | Copernicus EMS Global Flood Monitoring (GFM), ensemble flood extent | Sentinel-1 IW, VV (GFM vv4.1.0) | 2026-01-16T16:22:12Z | 0.68 | 0.59 | yes | 556.83 | published | Copernicus EMS terms (free, full and open; source to be acknowledged); the GFM terms page itself could not be read (JavaScript) | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_gfm_20260116t1622.geojson` (416,628 B) |
| 2026 | gfm_20260117t0318 | Copernicus EMS Global Flood Monitoring (GFM), ensemble flood extent | Sentinel-1 IW, VV (GFM vv4.1.0) | 2026-01-17T03:18:22Z | 1.14 | 0.44 | yes | 394.46 | published | Copernicus EMS terms (free, full and open; source to be acknowledged); the GFM terms page itself could not be read (JavaScript) | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_gfm_20260117t0318.geojson` (352,693 B) |
| 2026 | unosat_s1_20260123 | UNITAR/UNOSAT FL20251229MOZ, layer S1_20260123_WaterExtent_Maputo | Sentinel-1 (SensorID code 42 in the layer) | 2026-01-23T03:17:26Z | 7.14 | 0.78 | yes | 1,007.37 | published | CC BY-SA (HDX dataset licence, UNOSAT); 'preliminary, not yet validated in the field' | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_unosat_s1_20260123.geojson` (243,611 B) |
| 2026 | unosat_s1_20260124 | UNITAR/UNOSAT FL20251229MOZ, layer S1_20260124_WaterExtent_Maputo_Gaza | Sentinel-1 (SensorID code 42 in the layer) | 2026-01-24T03:10:31Z | 8.13 | 1.00 | yes | 1,393.63 | published | CC BY-SA (HDX dataset licence, UNOSAT); 'preliminary, not yet validated in the field' | `site/flood/data/mozambique/m6/holdout_2026/m6_2026_unosat_s1_20260124.geojson` (335,340 B) |

Times: ems_2212: first post-event image of the product (activation record); ems_2213: first post-event image of the product (activation record); ems_2216: first post-event image of the product (activation record); ems_2221: first post-event image of the product (activation record); ems_2223: first post-event image of the product (activation record); ems_2243: first post-event image of the product (activation record); ems_2270: first post-event image of the product (activation record); ems_2275: first post-event image of the product (activation record); ems_2278: first post-event image of the product (activation record); ems_2285: first post-event image of the product (activation record); gfd_dfo4023: maximum over the event window 17 Jan to 4 Mar 2013, not a snapshot; gfm_20260116t1622: first sub-scene of the pass; last 2026-01-16T16:23:27Z; gfm_20260117t0318: first sub-scene of the pass; last 2026-01-17T03:19:12Z; landsat7_20000301: scene centre time of the first scene (STAC datetime); landsat7_20130123: scene centre time of the first scene (STAC datetime); unosat_s1_20260123: date from the layer name and Sensor_Dat; time of day inferred as the only Sentinel-1 pass over the domain that day in the Copernicus Data Space catalogue; unosat_s1_20260124: date from the layer name and Sensor_Dat; time of day inferred as the only Sentinel-1 pass over the domain that day in the Copernicus Data Space catalogue; unosat_sp_20130124: date only (attribute Sensor_Dat); time of day not in the data, noon UTC assumed (half a day either way); unosat_sp_20130129: date only (attribute Sensor_Dat); time of day not in the data, noon UTC assumed (half a day either way); unosat_tx_20130124: date only (attribute Sensor_Dat); time of day not in the data, noon UTC assumed (half a day either way).

![m6_extents_2000](../figures/m6/m6_extents_2000.png)

![m6_extents_2013](../figures/m6/m6_extents_2013.png)

![m6_extents_2026](../figures/m6/holdout_2026/m6_extents_2026.png)

## 4. Permanent-water mask (plan step 7)

- JRC Global Surface Water v1.4 transitions, classes 1, 2, 7; 67.07 km², 1.1% of the domain.
- Published: `site/flood/data/mozambique/m6/m6_permanent_water.geojson`. Licence: free of charge, without restriction of use (Copernicus programme); attribution 'Source: EC JRC/Google'.

![m6_permanent_water](../figures/m6/m6_permanent_water.png)

## 5. Depth from extents: FLEXTH (FR-12, plan step 8)

- Code: https://code.europa.eu/floods/floods-river/flexth.git at commit `a409e3ba14ba6833539f1a6f6076bdb865cd5207`, EUPL-1.2 (Licence.txt and Notice.txt in the repository); from the cache, not vendored.
- DEM: M5 GLO-30 corrected for trees and buildings, channel not burned (`$FLOOD_CACHE/mozambique/m5/out/m5_terrain_corrected.tif`, sha256 b2ac4414297b59e6...).
- Parameters: the script's defaults, unchanged: param_WD_star = 10, param_WL_estimation_method = method_A, param_border_quantile = 0.5, param_border_subsampling = 0, param_distance_range = 10, param_inner_quantile = 0.98, param_inverse_dist_exp = 1, param_max_number_neighbors = 200, param_max_propagation_distance = 10, param_merge_tiles = True, param_min_flood_border_size = 10, param_output_map = WL_WD, param_size_gaps_close = 0.1, param_spread_outside_exclusion_mask = False, param_threshold_slope = 0.1, param_tile_inputs = True, param_tile_size = 10000, param_tiling = False.

| Event | Layer | Seconds | Window px | Observed depth median (m) | p95 (m) | max (m) | Share at 10 cm (WD*) | Enhanced extent km² | Depth raster |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 2000 | landsat7_20000301 | 54.30 | [3354, 3335] | 1.70 | 6.05 | 11.84 | 0.07 | 1,814.47 | `$FLOOD_CACHE/mozambique/m6/layers/landsat7_20000301/depth_m.tif` |
| 2013 | landsat7_20130123 | 27.40 | [4673, 3109] | 3.13 | 8.33 | 14.89 | 0.05 | 649.20 | `$FLOOD_CACHE/mozambique/m6/layers/landsat7_20130123/depth_m.tif` |
| 2013 | unosat_sp_20130124 | 24.00 | [2696, 2672] | 1.50 | 5.45 | 12.11 | 0.09 | 1,009.94 | `$FLOOD_CACHE/mozambique/m6/layers/unosat_sp_20130124/depth_m.tif` |
| 2013 | unosat_sp_20130129 | – | – | – | – | – | – | – | none: no flood pixel in the domain |
| 2013 | unosat_tx_20130124 | 22.10 | [3968, 3587] | 1.30 | 4.54 | 10.43 | 0.06 | 1,160.77 | `$FLOOD_CACHE/mozambique/m6/layers/unosat_tx_20130124/depth_m.tif` |
| 2013 | gfd_dfo4023 | 13.40 | [5281, 4667] | 0.57 | 4.77 | 22.94 | 0.24 | 580.68 | `$FLOOD_CACHE/mozambique/m6/benchmark/layers/gfd_dfo4023/depth_m.tif` |
| 2026 | ems_2212 | 7.20 | [2042, 2401] | 0.67 | 3.29 | 7.92 | 0.30 | 241.95 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2212/depth_m.tif` |
| 2026 | ems_2216 | 19.30 | [2194, 2401] | 0.80 | 3.07 | 9.89 | 0.22 | 829.53 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2216/depth_m.tif` |
| 2026 | ems_2243 | 23.10 | [2194, 2401] | 0.74 | 4.16 | 10.48 | 0.29 | 918.43 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2243/depth_m.tif` |
| 2026 | ems_2270 | 12.20 | [2029, 2230] | 0.66 | 2.88 | 9.15 | 0.20 | 470.68 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2270/depth_m.tif` |
| 2026 | ems_2278 | 8.10 | [2194, 2401] | 0.62 | 2.71 | 8.47 | 0.20 | 361.21 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2278/depth_m.tif` |
| 2026 | ems_2285 | 5.20 | [2194, 2354] | 0.38 | 2.15 | 7.73 | 0.28 | 205.80 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2285/depth_m.tif` |
| 2026 | ems_2213 | 4.50 | [1779, 1837] | 1.10 | 5.11 | 41.20 | 0.29 | 154.38 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2213/depth_m.tif` |
| 2026 | ems_2221 | 4.80 | [1779, 1837] | 1.09 | 4.56 | 21.43 | 0.27 | 151.55 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2221/depth_m.tif` |
| 2026 | ems_2223 | 2.80 | [1779, 1837] | 0.72 | 3.53 | 15.56 | 0.32 | 99.51 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2223/depth_m.tif` |
| 2026 | ems_2275 | 6.10 | [2852, 1789] | 0.36 | 1.39 | 6.54 | 0.19 | 294.06 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/ems_2275/depth_m.tif` |
| 2026 | gfm_20260116t1622 | 28.20 | [5281, 4667] | 0.95 | 4.30 | 13.38 | 0.16 | 861.40 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/gfm_20260116t1622/depth_m.tif` |
| 2026 | gfm_20260117t0318 | 23.00 | [5217, 3884] | 0.65 | 3.40 | 12.07 | 0.22 | 670.89 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/gfm_20260117t0318/depth_m.tif` |
| 2026 | unosat_s1_20260123 | 41.90 | [5217, 3888] | 0.87 | 5.11 | 44.41 | 0.13 | 1,358.40 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/unosat_s1_20260123/depth_m.tif` |
| 2026 | unosat_s1_20260124 | 42.00 | [5281, 4667] | 0.89 | 5.35 | 44.41 | 0.13 | 1,597.11 | `$FLOOD_CACHE/mozambique/m6/holdout_2026/layers/unosat_s1_20260124/depth_m.tif` |

![m6_depth_2000](../figures/m6/m6_depth_2000.png)

![m6_depth_2013](../figures/m6/m6_depth_2013.png)

![m6_depth_2026](../figures/m6/holdout_2026/m6_depth_2026.png)

## 6. FR-16: the 2026 hold-out (plan step 9)

- Tuning code is any module matching `flood_lab/mozambique/tuning*.py`, `flood_lab/mozambique/tune_*.py` or `flood_lab/checks/m8_*.py` (`mozambique.holdout`).
- Static test: such a module may not import a module that reads 2026 truth (EMS, M3, M6, the page), name a hold-out path, or contain the year 2026. Today no tuning module exists, so the test over the real tree passes vacuously; its scanner is tested on planted violations.
- Runtime guard: `holdout.tuning_guard()` makes any open of a file under a hold-out root raise `PermissionError`; M8 runs its tuning inside it. Tested on a temporary hold-out.
- Layout test: every M6 file about 2026 under `site/` lies in `holdout_2026`.
- The scorer (M3, M9) and the page code read 2026 extents outside the guard; that is allowed and is how M3 already works.

## 7. Cut

- own NISAR water maps: the plan's first cut; NISAR GCOV needs an account (NASA Earthdata Login).
- own Sentinel-2 water maps: the plan's first cut; scenes of 9 to 24 Jan 2026 are mostly cloudy (catalogue).
- MODIS for 2013 (own maps): the plan's second cut; the Global Flood Database's MODIS extent (DFO 4023) is kept, benchmark-only.
- MODIS for 2000 (own maps): daily MOD09GQ needs an account; the open 8-day composite mixes dates across the peak.

## Parameters

| Name | Value | Tag | Source |
| --- | --- | --- | --- |
| grid | UTM 36S (EPSG:32736), 30 m | I | metric grid for FLEXTH (projected CRS required); 30 m as GLO-30 |
| dem_for_flexth | M5 GLO-30 corrected for trees and buildings (m5_terrain_corrected.tif, channel not burned), bilinear to the M6 grid | I | the brief: corrected GLO-30; the burned channel bed is not a floodplain level |
| peak_window_2000 | 2000-02-26 to 2000-02-27 | I | OCHA, Mozambique floods situation report (ReliefWeb, March 2000): the Limpopo 'peaked on February 26'; USAID Southern Africa floods fact sheet (FY 2000): water levels 'peaked in most areas late on Sunday, February 27', Chókwè flooded on 27 Feb. Both read second-hand through search summaries (ReliefWeb refused automated reads). |
| peak_window_2013 | 2013-01-23 | I | Lusa via RTP, 24 Jan 2013: the Limpopo at Chókwè reached 9.8 m 'on Wednesday' (23 Jan; the 2000 record is given as 10 m); AIM, 24 Jan 2013: 'the main flood wave hit Chokwe at about 11.00 on Wednesday morning'. Neither names the peak. |
| peak_window_2026 | 2026-01-15 to 2026-01-16 | I | Requirements section 14: Chókwè and Guijá submerged on 15 to 16 January 2026; AIM, 21 Jan 2026: peak of 'quase 10 metros' at Chókwè, date not given. |
| days_from_peak_reference | middle of the peak window | I | one reference per event; the window's half-width is the uncertainty |
| inventory_windows | {'2000': ['2000-02-01', '2000-03-31'], '2013': ['2013-01-10', '2013-02-15'], '2026': ['2026-01-08', '2026-01-25']} | P | wide enough to hold the rise and the recession; not tuned |
| mndwi_threshold | 0.00 | I | Xu 2006 (MNDWI): water above 0; not tuned to these scenes |
| landsat_invalid_qa_bits | 0 fill, 1 dilated cloud, 3 cloud, 4 cloud shadow (2 cirrus for Landsat 8 and 9) | S | USGS Landsat C2 L2 Science Product Guide, QA_PIXEL bit table |
| gfm_passes | ['2026-01-14T16:38', '2026-01-16T16:22', '2026-01-17T03:18'] | I | the GFM passes nearest the peak: before (14 Jan), at (16 Jan evening) and after (17 Jan morning) |
| ems_aois | [1, 5, 6] | I | EMSR857 areas of interest whose extents meet the domain with flood delineations (AOIs 11 and 12 are gradings) |
| permanent_water_classes | [1, 2, 7] | I | GSW transitions classes permanent in the last year of the record (Data Users Guide v2021) |
| coverage_judged_share | 0.20 | S | requirements section 8: not judged when covering less than 20% of the domain |
| pass_minutes | 5.00 | I | scenes of one overpass are seconds apart |
| outline_tolerance_m | 90.00 | P | simplification of committed outlines (one 90 m cell); not used in any score |
| outline_min_area_m2 | 50,000.00 | P | patches and holes under 5 ha dropped from outlines only; the outline's area is recorded beside the mask's |
| outline_block | 3 | P | outlines traced on 90 m majority cells, for display; areas and FLEXTH use the 30 m masks |
| outline_max_bytes | 1,500,000 | P | an outline small enough to commit |
| flexth_margin_m | 5,000.00 | P | window around the coverage for each FLEXTH run |
| flexth_commit | a409e3ba14ba6833539f1a6f6076bdb865cd5207 | S | https://code.europa.eu/floods/floods-river/flexth |
| flexth.param_tiling | no | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_tile_inputs | yes | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_tile_size | 10,000 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_merge_tiles | yes | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_output_map | WL_WD | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_WL_estimation_method | method_A | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_threshold_slope | 0.10 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_size_gaps_close | 0.10 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_max_number_neighbors | 200 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_inverse_dist_exp | 1 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_border_subsampling | 0 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_min_flood_border_size | 10 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_border_quantile | 0.50 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_inner_quantile | 0.98 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_spread_outside_exclusion_mask | no | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_max_propagation_distance | 10 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_distance_range | 10 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |
| flexth.param_WD_star | 10 | S | FLEXTH.py default, kept unchanged (Betterle and Salamon 2024) |

## Notes

- UNOSAT 2013 UNOSAT_RS2_20130202_Crisis: 991 features, attributes {'Water_Stat': {'Water Levels Decreased / No Water': 991}, 'Water_Clas': {'Flood-Affected Land / Possible Flood Water': 991}, 'Sensor_ID': {'Radarsat-2': 991}, 'Sensor_Dat': {'2013-02-02': 991}, 'Confidence': {'Medium': 991}, 'Field_Vali': {'Not yet field Validated': 991}}
- UNOSAT 2013 UNOSAT_SP_20130124_Crisis: 4203 features, attributes {'Water_Stat': {'New Water / Water Increase': 4203}, 'Water_Clas': {'Flood-Affected Land / Possible Flood Water': 4203}, 'Sensor_ID': {'SPOT-5': 4203}, 'Sensor_Dat': {'2013-01-24': 4203}, 'Confidence': {'Medium': 4203}, 'Field_Vali': {'Not yet field Validated': 4203}}
- UNOSAT 2013 UNOSAT_SP_20130129_Crisis: 1 features, attributes {'Water_Stat': {'New Water / Water Increase': 1}, 'Water_Clas': {'Flood-Affected Land / Possible Flood Water': 1}, 'Sensor_ID': {'SPOT-5': 1}, 'Sensor_Dat': {'2013-01-29': 1}, 'Confidence': {'Medium': 1}, 'Field_Vali': {'Not yet field Validated': 1}}
- UNOSAT 2013 UNOSAT_TX_20130124_Crisis: 22511 features, attributes {'Water_Stat': {'New Water / Water Increase': 22511}, 'Water_Clas': {'Flood-Affected Land / Possible Flood Water': 22511}, 'Sensor_ID': {'TerraSAR-X': 22511}, 'Sensor_Dat': {'2013-01-24': 22511}, 'Confidence': {'Medium': 22511}, 'Field_Vali': {'Not yet field Validated': 22511}}
- UNOSAT 2013 UNOSAT_RS2_20130202_Crisis: every polygon is 'Water Levels Decreased / No Water', a recession layer; not used as a flood extent
- ems_2215 (Copernicus EMS rapid mapping EMSR857, product 2215 AOI 06 first estimate): its coverage does not meet the domain; not a layer
- ems_2219 (Copernicus EMS rapid mapping EMSR857, product 2219 AOI 06 delineation): its coverage does not meet the domain; not a layer
- ems_2224 (Copernicus EMS rapid mapping EMSR857, product 2224 AOI 06 delineation monitoring 1): its coverage does not meet the domain; not a layer
- ems_2277 (Copernicus EMS rapid mapping EMSR857, product 2277 AOI 06 delineation monitoring 4): its coverage does not meet the domain; not a layer
- gfm_20260114t1638 (Copernicus EMS Global Flood Monitoring (GFM), ensemble flood extent): its coverage does not meet the domain; not a layer
- UNOSAT 2026 S1_20251231_WaterExtent_Sofala: outside the domain, not used
- UNOSAT 2026 S1_20260105_WaterExtent_Sofala: outside the domain, not used
- UNOSAT 2026 S1_20260123_WaterExtent_Maputo: 1 features, attributes {'Water_Stat': {'1': 1}, 'Water_Clas': {'2': 1}, 'Sensor_ID': {'42': 1}, 'Sensor_Dat': {'2026-01-23': 1}, 'Confidence': {'4': 1}, 'Field_Vali': {'0': 1}, 'StaffID': {'213': 1}, 'EventCode': {'FL20251229MOZ': 1}}
- UNOSAT 2026 S1_20260124_WaterExtent_Maputo_Gaza: 1 features, attributes {'Water_Stat': {'1': 1}, 'Water_Clas': {'2': 1}, 'Sensor_ID': {'42': 1}, 'Sensor_Dat': {'2026-01-24': 1}, 'Confidence': {'4': 1}, 'Field_Vali': {'0': 1}, 'StaffID': {'213': 1}, 'EventCode': {'FL20251229MOZ': 1}}
- Sources are kept apart: one layer per source and acquisition, each with its own data card; nothing is merged (requirements section 8, rule 3).
- Permanent water (JRC Global Surface Water, classes 1, 2, 7) is removed from every extent before the areas, outlines and FLEXTH; FLEXTH also receives it as permanent_water.tif.
- Domain share is the share of the M5 domain's pixels where the source looked (its footprint minus areas it could not analyse, cloud or radar exclusion); below 20% an extent is 'not judged' (requirements section 8).
- FLEXTH is run over each layer's coverage in the domain plus 5 km; outside the domain and outside the coverage is no-data (exclusion.tif), and the DEM is not defined outside the domain, so FLEXTH never propagates beyond the domain.
- 2026 layers, outlines, tables and depth rasters lie under holdout_2026 (cache and site); tuning code may not read them (FR-16; tests/flood/test_m6_holdout.py). The scorer and the page may.
- Peak dates are inferred from press and situation reports (parameters peak_window_*); none is a gauge record. Days from the peak carry about half a day plus the sources' disagreement (one day for 2000).
- Model and agents: the inventory sources were found and their licence pages read by Sonnet subagents on 16 Dec 2026; every claim used here was checked against the files read.

Run time 743.5 s, peak memory 1888.5 MB; steps {'figures': 2.9, 'inventory': 0.4, 'layers_ems': 173.3, 'layers_gfd': 18.1, 'layers_gfm': 71.1, 'layers_landsat': 90.4, 'layers_unosat_2013': 73.1, 'layers_unosat_2026': 305.7, 'setup': 1.6}.
