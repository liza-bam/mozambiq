# ruff: noqa: E501
"""R7: GridRad-Severe hail retrievals for the era offsets, streamed from Zenodo (record 13887225).

GridRad-Severe (Homeyer and co-workers) keeps severe-weather event days only, chosen by storm reports,
so it serves for offsets between eras; each day's file covers that day's event domain, which may
not reach the window (such a day is stored empty, and counts as "not covered", not as hail-free), never for frequency (R7). Its Zenodo record holds one tar per
year (1.5-4.15 GB) of daily netCDF-4 files: 5-minute fields from 12 UTC to 12 UTC of ``SHI``,
``MESH75`` and ``MESH95`` (Murillo & Homeyer 2019) on a 1/48 degree grid. The operational MESH is
Witt et al.'s 2.54 SHI^0.5 ([S] Murillo & Homeyer 2019 eq. 6, run 3 check #4; Witt 1998 not opened), so the Witt MESH
of GridRad is computed here from the daily maximum SHI; GridRad's own MESH75 is kept beside it.

The tar is read as a stream (``tarfile`` mode ``r|*``): each day is decoded in memory, cut to the
extraction window of ``swaths.WINDOW``, reduced to pixels >= 19 mm, and written as a small ``.npz``
labelled with the end date of its convective day (the MRMS convention). Nothing else touches the
disk. A year's ``done`` marker makes the pull resumable by year.
"""

from __future__ import annotations

import datetime as dt
import io
import json
import os
import tarfile
import tempfile
import time
import urllib.request
from pathlib import Path

import numpy as np

from crc_lab.radar import area, swaths

RECORD = "https://zenodo.org/api/records/13887225/files/{year}.tar/content"
YEARS = (2010, 2011, 2020, 2021, 2022, 2023)  # overlaps with MYRORSS and with MRMS
KEEP_MM = 19.0


def witt_mesh(shi: np.ndarray) -> np.ndarray:
    """Witt et al. (1998) MESH (mm) from SHI (J m-1 s-1)."""
    return 2.54 * np.sqrt(np.maximum(shi, 0.0))


def reduce_day(
    data: bytes, window: tuple[float, float, float, float] = swaths.WINDOW
) -> dict[str, np.ndarray]:
    import h5py

    with h5py.File(io.BytesIO(data), "r") as f:
        lat = f["Latitude"][:]
        lon = f["Longitude"][:]
        lon = np.where(lon > 180, lon - 360, lon)
        j = np.flatnonzero((lat >= window[1]) & (lat <= window[3]))
        i = np.flatnonzero((lon >= window[0]) & (lon <= window[2]))
        if not len(j) or not len(i):  # the day's domain does not reach the window
            empty = np.zeros(0, np.uint16)
            return {
                "rows": empty,
                "cols": empty,
                "witt_tenths": empty,
                "mesh75_tenths": empty,
                "lat": np.zeros(0, np.float32),
                "lon": np.zeros(0, np.float32),
            }
        sl = (slice(None), slice(j[0], j[-1] + 1), slice(i[0], i[-1] + 1))
        shi = np.nanmax(np.nan_to_num(f["SHI"][sl], nan=0.0), axis=0)
        m75 = np.nanmax(np.nan_to_num(f["MESH75"][sl], nan=0.0), axis=0)
    mesh = witt_mesh(shi)
    r, c = np.nonzero((mesh >= KEEP_MM) | (m75 >= KEEP_MM))
    return {
        "rows": r.astype(np.uint16),
        "cols": c.astype(np.uint16),
        "witt_tenths": np.round(mesh[r, c] * 10).astype(np.uint16),
        "mesh75_tenths": np.round(m75[r, c] * 10).astype(np.uint16),
        "lat": lat[j].astype(np.float32),
        "lon": lon[i].astype(np.float32),
    }


def pull_year(
    year: int, cache: Path, window: tuple[float, float, float, float] = swaths.WINDOW
) -> dict[str, object]:
    done = cache / f"{year}.done"
    if done.exists():
        return json.loads(done.read_text())
    started = time.time()
    folder = cache / "days"
    n, nbytes = 0, 0
    with urllib.request.urlopen(RECORD.format(year=year), timeout=300) as response:
        with tarfile.open(fileobj=response, mode="r|*") as tar:
            for member in tar:
                if not member.isfile() or not member.name.endswith(".nc"):
                    continue
                stamp = Path(member.name).stem
                first = dt.datetime.strptime(stamp, "%Y%m%d").date()
                day = first + dt.timedelta(days=1)
                out = folder / f"{day:%Y}" / f"{day:%Y%m%d}.npz"
                data = tar.extractfile(member).read()
                nbytes += len(data)
                if out.exists():
                    continue
                cut = reduce_day(data, window)
                out.parent.mkdir(parents=True, exist_ok=True)
                fd, tmp = tempfile.mkstemp(dir=out.parent, suffix=".part.npz")
                os.close(fd)
                np.savez_compressed(tmp, **cut)
                os.replace(tmp, out)
                n += 1
    entry = {
        "year": year,
        "days": n,
        "bytes_decoded": nbytes,
        "seconds": round(time.time() - started, 1),
    }
    done.write_text(json.dumps(entry))
    return entry


def load_day(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(lat, lon, Witt MESH mm) of the kept pixels."""
    with np.load(path) as z:
        return z["lat"][z["rows"]], z["lon"][z["cols"]], z["witt_tenths"] / 10.0


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=None)
    parser.add_argument("--years", type=int, nargs="*", default=list(YEARS))
    parser.add_argument(
        "--box",
        choices=("focus", "texas"),
        default="focus",
        help="cut to swaths.WINDOW (focus box + 3 degrees, default) or to the Texas box mrms.BOX",
    )
    a = parser.parse_args()
    from crc_lab.radar import mrms

    cache = a.cache or Path(
        "data/cache/gridrad-severe" if a.box == "focus" else "data/cache/gridrad-severe-texas"
    )
    window = swaths.WINDOW if a.box == "focus" else mrms.BOX
    cache.mkdir(parents=True, exist_ok=True)
    for y in a.years:
        print(json.dumps(pull_year(y, cache, window)), flush=True)


# ---- era offsets (R7) ------------------------------------------------------------------------


def _archive_pixels(
    path: Path, box: tuple[float, float, float, float]
) -> tuple[np.ndarray, np.ndarray]:
    """(MESH mm, pixel area km²) of an MRMS-grid day file inside ``box``, capped at 127 mm."""
    with np.load(path) as z:
        r, c, v = z["rows"], z["cols"], z["tenths"] / 10.0
        lat = float(z["lat0"]) + float(z["dlat"]) * r
        lon = float(z["lon0"]) + float(z["dlon"]) * c
        dlat, dlon = abs(float(z["dlat"])), abs(float(z["dlon"]))
    keep = (
        (lon >= box[0]) & (lon <= box[2]) & (lat >= box[1]) & (lat <= box[3]) & (v <= swaths.CAP_MM)
    )
    area = dlat * 110.57 * dlon * 111.32 * np.cos(np.radians(lat[keep]))
    return v[keep], area


def _gridrad_pixels(
    path: Path, box: tuple[float, float, float, float]
) -> tuple[np.ndarray, np.ndarray]:
    lat, lon, v = load_day(path)
    keep = (
        (lon >= box[0])
        & (lon <= box[2])
        & (lat >= box[1])
        & (lat <= box[3])
        & (v >= KEEP_MM)
        & (v <= swaths.CAP_MM)
    )
    step = 1.0 / 48.0
    area = step * 110.57 * step * 111.32 * np.cos(np.radians(lat[keep]))
    return v[keep], area


def era_offsets(root: Path, box: tuple[float, float, float, float]) -> dict[str, object]:
    """Areas >= 25 and >= 50 mm on the days both archives hold, per era, and the bridged quantile map.

    For each overlap (MYRORSS with GridRad in 2010-2011, MRMS with GridRad in 2020-2023) and each
    threshold: total area at or above it in the archive and in GridRad (Witt MESH from SHI), summed
    over the common days, and their ratio. The era offset of MYRORSS against MRMS at a threshold is
    the ratio of the two ratios, GridRad being the common reference.
    """
    # the pilot box keeps its own pull (cut to its window); other areas read the Texas pull (mrms.BOX)
    gdir = root / (
        "data/cache/gridrad-severe/days"
        if area.NAME == "focus"
        else "data/cache/gridrad-severe-texas/days"
    )
    gdays = {p.stem: p for p in gdir.glob("*/*.npz")}
    pairs_ = {
        "myrorss": (root / "data/cache/myrorss/days", range(2010, 2013)),
        "mrms": (root / "data/cache/mrms/days", range(2020, 2025)),
    }
    out: dict[str, object] = {"box": list(box), "thresholds_mm": [25.0, 50.0]}
    values: dict[str, dict[str, list[np.ndarray]]] = {}
    for era, (folder, years) in pairs_.items():
        stats = {
            "days": 0,
            "area_era": {25.0: 0.0, 50.0: 0.0},
            "area_gridrad": {25.0: 0.0, 50.0: 0.0},
        }
        values[era] = {"era": [], "gridrad": []}
        for stem, gpath in sorted(gdays.items()):
            day = dt.datetime.strptime(stem, "%Y%m%d").date()
            if day.year not in years:
                continue
            epath = folder / f"{day:%Y}" / f"{stem}.npz"
            if not epath.exists():
                continue
            if era == "mrms" and day < dt.date(2020, 10, 14):
                continue
            with np.load(gpath) as z:
                glat, glon = z["lat"], z["lon"]
            if not len(glat) or not len(glon):
                continue  # GridRad's event domain that day does not reach the window
            # compare only where GridRad has a domain that day
            sub = (
                max(box[0], float(glon.min())),
                max(box[1], float(glat.min())),
                min(box[2], float(glon.max())),
                min(box[3], float(glat.max())),
            )
            if sub[0] >= sub[2] or sub[1] >= sub[3]:
                continue
            ev, ea = _archive_pixels(epath, sub)
            gv, ga = _gridrad_pixels(gpath, sub)
            stats["days"] += 1
            for t in (25.0, 50.0):
                stats["area_era"][t] += float(ea[ev >= t].sum())
                stats["area_gridrad"][t] += float(ga[gv >= t].sum())
            values[era]["era"].append(np.repeat(ev, np.maximum(1, np.round(ea).astype(int))))
            values[era]["gridrad"].append(np.repeat(gv, np.maximum(1, np.round(ga).astype(int))))
        stats["ratio"] = {
            str(t): (stats["area_era"][t] / stats["area_gridrad"][t])
            if stats["area_gridrad"][t]
            else None
            for t in (25.0, 50.0)
        }
        stats["area_era"] = {str(k): round(v, 0) for k, v in stats["area_era"].items()}
        stats["area_gridrad"] = {str(k): round(v, 0) for k, v in stats["area_gridrad"].items()}
        out[era] = stats
    rm, rn = out["myrorss"]["ratio"], out["mrms"]["ratio"]  # type: ignore[index]
    out["offset_myrorss_vs_mrms"] = {t: (rm[t] / rn[t]) if rm[t] and rn[t] else None for t in rm}
    # bridged quantile map (area-weighted pixel values, >= 19 mm): MYRORSS -> GridRad(2010-11) -> GridRad(2020-23) -> MRMS
    probs = np.linspace(0, 1, 201)
    q = {}
    for era in ("myrorss", "mrms"):
        for src in ("era", "gridrad"):
            arr = np.concatenate(values[era][src]) if values[era][src] else np.zeros(0)
            q[(era, src)] = np.quantile(arr, probs) if len(arr) else None
    if all(v is not None for v in q.values()):
        # value v in MYRORSS -> p in MYRORSS(2010-11) -> GridRad value -> p' in GridRad(2020-23) -> MRMS value
        out["bridged_map"] = {
            "probabilities": probs.tolist(),
            "myrorss_mm": q[("myrorss", "era")].tolist(),
            "mrms_mm": np.interp(
                np.interp(q[("myrorss", "gridrad")], q[("mrms", "gridrad")], probs),
                probs,
                q[("mrms", "era")],
            ).tolist(),
        }
    return out
