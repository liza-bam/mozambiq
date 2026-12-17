"""FABDEM as a local reference only: a small-area comparison that is never published.

    FLOOD_CACHE=... uv run --extra flood --with matplotlib \
        python -m flood_lab.mozambique.fabdem_local [--fetch] [--out DIR]

FABDEM v1-2 (Hawker et al. 2022) is licensed CC BY-NC-SA 4.0: non-commercial, and anything
adapted from it carries the same licence. The owner decided on 16 Dec 2026 that it is not used in
the model and that a comparison with it is kept for reference on a small area only, never
published. "Published" means anything in a commit, a record, the test gallery, ``docs/`` or
``site/``.

This command therefore:

- runs only when the FABDEM archive is held in the cache (``--fetch`` downloads it first);
- compares GLO-30, the lab's corrected terrain (the rasters stage M5 leaves in the cache) and
  FABDEM in a window of 0.25 by 0.25 degrees centred on Chókwè town (``domain.point``), inside the
  M5 domain, overall and inside the JRC 100-year extent;
- writes a JSON of difference statistics and a figure only under the git-ignored ``local/`` folder
  of the main checkout (default ``local/mozambique/fabdem/``) or under the cache's benchmark
  folder, and refuses any folder under ``docs/`` or ``site/`` of any checkout.

``leaks`` is the guard stage M5 runs on its record and report: no key and no text there may hold a
FABDEM-derived number.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from flood_lab import net, paths
from flood_lab.mozambique import m5_fetch as mf

#: half the side of the comparison window in degrees (a window of 0.25 by 0.25 degrees)
HALF_SIDE_DEG = 0.125
#: the town the window is centred on (``domain.POINTS``)
CENTRE = "Chókwè"
ARCHIVE_NAME = "S30E030-S20E040_FABDEM_V1-2.zip"

#: the one line stage M5 keeps about FABDEM, in its record and its report; it carries no number
#: other than the licence version
NOT_USED_LINE = (
    "FABDEM (CC BY-NC-SA 4.0) is not used in this model because of its licence (owner's decision "
    "of 16 Dec 2026); a reference comparison on a small area is kept locally, outside the "
    "repository, and is not published."
)

#: text that may stand next to the word FABDEM: the licence and the release, nothing derived
_ALLOWED = re.compile(r"CC BY-NC-SA 4\.0|\bv1-2\b|16 Dec 2026", re.IGNORECASE)
_DIGIT = re.compile(r"\d")
#: a file name: a FABDEM file, figure or table named in a record or report is a leak
_FILE = re.compile(r"\.(png|svg|jpe?g|pdf|tiff?|csv|json|geojson|parquet|html|zip)\b", re.I)


# ---------------------------------------------------------------------------- the M5 guard
def _walk(value: Any, where: str) -> Iterator[tuple[str, str, bool]]:
    """(path, text, is_key) for every key and every string at any depth."""
    if isinstance(value, dict):
        for k, v in value.items():
            here = f"{where}.{k}" if where else str(k)
            yield here, str(k), True
            yield from _walk(v, here)
    elif isinstance(value, list | tuple):
        for i, v in enumerate(value):
            yield from _walk(v, f"{where}[{i}]")
    elif isinstance(value, str):
        yield where, value, False


def _numbered(text: str) -> bool:
    """True when ``text`` names FABDEM and holds a digit outside the licence and release, or a
    file name."""
    if "fabdem" not in text.lower():
        return False
    return bool(_DIGIT.search(_ALLOWED.sub("", text)) or _FILE.search(text))


def leaks(doc: dict[str, Any], report_text: str = "") -> list[str]:
    """Where a FABDEM-derived number could sit in a record and its report.

    A leak is a key at any depth that names FABDEM; a string in the record that names FABDEM and
    holds a digit other than in the licence or release; a line of the report that does the same.
    The words "FABDEM" with no number (``NOT_USED_LINE``) are allowed.
    """
    found = []
    for where, text, is_key in _walk(doc, ""):
        if is_key and "fabdem" in text.lower():
            found.append(f"record key {where}")
        elif not is_key and _numbered(text):
            found.append(f"record text at {where}")
    for i, line in enumerate(report_text.splitlines(), start=1):
        if _numbered(line):
            found.append(f"report line {i}")
    return found


# ---------------------------------------------------------------------------- where it may write
def main_checkout() -> Path:
    """The main checkout of this repository (a worktree's ``local/`` vanishes with it)."""
    try:
        out = subprocess.run(
            [
                "git",
                "-C",
                str(paths.ROOT),
                "rev-parse",
                "--path-format=absolute",
                "--git-common-dir",
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return paths.ROOT
    common = Path(out)
    return common.parent if common.name == ".git" else paths.ROOT


def default_out() -> Path:
    return main_checkout() / "local" / "mozambique" / "fabdem"


def allowed_roots() -> list[Path]:
    return [
        (main_checkout() / "local").resolve(),
        (paths.ROOT / "local").resolve(),
        mf.benchmark_folder().resolve(),
    ]


def forbidden_roots() -> list[Path]:
    roots = []
    for base in {main_checkout().resolve(), paths.ROOT.resolve()}:
        roots += [base / "docs", base / "site"]
    return roots


def _under(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def safe_out(folder: Path) -> Path:
    """``folder`` resolved, or ValueError when it is not a local-only place.

    Refused: anything under ``docs/`` or ``site/`` of this or the main checkout, and anything not
    under a git-ignored ``local/`` folder or the cache's benchmark folder.
    """
    p = Path(folder).expanduser().resolve()
    for root in forbidden_roots():
        if _under(p, root):
            raise ValueError(f"refused: {p} is under {root} (FABDEM results are never published)")
    if not any(_under(p, r) for r in allowed_roots()):
        raise ValueError(
            f"refused: {p} is not under local/ or the cache's benchmark folder "
            f"({', '.join(str(r) for r in allowed_roots())})"
        )
    return p


# ---------------------------------------------------------------------------- data
def archive() -> Path:
    return mf.benchmark_folder() / "fabdem" / ARCHIVE_NAME


def fetch(live: bool) -> None:
    net.fetch(mf.FABDEM_URL, archive(), live=live, timeout=3600)


def window_bounds() -> tuple[float, float, float, float]:
    """(west, south, east, north) of the window centred on the town."""
    from flood_lab.mozambique import domain as dm

    p = dm.point(CENTRE)
    h = HALF_SIDE_DEG
    return (p.lon - h, p.lat - h, p.lon + h, p.lat + h)


def members(bounds: tuple[float, float, float, float]) -> list[str]:
    """The archive's 1 x 1 degree tiles that cover ``bounds``."""
    from flood_lab.mozambique import terrain_fill as tf

    out = []
    for n in tf.tiles_for(bounds):
        m = re.search(r"_(S|N)(\d\d)_00_(E|W)(\d\d\d)_00_", n)
        if m is None:
            raise ValueError(f"unexpected GLO-30 tile name {n}")
        out.append(f"{m.group(1)}{m.group(2)}{m.group(3)}{m.group(4)}_FABDEM_V1-2.tif")
    return out


def _read_window(path: Path, bounds: tuple[float, float, float, float]) -> tuple[Any, Any]:
    """A cached M5 raster cut to whole pixels over ``bounds``, with its grid."""
    import rasterio
    from rasterio.windows import from_bounds

    from flood_lab.mozambique import exposure as ex

    with rasterio.open(path) as src:
        w = from_bounds(*bounds, src.transform)
        c0, r0 = max(0, math.floor(w.col_off)), max(0, math.floor(w.row_off))
        c1 = min(src.width, math.ceil(w.col_off + w.width))
        r1 = min(src.height, math.ceil(w.row_off + w.height))
        from rasterio.windows import Window

        win = Window(c0, r0, c1 - c0, r1 - r0)
        data = src.read(1, window=win)
        t = src.window_transform(win)
    grid = ex.Grid(west=t.c, north=t.f, dx=t.a, dy=-t.e, height=r1 - r0, width=c1 - c0, cell=1)
    return data, grid


def _wet100(grid: Any) -> Any:
    """The JRC 100-year extent on ``grid`` (as stage M5 reads it)."""
    import numpy as np

    from flood_lab.checks import m5_domain_terrain as m5
    from flood_lab.mozambique import exposure as ex
    from flood_lab.mozambique import jrc_files
    from flood_lab.page_mozambique import TILES, Mosaic
    from flood_lab.reference import jrc_maps

    w, s = grid.west, grid.north - grid.height * grid.dy
    e, n = grid.west + grid.width * grid.dx, grid.north
    mosaic = Mosaic(jrc_files.folder(), TILES)
    try:
        c0, c1 = math.floor(mosaic.col(w)), math.ceil(mosaic.col(e))
        r0, r1 = math.floor(mosaic.row(n)), math.ceil(mosaic.row(s))
        depths, _ = mosaic.read(c0, r0, c1, r1)
        jgrid = ex.Grid(
            west=mosaic.left + c0 * mosaic.dx,
            north=mosaic.top - r0 * mosaic.dy,
            dx=mosaic.dx,
            dy=mosaic.dy,
            height=r1 - r0,
            width=c1 - c0,
            cell=1,
        )
    finally:
        mosaic.close()
    return m5.mask_on(np.isfinite(depths[jrc_maps.PERIODS.index(100)]), jgrid, grid)


def compare() -> tuple[dict[str, Any], dict[str, Any]]:
    """The statistics (JSON-ready) and the arrays for the figure."""
    import numpy as np

    from flood_lab.checks import m5_domain_terrain as m5
    from flood_lab.mozambique import terrain as tr
    from flood_lab.mozambique import terrain_fill as tf

    bounds = window_bounds()
    out = m5.out_folder()
    glo, grid = _read_window(out / "m5_terrain_glo30.tif", bounds)
    corrected, _ = _read_window(out / "m5_terrain_corrected.tif", bounds)
    dmask, _ = _read_window(out / "m5_domain_mask.tif", bounds)
    names = members(bounds)
    fab = tf.on_grid([f"/vsizip/{archive()}/{m}" for m in names], grid)
    inside = (dmask > 0) & np.isfinite(glo) & np.isfinite(corrected) & np.isfinite(fab)
    wet = _wet100(grid)
    dy, dx = tf.pixel_metres(grid, m5.EARTH_RADIUS_KM)
    lat_rows = grid.row_lat(np.arange(grid.height))
    mid = grid.north - grid.height * grid.dy / 2
    pix_km2 = (dy * dx / 1e6) * (np.cos(np.radians(lat_rows)) / math.cos(math.radians(mid)))[
        :, None
    ]
    stats = {
        "not_published": "local reference only (owner's decision of 16 Dec 2026)",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "window": {
            "centre": CENTRE,
            "west_south_east_north": [round(v, 5) for v in bounds],
            "side_deg": 2 * HALF_SIDE_DEG,
            "pixels": [grid.height, grid.width],
            "pixels_in_m5_domain": int(inside.sum()),
            "share_in_m5_domain": round(float(inside.mean()), 4),
        },
        "archive": {"members": names, "sha256": (net.held(archive()) or {}).get("sha256")},
        "terrain_from": {
            k: {"path": str(out / f), "sha256": net.sha256(out / f)}
            for k, f in (
                ("glo30", "m5_terrain_glo30.tif"),
                ("corrected", "m5_terrain_corrected.tif"),
                ("domain_mask", "m5_domain_mask.tif"),
            )
        },
        "glo30_minus_fabdem": tr.difference_stats(glo, fab, inside, pix_km2),
        "corrected_minus_fabdem": tr.difference_stats(corrected, fab, inside, pix_km2),
        "corrected_minus_glo30": tr.difference_stats(corrected, glo, inside, pix_km2),
        "glo30_minus_fabdem_rp100": tr.difference_stats(glo, fab, inside & wet, pix_km2),
        "corrected_minus_fabdem_rp100": tr.difference_stats(corrected, fab, inside & wet, pix_km2),
        "corrected_minus_glo30_rp100": tr.difference_stats(corrected, glo, inside & wet, pix_km2),
    }
    arrays = {
        "grid": grid,
        "glo": glo,
        "corrected": corrected,
        "fab": fab,
        "inside": inside,
        "wet": wet,
    }
    return stats, arrays


def figure(arrays: dict[str, Any], path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    from flood_lab.mozambique import domain as dm

    grid, inside = arrays["grid"], arrays["inside"]
    ext = [
        grid.west,
        grid.west + grid.width * grid.dx,
        grid.north - grid.height * grid.dy,
        grid.north,
    ]
    town = dm.point(CENTRE)
    fig, axes = plt.subplots(1, 3, figsize=(17, 6))
    panels = (
        ("GLO-30 minus FABDEM", arrays["glo"] - arrays["fab"]),
        ("corrected minus FABDEM", arrays["corrected"] - arrays["fab"]),
        ("corrected minus GLO-30", arrays["corrected"] - arrays["glo"]),
    )
    for ax, (title, d) in zip(axes, panels, strict=True):
        im = ax.imshow(
            np.where(inside, d, np.nan),
            extent=ext,
            cmap="RdBu_r",
            vmin=-5,
            vmax=5,
            interpolation="nearest",
        )
        ax.contour(
            arrays["wet"].astype(float),
            levels=[0.5],
            colors="k",
            linewidths=0.5,
            extent=ext,
            origin="upper",
        )
        ax.plot(town.lon, town.lat, "k^", ms=6)
        ax.set_title(f"{title} (m)", fontsize=9)
        ax.tick_params(labelsize=7)
        fig.colorbar(im, ax=ax, shrink=0.6)
    fig.suptitle(
        "LOCAL REFERENCE ONLY, NOT FOR PUBLICATION (FABDEM CC BY-NC-SA 4.0). "
        "Black line: JRC 100-year extent; triangle: Chókwè",
        fontsize=9,
    )
    part = path.with_name(path.name + ".part.png")
    fig.savefig(part, dpi=100, bbox_inches="tight")
    plt.close(fig)
    part.replace(path)


def _write_json(path: Path, doc: dict[str, Any]) -> None:
    part = path.with_name(path.name + ".part")
    part.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    part.replace(path)


def run(out: Path) -> dict[str, Any]:
    out = safe_out(out)
    if not archive().exists():
        raise FileNotFoundError(
            f"the FABDEM archive is not held at {archive()}: run with --fetch, or not at all"
        )
    stats, arrays = compare()
    out.mkdir(parents=True, exist_ok=True)
    _write_json(out / "fabdem_chokwe_comparison.json", stats)
    figure(arrays, out / "fabdem_chokwe_difference.png")
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fetch", action="store_true", help="download the archive if not held")
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="a folder under local/ or the cache's benchmark folder",
    )
    args = parser.parse_args(argv)
    out = safe_out(args.out if args.out is not None else default_out())
    if args.fetch:
        fetch(live=True)
    if not archive().exists():
        print(f"FABDEM archive not held at {archive()}; nothing done (use --fetch).")
        return 1
    stats = run(out)
    keys = [k for k in stats if k.endswith(("fabdem", "rp100", "glo30"))]
    print(json.dumps({"out": str(out), **{k: stats[k] for k in keys}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
