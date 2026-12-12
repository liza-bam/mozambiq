"""Stage S speedups: each new path against the old one on a fixed sample (equivalence tests).

The old paths are kept here, copied as they were before the speedup, so the comparison stays
possible after they left the code. Outputs must be identical (tables, JSON) or within relative
1e-6 (fitted curve values).
"""

from __future__ import annotations

import numpy as np


def _swath_areas_before(hit: np.ndarray, row_area: np.ndarray, min_swath_cells: int) -> list[float]:
    """``radar/analysis.py`` before Stage S: ``ndimage.sum`` over the whole grid."""
    from scipy import ndimage

    labels, n = ndimage.label(hit)
    if not n:
        return []
    areas = ndimage.sum(
        np.broadcast_to(row_area[:, None], hit.shape), labels, index=np.arange(1, n + 1)
    )
    sizes = ndimage.sum(hit, labels, index=np.arange(1, n + 1))
    return [float(a) for a, s in zip(areas, sizes, strict=True) if s >= min_swath_cells]


def test_swath_areas_equal_the_full_grid_sums_bit_for_bit() -> None:
    from crc_lab.radar.analysis import cell_area_km2, swath_areas

    grid = {"shape": (230, 280), "lat0": 37.0, "lon0": -107.0, "dlat": -0.01, "dlon": 0.01}
    row_area = cell_area_km2(grid)
    rng = np.random.default_rng(11)
    checked = 0
    for day in range(40):
        dense = np.zeros(grid["shape"], dtype=np.float32)
        for _ in range(int(rng.integers(0, 6))):  # a few storms of blobs per day
            r, c = rng.integers(0, 230), rng.integers(0, 280)
            h, w = rng.integers(1, 40, size=2)
            block = rng.gamma(2.0, 15.0, size=(h, w)).astype(np.float32)
            window = dense[r : r + h, c : c + w]
            window[...] = np.maximum(window, block[: window.shape[0], : window.shape[1]])
        if day == 0:
            dense[0, :] = 60.0  # edges of the grid
            dense[:, -1] = 60.0
        for threshold in (30.0, 50.0):
            hit = dense >= threshold
            for minimum in (1, 5):
                old = _swath_areas_before(hit, row_area, minimum)
                new = swath_areas(hit, row_area, minimum)
                assert new == old  # exact float equality, same order
                checked += len(old)
    assert checked > 100


def _polyfill_before(wkb_values, resolution: int):
    """``lab_common.h3cells.polyfill_wkb`` rows before Stage S: every row decoded and filled."""
    import shapely

    from lab_common.h3cells import _unique, geometry_cells

    geometries = shapely.force_2d(
        shapely.from_wkb(np.asarray(wkb_values.to_numpy(zero_copy_only=False)))
    )
    return [
        None if g is None else _unique(geometry_cells(g, resolution)).tolist() for g in geometries
    ]


def test_polyfill_fills_each_distinct_wkb_once_with_the_same_rows() -> None:
    import pyarrow as pa
    import shapely

    from lab_common.h3cells import polyfill_wkb

    county = shapely.box(-99.4, 31.0, -98.9, 31.4)
    zone = shapely.MultiPolygon(
        [shapely.box(-97.0, 29.0, -96.8, 29.1), shapely.box(-96.0, 30.0, -95.7, 30.2)]
    )
    path = shapely.LineString([(-101.0, 33.0), (-100.2, 33.3), (-100.2, 33.3), (-99.0, 34.0)])
    point = shapely.Point(-95.37, 29.76)
    point_z = shapely.Point(-95.37, 29.76, 12.0)
    tiny = shapely.box(-97.701, 30.301, -97.700, 30.302)
    sample = [county, None, zone, point, county, path, point_z, county, None, tiny, zone]
    sample += [shapely.Polygon(), shapely.LineString(), county, point]
    wkbs = pa.array([None if g is None else shapely.to_wkb(g) for g in sample], pa.binary())
    for resolution in (4, 5, 7):
        new = polyfill_wkb(wkbs, resolution)
        assert new.to_pylist() == _polyfill_before(wkbs, resolution)
        flat = polyfill_wkb(wkbs, resolution, flatten=True).to_pylist()
        assert flat == [c for row in _polyfill_before(wkbs, resolution) if row for c in row]
    assert polyfill_wkb(pa.array([], pa.binary()), 5).to_pylist() == []


def _write_horizon_files_before(
    paths, hazard, cells_by_resolution, out_dir, *, horizons, period_of
):
    """The horizon loop of ``lab_common.horizons.write_horizon_files`` before Stage S: one
    read and one ``evaluate`` per file and horizon. Returns the payload pieces it wrote."""
    import pyarrow as pa
    from crc_sdk import Dataset

    from lab_common.horizons import RETURN_PERIODS, _params, _round, evaluate_cells, flat_curve

    datasets = [Dataset.open(p) for p in paths]
    resolution = datasets[0].metadata.spatial.index_resolution
    cells = cells_by_resolution[resolution]
    out = {}
    for horizon in horizons:
        rows, values, outside = [], {}, 0
        for dataset in datasets:
            periods = [p for p in dataset.metadata.spec.periods if period_of(p) == horizon]
            if not periods:
                continue
            part = dataset.select(periods=periods)
            table = part.read().table
            keep = [i for i, c in enumerate(table["cell_id"].to_pylist()) if c in cells]
            found = table.take(pa.array(keep, pa.int64())).to_pylist()
            rows += [flat_curve(r) for r in found]
            v, failures = evaluate_cells(
                part, sorted({r["cell_id"] for r in found}), RETURN_PERIODS
            )
            values.update(v)
            outside += sum(
                sum(1 for x in v[c] if x is None)
                for c, codes in failures.items()
                if "query_outside_support" in codes
            )
        rows.sort(key=lambda r: r["cell_index"])
        out[horizon] = {
            "cells": [f"{row['cell_index']:x}" for row in rows],
            "values": [
                [_round(v) for v in values.get(row["cell_index"], [None] * len(RETURN_PERIODS))]
                for row in rows
            ],
            "params": [_params(row) for row in rows],
            "outside": outside,
        }
    return out


def _compare_horizon_files(paths, hazard, cells, tmp_path, horizons, period_of) -> int:
    import json

    from lab_common.horizons import write_horizon_files

    old = _write_horizon_files_before(
        paths, hazard, cells, tmp_path, horizons=horizons, period_of=period_of
    )
    result = write_horizon_files(
        paths, hazard, cells, tmp_path, horizons=horizons, pathway="p", release="r",
        period_of=period_of,
    )  # fmt: skip
    assert result.outside_tabulated_support == sum(o["outside"] for o in old.values())
    compared = 0
    for horizon in horizons:
        new = json.loads((tmp_path / hazard / f"{horizon}.json").read_text())
        for key in ("cells", "values", "params"):
            assert new[key] == old[horizon][key], (horizon, key)
        compared += len(new["cells"])
    return compared


def test_horizon_files_from_curve_parts_equal_the_per_horizon_path(tmp_path) -> None:
    import h3
    import pyarrow as pa

    from crc_lab.curves import annual_maxima as am_mod
    from crc_lab.curves import fit

    rng = np.random.default_rng(5)
    centre = h3.latlng_to_cell(31.0, -99.0, 5)
    ring = [h3.str_to_int(c) for c in h3.grid_disk(centre, 2)]
    rows = [
        (cell, year, float(rng.gumbel(30, 10)) if rng.random() < 0.3 + 0.03 * i else 0.0)
        for i, cell in enumerate(ring)
        for year in range(1996, 2026)
    ]
    # three fit groups, so three parts: hurdles at 0, a hurdle at 12 mm, a plain fit
    for year in range(1996, 2026):
        rows[year - 1996] = (ring[0], year, 12.0 if year % 3 else float(rng.gumbel(40, 8)) + 13)
        rows[30 + year - 1996] = (ring[1], year, float(rng.gumbel(30, 10)) + 40)
    am = pa.table(
        {
            "cell": pa.array([r[0] for r in rows], pa.uint64()),
            "year": pa.array([r[1] for r in rows], pa.int32()),
            "hail_mm": [max(r[2], 0.0) for r in rows],
            "gust_ms": [0.0] * len(rows),
        }
    )
    out = tmp_path / "curves" / "hail_size.parquet"
    fit.fit_hazard(am, fit.HAIL, am_mod.Window(1996, 2025), fit.Variant(k=0), out)
    paths = fit.curve_files(out)
    assert len(paths) > 1  # the parts path: hurdles at different atoms
    cells = {5: set(ring[:15])}
    site = tmp_path / "site"
    assert _compare_horizon_files(paths, fit.HAIL, cells, site, (2025,), lambda p: p.end) == 15


def test_horizon_files_of_a_crc_open_file_equal_the_per_horizon_path(tmp_path) -> None:
    """Three horizons in one file (CRC Open, from the local cache; skipped without it)."""
    from pathlib import Path

    import pytest

    from lab_common.horizons import horizon_of

    root = Path(__file__).resolve().parents[1] / "data" / "cache" / "crc-open-2"
    found = sorted(root.glob("*/rx1day.parquet")) + sorted(root.glob("*/spei.parquet"))
    if not found:
        pytest.skip("CRC Open files not in data/cache")
    import pyarrow.parquet as pq

    for path in found:
        all_cells = sorted(set(pq.read_table(path, columns=["cell_id"])["cell_id"].to_pylist()))
        cells = {5: set(all_cells[::97])}
        compared = _compare_horizon_files(
            [path], path.stem, cells, tmp_path / path.stem, (2030, 2050, 2080), horizon_of
        )
        assert compared == 3 * len(cells[5])


def _synthetic_maxima(seed: int = 9):
    """Annual maxima 1996-2025 around Dallas and Lubbock (two of the sensitivity cities)."""
    import h3
    import pyarrow as pa

    rng = np.random.default_rng(seed)
    cells = [
        h3.str_to_int(c)
        for lat, lon in ((32.78, -96.80), (33.58, -101.86))
        for c in h3.grid_disk(h3.latlng_to_cell(lat, lon, 5), 2)
    ]
    rows = [
        (cell, year, float(rng.gumbel(30, 10)) if rng.random() < 0.4 else 0.0,
         float(rng.gumbel(25, 5)) if rng.random() < 0.6 else 0.0)
        for cell in cells
        for year in range(1996, 2026)
    ]  # fmt: skip
    return pa.table(
        {
            "cell": pa.array([r[0] for r in rows], pa.uint64()),
            "year": pa.array([r[1] for r in rows], pa.int32()),
            "hail_mm": [max(r[2], 0.0) for r in rows],
            "gust_ms": [max(r[3], 0.0) for r in rows],
        }
    )


def _sensitivity_run_before(am, end, work):
    """``crc_lab.curves.sensitivity.run`` before Stage S: one variant and hazard after another."""
    from crc_lab.curves import fit
    from crc_lab.curves.annual_maxima import Window
    from crc_lab.curves.sensitivity import CITIES, SHOW, VARIANTS

    out = {"cities": CITIES, "return_periods": list(SHOW), "variants": []}
    for variant in VARIANTS:
        entry = {
            "name": variant.name, "label": variant.label, "k": variant.k,
            "start": variant.start, "family": variant.family, "hazards": {},
        }  # fmt: skip
        for hazard in fit.HAZARDS:
            path = work / f"{hazard}-{variant.label}.parquet"
            warns = fit.fit_hazard(am, hazard, Window(variant.start, end), variant, path)
            rows = fit.evaluate_points(path, CITIES, return_periods=SHOW)
            entry["hazards"][hazard] = {
                "kinds": fit.curve_kind_counts(path),
                "warnings": warns,
                "cities": {r["asset_id"]: [r[f"value_rp{t}"] for t in SHOW] for r in rows},
            }
        out["variants"].append(entry)
    return out


def test_sensitivity_in_worker_processes_equals_the_serial_run(tmp_path) -> None:
    import json

    from crc_lab.curves import fit, sensitivity

    am = _synthetic_maxima()
    old_dir, new_dir = tmp_path / "old", tmp_path / "new"
    old_dir.mkdir()
    new_dir.mkdir()
    fit._TABLES.clear()  # the old path read every file from disk
    old = _sensitivity_run_before(am, 2025, old_dir)
    new = sensitivity.run(am, 2025, new_dir, workers=3)
    assert json.dumps(new) == json.dumps(old)  # same values, same key order
    assert new["variants"][1]["hazards"][fit.HAIL]["cities"]["Dallas"][0] is not None
    files = sorted(p.name for p in old_dir.glob("*.parquet"))
    assert files == sorted(p.name for p in new_dir.glob("*.parquet")) and len(files) >= 10
    for name in files:
        assert (old_dir / name).read_bytes() == (new_dir / name).read_bytes(), name


def test_remembered_curve_tables_equal_a_fresh_read_and_follow_rewrites(tmp_path) -> None:
    from crc_sdk import Dataset

    from crc_lab.curves import annual_maxima as am_mod
    from crc_lab.curves import fit

    am = _synthetic_maxima(4)
    out = tmp_path / "hail_size.parquet"
    fit.fit_hazard(am, fit.HAIL, am_mod.Window(1996, 2025), fit.Variant(), out)
    assert fit._read_table(out).equals(Dataset.open(out).read().table)
    kinds = fit.curve_kind_counts(out)
    diag_new = tmp_path / "new.diagnostics.parquet"
    fit.write_diagnostics([out], diag_new)
    fit._TABLES.clear()
    diag_old = tmp_path / "old.diagnostics.parquet"
    fit.write_diagnostics([out], diag_old)
    assert fit.curve_kind_counts(out) == kinds
    assert diag_new.read_bytes() == diag_old.read_bytes()
    # a rewrite with other data is read again, not served from memory
    fit.fit_hazard(am, fit.HAIL, am_mod.Window(2005, 2025), fit.Variant(k=0), out)
    fit._TABLES.clear()
    fresh = Dataset.open(out).read().table
    fit.fit_hazard(am, fit.HAIL, am_mod.Window(1996, 2025), fit.Variant(), out)
    assert not fit._read_table(out).equals(fresh)
    assert fit._read_table(out).equals(Dataset.open(out).read().table)


def test_bootstrap_in_worker_processes_equals_the_serial_loop() -> None:
    from crc_lab.assets import reporting_bias as rb

    rng = np.random.default_rng(3)
    region = np.repeat(np.arange(4), 60)
    pop = rng.lognormal(1.5, 1.8, 240)
    road = rng.gamma(1.2, 0.08, 240)
    rho = rb.reporting_rate(pop, road, 0.2, 0.05, 2.0)
    counts = rng.poisson(30.0 * rng.uniform(0.5, 4.0, 4)[region] * rho).astype(float)

    def before(reps: int, seed: int) -> dict:  # the loop before Stage S
        draw = np.random.default_rng(seed)
        params, rhos = [], []
        for _ in range(reps):
            idx = draw.integers(0, len(counts), len(counts))
            f = rb.fit(counts[idx], pop[idx], road[idx], region[idx], 30.0, "both")
            params.append((f.floor, f.b_pop, f.b_road))
            rhos.append(rb.reporting_rate(pop, road, f.floor, f.b_pop, f.b_road))
        return {"params": params, "rhos": np.array(rhos)}

    old = before(12, 5)
    p = np.array(old["params"])
    q = lambda a: [float(np.quantile(a, 0.05)), float(np.quantile(a, 0.95))]  # noqa: E731
    for workers in (1, 3):
        new = rb.bootstrap(counts, pop, road, region, 30.0, "both", reps=12, workers=workers)
        assert new["floor"] == q(p[:, 0]) and new["b_pop"] == q(p[:, 1])
        assert new["b_road"] == q(p[:, 2])
        assert np.array_equal(new["rho_lo"], np.quantile(old["rhos"], 0.05, axis=0))
        assert np.array_equal(new["rho_hi"], np.quantile(old["rhos"], 0.95, axis=0))


def test_annual_losses_from_worker_processes_equal_the_direct_calls() -> None:
    """``impacts/build.py`` now submits ``annual_loss`` to a pool and collects each plant's
    result by its own future; the distributions must equal the direct calls bit for bit."""
    from concurrent.futures import ProcessPoolExecutor

    from crc_lab.impacts import annual

    rng = np.random.default_rng(2)
    jobs = [
        (float(rate), np.outer(rng.beta(0.6, 4.0, n), annual.covered_shares(area, 61.0)).ravel())
        for rate, n, area in zip(
            rng.gamma(1.0, 0.05, 12), rng.integers(1, 300, 12), rng.uniform(0, 8, 12), strict=True
        )
    ]
    with ProcessPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(annual.annual_loss, rate, damage) for rate, damage in jobs]
        new = [f.result() for f in futures]
    for (rate, damage), got in zip(jobs, new, strict=True):
        old = annual.annual_loss(rate, damage)
        assert np.array_equal(got.pmf, old.pmf) and got.expected == old.expected
        assert got.chance_of_any == old.chance_of_any
