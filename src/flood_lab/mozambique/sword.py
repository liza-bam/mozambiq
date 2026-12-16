"""SWORD v16 reaches and nodes of the Limpopo and the Elefantes (Olifants) for stage M5.

The SWOT River Database (Altenau et al. 2021; v16, Zenodo record 10013982, CC BY 4.0) gives
reaches with their topology (``rch_id_dn``), and nodes about 200 m apart with a centreline point,
a wetted width (``width``, from GRWL at mean flow) and a maximum width (``max_width``). Reach
``type`` 4 marks a dam or waterfall, 3 a lake on the river, 5 a reach of unreliable topology, 6 a
ghost reach. Reach slopes are in m/km.

``path`` follows ``rch_id_dn`` from a reach down to another; ``nodes_along`` returns the nodes of
those reaches ordered from upstream to downstream (``dist_out`` falling).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

#: the archive member names of the Africa layers
NODES = "gpkg/af_sword_nodes_v16.gpkg"
REACHES = "gpkg/af_sword_reaches_v16.gpkg"
#: reach types (SWORD product description v16)
DAM = 4


def read(zip_path: Path, bounds: tuple[float, float, float, float]) -> tuple[Any, Any]:
    """Reaches and nodes meeting a box, read from inside the archive (GDAL ``/vsizip/``)."""
    import pyogrio

    reaches = pyogrio.read_dataframe(f"/vsizip/{zip_path}/{REACHES}", bbox=bounds)
    nodes = pyogrio.read_dataframe(f"/vsizip/{zip_path}/{NODES}", bbox=bounds)
    return reaches, nodes


def path(reaches: Any, start: int, stop: int | None = None) -> list[int]:
    """Reach ids from ``start`` down ``rch_id_dn`` (first id when a reach has several) until
    ``stop`` (included) or the box's edge."""
    by_id = {int(r.reach_id): r for r in reaches.itertuples()}
    out, rid = [], start
    while rid in by_id and rid not in out:
        out.append(rid)
        if rid == stop:
            break
        down = str(by_id[rid].rch_id_dn or "").split()
        if not down:
            break
        rid = int(down[0])
    return out


@dataclass
class Line:
    """Nodes of a path, upstream first."""

    node_id: np.ndarray
    reach_id: np.ndarray
    lon: np.ndarray
    lat: np.ndarray
    width: np.ndarray
    max_width: np.ndarray
    dist_out: np.ndarray
    reach_type: np.ndarray

    def take(self, index: np.ndarray | slice) -> Line:
        return Line(**{k: getattr(self, k)[index] for k in self.__dataclass_fields__})

    def __len__(self) -> int:
        return int(self.node_id.size)


def nodes_along(nodes: Any, reaches: Any, reach_ids: list[int]) -> Line:
    types = {int(r.reach_id): int(r.type) for r in reaches.itertuples()}
    sub = nodes[nodes.reach_id.astype("int64").isin(reach_ids)].sort_values(
        "dist_out", ascending=False
    )
    return Line(
        node_id=sub.node_id.to_numpy(np.int64),
        reach_id=sub.reach_id.to_numpy(np.int64),
        lon=sub.x.to_numpy(np.float64),
        lat=sub.y.to_numpy(np.float64),
        width=sub.width.to_numpy(np.float64),
        max_width=sub.max_width.to_numpy(np.float64),
        dist_out=sub.dist_out.to_numpy(np.float64),
        reach_type=np.array([types[int(r)] for r in sub.reach_id], dtype=np.int64),
    )
