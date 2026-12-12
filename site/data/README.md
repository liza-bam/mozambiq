# Data of the explorer and hail pages

Built with crc-sdk 1.2.0 and crc-framework 1.2.0 since the port of 2026-12-12
(`docs/reports/u6-hail-explorer-1.2.0.md`); the versions are in `manifest.json` and in each file's own
header. Everything here is committed. Where each part comes from:

| Files | Built by | State |
| --- | --- | --- |
| `catalog.json`, `manifest.json`, `texas.geojson`, `hazards/<eight CRC Open hazards>/` | `just data` (`python -m crc_data_explorer.build --verify`), also in the pages workflow | CRC Open release `ssp585-global-2026-11-30-dataset2-v1`; a horizon is the ten-year climatology around it (2050: 2046–2055), river flood keeps single years |
| `storm-events/`, `hazards/hail_size/`, `hazards/thunderstorm_gust/` | `just storm-events`, `just curves`, also in the pages workflow | Committed files are the 2026-11-24 snapshot of NOAA Storm Events; the workflow rebuilds them on 1.2.0 from a fresh download on deploy |
| `assets/`, `hail_compare/` | `just assets reporting-bias radar impacts` (local only: radar pulls, bias model) | Rebuilt on 1.2.0 on 2026-12-12 |
| `sources/` (IBTrACS, CO-OPS, GHCNh, ERA5, JRC) | `just sources` (network) | Still the crc-sdk 0.11.2 build of 2026-11-24, taken from the pages workflow run of commit `a18dd3f`. The builders are ported but were not run; IBTrACS tracks cannot be rebuilt on 1.2.0, which does not return the storm name, category or wind radii |

The validation project (`site/validation/`) keeps its own data under `site/validation/data/`.
