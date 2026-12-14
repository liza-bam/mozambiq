# Data card: GHS-POP R2023A, epoch 2020, 1 km (population mask)

| Field | Value |
| --- | --- |
| Source | https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_POP_GLOBE_R2023A/GHS_POP_E2020_GLOBE_R2023A_54009_1000/V1-0/tiles/ |
| Citation | Schiavina M., Freire S., Carioli A., MacManus K. (2023): GHS-POP R2023A - GHS population grid multitemporal (1975-2030). European Commission, Joint Research Centre (JRC), doi:10.2905/2FF68A52-5B5B-4A22-8F40-C41DA8332CFE |
| Fetched | 2026-12-13, tiles R5_C9, R5_C10, R6_C9, R6_C10 (Mollweide ESRI:54009); SHA-256 of the zips in the Stage R report |
| Licence | CC BY 4.0 |
| Coverage | global tiles; used over the northern Texas study area 31-36.5 N 93.5-103.1 W |
| Mask (R2) | > 100 people per 1 km cell, 3 x 3 km dilation, contiguous >= 200 km² [P], Texas only; area 16020.7 km² of 318808.7 km² of Texas in the box |

Known biases and limits:

- A modelled grid: census counts disaggregated with built-up surfaces, not a count per cell.
- Epoch 2020 is used for every year 2020-2025.
