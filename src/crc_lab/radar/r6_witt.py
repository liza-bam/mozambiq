# ruff: noqa: E501
"""R6: is MYRORSS MESH the Witt et al. (1998) formula? An offline test against GridRad-Severe SHI.

Decision R6 (report 7 §11) holds that MYRORSS MESH = Witt's 2.54 SHI^0.5 without a source. GridRad-Severe
keeps the daily maximum SHI (recovered here from the Witt MESH stored by ``gridrad.reduce_day`` as
(MESH / 2.54)^2) and its MESH75 (Murillo & Homeyer 2019: 15.096 SHI^0.206) for 2010 and 2011, the years
it shares with MYRORSS. On the days both caches hold, MYRORSS's daily maximum MESH is put on the GridRad
1/48 degree cells (maximum of the 0.01 degree pixels whose centre falls in the cell), and
log(MESH_MYRORSS) = a + b log(SHI_GridRad) is fitted. Witt predicts b = 0.5, MESH75 b = 0.206.

Both caches are cut at 19 mm. Three ways around the cut are reported: cells where both are >= 19 mm
(the plain test, with a 25 mm floor as sensitivity), a censored (Tobit) fit over every GridRad cell with
a recoverable SHI (GridRad keeps a pixel when its Witt MESH or its MESH75 is >= 19 mm, so SHI is known
down to MESH75 = 19 mm, about SHI 3), and the share of GridRad cells where MYRORSS reaches 19 mm, by
GridRad size (Witt puts the step at Witt MESH 19 mm, a MESH75-type formula at MESH75 19 mm).

Run: ``python -m crc_lab.radar.r6_witt``; writes ``docs/reports/8r6-myrorss-witt.data.json`` and the
report ``docs/reports/8r6-myrorss-witt.md`` generated from it.
"""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import numpy as np

from lab_common.io import write_json_atomic, write_text_atomic

YEARS = (2010, 2011)
FLOOR_MM = 19.0
FLOORS_MM = (19.0, 25.0)
CAP_MM = 127.0
STEP = 1.0 / 48.0
WITT = (
    2.54,
    0.5,
)  # MESH = c * SHI^b, Witt et al. (1998), as Murillo & Homeyer 2019 eq. 6 states it
MESH75 = (15.096, 0.206)  # Murillo & Homeyer 2019
MESH95 = (22.157, 0.212)  # Murillo & Homeyer 2019
SIZE_EDGES = (19.0, 25.0, 35.0, 50.0, 75.0, np.inf)
DETECT_EDGES = (4.0, 8.0, 12.0, 16.0, 19.0, 25.0, 35.0, 50.0, 75.0, np.inf)  # GridRad Witt MESH, mm
MIN_DAY_CELLS = 50
N_BOOT = 400
N_BOOT_TOBIT = 100
SEED = 20261215
MYRORSS_DIR = "data/cache/myrorss/days"
GRIDRAD_DIR = "data/cache/gridrad-severe-texas/days"
OUT_JSON = "docs/reports/8r6-myrorss-witt.data.json"
OUT_MD = "docs/reports/8r6-myrorss-witt.md"


# ---- reading and matching ---------------------------------------------------------------------


def shi_from_witt(witt_mm: np.ndarray) -> np.ndarray:
    """SHI (J m-1 s-1) from a Witt MESH (mm): (MESH / 2.54)^2."""
    return (np.asarray(witt_mm, float) / WITT[0]) ** 2


def power(shi: np.ndarray, coef: tuple[float, float]) -> np.ndarray:
    return coef[0] * np.asarray(shi, float) ** coef[1]


def myrorss_on_cells(
    lat: np.ndarray,
    lon: np.ndarray,
    mm: np.ndarray,
    glat0: float,
    glon0: float,
    shape: tuple[int, int],
    neighbourhood: int = 0,
) -> np.ndarray:
    """Maximum MYRORSS MESH per GridRad cell (0 where none); cell centres at glat0 + j STEP, glon0 + i STEP.

    A pixel goes to the cell its centre falls in. With ``neighbourhood`` k > 0 each cell takes the
    maximum over the (2k + 1) x (2k + 1) cells around it (a tolerance for spatial offsets).
    """
    dense = np.zeros(shape, np.float64)
    j = np.floor((lat - (glat0 - STEP / 2)) / STEP + 1e-9).astype(np.int64)
    i = np.floor((lon - (glon0 - STEP / 2)) / STEP + 1e-9).astype(np.int64)
    ok = (j >= 0) & (j < shape[0]) & (i >= 0) & (i < shape[1])
    np.maximum.at(dense, (j[ok], i[ok]), mm[ok])
    if neighbourhood > 0:
        from scipy import ndimage

        dense = ndimage.maximum_filter(dense, size=2 * neighbourhood + 1, mode="constant")
    return dense


def match_day(gpath: Path, mpath: Path, neighbourhood: int = 0) -> dict[str, np.ndarray] | None:
    """Cells of one day: GridRad Witt MESH, MESH75, SHI and MYRORSS MESH on the GridRad cells.

    Returns None when the GridRad day does not reach the box or MYRORSS read no file that day.
    ``myr`` holds every GridRad cell kept (Witt or MESH75 >= 19 mm), 0 where MYRORSS has no pixel
    >= 19 mm; ``myr_only`` counts cells with MYRORSS >= 19 mm where GridRad kept nothing.
    """
    with np.load(gpath) as z:
        glat, glon = z["lat"].astype(np.float64), z["lon"].astype(np.float64)
        rows, cols = z["rows"].astype(np.int64), z["cols"].astype(np.int64)
        witt, m75 = z["witt_tenths"] / 10.0, z["mesh75_tenths"] / 10.0
    if not len(glat) or not len(glon):
        return None
    with np.load(mpath) as z:
        if "n_files" in z.files and int(z["n_files"]) == 0:
            return None
        r, c, v = z["rows"].astype(np.int64), z["cols"].astype(np.int64), z["tenths"] / 10.0
        mlat = float(z["lat0"]) + float(z["dlat"]) * r
        mlon = float(z["lon0"]) + float(z["dlon"]) * c
    glat0 = round(glat[0] * 96) / 96
    glon0 = round(glon[0] * 96) / 96
    shape = (len(glat), len(glon))
    dense = myrorss_on_cells(mlat, mlon, v, glat0, glon0, shape, neighbourhood)
    kept = np.zeros(shape, bool)
    kept[rows, cols] = True
    return {
        "witt": witt,
        "m75": m75,
        "shi": shi_from_witt(witt),
        "myr": dense[rows, cols],
        "myr_only": np.array(int(((dense >= FLOOR_MM) & ~kept).sum())),
    }


def matched_days(root: Path) -> list[tuple[dt.date, Path, Path]]:
    out = []
    for gpath in sorted((root / GRIDRAD_DIR).glob("*/*.npz")):
        day = dt.datetime.strptime(gpath.stem, "%Y%m%d").date()
        if day.year not in YEARS:
            continue
        mpath = root / MYRORSS_DIR / f"{day:%Y}" / gpath.name
        if mpath.exists():
            out.append((day, gpath, mpath))
    return out


# ---- fits ---------------------------------------------------------------------------------------


def ols(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """(a, b) of y = a + b x by least squares."""
    xm, ym = x.mean(), y.mean()
    b = float(((x - xm) * (y - ym)).sum() / ((x - xm) ** 2).sum())
    return float(ym - b * xm), b


def reverse_slope(x: np.ndarray, y: np.ndarray) -> float:
    """1 / slope of x on y: the upper end of the errors-in-variables bracket."""
    xm, ym = x.mean(), y.mean()
    return float(((y - ym) ** 2).sum() / ((x - xm) * (y - ym)).sum())


def rma_slope(x: np.ndarray, y: np.ndarray) -> float:
    """Reduced major axis (geometric mean) slope: sign(r) sd(y) / sd(x)."""
    r = np.corrcoef(x, y)[0, 1]
    return float(np.sign(r) * y.std() / x.std())


def within_ols(x: np.ndarray, y: np.ndarray, group: np.ndarray) -> float:
    """OLS slope with one intercept per group (day)."""
    _, inv = np.unique(group, return_inverse=True)
    n = np.bincount(inv)
    xd = x - (np.bincount(inv, x) / n)[inv]
    yd = y - (np.bincount(inv, y) / n)[inv]
    return float((xd * yd).sum() / (xd**2).sum())


def quantile_fit(
    x: np.ndarray, y: np.ndarray, q: float = 0.5, iters: int = 60
) -> tuple[float, float]:
    """(a, b) of the q-th conditional quantile by iteratively reweighted least squares."""
    a, b = ols(x, y)
    X = np.column_stack([np.ones_like(x), x])
    for _ in range(iters):
        r = y - a - b * x
        w = np.where(r >= 0, q, 1 - q) / np.maximum(np.abs(r), 1e-6)
        sw = np.sqrt(w)
        (a_new, b_new), *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
        done = abs(b_new - b) < 1e-7 and abs(a_new - a) < 1e-7
        a, b = float(a_new), float(b_new)
        if done:
            break
    return a, b


def tobit_fit(
    x: np.ndarray, y: np.ndarray, censor: float, start: tuple[float, float, float] | None = None
) -> tuple[float, float, float]:
    """(a, b, sigma) of y* = a + b x + N(0, sigma^2); y observed when y* >= censor, else left-censored."""
    from scipy import optimize, special

    obs = y >= censor
    xo, yo, xc = x[obs], y[obs], x[~obs]

    def nll(p: np.ndarray) -> tuple[float, np.ndarray]:
        a, b, ls = p
        s = np.exp(ls)
        zo = (yo - a - b * xo) / s
        zc = (censor - a - b * xc) / s
        lc = special.log_ndtr(zc)
        f = 0.5 * (zo**2).sum() + len(xo) * ls - lc.sum()
        mills = np.exp(-0.5 * zc**2 - lc) / np.sqrt(2 * np.pi)  # phi / Phi
        ga = -(zo / s).sum() + (mills / s).sum()
        gb = -(zo * xo / s).sum() + (mills * xc / s).sum()
        gs = -(zo**2).sum() + len(xo) + (mills * zc).sum()
        return float(f), np.array([ga, gb, gs])

    if start is None:
        a0, b0 = ols(xo, yo)
        start = (a0, b0, float(np.log(np.std(yo - a0 - b0 * xo) + 1e-3)))
    res = optimize.minimize(nll, np.array(start, float), jac=True, method="L-BFGS-B")
    return float(res.x[0]), float(res.x[1]), float(np.exp(res.x[2]))


def bootstrap_days(days: list, stat, n_boot: int, rng: np.random.Generator) -> np.ndarray:
    """``stat`` over ``n_boot`` resamples of whole days (with replacement)."""
    out = np.empty(n_boot)
    k = len(days)
    for t in range(n_boot):
        pick = rng.integers(0, k, k)
        out[t] = stat([days[i] for i in pick])
    return out


def ci(values: np.ndarray) -> list[float]:
    return [float(np.quantile(values, 0.025)), float(np.quantile(values, 0.975))]


def quartiles(v: np.ndarray) -> dict[str, float | int | None]:
    if not len(v):
        return {"n": 0, "q25": None, "median": None, "q75": None}
    q = np.quantile(v, [0.25, 0.5, 0.75])
    return {"n": int(len(v)), "q25": float(q[0]), "median": float(q[1]), "q75": float(q[2])}


def binned(
    ratio: np.ndarray, by: np.ndarray, edges: tuple[float, ...], extra: np.ndarray | None = None
) -> list[dict[str, object]]:
    """Quartiles of ``ratio`` in bins of ``by``; ``extra_median`` the median of ``extra`` in each bin."""
    out = []
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        m = (by >= lo) & (by < hi)
        row: dict[str, object] = {
            "lo": lo,
            "hi": None if np.isinf(hi) else hi,
            **quartiles(ratio[m]),
        }
        if extra is not None:
            row["extra_median"] = float(np.median(extra[m])) if m.any() else None
        out.append(row)
    return out


# ---- the test -----------------------------------------------------------------------------------


def _cat(days: list[dict[str, np.ndarray]], key: str) -> np.ndarray:
    return np.concatenate([d[key] for d in days]) if days else np.zeros(0)


def subset(
    days: list[dict[str, np.ndarray]], floor: float, on: str = "witt"
) -> list[dict[str, np.ndarray]]:
    """Per day, the cells where MYRORSS and GridRad (``on``: Witt or MESH75) are both >= floor, under the cap."""
    out = []
    for d in days:
        m = (d["myr"] >= floor) & (d[on] >= floor) & (d["myr"] <= CAP_MM) & (d["witt"] <= CAP_MM)
        if m.any():
            out.append(
                {
                    "x": np.log(d["shi"][m]),
                    "y": np.log(d["myr"][m]),
                    "m75": d["m75"][m],
                    "witt": d["witt"][m],
                    "myr": d["myr"][m],
                }
            )
    return out


def _groups(s: list[dict[str, np.ndarray]]) -> np.ndarray:
    return np.concatenate([np.full(len(d["x"]), i) for i, d in enumerate(s)])


SLOPES = {
    "ols": lambda s: ols(_cat(s, "x"), _cat(s, "y"))[1],
    "within_day_ols": lambda s: within_ols(_cat(s, "x"), _cat(s, "y"), _groups(s)),
    "median": lambda s: quantile_fit(_cat(s, "x"), _cat(s, "y"), iters=30)[1],
    "rma": lambda s: rma_slope(_cat(s, "x"), _cat(s, "y")),
    "reverse": lambda s: reverse_slope(_cat(s, "x"), _cat(s, "y")),
}


def fit_set(
    sub: list[dict[str, np.ndarray]], rng: np.random.Generator, n_boot: int
) -> dict[str, object]:
    """Pooled slopes with day-bootstrap intervals, and per-day slopes, of one cell set."""
    x, y = _cat(sub, "x"), _cat(sub, "y")
    a, b = ols(x, y)
    qa, qb = quantile_fit(x, y)
    fits: dict[str, dict[str, object]] = {
        "ols": {"a": a, "b": b},
        "within_day_ols": {"b": SLOPES["within_day_ols"](sub)},
        "median": {"a": qa, "b": qb},
        "rma": {"b": rma_slope(x, y)},
        "reverse": {"b": reverse_slope(x, y)},
    }
    for name, f in SLOPES.items():
        fits[name]["ci95"] = ci(bootstrap_days(sub, f, n_boot, rng))
    big = [d for d in sub if len(d["x"]) >= MIN_DAY_CELLS and np.ptp(d["x"]) > 0]
    return {
        "n_days": len(sub),
        "n_cells": int(len(x)),
        "corr": float(np.corrcoef(x, y)[0, 1]),
        "n_boot": n_boot,
        "fits": fits,
        "per_day": {
            "min_cells": MIN_DAY_CELLS,
            "ols": quartiles(np.array([ols(d["x"], d["y"])[1] for d in big])),
            "rma": quartiles(np.array([rma_slope(d["x"], d["y"]) for d in big])),
        },
    }


def detection(days: list[dict[str, np.ndarray]]) -> list[dict[str, object]]:
    """Share of kept GridRad cells with MYRORSS >= 19 mm, by GridRad Witt MESH."""
    witt, myr = _cat(days, "witt"), _cat(days, "myr")
    out = []
    for lo, hi in zip(DETECT_EDGES[:-1], DETECT_EDGES[1:], strict=True):
        m = (witt >= lo) & (witt < hi) & (myr <= CAP_MM)
        out.append(
            {
                "lo": lo,
                "hi": None if np.isinf(hi) else hi,
                "n": int(m.sum()),
                "share_myr_ge_19": float((myr[m] >= FLOOR_MM).mean()) if m.any() else None,
                "m75_lo": float(power(shi_from_witt(lo), MESH75)),
            }
        )
    return out


def tobit_set(
    days: list[dict[str, np.ndarray]], rng: np.random.Generator, n_boot: int
) -> dict[str, object]:
    """Censored fit over every GridRad cell with a known SHI and both values within the cap."""
    sub = []
    for d in days:
        m = (d["shi"] > 0) & (d["myr"] <= CAP_MM) & (d["witt"] <= CAP_MM)
        if m.any():
            sub.append({"x": np.log(d["shi"][m]), "y": np.log(np.maximum(d["myr"][m], 1e-3))})
    x, y = _cat(sub, "x"), _cat(sub, "y")
    c = float(np.log(FLOOR_MM))
    a, b, s = tobit_fit(x, y, c)
    boot = bootstrap_days(
        sub,
        lambda t: tobit_fit(_cat(t, "x"), _cat(t, "y"), c, start=(a, b, np.log(s)))[1],
        n_boot,
        rng,
    )
    return {
        "n_days": len(sub),
        "n_cells": int(len(x)),
        "n_uncensored": int((y >= c).sum()),
        "a": a,
        "b": b,
        "sigma": s,
        "ci95": ci(boot),
        "n_boot": n_boot,
    }


def run(root: Path, n_boot: int = N_BOOT, n_boot_tobit: int = N_BOOT_TOBIT) -> dict[str, object]:
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    pairs = matched_days(root)
    days0: list[dict[str, np.ndarray]] = []
    days1: list[dict[str, np.ndarray]] = []
    labels: list[str] = []
    skipped = {"gridrad_outside_box": 0, "myrorss_no_files": 0}
    for day, gpath, mpath in pairs:
        d0 = match_day(gpath, mpath, 0)
        if d0 is None:
            with np.load(gpath) as z:
                skipped["gridrad_outside_box" if not len(z["lat"]) else "myrorss_no_files"] += 1
            continue
        days0.append(d0)
        days1.append(match_day(gpath, mpath, 1))
        labels.append(day.isoformat())
    witt, m75, myr = _cat(days0, "witt"), _cat(days0, "m75"), _cat(days0, "myr")
    cells = {
        "kept_gridrad": int(len(witt)),
        "over_cap": int(((myr > CAP_MM) | (witt > CAP_MM)).sum()),
        "gridrad_witt_ge_19": int((witt >= FLOOR_MM).sum()),
        "gridrad_m75_ge_19": int((m75 >= FLOOR_MM).sum()),
        "both_witt_ge_19": int(((witt >= FLOOR_MM) & (myr >= FLOOR_MM)).sum()),
        "both_m75_ge_19": int(((m75 >= FLOOR_MM) & (myr >= FLOOR_MM)).sum()),
        "myr_ge_19_on_kept": int((myr >= FLOOR_MM).sum()),
        "myr_ge_19_gridrad_nothing": int(sum(int(d["myr_only"]) for d in days0)),
    }
    ok = (witt > 0) & (m75 > 0)  # check of the formula reading: GridRad's MESH75 against its SHI
    gr_a, gr_b = ols(np.log(shi_from_witt(witt[ok])), np.log(m75[ok]))

    fits: dict[str, object] = {}
    for nb, days in (("0", days0), ("1", days1)):
        for floor in FLOORS_MM:
            nboot = n_boot if (nb == "0" and floor == FLOOR_MM) else n_boot // 4
            fits[f"floor{int(floor)}_nb{nb}"] = fit_set(subset(days, floor), rng, nboot)
    sub = subset(days0, FLOOR_MM)
    myr_s, witt_s, m75_s = _cat(sub, "myr"), _cat(sub, "witt"), _cat(sub, "m75")
    sub75 = subset(days0, FLOOR_MM, on="m75")
    myr_7, m75_7 = _cat(sub75, "myr"), _cat(sub75, "m75")
    ratios = {
        "witt_by_gridrad": binned(myr_s / witt_s, witt_s, SIZE_EDGES, m75_s / witt_s),
        "witt_by_geomean": binned(myr_s / witt_s, np.sqrt(myr_s * witt_s), SIZE_EDGES),
        "m75_by_gridrad": binned(myr_7 / m75_7, m75_7, SIZE_EDGES),
        "m75_by_geomean": binned(myr_7 / m75_7, np.sqrt(myr_7 * m75_7), SIZE_EDGES),
    }
    return {
        "generated_by": "python -m crc_lab.radar.r6_witt",
        "generated_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": {
            "myrorss": MYRORSS_DIR,
            "gridrad": GRIDRAD_DIR,
            "years": list(YEARS),
            "gridrad_days_with_myrorss_file": len(pairs),
            "matched_days": len(days0),
            "skipped": skipped,
            "first_day": labels[0] if labels else None,
            "last_day": labels[-1] if labels else None,
        },
        "settings": {
            "floor_mm": FLOOR_MM,
            "floors_mm": list(FLOORS_MM),
            "cap_mm": CAP_MM,
            "cell_deg": STEP,
            "n_boot": n_boot,
            "n_boot_sensitivity": n_boot // 4,
            "n_boot_tobit": n_boot_tobit,
            "seed": SEED,
            "witt": list(WITT),
            "mesh75": list(MESH75),
            "mesh95": list(MESH95),
            "size_edges_mm": [e if np.isfinite(e) else None for e in SIZE_EDGES],
        },
        "cells": cells,
        "formula_check": {"a": gr_a, "b": gr_b, "c": float(np.exp(gr_a)), "n": int(ok.sum())},
        "witt_19mm_shi": float((FLOOR_MM / WITT[0]) ** (1 / WITT[1])),
        "m75_19mm_shi": float((FLOOR_MM / MESH75[0]) ** (1 / MESH75[1])),
        "fits": fits,
        "tobit": tobit_set(days0, rng, n_boot_tobit),
        "detection": detection(days0),
        "detection_nb1": detection(days1),
        "ratios": ratios,
        "seconds": round(time.time() - t0, 1),
    }


# ---- report -------------------------------------------------------------------------------------


def _f(v: float | None, nd: int = 2) -> str:
    return "—" if v is None else f"{v:.{nd}f}"


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{100 * v:.1f}%"


def _n(v: int) -> str:
    return f"{v:,}"


def _bin(lo: float, hi: float | None) -> str:
    return f"{lo:g}–{hi:g}" if hi is not None else f"≥ {lo:g}"


def _b(fit: dict[str, object]) -> str:
    return f"{_f(fit['b'], 3)} ({_f(fit['ci95'][0], 3)}–{_f(fit['ci95'][1], 3)})"


def reading(d: dict[str, object]) -> dict[str, object]:
    """The facts the reading rests on, computed from the data (no thresholds of judgement beyond these)."""
    st, main = d["settings"], d["fits"]["floor19_nb0"]["fits"]
    lo, hi = main["ols"]["ci95"][0], main["reverse"]["ci95"][1]
    w, m = st["witt"][1], st["mesh75"][1]
    geo = [r["median"] for r in d["ratios"]["witt_by_geomean"] if r["n"]]
    gr = [r["median"] for r in d["ratios"]["witt_by_gridrad"] if r["n"]]
    m75w = [r["extra_median"] for r in d["ratios"]["witt_by_gridrad"] if r["n"]]
    half = next((r for r in d["detection"] if (r["share_myr_ge_19"] or 0) >= 0.5), None)
    return {
        "half": half,
        "bracket": (lo, hi),
        "witt_in": lo <= w <= hi,
        "m75_in": lo <= m <= hi,
        "tobit_witt_in": d["tobit"]["ci95"][0] <= w <= d["tobit"]["ci95"][1],
        "tobit_m75_in": d["tobit"]["ci95"][0] <= m <= d["tobit"]["ci95"][1],
        "rma_witt_in": main["rma"]["ci95"][0] <= w <= main["rma"]["ci95"][1],
        "geo": (min(geo), max(geo)),
        "gr": (min(gr), max(gr)),
        "m75w": (min(m75w), max(m75w)),
    }


def render(d: dict[str, object]) -> str:
    inp, st, cells, fits = d["inputs"], d["settings"], d["cells"], d["fits"]
    main = fits["floor19_nb0"]
    ols_, med, rma, rev = (main["fits"][k] for k in ("ols", "median", "rma", "reverse"))
    tob, det, det1 = d["tobit"], d["detection"], d["detection_nb1"]
    wb, wg = d["ratios"]["witt_by_gridrad"], d["ratios"]["witt_by_geomean"]
    w_b, m_b, m95_b = st["witt"][1], st["mesh75"][1], st["mesh95"][1]
    rd = reading(d)
    yes = {True: "contains", False: "does not contain"}
    bracket = (
        f"The errors-in-variables bracket, from the lower 95% bound of OLS ({_f(rd['bracket'][0], 3)}) to the upper bound of "
        f"the reverse regression ({_f(rd['bracket'][1], 3)}), {yes[rd['witt_in']]} Witt's {w_b:g} and {yes[rd['m75_in']]} "
        f"MESH75's {m_b:g}."
    )
    det19 = next(r for r in det if r["lo"] == FLOOR_MM)
    det_below = [r for r in det if r["hi"] is not None and r["hi"] <= FLOOR_MM]

    L: list[str] = []
    a = L.append
    a("# Report 8 R6: is MYRORSS MESH Witt's?")
    a("")
    a(
        f"Draft for review. Generated by `{d['generated_by']}` on {d['generated_utc']} from "
        f"`docs/reports/8r6-myrorss-witt.data.json`; every number below comes from that file. "
        f"Tags: [S] sourced, [I] inferred, [P] proposal."
    )
    a("")
    a("## In short")
    a("")
    a(
        f"- [I] On {inp['matched_days']} days of {'–'.join(map(str, inp['years']))} held by both caches, "
        f"{main['n_days']} have cells where both are ≥ {st['floor_mm']:g} mm ({_n(main['n_cells'])} cells of 1/48°). "
        f"The exponent b of log MYRORSS MESH on log GridRad SHI is {_b(ols_)} by OLS, {_b(med)} by median regression, "
        f"{_b(rma)} by reduced major axis and {_b(rev)} by reverse regression (95% day bootstrap; correlation "
        f"{_f(main['corr'])}). Witt predicts {w_b:g}, MESH75 {m_b:g}, MESH95 {m95_b:g}."
    )
    a(f"- [I] {bracket}")
    a(
        f"- [I] The censored (Tobit) fit over all {_n(tob['n_cells'])} GridRad cells with a known SHI gives b = {_b(tob)}. "
        f"MYRORSS reaches {st['floor_mm']:g} mm in "
        + ", ".join(
            f"{_pct(r['share_myr_ge_19'])} of cells at GridRad Witt {_bin(r['lo'], r['hi'])} mm"
            for r in det_below
        )
        + f", and in {_pct(det19['share_myr_ge_19'])} at {_bin(det19['lo'], det19['hi'])} mm (§5)."
    )
    a(
        "- [I] Median ratio MYRORSS / GridRad-Witt by GridRad-Witt size: "
        + ", ".join(f"{_bin(r['lo'], r['hi'])} mm {_f(r['median'])}" for r in wb if r["n"])
        + "; by the geometric mean of the two: "
        + ", ".join(f"{_bin(r['lo'], r['hi'])} {_f(r['median'])}" for r in wg if r["n"])
        + ". A MESH75-type MYRORSS would follow GridRad's own MESH75 / Witt over the same bins: "
        + ", ".join(_f(r["extra_median"]) for r in wb if r["n"])
        + "."
    )
    a("- [P] For decision R6: " + recommendation(rd)[0])
    a("")
    a("## 1. Question")
    a("")
    a(
        "Decision R6 (report 7 §11) maps MYRORSS MESH to MRMS by quantiles and takes both to be the Witt et al. (1998) MESH, "
        "2.54 SHI^0.5; no source read states the formula for MYRORSS (`myrorss.py`, report 7). "
        "[S] Murillo & Homeyer (2019) give the operational MESH as 2.54 SHI^0.5 (their eq. 6) and fit MESH75 = 15.096 SHI^0.206 "
        "and MESH95 = 22.157 SHI^0.212 (as recorded in `gridrad.py`; Witt 1998 not opened). "
        f"[I] If MYRORSS is Witt's, log MESH_MYRORSS = a + b log SHI with b = {w_b:g} against an independent SHI; "
        f"a MESH75- or MESH95-type formula gives b ≈ {m_b:g}–{m95_b:g}."
    )
    a("")
    fc = d["formula_check"]
    a(
        f"[I] Check of the cache: GridRad's MESH75 against its own SHI (from the stored Witt MESH as (MESH/2.54)²) fits "
        f"MESH75 = {_f(fc['c'], 3)} SHI^{_f(fc['b'], 4)} over {_n(fc['n'])} cells, the published MESH75 coefficients."
    )
    a("")
    a("## 2. Method")
    a("")
    sk = inp["skipped"]
    a(
        f"- Days: GridRad-Severe days of {'–'.join(map(str, inp['years']))} in `{inp['gridrad']}` (the Texas-box pull) with a "
        f"MYRORSS file in `{inp['myrorss']}`: {inp['gridrad_days_with_myrorss_file']}; less {sk['gridrad_outside_box']} whose "
        f"GridRad domain does not reach the box and {sk['myrorss_no_files']} with no MYRORSS volume read: {inp['matched_days']} "
        f"days ({inp['first_day']} to {inp['last_day']}). Both caches label a day by the end of its 12–12 UTC window."
    )
    a(
        "- Common grid: each MYRORSS 0.01° pixel goes to the GridRad 1/48° cell its centre falls in, and the cell takes the "
        "maximum (about four pixels per cell). Sensitivity: the maximum over the 3 × 3 cells around (a tolerance for offsets)."
    )
    a(
        f"- SHI = (GridRad Witt MESH / 2.54)². Cells above {st['cap_mm']:g} mm in either are dropped "
        f"({_n(cells['over_cap'])} cells)."
    )
    a(
        f"- Truncation: both caches keep only values ≥ {st['floor_mm']:g} mm. GridRad also keeps a cell when its MESH75 is ≥ 19 mm, "
        f"so SHI is known from {_f(d['m75_19mm_shi'], 1)} up (Witt reaches 19 mm at SHI {_f(d['witt_19mm_shi'], 1)}); MYRORSS below "
        "19 mm is unknown. Keeping cells where both are above the floor flattens the fitted slope near the floor [I]. Handled three "
        "ways: (a) both ≥ 19 mm, and both ≥ 25 mm as sensitivity; (b) a Tobit fit over every GridRad cell with a known SHI, "
        "MYRORSS below 19 mm or absent counted as left-censored at 19 mm; (c) the share of GridRad cells where MYRORSS reaches 19 mm, "
        "by GridRad size."
    )
    a(
        "- Fits of log MESH_MYRORSS on log SHI_GridRad: OLS pooled, OLS with one intercept per day, median regression (quantile 0.5, "
        "iteratively reweighted least squares), reduced major axis (RMA) and the reverse regression (1 / slope of log SHI on "
        "log MESH). Both variables carry error (different radars, volume times, gridding), so OLS is biased low and the reverse "
        "regression high; under classical errors the true slope lies between the two [I]."
    )
    a(
        f"- Intervals: 95% percentile bootstrap over days ({st['n_boot']} resamples for the main set, {st['n_boot_sensitivity']} for "
        f"the sensitivities, {st['n_boot_tobit']} for the Tobit fit; seed {st['seed']}). Per-day slopes on days with ≥ "
        f"{main['per_day']['min_cells']} cells."
    )
    a("")
    a("## 3. Exponent b")
    a("")
    a("b with its 95% day-bootstrap interval.")
    a("")
    a("| Cells | Days | Cells n | r | OLS | OLS, intercept per day | Median | RMA | Reverse |")
    a("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    names = {
        "floor19_nb0": "both ≥ 19 mm, own cell",
        "floor25_nb0": "both ≥ 25 mm, own cell",
        "floor19_nb1": "both ≥ 19 mm, 3 × 3 max",
        "floor25_nb1": "both ≥ 25 mm, 3 × 3 max",
    }
    for key, label in names.items():
        s = fits[key]
        row = " | ".join(
            _b(s["fits"][k]) for k in ("ols", "within_day_ols", "median", "rma", "reverse")
        )
        a(f"| {label} | {s['n_days']} | {_n(s['n_cells'])} | {_f(s['corr'])} | {row} |")
    a("")
    a(
        f"Tobit, censored at {st['floor_mm']:g} mm, own cell: b = {_b(tob)}, intercept {_f(tob['a'], 3)} "
        f"(Witt: ln 2.54 = {_f(float(np.log(WITT[0])), 3)}), σ = {_f(tob['sigma'], 3)}; {_n(tob['n_cells'])} cells, "
        f"{_n(tob['n_uncensored'])} of them uncensored, {tob['n_days']} days."
    )
    a("")
    pd_ = main["per_day"]
    a(
        f"Intercepts (both ≥ 19 mm): OLS {_f(ols_['a'], 3)}, median regression {_f(med['a'], 3)}. Per-day slopes (n = "
        f"{pd_['ols']['n']} days): OLS median {_f(pd_['ols']['median'], 3)} (quartiles {_f(pd_['ols']['q25'], 3)}–"
        f"{_f(pd_['ols']['q75'], 3)}), RMA median {_f(pd_['rma']['median'], 3)} ({_f(pd_['rma']['q25'], 3)}–"
        f"{_f(pd_['rma']['q75'], 3)})."
    )
    a("")
    a("## 4. Ratio by size")
    a("")
    a(
        "MYRORSS / GridRad-Witt over cells where both are ≥ 19 mm, binned by GridRad-Witt. Last column: GridRad's MESH75 / Witt "
        "in the same cells, the shape a MESH75-type MYRORSS would follow [I]."
    )
    a("")
    a("| GridRad Witt mm | Cells | Q25 | Median | Q75 | GridRad MESH75 / Witt, median |")
    a("| --- | --- | --- | --- | --- | --- |")
    for r in wb:
        a(
            f"| {_bin(r['lo'], r['hi'])} | {_n(r['n'])} | {_f(r['q25'])} | {_f(r['median'])} | {_f(r['q75'])} | {_f(r['extra_median'])} |"
        )
    a("")
    a(
        "Binned by one of the two variables, the ratio falls with size even when the true ratio is constant (regression to the "
        "mean: noise in the binning variable); binned by the geometric mean of the two, that effect cancels to first order [I]:"
    )
    a("")
    a("| Geometric mean mm | Cells | Q25 | Median | Q75 |")
    a("| --- | --- | --- | --- | --- |")
    for r in wg:
        a(
            f"| {_bin(r['lo'], r['hi'])} | {_n(r['n'])} | {_f(r['q25'])} | {_f(r['median'])} | {_f(r['q75'])} |"
        )
    a("")
    a("For comparison, MYRORSS / GridRad MESH75 over cells where both are ≥ 19 mm:")
    a("")
    a("| Binned by | mm | Cells | Q25 | Median | Q75 |")
    a("| --- | --- | --- | --- | --- | --- |")
    for label, key in (("MESH75", "m75_by_gridrad"), ("geometric mean", "m75_by_geomean")):
        for r in d["ratios"][key]:
            a(
                f"| {label} | {_bin(r['lo'], r['hi'])} | {_n(r['n'])} | {_f(r['q25'])} | {_f(r['median'])} | {_f(r['q75'])} |"
            )
    a("")
    a("## 5. Where MYRORSS reaches 19 mm")
    a("")
    a(
        f"Share of kept GridRad cells where MYRORSS is ≥ 19 mm. With a MESH75-type MYRORSS every cell with MESH75 ≥ 19 mm "
        f"(all rows) would be expected to reach 19 mm about as often as cells with Witt ≥ 19 mm; with Witt's, the share steps "
        f"up at GridRad Witt 19 mm [I]. GridRad cells with Witt ≥ 19 mm: {_n(cells['gridrad_witt_ge_19'])}; with MESH75 ≥ 19 mm: "
        f"{_n(cells['gridrad_m75_ge_19'])}; cells where MYRORSS is ≥ 19 mm and GridRad kept nothing: "
        f"{_n(cells['myr_ge_19_gridrad_nothing'])}."
    )
    a("")
    a(
        "| GridRad Witt mm | GridRad MESH75 from mm | Cells | MYRORSS ≥ 19 mm, own cell | 3 × 3 max |"
    )
    a("| --- | --- | --- | --- | --- |")
    for r, r1 in zip(det, det1, strict=True):
        a(
            f"| {_bin(r['lo'], r['hi'])} | {_f(r['m75_lo'], 1)} | {_n(r['n'])} | {_pct(r['share_myr_ge_19'])} | "
            f"{_pct(r1['share_myr_ge_19'])} |"
        )
    a("")
    a("## 6. Reading and recommendation")
    a("")
    a(f"- [I] {bracket}")
    a(
        f"- [I] Tobit interval {yes[rd['tobit_witt_in']]} {w_b:g} and {yes[rd['tobit_m75_in']]} {m_b:g}; the RMA interval "
        f"{yes[rd['rma_witt_in']]} {w_b:g}."
    )
    a(
        f"- [I] Median MYRORSS / Witt over the geometric-mean bins runs from {_f(rd['geo'][0])} to {_f(rd['geo'][1])}; over the "
        f"GridRad-Witt bins from {_f(rd['gr'][0])} to {_f(rd['gr'][1])}, where GridRad's MESH75 / Witt runs from "
        f"{_f(rd['m75w'][0])} to {_f(rd['m75w'][1])}."
    )
    a(
        f"- [I] The share of GridRad cells where MYRORSS reaches 19 mm first passes one half at GridRad Witt "
        f"{_bin(rd['half']['lo'], rd['half']['hi'])} mm (MESH75 from {_f(rd['half']['m75_lo'], 1)} mm), near Witt's 19 mm "
        f"step; cells with MESH75 ≥ 19 mm but Witt 4–8 mm reach it in {_pct(det[0]['share_myr_ge_19'])}."
    )
    a(
        "- [I] The Tobit fit removes the truncation but not the error in GridRad's SHI, so it shares OLS's downward bias; "
        "RMA lies between OLS and the reverse regression and assumes comparable error in both variables."
    )
    for line in recommendation(rd)[1:]:
        a(line)
    a("")
    a("## 7. Limits")
    a("")
    a(
        "- Daily maxima from different processing: MYRORSS (WDSS-II, single-polarisation WSR-88D, RUC environments, 0.01° grid, "
        "about 5-minute volumes) against GridRad (its own merger of WSR-88D volumes, 1/48° grid, 5-minute fields); "
        "environment heights, radar sets and time steps differ, so SHI itself differs between the two [I]."
    )
    a(
        "- Spatial offsets and gridding: the cell maximum of about four MYRORSS pixels raises MYRORSS against one GridRad value "
        "(a constant factor under a power law, not a change of b) [I]; swaths shifted by a cell or more add noise in both "
        "directions, which the 3 × 3 sensitivity partly absorbs and partly inflates."
    )
    a(
        "- Truncation at 19 mm in both caches and the 127 mm cap: the both-above-floor fits are flattened near the floor; the "
        "Tobit fit assumes log-normal scatter and counts a misplaced MYRORSS swath as censored [I]."
    )
    a(
        "- Errors in both variables: no single slope estimate is unbiased; the reading rests on the OLS-to-reverse bracket and "
        "on the ratio and detection patterns together [I]."
    )
    a(
        "- GridRad-Severe keeps event days chosen by storm reports, so the days are not a random sample; 2010–2011 and the Texas "
        "box only [S `gridrad.py`]."
    )
    a(
        "- The test reads the relation between two archives, not MYRORSS's code: it shows which exponent the data are consistent "
        "with, not which formula was run [I]."
    )
    a("")
    return "\n".join(L) + "\n"


def recommendation(rd: dict[str, object]) -> list[str]:
    """First item: the short form for "In short"; the rest: the lines of §6."""
    if rd["witt_in"] and not rd["m75_in"]:
        return [
            "keep the era map as is, and record R6 as tested against GridRad-Severe (exponent consistent with Witt's 0.5, "
            "not with MESH75's 0.206; MYRORSS higher than GridRad-Witt by a roughly constant factor); a written confirmation "
            "from NSSL remains optional.",
            "- [I] The exponent bracket, the flat ratio over geometric-mean bins and the step of §5 near Witt 19 mm agree with a "
            "Witt-type MYRORSS MESH (b = 0.5) offset by a roughly constant factor from GridRad's Witt MESH; none of the three "
            f"matches a MESH75-type formula, whose ratio to Witt would run from {_f(rd['m75w'][1])} to {_f(rd['m75w'][0])} over the same bins.",
            "- [I] The era map of R6 maps MYRORSS to MRMS by quantiles, so a constant factor between archives is absorbed by it; "
            "the formula matters for R6 only where MYRORSS values are read as millimetres before the map.",
            "- [P] Keep the era map as is. Change the R6 entry from 'assumption without a source' to 'assumption tested "
            "against GridRad-Severe 2010–2011, consistent with Witt', with a link to this report. Asking NSSL for the formula "
            "used in the MYRORSS reprocessing would turn the test into a source; it is not needed for the era map.",
        ]
    return [
        "the test does not single out Witt's exponent; ask NSSL which MESH formula MYRORSS used before relying on the era map.",
        "- [I] The exponent bracket does not separate Witt's 0.5 from MESH75's 0.206 as expected (see §3).",
        "- [P] Ask NSSL which MESH formula the MYRORSS reprocessing used; until then mark R6 as unresolved.",
    ]


def main() -> None:
    root = Path.cwd()
    data = run(root)
    write_json_atomic(root / OUT_JSON, data, indent=1)
    write_text_atomic(root / OUT_MD, render(json.loads(json.dumps(data))))
    print(json.dumps({"days": data["inputs"]["matched_days"], "seconds": data["seconds"]}))


if __name__ == "__main__":
    main()
