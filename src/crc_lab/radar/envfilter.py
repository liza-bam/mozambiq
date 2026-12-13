# ruff: noqa: E501
"""R.5: environmental filter (Yuri's R4 / R8): a weight for every swath from precipitable water and 0-6 km shear.

Source: NCEP North American Regional Reanalysis (NARR, 32 km, 3-hourly, 1979 to the present),
read from NOAA PSL's OPeNDAP server with a box cut on the server (``Datasets/NARR``). Chosen as the
lightest open source that covers **both** radar eras with **one** model: the plan's pairing (HRRR
or RAP for 2019-2025, ERA5 for 1998-2011) would put a model change exactly at the era boundary that
R6 tries to keep apart, ERA5 needs a Copernicus account (none on this machine) or whole-globe
files (ARCO-ERA5 chunks are one global field per hour: ~1-30 MB per variable and time), HRRR starts
in 2014, and NARR's cut for 28 years is about 0.4 GB of text over the network and ~10 MB on disk.
NARR is coarser than HRRR (32 km against 3 km): enough for an environment, not for a storm.

Fields, at 21 UTC on the first date of each convective day (the day ends 12 UTC the next date;
21 UTC is mid-afternoon CST, before most storms) [P]:

* ``pr_wtr``: precipitable water, kg m-2 (= mm), whole atmosphere;
* 0-6 km bulk shear approximated as |V(500 hPa) - V(10 m)| in m/s [P] (500 hPa is about 5.5-5.9 km
  above sea level; the plains of the box are 0.2-0.8 km high, so the layer is ~5-5.7 km deep).

The filter (``fit``): a logistic model P(confirmed | PW, shear) fitted on MRMS-era swaths in the
population mask, where "confirmed" means a hail report on the same convective day inside the
swath's masked units (R8: refitted at swath scale in populated cells). Weight of a swath =
P(confirmed | its environment) / mean P over the MRMS swaths of the domain [P], so the mean weight
is 1 and the event frequency stays MRMS's (R6); the weight only moves probability between swaths.
Skill: leave-one-year-out log-loss and Brier skill against the climatological rate, and the area
under the ROC curve.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

BASE = "https://psl.noaa.gov/thredds/dodsC/Datasets/NARR"
Y0, Y1, X0, X1 = 50, 107, 168, 227  # NARR grid window covering 24.5-38 N, 108-92 W
LEVEL_500 = 16  # index of 500 hPa in NARR's 29 pressure levels
HOUR_INDEX = 7  # 21 UTC in a 3-hourly series starting 00 UTC
FIRST_YEAR, LAST_YEAR = 1998, 2025


def _ascii(url: str, tries: int = 5) -> str:
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=300) as r:
                return r.read().decode()
        except Exception:  # noqa: BLE001
            if attempt == tries - 1:
                raise
            time.sleep(5 * 2**attempt)
    raise RuntimeError("unreachable")


def parse_ascii(text: str, name: str) -> np.ndarray:
    """The array ``name`` (e.g. ``pr_wtr.pr_wtr``) of an OPeNDAP ASCII response."""
    head = text.index(name + "[")
    dims = [int(d) for d in text[head + len(name) :].split("\n", 1)[0].strip("[]").split("][")]
    values = []
    for line in text[head:].split("\n")[1:]:
        if not line.startswith("["):
            break
        values.extend(float(v) for v in line.split(",")[1:])
    return np.array(values, dtype=np.float32).reshape(dims)


def _grid_url(path: str, var: str, t1: int, level: int | None) -> str:
    lev = f"[{level}:1:{level}]" if level is not None else ""
    sel = f"{var}[{HOUR_INDEX}:8:{t1}]{lev}[{Y0}:1:{Y1}][{X0}:1:{X1}]"
    return f"{BASE}/{path}.ascii?" + urllib.request.quote(sel, safe=":,")


def _times(year: int, month: int | None) -> int:
    if month is None:
        days = 366 if year % 4 == 0 else 365
    else:
        nxt = dt.date(year + (month == 12), month % 12 + 1, 1)
        days = (nxt - dt.date(year, month, 1)).days
    return days * 8 - 1


def fetch_year(year: int, cache: Path) -> dict[str, object]:
    out = cache / f"narr_{year}.npz"
    if out.exists():
        return {"year": year, "status": "cached"}
    started = time.time()
    t1 = _times(year, None)
    pw = parse_ascii(
        _ascii(_grid_url(f"monolevel/pr_wtr.{year}.nc", "pr_wtr", t1, None)), "pr_wtr.pr_wtr"
    )
    u10 = parse_ascii(
        _ascii(_grid_url(f"monolevel/uwnd.10m.{year}.nc", "uwnd", t1, None)), "uwnd.uwnd"
    )
    v10 = parse_ascii(
        _ascii(_grid_url(f"monolevel/vwnd.10m.{year}.nc", "vwnd", t1, None)), "vwnd.vwnd"
    )
    u5, v5 = [], []
    for m in range(1, 13):
        tm = _times(year, m)
        u5.append(
            parse_ascii(
                _ascii(_grid_url(f"pressure/uwnd.{year}{m:02d}.nc", "uwnd", tm, LEVEL_500)),
                "uwnd.uwnd",
            )[:, 0]
        )
        v5.append(
            parse_ascii(
                _ascii(_grid_url(f"pressure/vwnd.{year}{m:02d}.nc", "vwnd", tm, LEVEL_500)),
                "vwnd.vwnd",
            )[:, 0]
        )
    u5, v5 = np.concatenate(u5), np.concatenate(v5)
    shear = np.hypot(u5 - u10, v5 - v10)
    cache.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=cache, suffix=".part.npz")
    os.close(fd)
    first = np.array(
        [(dt.date(year, 1, 1) + dt.timedelta(days=i)).toordinal() for i in range(pw.shape[0])]
    )
    np.savez_compressed(
        tmp,
        pw=pw.astype(np.float32),
        shear=shear.astype(np.float32),
        first_date_ordinal=first,
        hour_utc=21,
    )
    os.replace(tmp, out)
    return {
        "year": year,
        "status": "ok",
        "days": int(pw.shape[0]),
        "seconds": round(time.time() - started, 1),
    }


def fetch_latlon(cache: Path) -> None:
    out = cache / "narr_latlon.npz"
    if out.exists():
        return
    sel = f"lat[{Y0}:1:{Y1}][{X0}:1:{X1}],lon[{Y0}:1:{Y1}][{X0}:1:{X1}]"
    text = _ascii(f"{BASE}/monolevel/pr_wtr.2024.nc.ascii?" + urllib.request.quote(sel, safe=":,"))
    cache.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=cache, suffix=".part.npz")
    os.close(fd)
    np.savez(tmp, lat=parse_ascii(text, "lat.lat"), lon=parse_ascii(text, "lon.lon"))
    os.replace(tmp, out)


def fetch(
    cache: Path, first: int = FIRST_YEAR, last: int = LAST_YEAR, workers: int = 3
) -> list[dict[str, object]]:
    fetch_latlon(cache)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda y: fetch_year(y, cache), range(first, last + 1)))


class Environment:
    """PW and shear at a convective day and place (nearest NARR point, 21 UTC of the first date)."""

    def __init__(self, cache: Path):
        ll = np.load(cache / "narr_latlon.npz")
        self.lat, self.lon = ll["lat"], ll["lon"]
        self.years: dict[int, dict[str, np.ndarray]] = {}
        for p in sorted(cache.glob("narr_*.npz")):
            if p.stem == "narr_latlon":
                continue
            with np.load(p) as z:
                self.years[int(p.stem.split("_")[1])] = {k: z[k] for k in ("pw", "shear")}

    def at(self, day: dt.date, lat: float, lon: float) -> tuple[float, float]:
        """``day`` is the convective day's label (end date); the fields are of ``day - 1`` 21 UTC."""
        first = day - dt.timedelta(days=1)
        y = self.years.get(first.year)
        if y is None:
            return math.nan, math.nan
        i = (first - dt.date(first.year, 1, 1)).days
        d2 = (self.lat - lat) ** 2 + ((self.lon - lon) * math.cos(math.radians(lat))) ** 2
        r, c = np.unravel_index(np.argmin(d2), d2.shape)
        return float(y["pw"][i, r, c]), float(y["shear"][i, r, c])


# ---- the filter -------------------------------------------------------------------------------


def _design(pw: np.ndarray, shear: np.ndarray) -> np.ndarray:
    return np.column_stack([np.ones(len(pw)), (pw - 30.0) / 10.0, (shear - 15.0) / 10.0])


def fit_logistic(pw: np.ndarray, shear: np.ndarray, y: np.ndarray) -> np.ndarray:
    from scipy.optimize import minimize

    x = _design(pw, shear)

    def nll(beta: np.ndarray) -> tuple[float, np.ndarray]:
        z = x @ beta
        p = 1 / (1 + np.exp(-z))
        eps = 1e-12
        loss = -np.sum(y * np.log(p + eps) + (1 - y) * np.log(1 - p + eps)) + 1e-3 * beta @ beta
        grad = x.T @ (p - y) + 2e-3 * beta
        return float(loss), grad

    return minimize(nll, np.zeros(x.shape[1]), jac=True, method="BFGS").x


def predict(beta: np.ndarray, pw: np.ndarray, shear: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-(_design(pw, shear) @ beta)))


def auc(p: np.ndarray, y: np.ndarray) -> float:
    from scipy.stats import rankdata

    pos, neg = y == 1, y == 0
    if not pos.any() or not neg.any():
        return math.nan
    ranks = rankdata(p)
    return float((ranks[pos].sum() - pos.sum() * (pos.sum() + 1) / 2) / (pos.sum() * neg.sum()))


def skill(pw: np.ndarray, shear: np.ndarray, y: np.ndarray, years: np.ndarray) -> dict[str, object]:
    """Leave-one-year-out: predictions for each year from a fit on the other years."""
    pred = np.full(len(y), np.nan)
    clim = np.full(len(y), np.nan)
    for yr in np.unique(years):
        tr, te = years != yr, years == yr
        beta = fit_logistic(pw[tr], shear[tr], y[tr])
        pred[te] = predict(beta, pw[te], shear[te])
        clim[te] = y[tr].mean()
    brier = float(np.mean((pred - y) ** 2))
    brier_clim = float(np.mean((clim - y) ** 2))
    return {
        "swaths": int(len(y)),
        "confirmed": int(y.sum()),
        "AUC_held_out": round(auc(pred, y), 3),
        "Brier_held_out": round(brier, 4),
        "Brier_climatology": round(brier_clim, 4),
        "Brier_skill_score": round(1 - brier / brier_clim, 3) if brier_clim else None,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("data/cache/narr"))
    parser.add_argument("--first", type=int, default=FIRST_YEAR)
    parser.add_argument("--last", type=int, default=LAST_YEAR)
    a = parser.parse_args()
    for entry in fetch(a.cache, a.first, a.last):
        print(json.dumps(entry))
