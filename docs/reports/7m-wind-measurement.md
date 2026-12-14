# How well wind and gust are measured at the gust stations (report 7m)

Branch `hail/radar-north` · draft for review, 2026-12-14. Every number is read from `docs/reports/7m-wind-measurement.data.json`, written by `python -m crc_lab.wind.measurement` from the cached GHCNh station files (2000–2025) and the wind build's `data/wind/peaks.parquet` and `annual_maxima.parquet`. Nothing was fetched. Thresholds marked [P] are proposals of this study.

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
| Peak-wind remark, as the build keeps it | 1,551,077 | 29 | 36 | 47 | 58 | 71 | 0 |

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
- Kept peaks of 50 kt or more at the stations in the regions: 8,170; 1,446 in a report with the maintenance indicator `$`, 4,762 in a report with no thunderstorm or precipitation, 585 with no peak of 30 kt or more at another station within 150 km and 2 h.
- Of these, 2,011 are annual maxima: 1,144 thunderstorm (the samples of the gust curves) and the rest non-thunderstorm (kept in the annual maxima, not fitted). The study marks 75 of them for review [P]: no thunderstorm or precipitation in the report and no neighbour support; 12 are thunderstorm maxima, at 9 stations.

| Station | Group | Year | Class | Peak kt | Sustained in report | Highest sustained ±1 h | `$` | Weather | Neighbours (in range) | Report |
| --- | --- | ---: | --- | ---: | ---: | ---: | --- | --- | --- | --- |
| FAYETTEVILLE SPRINGDALE NW AR (USW00053922) | own curve | 2009 | T | 98 | 5 | 48 |  | no | 0 (18) | `MET10806/10/09 01:53:02 METAR KXNA 100753Z 16005KT 10SM CLR 18/18 A2985 RMK AO2 PK WND 15098/0654 SLP091 T0183` |
| GUYMON MUNI AP (USW00003030) | own curve | 2018 | T | 97 | 80 | 80 |  | no | 0 (8) | `MET10705/31/18 02:24:02 SPECI KGUY 310824Z 21080G97KT 10SM SQ CLR 17/16 A2981 RMK AO2 PK WND 21097/0822 T01670` |
| CORPUS CHRISTI NAS (USW00012926) | own curve | 2010 | T | 95 | 22 | 58 | yes | no | 0 (17) | `MET12406/08/10 01:12:02 SPECI KNGP 080712Z 05022G95KT 10SM FEW014 SCT022 BKN028 28/27 A2989 RMK AO2 PK WND 330` |
| HOLLOMAN AFB (USW00023002) | own curve | 2013 | T | 70 | 33 | 45 |  | no | 0 (7) | `MET150SPECI KHMN 010125Z AUTO 35033G70KT 310V090 1/2SM R25/P6000FT HZ SQ      BKN120 32/12 A2998 RMK AO2 PK WN` |
| MINERAL WELLS AP (USW00093985) | own curve | 2007 | T | 68 | 62 | 62 | yes | no | 0 (31) | `MET13903/20/07 08:45:26 SPECI KMWL 201445Z 27062KT 10SM OVC011 17/16 A3016 RMK AO2 PK WND 27068/1428 WSHFT 135` |
| VICTORIA RGNL AP (USW00012912) | own curve | 2012 | T | 60 | 27 | 35 |  | no | 0 (26) | `MET12603/19/12 05:39:02 SPECI KVCT 191139Z 16027G44KT 9SM FEW011 22/20 A2980 RMK AO2 PK WND 13060/1116 TSB1058` |
| LUBBOCK (USW00023042) | own curve | 2003 | T | 58 | 38 | 44 |  | no | 0 (6) | `MET093KLBB 160007Z 24038G54KT 1/2SM BLDU OVC001 23/M01 A2959 RMK AO2 PK WND 23058/2354 TWR VIS 3/4;` |
| CLOVIS CANNON AFB (USW00023008) | own curve | 2010 | T | 57 | 35 | 39 | yes | no | 0 (5) | `MET12106/09/10 21:55:01 METAR KCVS 100455Z 18035G48KT 10SM CLR 30/04 A2991 RMK AO2A PK WND 19057/0417 PRESFR S` |
| LUBBOCK (USW00023042) | own curve | 2001 | T | 55 | 20 | 31 |  | no | 0 (6) | `MET150KLBB 220453Z 15020G24KT 9SM OVC026 19/17 A2982 RMK AO2 PK WND 16055/0355 TSE45RAB0355E20 SLP051 OCNL LTG` |
| HOLLOMAN AFB (USW00023002) | own curve | 2008 | T | 52 | 36 | 36 | yes | no | 0 (7) | `MET12309/07/08 17:45:00 METAR KHMN 080045Z 33036G52KT 9SM OVC075 21/13 A2997 RMK AO2 PK WND 33052/0044 WSHFT 0` |
| GUTHRIE MUNI AP (USW00053913) | own curve | 2016 | T | 52 | – | 28 | yes | no | 0 (26) | `MET13108/25/16 19:13:02 SPECI KGOK 260113Z      KT S 21/19 RMK AO2 PK WND 27052/0110 LTG DSNT ALQDS RAEMMB09RA` |
| HOLLOMAN AFB (USW00023002) | own curve | 2011 | T | 50 | 30 | 36 | yes | no | 0 (7) | `MET12709/21/11 00:27:01 METAR KHMN 210727Z 26030KT 10SM R16/5500VP6000FT SQ CLR 25/04 A3003 RMK AO2 PK WND 260` |
| CORPUS CHRISTI NAS (USW00012926) | own curve | 2010 | NT | 105 | 17 | 83 | yes | no | 0 (17) | `MET11006/11/10 20:34:01 SPECI KNGP 120234Z 08017G105KT 9SM SQ BKN013 OVC022 29/27 A2986 RMK AO2 PK WND 330105/` |
| ROCKPORT ARANSAS CO AP (USW00012972) | own curve | 2008 | NT | 101 | 89 | 89 | yes | no | 0 (18) | `MET12001/22/08 17:47:26 SPECI KRKP 222347Z 11089G102KT 5SM BR SQ FEW028 BKN060 OVC080 19/18 A3008 RMK AO2 PK W` |
| GUYMON MUNI AP (USW00003030) | own curve | 2018 | NT | 100 | 56 | 56 | yes | no | 0 (8) | `MET11505/31/18 03:53:02 METAR KGUY 310953Z 21056G100KT 10SM CLR 16/15 A2982 RMK AO2 PK WND 210100/0949 SLP051 ` |
| WINK FAA AP (USW00023040) | own curve | 2016 | NT | 97 | 78 | 82 | yes | no | 0 (9) | `MET14205/22/16 05:53:02 METAR KINK 221153Z 10078G84KT 10SM CLR 22/19 A2991 RMK AO2 PK WND 09097/1124 SLP087 70` |
| RATON MUNI CREWS FLD AP (USW00023052) | pool only | 2008 | NT | 96 | 51 | 51 |  | no | 0 (4) | `MET12911/08/08 23:52:21 SPECI KRTN 090651Z 16051G100KT 10SM SQ CLR M03/M11 A2998 RMK AO2 PK WND 21096/0651 401` |
| LAWTON MUNI AP (USW00003950) | own curve | 2003 | NT | 93 | 61 | 61 |  | no | 0 (26) | `MET090KLAW 031853Z 22061G90KT 10SM CLR 11/02 A3016 RMK AO2 PK WND 22093/1843 SLP220 T01110017 /;` |
| PORT ISABEL CAMERON CO AP (USW00012957) | own curve | 2009 | NT | 81 | 46 | 46 |  | no | 0 (7) | `MET10008/24/09 05:26:02 SPECI KPIL 241126Z 24046G81KT 10SM SQ FEW024 26/23 A2997 RMK AO2 PK WND 18081/1126` |
| COTULLA LA SALLE CO AP (USW00012947) | own curve | 2003 | NT | 76 | 63 | 63 |  | no | 0 (17) | `MET110SPECI KCOT 051845Z AUTO 28063G76KT 020V360 10SM SQ OVC001 30/22 A2996 RMK AO2 PK WND 36076/1845 P0010 PW` |
| SHREVEPORT BARKSDALE AFB (USW00013944) | own curve | 2009 | NT | 76 | 30 | 42 |  | no | 0 (14) | `MET10403/10/09 15:09:01 METAR KBAD 102109Z 20030KT 10SM SQ SCT070 28/13 A2994 RMK AO2 PK WND 21076/2108 SLP137` |
| GUYMON MUNI AP (USW00003030) | own curve | 2006 | NT | 72 | 71 | 71 | yes | no | 0 (8) | `MET11612/20/06 14:44:26 SPECI KGUY 202044Z 21071KT 10SM SCT006 OVC013 01/M01 A2963 RMK AO2 PK WND 21072/2044 F` |
| SHREVEPORT BARKSDALE AFB (USW00013944) | own curve | 2008 | NT | 67 | 33 | 33 | yes | no | 0 (14) | `MET11705/31/08 16:38:00 METAR KBAD 312238Z 12033KT 10SM SQ CLR 33/18 A2997 RMK AO2 PK WND 12067/2237 CIG 065 R` |
| DEL RIO LAUGHLIN AFB (USW00022001) | own curve | 2012 | NT | 67 | 29 | 29 |  | no | 0 (8) | `MET10109/21/12 09:25:01 METAR KDLF 211525Z 12029KT 10SM SQ CLR 25/14 A3003 RMK AO2 PK WND 12067/1524 SLP156` |
| DEL RIO LAUGHLIN AFB (USW00022001) | own curve | 2010 | NT | 63 | 27 | 27 | yes | no | 0 (8) | `MET11807/06/10 03:42:01 METAR KDLF 060942Z 34027KT 10SM SQ OVC011 24/23 A2988 RMK AO2 PK WND 35063/0940 CIG 01` |
| ABILENE DYESS AFB (USW00013910) | own curve | 2008 | NT | 62 | 45 | 45 | yes | no | 0 (11) | `MET11808/23/08 14:04:00 METAR KDYS 232004Z 36045KT 10SM SQ FEW190 32/20 A3004 RMK AO2 PK WND 36062/2002 SLP149` |
| RATON MUNI CREWS FLD AP (USW00023052) | pool only | 2020 | NT | 62 | 41 | 41 |  | no | 0 (4) | `MET11212/27/20 02:53:02 METAR KRTN 270953Z 29041G57KT 10SM CLR 08/M13 A2978 RMK AO2 PK WND 29062/0942 SLP021 T` |
| DENTON MUNICPAL AP (USW00003991) | own curve | 2010 | NT | 61 | 33 | 33 |  | no | 0 (35) | `MET12102/21/10 02:51:02 SPECI KDTO 210851Z 16033G61KT 10SM SQ OVC017 14/11 A2983 RMK AO2 PK WND 15061/0851 RAE` |
| ENID VANCE AFB (USW00013909) | own curve | 2021 | NT | 61 | 8 | 44 | yes | no | 0 (21) | `MET12605/07/21 22:56:02 METAR KEND 080456Z 08008G25KT 9SM SCT018 22/14 A2982 RMK AO2A PK WND 19061/39 PRESRR S` |
| DEL RIO LAUGHLIN AFB (USW00022001) | own curve | 2007 | NT | 61 | 30 | 38 |  | no | 0 (8) | `MET10112/13/07 05:36:00 METAR KDLF 131136Z 02030KT 10SM SQ CLR 05/03 A3019 RMK AO2 PK WND 02061/1135 SLP222` |
| ROSWELL IND AIR PK (USW00023009) | own curve | 2013 | NT | 61 | 23 | 30 | yes | no | 0 (7) | `MET11805/24/13 18:02:01 SPECI KROW 250102Z 17023G61KT 3SM HZ SQ FEW008 SCT095 SCT110 32/02 A2992 RMK AO2 PK WN` |
| ROSWELL IND AIR PK (USW00023009) | own curve | 2021 | NT | 60 | 39 | 43 |  | no | 0 (7) | `MET11512/15/21 09:39:02 SPECI KROW 151639Z 24039G60KT 1 3/4SM HZ CLR 23/00 A2976 RMK AO2 PK WND 24060/1634 T02` |
| DENTON MUNICPAL AP (USW00003991) | own curve | 2016 | NT | 59 | 26 | 26 | yes | no | 0 (35) | `MET11604/11/16 21:53:02 METAR KDTO 120353Z 06026G59KT 10SM OVC034 16/13 A3010 RMK AO2 PK WND 08059/0344 SLP188` |
| LUBBOCK (USW00023042) | own curve | 2011 | NT | 59 | 31 | 34 |  | no | 0 (6) | `MET13304/29/11 15:33:02 SPECI KLBB 292133Z 22031G59KT 1 1/2SM BLDU FEW200 36/M12 A2955 RMK AO2 PK WND 22059/21` |
| HOLLOMAN AFB (USW00023002) | own curve | 2020 | NT | 58 | 23 | 25 | yes | no | 0 (7) | `MET15306/26/20 16:58:02 METAR KHMN 262358Z 11023G28KT 10SM FEW090 FEW110 BKN140 35/05 A2992 RMK AO2 PK WND 220` |
| LUBBOCK (USW00023042) | own curve | 2008 | NT | 57 | 35 | 35 |  | no | 0 (6) | `MET16301/29/08 05:26:26 SPECI KLBB 291124Z 30035G57KT 1 1/2SM BLDU FEW011 09/M04 A2970 RMK AO2 PK WND 23057/11` |
| LUFKIN ANGELINA CO AP (USW00093987) | own curve | 2021 | NT | 57 | 22 | 34 | yes | no | 0 (17) | `MET11302/17/21 21:00:01 SPECI KLFK 180300Z 32022G57KT 6SM BR OVC004 M01/M01 A3011 RMK AO2 PK WND 28057/0300 T1` |
| PORT ARTHUR SE TX RGNL AP (USW00012917) | own curve | 2018 | NT | 56 | – | 23 |  | no | 0 (21) | `MET11405/26/18 02:53:02 METAR KBPT 260853Z      KT 10SM CLR 23/22 A2983 RMK AO2 PK WND 15056/0803 SLP100 T0233` |
| CHILDRESS MUNI AP (USW00023007) | own curve | 2000 | NT | 56 | 45 | 45 |  | no | 0 (9) | `MET104KCDS 080353Z AUTO 26045G56KT 4SM HZ FEW006 15/M03 A2975 RMK AO2 PK WND 26056/0352 SLP059 T01501028 TSNO;` |
| LUBBOCK (USW00023042) | own curve | 2006 | NT | 56 | 36 | 38 |  | no | 0 (6) | `MET13301/01/06 12:57:38 METAR KLBB 011853Z 26036G47KT 3/4SM BLDU CLR 19/M11 A2955 RMK AO2 PK WND 25056/1825 TW` |
| RATON MUNI CREWS FLD AP (USW00023052) | pool only | 2015 | NT | 56 | 25 | 28 |  | no | 0 (4) | `MET12011/17/15 07:44:02 SPECI KRTN 171444Z 35025G56KT 1/4SM FZFG VV004 M01/M02 A2952 RMK AO2 PK WND 34056/1437` |
| FT STOCKTON PECOS CO AP (USW00023091) | own curve | 2015 | NT | 56 | 32 | 32 |  | no | 0 (8) | `MET13404/16/15 01:12:01 SPECI KFST 160712Z 28032G56KT 8SM SQ FEW070 SCT090 SCT120 22/03 A2989 RMK AO2 PK WND 2` |
| FT POLK AAF (USW00003931) | own curve | 2011 | NT | 55 | 25 | 25 | yes | no | 0 (13) | `MET14704/14/11 22:55:01 METAR KPOE 150455Z 16025G55KT 10SM FEW012 SCT018 OVC045 22/20 A2974 RMK AO2 PK WND 150` |
| FT WORTH NAS (USW00013911) | own curve | 2014 | NT | 55 | 31 | 31 | yes | no | 0 (35) | `MET12106/01/14 22:52:02 METAR KNFW 020452Z 14031G52KT 10SM CLR 28/19 A2992 RMK AO2 PK WND 13055/0400 SLP114 T0` |
| CLOVIS CANNON AFB (USW00023008) | own curve | 2021 | NT | 55 | 23 | 24 | yes | no | 0 (5) | `MET16805/22/21 11:58:02 METAR KCVS 221858Z 11023G28KT 10SM SCT150 SCT200 19/16 A3014 RMK AO2A PK WND 12055/17 ` |
| OKLAHOMA CITY WILEY POST AP (USW00003954) | own curve | 2013 | NT | 54 | 37 | 78 |  | no | 0 (28) | `MET10602/13/13 06:04:02 SPECI KPWA 131204Z 34037G54KT 3/4SM BR SQ OVC002 M01/M01 A3004 RMK AO2 PK WND 01054/12` |
| SAN ANGELO (USW00023034) | own curve | 2023 | NT | 54 | 27 | 27 |  | no | 0 (9) | `MET11106/02/23 16:51:01 METAR KSJT 022251Z 15027G53KT 10SM CLR 28/16 A2965 RMK AO2 PK WND 15054/2236 SLP015 T0` |
| LUBBOCK (USW00023042) | own curve | 2009 | NT | 54 | 36 | 37 |  | no | 0 (6) | `MET13904/09/09 11:53:02 METAR KLBB 091753Z 29036G48KT 2SM BLDU CLR 21/M09 A2964 RMK AO2 PK WND 28054/1742 SLP9` |
| SANTA FE CO MUNI AP (USW00023049) | own curve | 2003 | NT | 54 | 42 | 42 |  | no | 0 (11) | `MET090KSAF 292008Z 35042G54KT 2 1/2SM HZ FEW046 26/00 A3023 RMK AO2 PK WND 35054/2007 VIS 3/4V5;` |
| HOLLOMAN AFB (USW00023002) | own curve | 2025 | NT | 53 | 25 | 38 | yes | no | 0 (7) | `MET12306/29/25 17:55:01 METAR KHMN 300055Z 06025G35KT 9SM SQ SCT007 BKN180 32/04 A3001 RMK AO2 PK WND 04053/29` |
| LUBBOCK (USW00023042) | own curve | 2017 | NT | 53 | 39 | 39 |  | no | 0 (6) | `MET15302/28/17 16:34:02 SPECI KLBB 282234Z 25039G53KT 2 1/2SM BLDU FU BKN000 BKN250 OVC300 24/M13 A2970 RMK AO` |
| EL PASO INTL AP (USW00023044) | own curve | 2006 | NT | 53 | 30 | 30 |  | no | 0 (6) | `MET13706/20/06 22:31:02 SPECI KELP 210529Z 33030G53KT 1SM BLDU SQ BKN140 34/02 A2998 RMK AO2 PK WND 33053/0527` |
| GAGE AP (USW00013975) | own curve | 2005 | NT | 51 | 18 | 25 | yes | no | 0 (11) | `MET15410/29/05 17:53:26 METAR KGAG 292353Z 18018G23KT 10SM CLR 16/11 A3001 RMK AO2 PK WND 17051/2311 RAB2255E3` |
| GAGE AP (USW00013975) | own curve | 2015 | NT | 51 | 33 | 33 |  | no | 0 (11) | `MET14805/07/15 14:53:02 METAR KGAG 072053Z 15033G40KT 10SM FEW028 SCT095 19/11 A2982 RMK AO2 PK WND 14051/2030` |
| FT STOCKTON PECOS CO AP (USW00023091) | own curve | 2003 | NT | 51 | 36 | 36 |  | no | 0 (8) | `MET099KFST 170053Z AUTO 21036G51KT 2SM HZ SQ CLR 25/M02 A2958 RMK AO2 PK WND 22051/0052 SLP977 T02501022;` |
| FT POLK AAF (USW00003931) | own curve | 2013 | NT | 50 | 8 | 12 |  | no | 0 (13) | `MET09711/26/13 00:13:02 SPECI KPOE 260613Z 32008G50KT 10SM OVC004 03/03 A2999 RMK AO2 PK WND 08050/0608` |
| PEASON RIDGE RANGE (USW00003949) | own curve | 2010 | NT | 50 | 3 | 4 |  | no | 0 (15) | `MET10602/04/10 16:31:02 METAR KAQV 042231Z VRB03KT 10SM OVC005 11/10 A2977 RMK AO2 PK WND 15050/2212 RAE08 P00` |
| DALLAS REDBIRD AP (USW00003971) | own curve | 2008 | NT | 50 | 13 | 13 | yes | no | 0 (39) | `MET10608/16/08 04:36:26 SPECI KRBD 161036Z 06013G50KT 10SM BKN008 BKN013 22/19 A3002 RMK AO2 PK WND 33050/1028` |
| DENTON MUNICPAL AP (USW00003991) | own curve | 2008 | NT | 50 | 15 | 15 | yes | no | 0 (35) | `MET14909/12/08 05:53:26 METAR KDTO 121153Z 05015G50KT 10SM CLR 23/21 A2985 RMK AO2 PK WND 34050/1153 SLP098 P0` |
| CORPUS CHRISTI (USW00012924) | own curve | 2007 | NT | 50 | 8 | 8 |  | no | 0 (16) | `MET11310/29/07 09:52:51 METAR KCRP 291551Z 02008KT 10SM CLR 20/11 A3040 RMK AO2 PK WND 08050/1510 SLP294 T0200` |
| CORPUS CHRISTI (USW00012924) | own curve | 2011 | NT | 50 | 12 | 12 |  | no | 0 (16) | `MET11806/20/11 06:51:02 METAR KCRP 201251Z 16012KT 10SM FEW019 27/24 A2976 RMK AO2 PK WND 03050/1215 SLP077 T0` |
| ALICE INTL AP (USW00012932) | own curve | 2015 | NT | 50 | 11 | 11 |  | no | 0 (18) | `MET14312/12/15 07:53:02 METAR KALI 121353Z 16011G22KT 10SM BKN015 BKN021 OVC026 23/21 A2979 RMK AO2 PK WND 100` |
| PALACIOS MUNI AP (USW00012935) | own curve | 2009 | NT | 50 | 8 | 10 |  | no | 0 (24) | `MET10712/23/09 03:53:02 METAR KPSX 230953Z 14008KT 9SM CLR 19/18 A2977 RMK AO2 PK WND 15050/0854 SLP079 T01890` |
| PALACIOS MUNI AP (USW00012935) | own curve | 2013 | NT | 50 | 11 | 11 | yes | no | 0 (24) | `MET11209/28/13 21:53:03 METAR KPSX 290353Z 15011G50KT 9SM CLR 27/26 A2997 RMK AO2 PK WND 09050/0353 SLP147 T02` |
| PORT ISABEL CAMERON CO AP (USW00012957) | own curve | 2011 | NT | 50 | 4 | 4 |  | no | 0 (7) | `MET10708/12/11 04:53:02 METAR KPIL 121053Z 13004KT 8SM CLR 27/26 A2987 RMK AO2 PK WND 09050/1016 SLP114 T02670` |
| FT WORTH NAS (USW00013911) | own curve | 2007 | NT | 50 | 5 | 5 | yes | no | 0 (35) | `MET10512/19/07 00:53:59 METAR KNFW 190652Z 30005KT CLR 05/01 A3017 RMK AO2 PK WND 09050/0627 SLP199 T00500011 ` |
| FT WORTH NAS (USW00013911) | own curve | 2018 | NT | 50 | 4 | 4 |  | no | 0 (35) | `MET11409/16/18 00:52:02 METAR KNFW 160652Z 35004KT 10SM CLR 25/23 A2998 RMK AO2 PK WND 15050/0630 SLP136 T0250` |
| DEL RIO INTL AP (USW00022010) | pool only | 2008 | NT | 50 | 0 | 0 |  | no | 0 (8) | `MET10812/11/08 21:53:00 METAR KDRT 120353Z 00000KT 10SM CLR 06/00 A3020 RMK AO2 PK WND 21050/0300 SLP223 T0056` |
| SAN ANGELO (USW00023034) | own curve | 2010 | NT | 50 | 7 | 10 | yes | no | 0 (9) | `MET11311/21/10 00:51:02 METAR KSJT 210651Z 18007G15KT 10SM CLR 18/13 A2996 RMK AO2 PK WND 21050/0625 SLP126 T0` |
| LUBBOCK (USW00023042) | own curve | 2000 | NT | 50 | 34 | 36 |  | no | 0 (6) | `MET115KLBB 222153Z 24034G44KT 2 1/2SM BLDU SCT100 30/M03 A2953 RMK AO2 PK WND 23050/2142 SLP951 CB NE-SE MOV E` |
| LUBBOCK (USW00023042) | own curve | 2005 | NT | 50 | 29 | 36 |  | no | 0 (6) | `MET14011/27/05 12:54:54 METAR KLBB 271853Z 27029G47KT 1 1/2SM BLDU FEW015 12/M12 A2944 RMK AO2 PK WND 27050/18` |
| ALBUQUERQUE INTL AP (USW00023050) | own curve | 2013 | NT | 50 | 41 | 41 |  | no | 0 (9) | `MET14706/30/13 21:59:03 SPECI KABQ 010459Z 08041G50KT 6SM BLDU SQ FEW050 SCT110 BKN160 22/11 A3021 RMK AO2 PK ` |
| SHREVEPORT DWTN AP (USW00053905) | own curve | 2008 | NT | 50 | 7 | 7 |  | no | 0 (14) | `MET12107/03/08 08:53:26 METAR KDTN 031453Z 24007KT 10SM CLR 28/21 A3005 RMK AO2 PK WND 10050/1417 SLP172 T0278` |
| ARLINGTON MUNI AP (USW00053907) | own curve | 2008 | NT | 50 | 14 | 14 |  | no | 0 (38) | `MET11101/04/08 09:53:00 METAR KGKY 041553Z 17014KT 10SM OVC011 05/01 A3035 RMK AO2 PK WND 10050/1540 SLP280 T0` |
| CORSICANA CAMPBELL FLD (USW00053912) | own curve | 2009 | NT | 50 | 9 | 9 | yes | no | 0 (37) | `MET12804/19/09 17:53:02 METAR KCRS 192353Z 35009KT 10SM CLR 21/09 A3003 RMK AO2 PK WND 02050/2309 SLP166 T0206` |

## 6. Reading

- The sustained wind and the gust group are well behaved in bulk (table in §2) and their GHCNh values are not used for the curves. GHCNh nevertheless carries impossible values (§3); most have a suspect or erroneous code, a few pass its checks, so a user of these columns has to apply the codes and a ceiling.
- The peak-wind remark, which the curves are fitted to, is cleaned by the build's three rules (§4). What passes them and is marked here is a review list, not a rule: of the 12 thunderstorm maxima marked, several sit in reports with a squall, blowing dust or haze (dry convective winds that are real on the High Plains and in New Mexico).
- Three marked thunderstorm maxima read as instrument faults from their reports: Fayetteville NW Arkansas 2009 (98 kt under a clear sky with a 5-kt wind, after a remark of 162 kt that the build dropped), Guymon 2018 (97 kt, clear sky, no precipitation, no neighbour above 30 kt) and Corpus Christi NAS 2010 (95 kt; from June to September 2010 this station wrote peaks of 75 to 105 kt with no weather and a sustained wind as high as 83 kt, so the corroboration rule, which reads the same anemometer, let them through).
- Proposal [P], for a decision: drop the three, re-fit, and add a neighbour rule to the build (a thunderstorm peak of 50 kt or more with no weather in its report and no neighbour peak of 30 kt within 150 km and 2 h goes to the review list instead of the sample).

