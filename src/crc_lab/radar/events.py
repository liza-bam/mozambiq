# ruff: noqa: E501
"""R.6: a stochastic hail event set by transposing measured swaths, and its loss through crc_event_loss.

Method (R9; ours, validated by R10):

1. **Frequency** from MRMS only (R6): rho_D = MRMS swaths centred in the domain D / (MRMS years x area
   of D), swaths per km² per year, times (mean MRMS swath area / weighted mean library swath area), so
   that the hail area at >= 19 mm per km² per year is MRMS's whatever the library mix. D is homogeneous in severe-MESH frequency by assumption; the
   domain sensitivity (D0 = focus box, D1 = +1 degree, D2 = +2 degrees) tests it.
2. **Placement**: in each synthetic year, a Poisson number (mean rho_D x |T|) of swaths is placed with
   their anchor (rounded centroid pixel) uniform over the target region T = focus box + 1 degree,
   on whole pixels, without rotation: the observed orientation is kept.
3. **Library**: every swath centred in D, MRMS and MYRORSS (era-mapped to MRMS, ``swaths.era_map``),
   drawn with probability proportional to its environmental weight (``envfilter``; mean 1 over
   MRMS swaths, so frequency is unchanged).
4. **Within-swath perturbation** [P]: MESH x exp(0.1 z_swath + 0.1 z_pixel), z standard normal,
   capped at 127 mm.
5. **Conversion** to observed size (``convert.Conversion``): one probability level u ~ U(0, 1) per
   event, the same for all its pixels (comonotone within a swath) [P].
6. **Intensity** at a target: every target pixel the swath covers gets its converted size. A plant is
   cut into the 0.01 degree pixels whose centres lie in the disc of its array area (at least the
   pixel under its centre); each pixel is one component carrying an equal share of the plant's value
   [P]. Validation targets (populated units, the Dallas 0.25 degree cell) take their maximum.

The event set is ``crc_event_loss.EventSet.synthetic_years`` (equal year weights); each placed swath
that reaches a plant is one event. The loss table is ``EventLossTable.from_intensities`` with the
v0 plant curve per plant (``crc_adapter``), and annual losses are ``annual_losses(AGGREGATE)`` per
component, added per plant and capped at the plant's value (the v0 rule, ``impacts/annual.py``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from crc_lab.radar import swaths as sw_mod
from crc_lab.radar.convert import Conversion

TARGET_MARGIN_DEG = 1.0
SIGMA_SWATH = 0.1  # [P]
SIGMA_PIXEL = 0.1  # [P]
CAP_MM = 127.0


@dataclass
class Targets:
    """Pixels of every target on the MRMS cache grid; target index per pixel."""

    names: list[str]
    kinds: list[str]  # plant | unit | cell
    rows: np.ndarray
    cols: np.ndarray
    target: np.ndarray  # index into names per pixel
    meta: dict[str, dict] = field(default_factory=dict)

    def positions(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Distinct pixel positions (rows, cols), and for each position the target pixels on it
        (CSR: ``start`` into ``entries``). Targets may overlap (a plant inside a unit)."""
        key = self.rows * 4096 + self.cols
        uniq, inverse = np.unique(key, return_inverse=True)
        order = np.argsort(inverse, kind="stable")
        start = np.concatenate([[0], np.cumsum(np.bincount(inverse, minlength=len(uniq)))])
        return uniq // 4096, uniq % 4096, start, order


def disc_pixels(
    lat: float, lon: float, area_km2: float, grid: dict
) -> tuple[np.ndarray, np.ndarray]:
    r = int(round((lat - grid["lat0"]) / grid["dlat"]))
    c = int(round((lon - grid["lon0"]) / grid["dlon"]))
    radius = math.sqrt(max(area_km2, 0.0) / math.pi)
    half = max(1, int(math.ceil(radius)) + 1)
    rr, cc = np.mgrid[-half : half + 1, -half : half + 1]
    plat = grid["lat0"] + grid["dlat"] * (r + rr)
    plon = grid["lon0"] + grid["dlon"] * (c + cc)
    d = np.hypot((plat - lat) * 110.57, (plon - lon) * 111.32 * math.cos(math.radians(lat)))
    keep = d <= radius
    if not keep.any():
        return np.array([r]), np.array([c])
    return (r + rr[keep]).astype(np.int64), (c + cc[keep]).astype(np.int64)


def h3_pixels(cell: int, grid: dict) -> tuple[np.ndarray, np.ndarray]:
    import h3
    import shapely

    boundary = h3.cell_to_boundary(h3.int_to_str(int(cell)))
    poly = shapely.Polygon([(lo, la) for la, lo in boundary])
    minx, miny, maxx, maxy = poly.bounds
    r0, r1 = (
        int((maxy - grid["lat0"]) / grid["dlat"]) - 1,
        int((miny - grid["lat0"]) / grid["dlat"]) + 1,
    )
    c0, c1 = (
        int((minx - grid["lon0"]) / grid["dlon"]) - 1,
        int((maxx - grid["lon0"]) / grid["dlon"]) + 1,
    )
    rr, cc = np.mgrid[r0 : r1 + 1, c0 : c1 + 1]
    inside = shapely.contains_xy(
        poly, grid["lon0"] + grid["dlon"] * cc, grid["lat0"] + grid["dlat"] * rr
    )
    return rr[inside].astype(np.int64), cc[inside].astype(np.int64)


def box_pixels(box: tuple[float, float, float, float], grid: dict) -> tuple[np.ndarray, np.ndarray]:
    from crc_lab.radar.daytime import window_rows_cols

    r0, r1, c0, c1 = window_rows_cols(grid, box)
    rr, cc = np.mgrid[r0 : r1 + 1, c0 : c1 + 1]
    return rr.ravel().astype(np.int64), cc.ravel().astype(np.int64)


def make_targets(parts: list[tuple[str, str, np.ndarray, np.ndarray]]) -> Targets:
    names, kinds, rows, cols, idx = [], [], [], [], []
    for i, (name, kind, r, c) in enumerate(parts):
        names.append(name)
        kinds.append(kind)
        rows.append(r)
        cols.append(c)
        idx.append(np.full(len(r), i))
    return Targets(names, kinds, np.concatenate(rows), np.concatenate(cols), np.concatenate(idx))


@dataclass
class Library:
    anchor: pd.DataFrame  # swaths used (rows of the catalogue)
    start: np.ndarray
    drow: np.ndarray
    dcol: np.ndarray
    mesh: np.ndarray  # era-mapped MESH per pixel
    prob: np.ndarray  # sampling probability per swath
    rho: float  # MRMS swaths per km² per year in the domain
    domain: str


def library(
    cat: sw_mod.Catalogue,
    domain: str,
    era_table: dict,
    weights: np.ndarray | None,
    *,
    use_myrorss: bool = True,
    mrms_years: float,
) -> Library:
    sw = cat.swaths
    keep = sw[f"in_{domain}"].to_numpy().copy()
    if not use_myrorss:
        keep &= sw["era"].isin(sw_mod.MRMS_ERAS).to_numpy()
    idx = np.flatnonzero(keep)
    lens = np.diff(cat.start)[idx]
    starts = cat.start[idx]
    pix = (
        np.concatenate([np.arange(s, s + n) for s, n in zip(starts, lens, strict=True)])
        if len(idx)
        else np.zeros(0, np.int64)
    )
    mesh = cat.mesh[pix].copy()
    era_px = np.repeat(sw["era"].to_numpy()[idx], lens)
    old = era_px == "myrorss"
    mesh[old] = sw_mod.apply_era_map(mesh[old], era_table)
    w = np.ones(len(idx)) if weights is None else np.asarray(weights, float)[idx]
    w = np.where(np.isfinite(w), w, 1.0)
    box = sw_mod.DOMAINS[domain]
    area = (
        (box[3] - box[1])
        * 110.57
        * (box[2] - box[0])
        * 111.32
        * math.cos(math.radians((box[1] + box[3]) / 2))
    )
    mrms_in = (sw[f"in_{domain}"] & sw["era"].isin(sw_mod.MRMS_ERAS)).to_numpy()
    n_mrms = int(mrms_in.sum())
    prob = w / w.sum()
    # Frequency from MRMS only (R6), as hail area: the swath rate is scaled so that the expected
    # area at >= 19 mm per km² per year equals MRMS's, whatever the library's mix of shapes and weights.
    mean_mrms = float(np.diff(cat.start)[mrms_in].mean())
    mean_lib = float((prob * lens).sum())
    return Library(
        sw.iloc[idx].reset_index(drop=True),
        np.concatenate([[0], np.cumsum(lens)]),
        cat.drow[pix],
        cat.dcol[pix],
        mesh,
        prob,
        n_mrms / (mrms_years * area) * mean_mrms / mean_lib,
        domain,
    )


@dataclass
class Simulation:
    years: int
    events: pd.DataFrame  # one row per placed swath that reached a target: event_id, year, swath, u
    hits: pd.DataFrame  # event_id, target, pixel (index into Targets arrays), mesh_mm, size_mm
    placements: int
    rate_per_year: float


def simulate(
    lib: Library,
    targets: Targets,
    grid: dict,
    *,
    years: int,
    seed: int,
    conv: Conversion,
    u_fixed: float | None = None,
    sigmas: tuple[float, float] = (SIGMA_SWATH, SIGMA_PIXEL),
    batch: int = 200_000,
    core: str = "D0",
) -> Simulation:
    rng = np.random.default_rng(seed)
    tbox = sw_mod.DOMAINS[core]
    tbox = (
        tbox[0] - TARGET_MARGIN_DEG,
        tbox[1] - TARGET_MARGIN_DEG,
        tbox[2] + TARGET_MARGIN_DEG,
        tbox[3] + TARGET_MARGIN_DEG,
    )
    from crc_lab.radar.daytime import window_rows_cols

    tr0, tr1, tc0, tc1 = window_rows_cols(grid, tbox)
    t_area = (
        (tbox[3] - tbox[1])
        * 110.57
        * (tbox[2] - tbox[0])
        * 111.32
        * math.cos(math.radians((tbox[1] + tbox[3]) / 2))
    )
    lam = lib.rho * t_area
    counts = rng.poisson(lam, size=years)
    total = int(counts.sum())
    year_of = np.repeat(np.arange(years), counts)
    # lookup grid of target pixels
    prow, pcol, pstart, pentries = targets.positions()
    lut = np.full(grid["shape"], -1, dtype=np.int64)
    lut[prow, pcol] = np.arange(len(prow))
    lens = np.diff(lib.start)
    ev_rows, hit_rows = [], []
    for b0 in range(0, total, batch):
        n = min(batch, total - b0)
        s = rng.choice(len(lens), size=n, p=lib.prob)
        ar = rng.integers(tr0, tr1 + 1, size=n)
        ac = rng.integers(tc0, tc1 + 1, size=n)
        ln = lens[s]
        rep = np.repeat(np.arange(n), ln)
        offs = np.arange(ln.sum()) - np.repeat(np.cumsum(ln) - ln, ln)
        pix = lib.start[s][rep] + offs
        pr = ar[rep] + lib.drow[pix]
        pc = ac[rep] + lib.dcol[pix]
        ok = (pr >= 0) & (pr < grid["shape"][0]) & (pc >= 0) & (pc < grid["shape"][1])
        tp = np.full(len(pr), -1)
        tp[ok] = lut[pr[ok], pc[ok]]
        hit = tp >= 0
        if not hit.any():
            continue
        placed = rep[hit]
        uniq = np.unique(placed)
        z_sw = rng.standard_normal(n)
        u = rng.random(n) if u_fixed is None else np.full(n, u_fixed)
        mesh = lib.mesh[pix[hit]] * np.exp(
            sigmas[0] * z_sw[placed] + sigmas[1] * rng.standard_normal(len(placed))
        )
        mesh = np.minimum(mesh, CAP_MM)
        size = conv.size(mesh, u[placed])
        gid = b0 + placed
        # expand each hit position to every target pixel on it
        pos = tp[hit]
        k = pstart[pos + 1] - pstart[pos]
        idx = np.repeat(np.arange(len(pos)), k)
        within = np.arange(k.sum()) - np.repeat(np.cumsum(k) - k, k)
        hit_rows.append(
            pd.DataFrame(
                {
                    "placement": gid[idx],
                    "pixel": pentries[pstart[pos][idx] + within],
                    "mesh_mm": mesh.astype(np.float32)[idx],
                    "size_mm": size.astype(np.float32)[idx],
                }
            )
        )
        ev_rows.append(
            pd.DataFrame(
                {"placement": b0 + uniq, "year": year_of[b0 + uniq], "swath": s[uniq], "u": u[uniq]}
            )
        )
    events = (
        pd.concat(ev_rows, ignore_index=True)
        if ev_rows
        else pd.DataFrame(columns=["placement", "year", "swath", "u"])
    )
    hits = (
        pd.concat(hit_rows, ignore_index=True)
        if hit_rows
        else pd.DataFrame(columns=["placement", "pixel", "mesh_mm", "size_mm"])
    )
    events["event_id"] = [
        f"y{y:05d}-p{p}" for y, p in zip(events["year"], events["placement"], strict=True)
    ]
    hits["target"] = targets.target[hits["pixel"].to_numpy().astype(np.int64)]
    hits = hits.merge(events[["placement", "event_id", "year"]], on="placement")
    return Simulation(years, events, hits, total, lam)


def per_target_max(sim: Simulation, targets: Targets, column: str) -> pd.DataFrame:
    """Largest value of ``column`` per (event, target)."""
    return sim.hits.groupby(["event_id", "year", "target"], as_index=False)[column].max()


def exceedance_rates(
    sim: Simulation, targets: Targets, column: str, thresholds: tuple[float, ...]
) -> pd.DataFrame:
    """Events per year with ``column`` >= threshold at each target."""
    m = per_target_max(sim, targets, column)
    out = []
    for i, name in enumerate(targets.names):
        v = m.loc[m["target"] == i, column].to_numpy()
        out.append(
            {"target": name, "kind": targets.kinds[i]}
            | {f"ge_{t:g}": float((v >= t).sum()) / sim.years for t in thresholds}
        )
    return pd.DataFrame(out)


def loss(
    sim: Simulation,
    targets: Targets,
    plants: pd.DataFrame,
    impacts: dict,
    *,
    label: str,
    description: str,
    provenance: dict[str, str],
):
    """EventSet and EventLossTable for the plant pixels; annual loss per plant (capped at value).

    ``per_plant[asset]["year_loss_usd"]`` holds the capped loss of every simulated year (its mean is
    ``eal_usd``)."""
    import pyarrow as pa

    from crc_event_loss import (
        AnnualMeasure,
        EventLossTable,
        EventSet,
        Exposure,
        YearWeights,
        annual_losses,
    )
    from crc_lab.impacts import crc_adapter

    plant_idx = [i for i, k in enumerate(targets.kinds) if k == "plant"]
    is_plant_px = np.isin(targets.target, plant_idx)
    px_names = {}
    exposures = []
    for i in plant_idx:
        name = targets.names[i]
        row = plants.loc[plants["asset_id"] == name].iloc[0]
        pixels = np.flatnonzero(targets.target == i)
        for k, p in enumerate(pixels):
            cid = f"{name}#{k}"
            px_names[int(p)] = cid
            exposures.append(Exposure(cid, float(row["value_usd"]) / len(pixels), row["impact"]))
    h = sim.hits[is_plant_px[sim.hits["pixel"].to_numpy().astype(np.int64)]]
    ev_ids = sorted(set(h["event_id"]))
    year_ids = [f"y{y:05d}" for y in range(sim.years)]
    year_of = dict(zip(sim.events["event_id"], sim.events["year"], strict=True))
    events = EventSet.synthetic_years(
        {e: f"y{year_of[e]:05d}" for e in ev_ids},
        years=YearWeights.equal(year_ids),
        description=description,
        provenance=provenance,
    )
    table = pa.table(
        {
            "event_id": pa.array(h["event_id"].tolist(), pa.string()),
            "component_id": pa.array([px_names[int(p)] for p in h["pixel"]], pa.string()),
            "value": pa.array(h["size_mm"].astype(float).to_numpy(), pa.float64()),
        }
    )
    elt = EventLossTable.from_intensities(
        events,
        table,
        intensity=crc_adapter.INPUT,
        exposures=tuple(exposures),
        impacts=impacts,
        currency="USD",
        valuation_basis="2024 USD, AC capacity x NREL ATB 2024 utility PV capital cost (asset table)",
        label=label,
    )
    annual = annual_losses(elt, measure=AnnualMeasure.AGGREGATE)
    per_plant = {}
    for i in plant_idx:
        name = targets.names[i]
        value = float(plants.loc[plants["asset_id"] == name, "value_usd"].iloc[0])
        cols = [c for c in annual.components if c.split("#")[0] == name]
        total = (
            np.sum([annual.components[c] for c in cols], axis=0) if cols else np.zeros(sim.years)
        )
        capped = np.minimum(total, value)
        per_plant[name] = {
            "eal_usd": float(capped.mean()),
            "eal_usd_uncapped": float(total.mean()),
            "loss_1_in_100_usd": float(np.quantile(capped, 0.99)),
            "years_with_loss_share": float((capped > 0).mean()),
            "year_loss_usd": capped,  # per simulated year, capped (Stage CA reads these)
        }
    return events, elt, annual, per_plant
