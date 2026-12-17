"""FLEXTH, called from the cache (Mozambique stage M6, FR-12).

FLEXTH (Betterle and Salamon 2024, NHESS 24, 2817-2836) is JRC's tool that extends a satellite
flood delineation over the terrain and estimates water level and depth. Its code is public at
https://code.europa.eu/floods/floods-river/flexth under EUPL-1.2; this lab does not vendor it. The
repository is cloned into ``$FLOOD_CACHE/mozambique/m6/flexth`` at a pinned commit, and each run
copies ``FLEXTH.py`` into a run folder with only the two path lines rewritten (``prepare``); every
``param_*`` value stays at the script's default and is read back for the record (``parameters``).

FLEXTH needs numpy, scipy, rasterio, OpenCV and astropy (its ``Conda_environment_setup.txt``);
the ``just flood-m6`` recipe adds OpenCV and astropy to the lab's environment for the run. Inputs,
all on one projected grid: ``flood.tif`` (0/1), ``dtm.tif``, and optionally ``exclusion.tif``
(1 = no data) and ``permanent_water.tif`` (1 = water). Output ``WD_*.tif`` is depth in cm
(uint16, 0 = no data, 9999 on permanent water); ``WL_*.tif`` is the water level in the DTM's
vertical datum.
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np

URL = "https://code.europa.eu/floods/floods-river/flexth.git"
COMMIT = "a409e3ba14ba6833539f1a6f6076bdb865cd5207"
LICENCE = "EUPL-1.2 (Licence.txt and Notice.txt in the repository)"
PERMANENT = 9999
_LINES = {
    "input_dir": re.compile(r"^input_dir\s*=.*$", re.M),
    "output_dir": re.compile(r"^output_dir\s*=.*$", re.M),
}
_PARAM = re.compile(r"^(param_\w+)\s*=\s*([^#\n]+?)\s*(?:#.*)?$", re.M)


def prepare(source: str, input_dir: Path, output_dir: Path) -> str:
    """The script with its two path lines pointing at ``input_dir`` and ``output_dir``."""
    out = source
    for name, rx in _LINES.items():
        if len(rx.findall(out)) != 1:
            raise ValueError(f"FLEXTH script: expected one '{name} =' line")
        target = input_dir if name == "input_dir" else output_dir
        pad = "  " if name == "input_dir" else " "
        out = rx.sub(lambda _m, n=name, p=pad, t=target: f"{n}{p}= Path(r'{t}')", out)
    return out


def parameters(source: str) -> dict[str, Any]:
    """Every ``param_*`` assignment of the script, as values."""
    found: dict[str, Any] = {}
    for name, value in _PARAM.findall(source):
        try:
            found[name] = ast.literal_eval(value.strip())
        except (ValueError, SyntaxError):
            found[name] = value.strip()
    return found


def clone(folder: Path, *, live: bool) -> str:
    """The repository at ``folder`` checked out at ``COMMIT``; returns the commit."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    if not (folder / ".git").exists():
        if not live:
            raise FileNotFoundError(f"no FLEXTH clone at {folder}")
        subprocess.run(["git", "clone", "-q", URL, str(folder)], check=True, env=env)  # noqa: S603,S607
    head = subprocess.run(  # noqa: S603
        ["git", "-C", str(folder), "rev-parse", "HEAD"],  # noqa: S607
        check=True, capture_output=True, text=True, env=env,
    ).stdout.strip()  # fmt: skip
    if head != COMMIT:
        subprocess.run(  # noqa: S603
            ["git", "-C", str(folder), "checkout", "-q", COMMIT],
            check=True,
            env=env,  # noqa: S607
        )
        head = COMMIT
    return head


def run(script: Path, run_dir: Path, *, timeout: float = 3600) -> dict[str, Any]:
    """Run a prepared script in ``run_dir`` with this interpreter; output tail and seconds."""
    import time

    t0 = time.perf_counter()
    done = subprocess.run(  # noqa: S603  the pinned FLEXTH script, prepared by ``prepare``
        [sys.executable, "-I", str(script)],
        cwd=run_dir,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return {
        "returncode": done.returncode,
        "seconds": round(time.perf_counter() - t0, 1),
        "stdout_tail": done.stdout[-400:],
        "stderr_tail": done.stderr[-800:],
    }


def depth_m(wd: np.ndarray) -> np.ndarray:
    """FLEXTH depth (cm, 0 no data, 9999 permanent water) in metres, NaN where none."""
    d = wd.astype(np.float32) / 100.0
    d[(wd == 0) | (wd == PERMANENT)] = np.nan
    return d


def summary(depth: np.ndarray, within: np.ndarray) -> dict[str, Any]:
    v = depth[within & np.isfinite(depth)]
    if v.size == 0:
        return {"pixels": 0}
    q = np.percentile(v, [5, 50, 95])
    return {
        "pixels": int(v.size),
        "mean_m": round(float(v.mean()), 3),
        "p5_m": round(float(q[0]), 3),
        "median_m": round(float(q[1]), 3),
        "p95_m": round(float(q[2]), 3),
        "max_m": round(float(v.max()), 3),
    }
