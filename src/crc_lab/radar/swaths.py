# ruff: noqa: E501
"""R.4: the swath catalogue of the three radar archives, with era, radar range and beam height.

A swath is an 8-connected area of daily maximum MESH >= 19 mm (the cut of every archive) with at
least ``MIN_PIXELS`` pixels [P], found on one convective day (12 UTC to 12 UTC, labelled with its end
date) in the extraction window. MESH above 127 mm is removed first [S] (Wendt & Jirak 2021 §3a).
Swaths whose centroid lies in ``KEEP_BOX`` (the largest test domain D2, or for the statewide run the
loss area + 2 degrees) are kept.

Eras (R6): ``myrorss`` 1998-2011 (single polarisation, RUC environments), ``mrms_isu`` 2019-09-28 to
2020-10-13 and ``mrms_aws`` 2020-10-14 on (MRMS, Witt MESH). Frequency is taken from the MRMS eras
only; MYRORSS swaths enter the library after quantile mapping to MRMS (``era_map``).

R11: every swath pixel carries its range to the nearest WSR-88D (NCEI HOMR list, today's network)
and the height of the 0.5 degree beam centre there (4/3 effective earth radius), so beam-height
effects on MESH can be checked by range.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from crc_lab.radar import analysis, area, daytime

CAP_MM = 127.0
KEEP_MM = 19.0
MIN_PIXELS = 4  # [P] about 4 km²; isolated pixels are mostly noise and carry no shape
FOCUS = daytime.FOCUS
#: domains: the core box and it grown by 1 and 2 degrees, clipped to the radar caches' box
#: (``area.clip``; for the pilot box the clip changes nothing)
DOMAINS = {
    "D0": FOCUS,
    "D1": area.grown(FOCUS, 1.0),
    "D2": area.grown(FOCUS, 2.0),
}
#: extraction window: the loss area plus 3 degrees, and the box swath centroids must lie in (loss area
#: plus 2 degrees), so swaths centred there are rarely cut by the window edge. For the pilot box and the
#: study area the loss area is the calibration area (FOCUS), so these are D2 + 1 degree and D2.
WINDOW = area.grown(area.CORE, 3.0)
KEEP_BOX = area.grown(area.CORE, 2.0)
ERAS = {
    "myrorss": "data/cache/myrorss",
    "mrms_isu": "data/cache/mrms-isu",
    "mrms_aws": "data/cache/mrms",
}
MRMS_ERAS = ("mrms_isu", "mrms_aws")
EARTH_KM = 6371.0
BEAM_DEG = 0.5
RESEARCH_RADARS = ("KCRI", "KOUN")  # NSSL research radars in the list, left out [P]


@dataclass
class Catalogue:
    swaths: pd.DataFrame  # one row per swath
    start: np.ndarray  # first pixel row of each swath in the pixel arrays
    drow: np.ndarray  # pixel offsets from the anchor (rounded centroid), int16
    dcol: np.ndarray
    mesh: np.ndarray  # raw MESH, mm, float32
    range_km: np.ndarray  # to the nearest WSR-88D, float32
    beam_m: (
        np.ndarray
    )  # height of the 0.5 degree beam centre above the radar, m (``beam_height_m``)
    days: dict[str, list[dt.date]]  # days read per era


SITES_URL = "https://www.ncei.noaa.gov/access/homr/file/nexrad-stations.txt"


def fetch_sites(path: Path) -> Path:
    """Download the WSR-88D list once."""
    import os
    import tempfile
    import urllib.request

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".part")
        os.close(fd)
        urllib.request.urlretrieve(SITES_URL, tmp)
        os.replace(tmp, path)
    return path


def nexrad_sites(path: Path) -> pd.DataFrame:
    """WSR-88D sites (lat, lon, elevation m) from NCEI HOMR's fixed-width list."""
    rows = []
    for line in path.read_text().splitlines()[2:]:
        if "NEXRAD" not in line[140:] or line[9:13] in RESEARCH_RADARS:
            continue
        parts = line[106:].split()
        rows.append(
            {
                "icao": line[9:13].strip(),
                "lat": float(parts[0]),
                "lon": float(parts[1]),
                "elev_m": float(parts[2]) * 0.3048,
            }
        )
    return pd.DataFrame(rows)


def beam_height_m(range_km: np.ndarray, elev_deg: float = BEAM_DEG) -> np.ndarray:
    """Beam-centre height above the radar (m), standard refraction (4/3 earth radius)."""
    re = 4.0 / 3.0 * EARTH_KM
    r = np.asarray(range_km, float)
    h = np.sqrt(r**2 + re**2 + 2 * r * re * math.sin(math.radians(elev_deg))) - re
    return h * 1000.0


def nearest_radar_km(lat: np.ndarray, lon: np.ndarray, sites: pd.DataFrame) -> np.ndarray:
    la, lo = np.radians(lat)[:, None], np.radians(lon)[:, None]
    sla, slo = (
        np.radians(sites["lat"].to_numpy())[None, :],
        np.radians(sites["lon"].to_numpy())[None, :],
    )
    a = np.sin((sla - la) / 2) ** 2 + np.cos(la) * np.cos(sla) * np.sin((slo - lo) / 2) ** 2
    return (2 * EARTH_KM * np.arcsin(np.sqrt(a))).min(axis=1)


def _window(grid: dict) -> tuple[int, int, int, int]:
    return daytime.window_rows_cols(grid, WINDOW)


def build(root: Path, sites: pd.DataFrame) -> Catalogue:
    from scipy import ndimage

    rows_out: list[dict] = []
    drow, dcol, mesh, start = [], [], [], []
    days: dict[str, list[dt.date]] = {}
    n = 0
    for era, folder in ERAS.items():
        files = analysis.day_files(root / folder)
        days[era] = []
        if not files:
            continue
        grid = analysis.grid_of(files[0])
        r0, r1, c0, c1 = _window(grid)
        dense = np.zeros((r1 - r0 + 1, c1 - c0 + 1), np.float32)
        for path in files:
            day = dt.datetime.strptime(path.stem, "%Y%m%d").date()
            if era == "mrms_aws" and day < dt.date(2020, 10, 14):
                continue
            with np.load(path) as z:
                if "n_files" in z.files and int(z["n_files"]) == 0:
                    continue  # an empty MYRORSS folder: no data, not a hail-free day
                r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
            days[era].append(day)
            ok = (r >= r0) & (r <= r1) & (c >= c0) & (c <= c1) & (v <= CAP_MM) & (v >= KEEP_MM)
            if not ok.any():
                continue
            dense.fill(0)
            dense[r[ok] - r0, c[ok] - c0] = v[ok]
            labels, k = ndimage.label(dense > 0, structure=np.ones((3, 3), bool))
            if k == 0:
                continue
            lr, lc = np.nonzero(labels)
            lab = labels[lr, lc]
            order = np.argsort(lab, kind="stable")
            lr, lc, lab = lr[order], lc[order], lab[order]
            bounds = np.searchsorted(lab, np.arange(1, k + 2))
            for i in range(k):
                pr, pc = lr[bounds[i] : bounds[i + 1]], lc[bounds[i] : bounds[i + 1]]
                if len(pr) < MIN_PIXELS:
                    continue
                vals = dense[pr, pc]
                gr, gc = pr + r0, pc + c0
                ar, ac = int(round(gr.mean())), int(round(gc.mean()))
                lat = grid["lat0"] + grid["dlat"] * ar
                lon = grid["lon0"] + grid["dlon"] * ac
                d2 = KEEP_BOX
                if not (d2[0] <= lon <= d2[2] and d2[1] <= lat <= d2[3]):
                    continue
                # shape: principal axes in km
                ky, kx = (
                    110.57 * abs(grid["dlat"]),
                    111.32 * abs(grid["dlon"]) * math.cos(math.radians(lat)),
                )
                y, x = (gr - gr.mean()) * ky * -1, (gc - gc.mean()) * kx
                if len(pr) > 2:
                    cov = np.cov(np.vstack([x, y]))
                    w, vec = np.linalg.eigh(cov)
                    major = vec[:, 1]
                    angle = (
                        math.degrees(math.atan2(major[1], major[0]))
                    ) % 180.0  # 0 = W-E, 45 = SW-NE
                    length = 4 * math.sqrt(max(w[1], 0))
                    width = 4 * math.sqrt(max(w[0], 0))
                else:
                    angle, length, width = math.nan, math.nan, math.nan
                start.append(n)
                n += len(pr)
                drow.append((gr - ar).astype(np.int16))
                dcol.append((gc - ac).astype(np.int16))
                mesh.append(vals.astype(np.float32))
                rows_out.append(
                    {
                        "era": era,
                        "day": day,
                        "anchor_row": ar,
                        "anchor_col": ac,
                        "lat": lat,
                        "lon": lon,
                        "pixels": len(pr),
                        "area_km2": float(len(pr) * ky * kx),
                        "max_mesh_mm": float(vals.max()),
                        "orientation_deg": angle,
                        "length_km": length,
                        "width_km": width,
                    }
                )
    swaths = pd.DataFrame(rows_out)
    drow_a = np.concatenate(drow) if drow else np.zeros(0, np.int16)
    dcol_a = np.concatenate(dcol) if dcol else np.zeros(0, np.int16)
    mesh_a = np.concatenate(mesh) if mesh else np.zeros(0, np.float32)
    start_a = np.array(start + [n], dtype=np.int64)
    # R11: range and beam height per pixel (grid of the MRMS cache, shared by all eras)
    ref = analysis.grid_of(analysis.day_files(root / ERAS["mrms_aws"])[0])
    anchor_r = (
        np.repeat(swaths["anchor_row"].to_numpy(), np.diff(start_a)) if len(swaths) else np.zeros(0)
    )
    anchor_c = (
        np.repeat(swaths["anchor_col"].to_numpy(), np.diff(start_a)) if len(swaths) else np.zeros(0)
    )
    plat = ref["lat0"] + ref["dlat"] * (anchor_r + drow_a)
    plon = ref["lon0"] + ref["dlon"] * (anchor_c + dcol_a)
    rng = np.zeros(len(plat), np.float32)
    for i in range(0, len(plat), 200_000):
        rng[i : i + 200_000] = nearest_radar_km(plat[i : i + 200_000], plon[i : i + 200_000], sites)
    beam = beam_height_m(rng).astype(np.float32)
    if len(swaths):
        idx = np.repeat(np.arange(len(swaths)), np.diff(start_a))
        swaths["range_km_mean"] = np.bincount(idx, rng, len(swaths)) / swaths["pixels"].to_numpy()
        swaths["beam_m_max"] = pd.Series(beam).groupby(idx).max().to_numpy()
        for name, box in DOMAINS.items():
            swaths[f"in_{name}"] = swaths["lon"].between(box[0], box[2]) & swaths["lat"].between(
                box[1], box[3]
            )
        swaths["swath_id"] = [
            f"{e}-{d:%Y%m%d}-{i}"
            for i, (e, d) in enumerate(zip(swaths["era"], swaths["day"], strict=True))
        ]
    return Catalogue(swaths, start_a, drow_a, dcol_a, mesh_a, rng, beam, days)


def write(cat: Catalogue, folder: Path) -> None:
    import os
    import tempfile

    folder.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".part.parquet")
    os.close(fd)
    cat.swaths.to_parquet(tmp, index=False)
    os.replace(tmp, folder / "swaths.parquet")
    fd, tmp = tempfile.mkstemp(dir=folder, suffix=".part.npz")
    os.close(fd)
    np.savez_compressed(
        tmp,
        start=cat.start,
        drow=cat.drow,
        dcol=cat.dcol,
        mesh=cat.mesh,
        range_km=cat.range_km,
        beam_m=cat.beam_m,
    )
    os.replace(tmp, folder / "swath_pixels.npz")


def era_map(cat: Catalogue, domain: str = "D2") -> dict[str, object]:
    """Quantile map MYRORSS pixel MESH to MRMS (both >= 19 mm, swaths centred in ``domain``) [P].

    No overlap year exists between the two archives here (GridRad-Severe offsets, R7, not done), so
    the map assumes the same hail climate in 1998-2011 and 2019-2025 and attributes the whole
    difference in the distribution of swath-pixel MESH to the system. Returns the mapping table.
    """
    sw = cat.swaths
    idx = np.repeat(np.arange(len(sw)), np.diff(cat.start))
    inside = sw[f"in_{domain}"].to_numpy()[idx]
    era = sw["era"].to_numpy()[idx]
    old = np.sort(cat.mesh[inside & (era == "myrorss")])
    new = np.sort(cat.mesh[inside & np.isin(era, MRMS_ERAS)])
    probs = np.linspace(0, 1, 201)
    return {
        "probabilities": probs.tolist(),
        "myrorss_mm": np.quantile(old, probs).tolist() if len(old) else [],
        "mrms_mm": np.quantile(new, probs).tolist() if len(new) else [],
        "pixels_myrorss": int(len(old)),
        "pixels_mrms": int(len(new)),
        "domain": domain,
    }


def apply_era_map(mesh: np.ndarray, table: dict[str, object]) -> np.ndarray:
    old, new = np.asarray(table["myrorss_mm"]), np.asarray(table["mrms_mm"])
    if not len(old):
        return mesh
    # monotone interpolation of the quantile pairs; ties in ``old`` are averaged by np.interp's rule
    keep = np.concatenate([[True], np.diff(old) > 0])
    return np.interp(mesh, old[keep], new[keep]).astype(np.float32)


def era_table(cat: Catalogue, domain: str = "D2") -> list[dict[str, object]]:
    sw = cat.swaths[cat.swaths[f"in_{domain}"]]
    out = []
    idx = np.repeat(np.arange(len(cat.swaths)), np.diff(cat.start))
    for era in ERAS:
        part = sw[sw["era"] == era]
        n_days = len(cat.days.get(era, []))
        if not n_days:
            continue
        years = n_days / 365.25
        mask = (cat.swaths["era"].to_numpy()[idx] == era) & cat.swaths[f"in_{domain}"].to_numpy()[
            idx
        ]
        px = cat.mesh[mask]
        out.append(
            {
                "era": era,
                "days_read": n_days,
                "first_day": min(cat.days[era]).isoformat(),
                "last_day": max(cat.days[era]).isoformat(),
                "swaths": int(len(part)),
                "swaths_per_year": round(len(part) / years, 1),
                "pixel_km2_ge19_per_year": round(float(part["area_km2"].sum()) / years, 0),
                "pixel_km2_ge38_per_year": round(
                    float((px >= 38).sum())
                    * float(part["area_km2"].sum() / max(part["pixels"].sum(), 1))
                    / years,
                    0,
                ),
                "area_km2_median": round(float(part["area_km2"].median()), 1),
                "area_km2_p90": round(float(part["area_km2"].quantile(0.9)), 1),
                "max_mesh_median": round(float(part["max_mesh_mm"].median()), 1),
                "max_mesh_p90": round(float(part["max_mesh_mm"].quantile(0.9)), 1),
                "pixel_mesh_p50": round(float(np.median(px)), 1) if len(px) else None,
                "pixel_mesh_p90": round(float(np.quantile(px, 0.9)), 1) if len(px) else None,
                "pixel_mesh_p99": round(float(np.quantile(px, 0.99)), 1) if len(px) else None,
                "orientation_median_deg": round(float(part["orientation_deg"].median()), 1),
                "share_sw_ne": round(float(part["orientation_deg"].between(22.5, 67.5).mean()), 3),
            }
        )
    return out
