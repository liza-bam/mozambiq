# How well wind and gust are measured at the gust stations (report 7m)

Branch `hail/radar-north` · draft for review, 2026-12-15. Every number is read from `docs/reports/7m-wind-measurement.data.json`, written by `python -m crc_lab.wind.measurement` from the cached GHCNh station files (2000–2025) and the wind build's `data/wind/peaks.parquet` and `annual_maxima.parquet`. Nothing was fetched. Thresholds marked [P] are proposals of this study.

## 1. What is measured

| Measure | Where it is written | What it is |
| --- | --- | --- |
| Sustained wind | METAR/SPECI body, `dddffKT`; GHCNh `wind_speed` | 2-minute mean, whole knots |
| Gust group | METAR/SPECI body, `dddffGggKT`; GHCNh `wind_gust` | highest 5-second wind of the last 10 minutes, written when the wind is gusty |
| Peak-wind remark | `PK WND dddff/hhmm` in the remarks | highest 5-second wind since the last routine report, written from 25 kt; the gust curves are fitted to these |

Stations studied: 318 with at least 10 years of METARs; 108 have their own gust curve, 5 are in a region's pool only, 5 are left out by a rule, and the rest are not in the build's extent or have too few complete years. Distributions below pool the 113 stations in the regions; GHCNh values are converted back to knots and rounded.

## 2. Distributions, pooled over the stations in the regions

| Measure | Reports | Median | 90% | 99% | 99.9% | 99.99% | Above 120 kt |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Sustained wind (2-min, METAR) | 14,124,839 | 9 | 17 | 25 | 33 | 41 | 21 |
| Gust group (METAR) | 4,844,181 | 22 | 30 | 41 | 53 | 76 | 226 |
| Peak-wind remark, as the build keeps it | 1,551,052 | 29 | 36 | 47 | 58 | 71 | 0 |

Knots. The peak-wind remark starts at 25 kt, so its distribution is cut there; it is the build's peaks, after its filters (§4).

![Pooled distributions](figures/wind-measurement-distributions.svg)

Gust group over the sustained wind of the same report (4,844,089 reports): median 1.50, 1% 1.18, 99% 3.00.

## 3. The highest value at each station

Each row is a station in the regions, sorted by its highest kept peak. A value beyond 110 kt is drawn at 110.

![Station maxima](figures/wind-measurement-maxima.svg)

Report text against GHCNh, all 318 stations, 37,987,326 METAR/SPECI reports: the sustained wind as written is not in GHCNh in 1,025 reports and differs from it by 2 kt or more in 8,249; for the gust group 2,000 and 157. Most of these are malformed reports (a date or time where the wind group belongs), which the text reader of this study misreads too; the values below are GHCNh's.

GHCNh values at the stations in the regions above two limits [P]: a 2-minute wind of 80 kt or more, a gust of 120 kt or more, with their GHCNh quality codes (1 or 5: passed all checks; 4: passed gross limits; 2 or 6: suspect; blank: none given; documentation v1.1.0, Table 3):

| Measure | Reports | Quality codes | Highest values (kt) |
| --- | ---: | --- | --- |
| Sustained wind (2-min, METAR) | 53 | 2: 20, 5: 2, 6: 31 | 186, 196, 198, 202, 218, 220, 221, 404 |
| Gust group (METAR) | 228 | 2: 6, 5: 13, 7: 207, P: 2 | 256, 256, 260, 261, 263, 264, 268, 281 |

The build does not read these columns for the curves (it reads the peak-wind remark); its corroboration rule reads GHCNh's sustained wind (§4).

## 4. What the wind build already removes

Over all stations of the build: 1,563 peak-wind remarks above 110 kt dropped; 1,512 above 50 kt dropped because the highest sustained wind within an hour is under 40% of the peak (275 of them in thunderstorm reports); 1,652 kept above 60 kt and listed for review. These rules read the station's own sustained wind, so a station whose anemometer fails high passes them (§5).

## 5. Suspicious maxima

- Gust on a light wind: 4,679 reports with a gust of 40 kt or more on a sustained wind under a third of it (e.g. `VRB06G77KT`). Gust group above the peak-wind remark of the same report: 8,389 reports.
- Kept peaks of 50 kt or more at the stations in the regions: 8,145; 1,434 in a report with the maintenance indicator `$`, 4,737 in a report with no thunderstorm or precipitation, 560 with no peak of 30 kt or more at another station within 150 km and 2 h.
- Of these, 2,006 are annual maxima: 1,139 thunderstorm (the samples of the gust curves) and the rest non-thunderstorm (kept in the annual maxima, not fitted). With no thunderstorm or precipitation in the report and no neighbour support: 0 thunderstorm and 63 non-thunderstorm maxima.

Review rule (W-f, decision of 2026-12-14): the build moves such thunderstorm peaks to its review list (`data/wind/summary.json`, "review"): 26 peaks at 14 stations; the year then takes its next peak. Those at the stations in the regions:

| Station | Group | Time | Peak kt | Neighbours in range | Report |
| --- | --- | --- | ---: | ---: | --- |
| FAYETTEVILLE SPRINGDALE NW AR (USW00053922) | own curve | 2009-06-10 06:54 | 98 | 21 | `MET10806/10/09 01:53:02 METAR KXNA 100753Z 16005KT 10SM CLR 18/18 A2985 RMK AO2 PK WND 15098/0654 SLP091 T0183` |
| GUYMON MUNI AP (USW00003030) | own curve | 2018-05-31 08:22 | 97 | 12 | `MET10705/31/18 02:24:02 SPECI KGUY 310824Z 21080G97KT 10SM SQ CLR 17/16 A2981 RMK AO2 PK WND 21097/0822 T01670` |
| CORPUS CHRISTI NAS (USW00012926) | own curve | 2010-06-08 07:04 | 95 | 22 | `MET12406/08/10 01:12:02 SPECI KNGP 080712Z 05022G95KT 10SM FEW014 SCT022 BKN028 28/27 A2989 RMK AO2 PK WND 330` |
| CORPUS CHRISTI NAS (USW00012926) | own curve | 2010-06-08 07:01 | 88 | 22 | `MET11506/08/10 01:01:02 SPECI KNGP 080701Z 32058G88KT 9SM SQ SCT014 BKN022 BKN028 28/27 A2990 RMK AO2 PK WND 3` |
| HOLLOMAN AFB (USW00023002) | own curve | 2013-07-01 01:25 | 70 | 11 | `MET150SPECI KHMN 010125Z AUTO 35033G70KT 310V090 1/2SM R25/P6000FT HZ SQ      BKN120 32/12 A2998 RMK AO2 PK WN` |
| MINERAL WELLS AP (USW00093985) | own curve | 2007-03-20 14:28 | 68 | 32 | `MET13903/20/07 08:45:26 SPECI KMWL 201445Z 27062KT 10SM OVC011 17/16 A3016 RMK AO2 PK WND 27068/1428 WSHFT 135` |
| VICTORIA RGNL AP (USW00012912) | own curve | 2012-03-19 11:16 | 60 | 30 | `MET12603/19/12 05:39:02 SPECI KVCT 191139Z 16027G44KT 9SM FEW011 22/20 A2980 RMK AO2 PK WND 13060/1116 TSB1058` |
| AMARILLO (USW00023047) | own curve | 2011-06-28 08:32 | 60 | 10 | `MET14906/28/11 02:41:02 SPECI KAMA 280841Z 15041G60KT 7SM FEW060 OVC100 22/13 A3003 RMK AO2 PK WND 17060/0832 ` |
| LUBBOCK (USW00023042) | own curve | 2003-04-15 23:54 | 58 | 8 | `MET093KLBB 160007Z 24038G54KT 1/2SM BLDU OVC001 23/M01 A2959 RMK AO2 PK WND 23058/2354 TWR VIS 3/4;` |
| LUBBOCK (USW00023042) | own curve | 2003-04-16 00:09 | 58 | 8 | `MET092KLBB 160035Z 25044G53KT 1/2SM BLDU OVC002 22/01 A2961 RMK AO2 PK WND 24058/0009 SFC VIS 3/4;` |
| CLOVIS CANNON AFB (USW00023008) | own curve | 2010-06-10 04:17 | 57 | 10 | `MET12106/09/10 21:55:01 METAR KCVS 100455Z 18035G48KT 10SM CLR 30/04 A2991 RMK AO2A PK WND 19057/0417 PRESFR S` |
| ROSWELL IND AIR PK (USW00023009) | own curve | 2021-05-23 00:04 | 57 | 13 | `MET15405/22/21 17:21:01 SPECI KROW 230021Z 13023G36KT 8SM FEW047 SCT090 BKN110 22/09 A3000 RMK AO2 PK WND 1305` |
| DALHART FAA AP (USW00093042) | own curve | 2006-12-20 00:08 | 56 | 13 | `MET11512/19/06 18:08:26 SPECI KDHT 200008Z 18047G56KT 8SM SQ OVC005 M02/M03 A3008 RMK AO2 PK WND 17056/0008 CI` |
| LUBBOCK (USW00023042) | own curve | 2001-04-22 03:55 | 55 | 8 | `MET150KLBB 220453Z 15020G24KT 9SM OVC026 19/17 A2982 RMK AO2 PK WND 16055/0355 TSE45RAB0355E20 SLP051 OCNL LTG` |
| AMARILLO (USW00023047) | own curve | 2012-06-02 06:24 | 53 | 10 | `MET11906/02/12 00:31:02 SPECI KAMA 020631Z 22034G53KT 10SM FEW040 24/09 A2986 RMK AO2 PK WND 22053/0624 WSHFT ` |
| HOLLOMAN AFB (USW00023002) | own curve | 2008-09-08 00:44 | 52 | 11 | `MET12309/07/08 17:45:00 METAR KHMN 080045Z 33036G52KT 9SM OVC075 21/13 A2997 RMK AO2 PK WND 33052/0044 WSHFT 0` |
| LUBBOCK (USW00023042) | own curve | 2003-04-15 23:53 | 52 | 8 | `MET182KLBB 152353Z 23041G52KT 1/2SM BLDU OVC003 24/M03 A2956 RMK AO2 PK WND 23052/2353 WSHFT 2302 TWR VIS 3/4 ` |
| CLAYTON MUNI AIR PK (USW00023051) | pool only | 2025-03-28 01:20 | 52 | 10 | `MET12803/27/25 18:55:01 METAR KCAO 280155Z 16023G40KT 10SM FEW020 18/02 A2990 RMK AO2 PK WND 17052/0120 RAE39 ` |
| GUTHRIE MUNI AP (USW00053913) | own curve | 2016-08-26 01:10 | 52 | 29 | `MET13108/25/16 19:13:02 SPECI KGOK 260113Z      KT S 21/19 RMK AO2 PK WND 27052/0110 LTG DSNT ALQDS RAEMMB09RA` |
| HOLLOMAN AFB (USW00023002) | own curve | 2008-07-02 08:40 | 51 | 11 | `MET13607/02/08 01:43:00 METAR KHMN 020843Z 16021G51KT 1/2SM R16/1600V2800FT 19/16 A3005 RMK AO2 PK WND 13051/0` |
| HOLLOMAN AFB (USW00023002) | own curve | 2020-06-06 01:35 | 51 | 11 | `MET15406/05/20 18:58:01 METAR KHMN 060158Z 11020G29KT 10SM SCT130 SCT170 BKN190 33/08 A2988 RMK AO2 PK WND 120` |
| LUBBOCK (USW00023042) | own curve | 2003-04-15 21:51 | 51 | 8 | `MET102KLBB 152153Z 18041G51KT 3SM BLDU SCT075 BKN200 27/09 A2952 RMK AO2 PK WND 16051/2151 SLP946 T02670094;` |
| AMARILLO (USW00023047) | own curve | 2023-07-06 06:00 | 51 | 10 | `MET13607/06/23 00:11:02 SPECI KAMA 060611Z 15020G35KT 10SM FEW026 21/16 A2997 RMK AO2 PK WND 14051/0600 LTG DS` |
| HOLLOMAN AFB (USW00023002) | own curve | 2011-09-21 07:26 | 50 | 11 | `MET12709/21/11 00:27:01 METAR KHMN 210727Z 26030KT 10SM R16/5500VP6000FT SQ CLR 25/04 A3003 RMK AO2 PK WND 260` |
| LUBBOCK (USW00023042) | own curve | 2006-06-22 04:56 | 50 | 8 | `MET13706/21/06 23:51:54 SPECI KLBB 220550Z 16019G25KT 10SM OVC130 27/09 A2995 RMK AO2 PK WND 18050/0456 WSHFT ` |

## 6. Reading

- The sustained wind and the gust group are well behaved in bulk (table in §2) and their GHCNh values are not used for the curves. GHCNh nevertheless carries impossible values (§3); most have a suspect or erroneous code, a few pass its checks, so a user of these columns has to apply the codes and a ceiling.
- Three peaks on the review list read as instrument faults from their reports: Fayetteville NW Arkansas 2009 (98 kt under a clear sky with a 5-kt wind, after a remark of 162 kt that the build dropped), Guymon 2018 (97 kt, clear sky, no precipitation, no neighbour above 30 kt) and Corpus Christi NAS 2010 (95 kt; from June to September 2010 this station wrote peaks of 75 to 105 kt with no weather and a sustained wind as high as 83 kt, so the corroboration rule, which reads the same anemometer, let them through).
- Others on the list are dry convective winds that are real on the High Plains and in New Mexico (a squall, blowing dust or haze in the report: Lubbock on 15 April 2003 in blowing dust, Holloman). The rule takes them out of the sample too until someone reviews them; the list is the place to put one back.
- Effect, against the same day's build without the rule (`--no-review`): the station curves of Fayetteville NW Arkansas (1 in 50 years 42.2 to 30.4 m/s), Guymon (46.6 to 36.8) and Corpus Christi NAS (55.2 to 41.0) fall; the regions South Central (34.25 to 33.52) and North Central (35.88 to 35.84) move, and northeastern New Mexico (Clovis, Tucumcari, Clayton) joins the western Oklahoma region. Of the 250 plants, 33 in South Central go from 34.2 to 33.5 m/s and 78 in North Central from 35.9 to 35.8; the rest are unchanged at one decimal.

