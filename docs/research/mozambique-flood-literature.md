# Mozambique flood lab: literature

**Status:** reference list, 15 Dec 2026. It holds the papers found in the database search and the research questions still open. Requirements and steps are in `docs/flood/mozambique_requirements.md` and `docs/flood/mozambique_implementation_plan.md`. Background research: web-sourced and unverified until checked.

## 1. Papers from the database search

A search of OpenAlex and Consensus on 14 Dec 2026 filled six topics the research runs left thin. Every paper below was read at abstract level only; none was read in full.

### Event sets and dependence (M13)

Reanalysis river flow can stand in for gauges when building a multi-site flood event set, which is the design M13 needs for Mozambique. The conditional-exceedance approach began with [Keef et al. 2012](https://doi.org/10.1002/env.2190) (not read in full) and was scaled to a 1,000-year US event set with losses by [Quinn et al. 2019](https://doi.org/10.1029/2018wr024205) (not read in full). [Wing et al. 2020](https://doi.org/10.1029/2020wr027692) (not read in full) report that modelled discharge reproduces flood spatial dependence about as well as gauges in the US, and [Olcese et al. 2022](https://doi.org/10.1029/2022wr032743) (not read in full) extend that test to data-scarce regions including South Africa. Wing et al. note the dependence is captured less well on larger rivers and in arid climates, which describes the Limpopo. Alternatives to conditional exceedance are a Fisher copula ([Brunner et al. 2019](https://doi.org/10.5194/hess-23-107-2019), not read in full), a multivariate extreme-value fit to matched peaks ([Diederen et al. 2019](https://doi.org/10.5194/nhess-19-1041-2019), not read in full) and extremal principal components ([Rohrbeck and Cooley 2023](https://doi.org/10.1214/22-aoas1672), not read in full). [Rotaru and Radice 2026](https://doi.org/10.1007/s00477-026-03372-2) (not read in full) give a synthesis of flood applications and a five-station worked example, the closest thing to an implementation guide.

### Clustering in time (M10, M13)

Whether 2000, 2013 and 2026 form a flood-rich period can be tested with published methods before any simulator is built. [Merz et al. 2016](https://doi.org/10.1016/j.jhydrol.2016.07.041) (not read in full) test for temporal clustering in German flood records, and [Lun et al. 2020](https://doi.org/10.1029/2019wr026575) (not read in full) propose scan statistics on threshold exceedances for the same question. For southern Africa, [Franchi et al. 2024](https://doi.org/10.1016/j.scitotenv.2024.171489) (not read in full) link prolonged droughts to higher flood intensity over four decades. On the lower Limpopo itself, [Maposa et al. 2016](https://doi.org/10.4102/jamba.v8i1.185) (not read in full) fit non-stationary extreme-value models to annual maximum flood heights at Chókwè, Sicacate and Combomune.

### Dike breach beyond a replay (M9, later)

Probabilistic breach modelling with fragility functions is established and would turn the single breach replay into a hazard estimate. [D'Oria et al. 2019](https://doi.org/10.1029/2019wr025369) (not read in full) and [Maranzoni et al. 2022](https://doi.org/10.1029/2021wr030874) (not read in full) map flood hazard from single and multiple levee breaches. [Wallace et al. 2024](https://doi.org/10.1111/jfr3.12988) (not read in full) combine existing fragility curves with empirical breach equations to avoid heavy Monte Carlo runs, and [Lazzarin et al. 2026](https://doi.org/10.1016/j.jhydrol.2026.136384) (not read in full) present a framework for levee-protected floodplains. All need geotechnical inputs Chókwè lacks, so this stays a later option.

### Channel, calibration and solvers (M5, M8)

The default channel treatment in the plan has a citable basis. [Neal et al. 2021](https://doi.org/10.1029/2020wr028301) (not read in full) estimate river bathymetry for large-scale models in data-sparse areas, and [Dey et al. 2019](https://doi.org/10.1016/j.jhydrol.2019.05.085) (not read in full) compare bathymetric models in hydraulic simulation. For tuning, [Balbi and Lallemant 2023](https://doi.org/10.5194/hess-27-1089-2023) (not read in full) calibrate a flood simulator on binary flood-extent observations in a Bayesian framework, a principled replacement for manual tuning on 2013. The keyword search found no recent head-to-head benchmark of open 2D solvers.

### Machine-learning transfer (M12)

Transfer to unseen domains is reported for graph-network surrogates, which makes them the first architecture to try. [Bentivoglio et al. 2025](https://doi.org/10.5194/nhess-25-335-2025) (not read in full) describe hydraulic graph neural networks transferable to domains not used in training, and [Fraehr et al. 2024](https://doi.org/10.1016/j.watres.2024.121202) (not read in full) compare a physics-guided surrogate with machine-learning models. For satellite mapping, [Kaushik et al. 2026](https://doi.org/10.1109/jstars.2026.3656855) (not read in full) benchmark geospatial foundation models against U-Net across Sentinel-1, Sentinel-2 and PlanetScope.

### Crops, climate and forecasts (M10, M14, M7)

Maize needs a duration term as rice does. A field experiment in Burkina Faso found three to six days of shallow flooding at tasseling cut grain yield by at least 35% ([Daku et al. 2022](https://doi.org/10.1088/2515-7620/ac6073), not read in full). [Bill-Weilandt et al. 2026](https://doi.org/10.5194/nhess-26-925-2026) (not read in full) is the rice model already in FR-23, and [Molinari et al. 2019](https://doi.org/10.5194/nhess-19-2565-2019) (not read in full) offer a conceptual crop-damage model that carries physical damage through to farm income. On climate, [Alfieri et al. 2017](https://doi.org/10.1002/2016ef000485) (not read in full) is the standard global projection of river flood risk by warming level, and [Mohomi et al. 2026](https://doi.org/10.1007/s00704-026-06579-z) (not read in full) project Limpopo river-flow extremes to 2100. On forecast skill, [Kuipers et al. 2026](https://doi.org/10.1111/jfr3.70247) (not read in full) evaluate GloFAS and Google Flood Hub against impact data in Mali, and a preprint by [Duku 2025](https://doi.org/10.5194/egusphere-2025-2294) (not read in full) states that both show low reliability in data-scarce regions for rare floods.

### What these papers change

| Stage | Change | Status |
| --- | --- | --- |
| M5 | Channel sizing after Neal et al. 2021 | Merged as an added step |
| M8 | Bayesian calibration on flood extents as a fallback to manual tuning | Merged as an added step |
| M10 | Maize duration sensitivity | Merged in FR-23 |
| M10 or M13 | Scan-statistics test for a flood-rich period on the Chókwè record | Proposal, about 3 h |
| M13 | Conditional-exceedance event set on reanalysis flow, with Rotaru and Radice 2026 as the guide | Proposal; an alternative to a single-site event simulator |
| M12 | Graph-network surrogate as the emulator architecture | Proposal |
| M9, later | Probabilistic dike breach | Proposal; needs geotechnical data |

Coverage: all papers were read as database abstracts, so check any number against the paper before reuse. DOIs were matched to titles and authors in OpenAlex records; the Crossref check, which also flags retractions and corrections, could not run from this workspace. Searches on reservoir operation in global flood models, flood projections for Africa and ENSO links to Limpopo floods returned little that was on topic and remain open.

## 2. Research questions still open

- Official water levels and discharge for January 2026, and Massingir's operating log and rating curves. The outlet capacities are now known from the CFBR engineering paper and the reported releases are traced to their sources (`mozambique-massingir-releases-checked.md`); a gauged outflow series is still missing.
- Dike alignment, crest levels and 2026 breach points at Chókwè.
- Whether GloFAS v5 includes Massingir in its reservoir list.
- GRRR variables, units and reach coverage on the Limpopo.
- District-level impact counts for Chókwè.
- Topics not yet searched: other open 2D solvers, river bathymetry estimation, dike fragility, flood clustering literature, global flood projections for Mozambique, construction unit costs, and the 2000, 2013 and 2019 damage assessments.
- The research-mode runs had no science-database connector; the database search in section 1 was run separately.
