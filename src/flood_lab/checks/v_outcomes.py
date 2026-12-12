"""B4: outcomes analysis of the citywide flood release (plan-validation-tier.md §5.6).

    uv run --extra flood python -m flood_lab.checks.v_outcomes --release <folder> [--fetch]
        [--maps-cache <flood cache>] [--bes-cache <flood cache>]

Compares the release's ranking of places with what was observed, **without retuning anything**:
a disagreement is reported and explained, never fitted away (plan §5.6). The 10 m search radius
and the two tiers are compared with the observations as information for Yuri; no default changes.

Sources (all fetched by ``--fetch`` into ``data/cache/flood/b4/``, git-ignored):

- NFIP claims (OpenFEMA ``NfipClaims`` v3, facts ``nfip-redacted-claims``), the five counties,
  ``dateOfLoss`` from ``CLAIMS_FIRST`` to the day of the fetch, only the fields of
  ``CLAIM_FIELDS`` (``$select``). The rows are placed by ``censusGeoid`` as ``sources.nfip``
  does (2020 vintage first, then 2010, ``nfip.LOOKUP_ORDER``); a 2010 block group is carried to
  the 2020 block group that holds its representative point [P], so that every comparison runs on
  one set of 2020 block groups.
- Census block groups 2010 and 2020 of the five counties from TIGERweb (``sources.nfip``'s
  layers, facts ``census-block-groups``).
- 311 flooding-related requests (``sources.nyc_311.FLOOD_TYPES``, both naming schemes, twins
  removed by F5's rule) citywide in each storm's F5 window (``STORMS_311``; facts ``nyc-311``).
- The City's Sandy Inundation Zone (NYC Open Data ``5xsi-dfpx``; facts
  ``nyc-sandy-inundation-zone``).
- The citywide building table of the page (building elevation and subgrade, read from an
  existing cache, ``--bes-cache``) gives every building's point: the count of buildings in a block
  group and the buildings inside the Sandy zone.

Comparisons (unit: 2020 block group with at least one building of that table [P]):

1. Rain loss (release ``rain_eal_high_usd``, ``rain_eal_low_usd``, summed per block group)
   against NFIP claims outside the Sandy window (``SANDY``) [P]: Spearman rank correlation, and
   hits and misses of the top ``TOP_SHARE`` of modelled loss against block groups with a claim.
2. The same against 311 flooding requests of each storm.
3. The search radius at 0, 5 and 10 m (``v_sensitivity.run_radius``, the page's own rule).
4. The two tiers in the Brooklyn study area (block groups whose representative point lies in it,
   ``sources.nfip`` rule step 4).
5. Storm tide against Sandy: buildings with ``coast_eal_usd > 0`` inside the zone; zone buildings
   without one; NFIP claims of the Sandy window against storm-tide loss per block group.

Limits, stated beside each comparison: claims count insured buildings only and NFIP take-up is
low and uneven; 311 reflects who calls; Sandy is one storm, not a frequency. Nothing here says
"valid": the judgement is Yuri's (plan §3).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
import urllib.parse
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flood_lab import paths
from flood_lab.records import Check, Input, Parameter, Record, sha256_file
from lab_common.io import write_text_atomic

RECORD_ID = "v-outcomes"
STAGE = "B4"
TABLE = "flood_nyc_buildings.parquet"
META = "meta.json"
CARD = "DATA_CARD.md"
#: downloads (git-ignored)
DOWNLOADS = paths.CACHE / "b4"
#: CSVs, GeoJSON and summary (git-ignored)
OUT = paths.CACHE / "validation" / "b4"
MD_NAME = "v_outcomes_summary.md"
USER_AGENT = "crc-lab-validation"
#: at least this long between two requests, s
PAUSE_S = 1.1

#: the five counties of New York City (FIPS) and their boroughs
COUNTIES = {
    "36005": "Bronx",
    "36047": "Brooklyn",
    "36061": "Manhattan",
    "36081": "Queens",
    "36085": "Staten Island",
}
#: first day of loss asked (task of B4) [P]
CLAIMS_FIRST = "2010-01-01"
#: Sandy's window, first and last day inclusive [P] (task of B4): storm tide, not rain
SANDY = ("2012-10-28", "2012-11-10")
#: OpenFEMA fields kept (``$select``)
CLAIM_FIELDS = (
    "id",
    "dateOfLoss",
    "censusGeoid",
    "countyCode",
    "state",
    "causeOfDamage",
    "floodEvent",
    "ratedFloodZone",
    "occupancyType",
    "netBuildingPaymentAmount",
    "netContentsPaymentAmount",
    "buildingDamageAmount",
    "asOfDate",
)
CLAIMS_ENDPOINT = "https://www.fema.gov/api/open/v3/NfipClaims"
CLAIMS_PAGE = 5000
#: 311 windows of F5 (CH-24: the storm days and one day after), New York days
STORMS_311 = {
    "ida_2021": ("2021-09-01", "2021-09-03"),
    "sep29_2023": ("2023-09-29", "2023-09-30"),
}
R311_DATASET = "erm2-nwe9"
R311_COLUMNS = (
    "unique_key",
    "created_date",
    "complaint_type",
    "descriptor",
    "borough",
    "incident_address",
    "latitude",
    "longitude",
)
#: the City's Sandy Inundation Zone (table behind the map view uyj8-7rv5)
SANDY_ZONE = "5xsi-dfpx"
SANDY_MAP_VIEW = "uyj8-7rv5"
#: hit/miss: the top share of block groups by modelled loss [P]
TOP_SHARE = 0.2
#: bootstrap of a difference of two rank correlations: resamples [P] and seed
BOOT_N = 1000
BOOT_SEED = 20261212
UTM = "EPSG:32618"
VINTAGES = ("2010", "2020")


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _f(x: Any) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


# --- network ------------------------------------------------------------------------------------


def _get(url: str) -> bytes:
    """One GET with curl after a pause, a generic user agent, four tries."""
    for attempt in range(4):
        time.sleep(PAUSE_S)
        done = subprocess.run(  # noqa: S603
            ["curl", "-sS", "--fail", "-L", "--max-time", "600", "-A", USER_AGENT, url],  # noqa: S607
            capture_output=True,
            check=False,
        )
        if done.returncode == 0:
            return done.stdout
        if attempt == 3:
            raise OSError(f"curl {done.returncode}: {done.stderr.decode(errors='replace')}")
        time.sleep(5 * (attempt + 1))
    raise AssertionError("unreachable")


def _write(path: Path, data: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    part.replace(path)
    return hashlib.sha256(data).hexdigest()


def _write_json(path: Path, obj: Any) -> None:
    _write(path, json.dumps(obj, indent=1).encode())


def claims_url(county: str, first: str, last: str, skip: int, top: int = CLAIMS_PAGE) -> str:
    from flood_lab.sources import nfip

    params = {
        "$filter": nfip.claims_filter(county, first, last),
        "$select": ",".join(CLAIM_FIELDS),
        "$orderby": "dateOfLoss,id",
        "$count": "true",
        "$top": str(top),
        "$skip": str(skip),
    }
    return CLAIMS_ENDPOINT + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


def fetch_claims(root: Path, county: str, first: str, last: str) -> dict[str, Any]:
    """All claims of one county and window, paged until the API's count; refused if they differ."""
    folder = root / "nfip" / f"{county}-{first}-{last}"
    pages, received, count = [], 0, None
    while count is None or received < count:
        url = claims_url(county, first, last, received)
        data = _get(url)
        body = json.loads(data)
        rows = body.get("NfipClaims")
        meta = body.get("metadata") or {}
        if not isinstance(rows, list) or "count" not in meta:
            raise ValueError(f"unexpected response at {url}")
        if count is not None and int(meta["count"]) != count:
            raise ValueError(f"count changed during paging: {count} then {meta['count']}")
        count = int(meta["count"])
        name = f"page_{len(pages) + 1}.json"
        pages.append(
            {
                "file": name,
                "url": url,
                "rows": len(rows),
                "bytes": len(data),
                "sha256": _write(folder / name, data),
                "rundate": meta.get("rundate"),
                "fetched_at": _now(),
            }
        )
        received += len(rows)
        if not rows:
            break
    query = {
        "endpoint": CLAIMS_ENDPOINT,
        "county": county,
        "window_days": [first, last],
        "select": list(CLAIM_FIELDS),
        "pages": pages,
        "metadata_count": count,
        "rows_received": received,
        "fetched_at": _now(),
    }
    _write_json(folder / "query.json", query)
    if received != count:
        raise ValueError(f"refused: API count {count}, rows received {received}")
    return query


def read_claims(root: Path, county: str, first: str, last: str) -> tuple[pd.DataFrame, dict]:
    from flood_lab.sources import nfip

    folder = root / "nfip" / f"{county}-{first}-{last}"
    query = json.loads((folder / "query.json").read_text())
    rows: list[dict[str, Any]] = []
    for page in query["pages"]:
        data = (folder / page["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != page["sha256"]:
            raise ValueError(f"{folder / page['file']}: checksum differs from query.json")
        rows += json.loads(data)["NfipClaims"]
    if len(rows) != query["metadata_count"]:
        raise ValueError(
            f"{county}: {len(rows)} rows cached, API counted {query['metadata_count']}"
        )
    frame = pd.DataFrame(rows).reindex(columns=list(CLAIM_FIELDS))
    stamps = frame["dateOfLoss"].astype(str)
    bad = ~stamps.str.fullmatch(r"\d{4}-\d{2}-\d{2}" + nfip.MIDNIGHT.replace(".", r"\."))
    if bad.any():
        raise ValueError(f"dateOfLoss not at {nfip.MIDNIGHT}: {sorted(stamps[bad].unique())[:5]}")
    frame["day"] = stamps.str[:10]
    for col in ("netBuildingPaymentAmount", "netContentsPaymentAmount", "buildingDamageAmount"):
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame["censusGeoid"] = frame["censusGeoid"].astype("string")
    frame["causeOfDamage"] = frame["causeOfDamage"].astype("string")
    return frame, query


def fetch_block_groups(root: Path, vintage: str, county: str) -> dict[str, Any]:
    """TIGERweb polygons, kept as returned, in the layout ``nfip.read_block_groups`` reads."""
    from flood_lab.sources import nfip

    folder = root / nfip.BG_FOLDER
    url = nfip.block_groups_url(vintage, county)
    data = _get(url)
    body = json.loads(data)
    if body.get("type") != "FeatureCollection":
        raise ValueError(f"not a FeatureCollection from {url}: {str(body)[:300]}")
    if body.get("exceededTransferLimit") or (body.get("properties") or {}).get(
        "exceededTransferLimit"
    ):
        raise ValueError(f"transfer limit exceeded at {url}")
    file = f"bg{vintage}_{county}.geojson"
    record = {
        "layer": nfip.BG_LAYERS[vintage],
        "vintage": vintage,
        "county": county,
        "url": url,
        "file": file,
        "features": len(body["features"]),
        "bytes": len(data),
        "sha256": _write(folder / file, data),
        "fetched_at": _now(),
    }
    _write_json(folder / f"bg{vintage}_{county}.query.json", record)
    return record


def r311_params(window: tuple[str, str], offset: int, page: int = 50_000) -> dict[str, str]:
    """Flooding-related requests (``nyc_311.FLOOD_TYPES``) created in the window, citywide."""
    from flood_lab.sources import nyc_311

    first, last = window
    return {
        "$select": ",".join(R311_COLUMNS),
        "$where": f"created_date between '{first}T00:00:00' and '{last}T23:59:59' AND "
        f"{nyc_311._where_types()}",
        "$order": "unique_key",
        "$limit": str(page),
        "$offset": str(offset),
    }


def fetch_311(root: Path, storm: str, window: tuple[str, str]) -> dict[str, Any]:
    folder = root / "nyc-311" / storm
    endpoint = f"https://data.cityofnewyork.us/resource/{R311_DATASET}.json"
    pages, offset, page_size = [], 0, 50_000
    while True:
        url = endpoint + "?" + urllib.parse.urlencode(r311_params(window, offset, page_size))
        data = _get(url)
        rows = json.loads(data)
        if not isinstance(rows, list):
            raise ValueError(f"unexpected response at {url}: {str(rows)[:300]}")
        name = f"page_{len(pages) + 1}.json"
        pages.append(
            {
                "file": name,
                "url": url,
                "rows": len(rows),
                "bytes": len(data),
                "sha256": _write(folder / name, data),
                "fetched_at": _now(),
            }
        )
        if len(rows) < page_size:
            break
        offset += page_size
    query = {
        "dataset": R311_DATASET,
        "endpoint": endpoint,
        "storm": storm,
        "window_local_days": list(window),
        "what": "flooding-related requests (nyc_311.FLOOD_TYPES), citywide, placed or not",
        "pages": pages,
        "fetched_at": _now(),
    }
    _write_json(folder / "query.json", query)
    return query


def read_311(root: Path, storm: str) -> tuple[pd.DataFrame, dict]:
    from flood_lab.sources import nyc_311

    folder = root / "nyc-311" / storm
    query = json.loads((folder / "query.json").read_text())
    rows: list[dict[str, Any]] = []
    for page in query["pages"]:
        data = (folder / page["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != page["sha256"]:
            raise ValueError(f"{folder / page['file']}: checksum differs from query.json")
        rows += json.loads(data)
    return nyc_311.requests_table(rows), query


def fetch_sandy_zone(root: Path) -> dict[str, Any]:
    folder = root / "sandy-zone"
    url = f"https://data.cityofnewyork.us/resource/{SANDY_ZONE}.geojson?" + urllib.parse.urlencode(
        {"$limit": "5000", "$order": "id"}
    )
    data = _get(url)
    body = json.loads(data)
    if body.get("type") != "FeatureCollection":
        raise ValueError(f"not a FeatureCollection from {url}")
    meta_url = f"https://data.cityofnewyork.us/api/views/{SANDY_ZONE}.json"
    meta = _get(meta_url)
    record = {
        "dataset": SANDY_ZONE,
        "map_view": SANDY_MAP_VIEW,
        "url": url,
        "file": "zone.geojson",
        "features": len(body["features"]),
        "bytes": len(data),
        "sha256": _write(folder / "zone.geojson", data),
        "metadata_url": meta_url,
        "metadata_sha256": _write(folder / "view.json", meta),
        "fetched_at": _now(),
    }
    _write_json(folder / "query.json", record)
    return record


def read_sandy_zone(root: Path):
    """The zone as one shapely geometry in EPSG:32618, and the fetch record."""
    import geopandas as gpd
    from shapely import make_valid
    from shapely.ops import unary_union

    folder = root / "sandy-zone"
    record = json.loads((folder / "query.json").read_text())
    path = folder / record["file"]
    if sha256_file(path) != record["sha256"]:
        raise ValueError(f"{path}: checksum differs")
    frame = gpd.read_file(path).set_crs("EPSG:4326", allow_override=True).to_crs(UTM)
    geom = unary_union([make_valid(g) for g in frame.geometry if g is not None])
    return geom, record, frame.drop(columns="geometry")


def fetch_all(root: Path, last: str) -> dict[str, Any]:
    """Every download of B4, each skipped when its ``query.json`` exists."""
    done: dict[str, Any] = {}
    for county in COUNTIES:
        if not (root / "nfip" / f"{county}-{CLAIMS_FIRST}-{last}" / "query.json").is_file():
            done[f"claims {county}"] = fetch_claims(root, county, CLAIMS_FIRST, last)[
                "rows_received"
            ]
        for vintage in VINTAGES:
            if not (root / "census-block-groups" / f"bg{vintage}_{county}.query.json").is_file():
                done[f"bg{vintage} {county}"] = fetch_block_groups(root, vintage, county)[
                    "features"
                ]
    for storm, window in STORMS_311.items():
        if not (root / "nyc-311" / storm / "query.json").is_file():
            done[f"311 {storm}"] = sum(p["rows"] for p in fetch_311(root, storm, window)["pages"])
    if not (root / "sandy-zone" / "query.json").is_file():
        done["sandy zone"] = fetch_sandy_zone(root)["features"]
    return done


def claims_last_day(root: Path) -> str:
    """The ``last`` day of the cached claim fetches (one value for all five counties)."""
    found = sorted(
        {p.name.split("-", 1)[1][len(CLAIMS_FIRST) + 1 :] for p in (root / "nfip").glob("36*")}
    )
    if len(found) != 1:
        raise ValueError(f"expected one claims window in {root / 'nfip'}, found {found}")
    return found[0]


# --- pure helpers (tested offline) --------------------------------------------------------------


def in_window(days: pd.Series, window: tuple[str, str]) -> pd.Series:
    """``YYYY-MM-DD`` strings inside ``[first, last]`` (inclusive)."""
    d = days.astype(str)
    return (d >= window[0]) & (d <= window[1])


def place_claims(geoids: pd.Series, g2020: set[str], map2010: dict[str, str]) -> pd.DataFrame:
    """Each claim's 2020 block group: its geoid when 2020 holds it, else the 2020 block group that
    holds the representative point of its 2010 block group (``map2010``); ``how`` says which."""
    g = geoids.astype("string")
    out = pd.DataFrame({"geoid": g}, index=geoids.index)
    in20 = g.isin(g2020).fillna(False).astype(bool)
    via10 = (~in20) & g.isin(set(map2010)).fillna(False).astype(bool)
    out["bg2020"] = pd.Series(pd.NA, index=geoids.index, dtype="string")
    out.loc[in20, "bg2020"] = g[in20]
    out.loc[via10, "bg2020"] = g[via10].map(map2010)
    how = np.where(in20, "2020", np.where(via10, "2010 to 2020", "not placed"))
    out["how"] = np.where(g.isna(), "no geoid", how)
    return out


def per_group(keys: pd.Series, values: pd.Series | None = None) -> pd.Series:
    """Count (``values`` None) or sum of values per key; rows without a key are left out."""
    ok = keys.notna()
    if values is None:
        return keys[ok].astype(str).value_counts().sort_index()
    v = pd.to_numeric(values[ok], errors="coerce").fillna(0.0).to_numpy(float)
    return pd.Series(v, index=keys[ok].astype(str).to_numpy()).groupby(level=0).sum().sort_index()


def spearman(a: np.ndarray, b: np.ndarray) -> float | None:
    """Spearman rank correlation (average ranks, Pearson of ranks) over finite pairs; None with
    fewer than 3 pairs or a constant side."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 3:
        return None
    ra = pd.Series(a[ok]).rank(method="average").to_numpy()
    rb = pd.Series(b[ok]).rank(method="average").to_numpy()
    if ra.std() == 0 or rb.std() == 0:
        return None
    return float(np.corrcoef(ra, rb)[0, 1])


def top_mask(values: np.ndarray, share: float = TOP_SHARE) -> np.ndarray:
    """The top ``share`` of units by value: value at or above the (1 - share) quantile and above
    zero [P]. Ties at the cut are all in; a unit with zero modelled loss is never in."""
    v = np.nan_to_num(np.asarray(values, float))
    if v.size == 0:
        return np.zeros(0, bool)
    cut = float(np.quantile(v, 1.0 - share))
    return (v >= cut) & (v > 0)


def hit_miss(model: np.ndarray, observed: np.ndarray, share: float = TOP_SHARE) -> dict[str, Any]:
    """Top ``share`` of modelled loss against units with at least one observation."""
    m = np.nan_to_num(np.asarray(model, float))
    o = np.nan_to_num(np.asarray(observed, float))
    top = top_mask(m, share)
    seen = o > 0
    hit, false_alarm = int((top & seen).sum()), int((top & ~seen).sum())
    miss, quiet = int((~top & seen).sum()), int((~top & ~seen).sum())
    n_top, n_rest = hit + false_alarm, miss + quiet
    share_top = hit / n_top if n_top else None
    share_rest = miss / n_rest if n_rest else None
    total = float(o.sum())
    return {
        "units": int(m.size),
        "top": n_top,
        "hit": hit,
        "false_alarm": false_alarm,
        "miss": miss,
        "quiet": quiet,
        "share_top_with_obs": share_top,
        "share_rest_with_obs": share_rest,
        "lift": (share_top / share_rest) if share_top is not None and share_rest else None,
        "recall": hit / (hit + miss) if (hit + miss) else None,
        "obs_share_in_top": float(o[top].sum()) / total if total else None,
        "model_zero_units": int((m == 0).sum()),
    }


def categories(model: np.ndarray, observed: np.ndarray, share: float = TOP_SHARE) -> np.ndarray:
    """Per unit: hit, false alarm, miss or quiet (for the map file)."""
    top = top_mask(model, share)
    seen = np.nan_to_num(np.asarray(observed, float)) > 0
    return np.where(
        top & seen, "hit", np.where(top, "false alarm", np.where(seen, "miss", "quiet"))
    )


def compare(model: pd.Series, observed: pd.Series, share: float = TOP_SHARE) -> dict[str, Any]:
    """Spearman and hit/miss of two series on the same index (missing values read as 0)."""
    idx = model.index.union(observed.index)
    m = model.reindex(idx).fillna(0.0).to_numpy(float)
    o = observed.reindex(idx).fillna(0.0).to_numpy(float)
    return {
        "spearman": spearman(m, o),
        "hit_miss": hit_miss(m, o, share),
        "model_total": float(m.sum()),
        "observed_total": float(o.sum()),
    }


def rho_difference(
    a: np.ndarray, b: np.ndarray, obs: np.ndarray, n: int = BOOT_N, seed: int = BOOT_SEED
) -> dict[str, Any]:
    """rho(a, obs) - rho(b, obs) and its 2.5 / 97.5 % paired bootstrap bounds over units [P]."""
    a, b, obs = (np.nan_to_num(np.asarray(x, float)) for x in (a, b, obs))
    point_a, point_b = spearman(a, obs), spearman(b, obs)
    if point_a is None or point_b is None:
        return {"difference": None, "low": None, "high": None, "resamples": 0}
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n):
        i = rng.integers(0, a.size, a.size)
        ra, rb = spearman(a[i], obs[i]), spearman(b[i], obs[i])
        if ra is not None and rb is not None:
            diffs.append(ra - rb)
    d = np.asarray(diffs)
    return {
        "difference": point_a - point_b,
        "low": float(np.quantile(d, 0.025)) if d.size else None,
        "high": float(np.quantile(d, 0.975)) if d.size else None,
        "resamples": int(d.size),
    }


def twin_keys(table: pd.DataFrame, x: pd.Series, y: pd.Series) -> set[str]:
    """``unique_key`` of the legacy row of each twin pair (F5's rule, ``nyc_311.twins``), found per
    connected group of candidate pairs so that a citywide table stays fast; the assignment of
    ``duplicate_pairs`` is global per group, and groups share no candidate, so the result is the
    one the whole table would give."""
    from flood_lab.sources import nyc_311

    flood = table[table["scheme"].notna()]
    cur = flood[flood["scheme"] == "current"]
    leg = flood[flood["scheme"] == "legacy"]
    if cur.empty or leg.empty:
        return set()
    when = pd.to_datetime(flood["created_date"])
    parent: dict[Any, Any] = {}

    def find(k: Any) -> Any:
        while parent.setdefault(k, k) != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for kind, legs in leg.groupby("kind"):
        curs = cur[cur["kind"] == kind]
        if curs.empty:
            continue
        lt = when[legs.index].sort_values()
        stamps = lt.to_numpy()
        for i in curs.index:
            lo = np.searchsorted(stamps, when[i] - pd.Timedelta(seconds=nyc_311.TWIN_S), "left")
            hi = np.searchsorted(stamps, when[i] + pd.Timedelta(seconds=nyc_311.TWIN_S), "right")
            for j in lt.index[lo:hi]:
                same = isinstance(flood.at[i, "incident_address"], str) and (
                    flood.at[i, "incident_address"] == flood.at[j, "incident_address"]
                )
                near = bool(pd.notna(x[i]) and pd.notna(x[j])) and (
                    float(np.hypot(x[i] - x[j], y[i] - y[j])) <= nyc_311.TWIN_M
                )
                if same or near:
                    parent[find(i)] = find(j)
    groups: dict[Any, list[Any]] = {}
    for k in list(parent):
        groups.setdefault(find(k), []).append(k)
    keys: set[str] = set()
    for members in groups.values():
        sub = flood.loc[sorted(members)]
        for pair in nyc_311.twins(sub, x.loc[sub.index], y.loc[sub.index]):
            keys.add(str(pair["legacy"]))
    return keys


# --- geometry -----------------------------------------------------------------------------------


def read_block_groups(root: Path):
    """2010 and 2020 block groups of the five counties (EPSG:4326), checksums checked."""
    import geopandas as gpd

    from flood_lab.sources import nfip

    out = {}
    for vintage in VINTAGES:
        parts = [nfip.read_block_groups(root, vintage, c) for c in COUNTIES]
        out[vintage] = gpd.GeoDataFrame(pd.concat(parts, ignore_index=True), crs="EPSG:4326")
    return out


def map_2010_to_2020(bg2010, bg2020) -> dict[str, str]:
    """2010 geoid -> the 2020 block group holding its representative point (computed in UTM)."""
    import geopandas as gpd

    reps = gpd.GeoDataFrame(
        {"g10": bg2010["GEOID"].astype(str).to_numpy()},
        geometry=bg2010.to_crs(UTM).geometry.representative_point().to_numpy(),
        crs=UTM,
    )
    hit = gpd.sjoin(reps, bg2020[["GEOID", "geometry"]].to_crs(UTM), predicate="within")
    hit = hit.drop_duplicates("g10")
    return dict(zip(hit["g10"], hit["GEOID"].astype(str), strict=True))


def points_in_groups(lon: np.ndarray, lat: np.ndarray, groups) -> np.ndarray:
    """The 2020 geoid holding each point (``within``; on an edge, the first match), or None."""
    import geopandas as gpd

    pts = gpd.GeoDataFrame(
        {"i": np.arange(len(lon))}, geometry=gpd.points_from_xy(lon, lat), crs="EPSG:4326"
    )
    hit = gpd.sjoin(pts, groups[["GEOID", "geometry"]], predicate="within", how="left")
    hit = hit.drop_duplicates("i").sort_values("i")
    return hit["GEOID"].astype(object).where(hit["GEOID"].notna(), None).to_numpy()


def points_in_geom(lon: np.ndarray, lat: np.ndarray, geom_utm) -> np.ndarray:
    """True where a point (lon/lat) lies in a geometry given in EPSG:32618."""
    import geopandas as gpd
    import shapely

    pts = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs="EPSG:4326").to_crs(UTM)
    shapely.prepare(geom_utm)
    return np.asarray(shapely.contains_xy(geom_utm, pts.x.to_numpy(), pts.y.to_numpy()), bool)


# --- the analysis -------------------------------------------------------------------------------

LIMITS = {
    "claims": "NFIP claims count insured buildings only: a claim exists where a policy was held "
    "and a claim filed. Take-up is low and uneven (policies cluster in FEMA's mapped flood zones, "
    "mostly on the coast), so a block group without a claim is not a dry block group, and claims "
    "near the coast may be storm tide on days outside the Sandy window. Locations are block "
    "groups, not buildings.",
    "311": "311 reflects who calls: requests depend on residents' habit of calling, on street "
    "traffic and on where the City's sewers back up; a request is a report of water at an "
    "address, not a depth and not a building's damage. Three days per storm.",
    "sandy": "Sandy is one storm, not a frequency: the zone is the area one storm wetted, the "
    "release's storm-tide figure is a loss per year over all storms (a bathtub upper bound). "
    "A building is a point; the zone's edge is mapped from a 1 m DEM and field-verified marks.",
    "radius": "Information for Yuri, not a retuning: the 10 m radius stays the release's stated "
    "placeholder whatever the comparison shows.",
    "tiers": "Few block groups (the Brooklyn study area only), so the rank correlations carry wide "
    "bounds; the observations of a block group include buildings of the whole group.",
}


def _universe(bes: pd.DataFrame, bg2020) -> tuple[pd.Series, dict[str, Any]]:
    """Buildings per 2020 block group (the page's citywide building table); the unit set."""
    g = points_in_groups(bes["longitude"].to_numpy(float), bes["latitude"].to_numpy(float), bg2020)
    keys = pd.Series(g, index=bes.index)
    counts = per_group(keys)
    return counts, {
        "buildings": int(len(bes)),
        "buildings_not_in_a_block_group": int(pd.isna(g).sum()),
    }


def read_bes_points(bes_root: Path) -> pd.DataFrame:
    """The page's citywide building table: one row per BIN with a point (``page_mine.build``)."""
    from flood_lab.assets import buildings
    from flood_lab.sources import citywide

    bes, _ = citywide.read_bes(bes_root)
    bes["bin"] = bes["bin"].map(buildings.normal_bin)
    keyed = bes[(bes["bin"] != "") & ~bes["bin"].map(buildings.is_million_bin)]
    keyed = keyed.dropna(subset=["latitude", "longitude"])
    return keyed.drop_duplicates("bin", keep="first")[["bin", "latitude", "longitude"]].reset_index(
        drop=True
    )


def run(
    release: Path,
    root: Path = DOWNLOADS,
    maps_root: Path | None = None,
    bes_root: Path | None = None,
) -> dict[str, Any]:
    from flood_lab.sources import nfip

    t0 = time.time()
    res: dict[str, Any] = {"limits": LIMITS}
    meta = json.loads((release / META).read_text(encoding="utf-8"))
    cols = [
        "bin",
        "lat",
        "lon",
        "borough",
        "nta2020",
        "tier",
        "value_usd",
        "rain_eal_high_usd",
        "rain_eal_low_usd",
        "detailed_eal_usd",
        "coast_area",
        "coast_eal_usd",
        "coast_why",
    ]
    rel = pd.read_parquet(release / TABLE, columns=cols)
    rel["bin"] = rel["bin"].astype(str)

    # block groups
    bgs = read_block_groups(root)
    bg20 = bgs["2020"]
    map10 = map_2010_to_2020(bgs["2010"], bg20)
    g2020 = set(bg20["GEOID"].astype(str))
    rel["bg"] = points_in_groups(rel["lon"].to_numpy(float), rel["lat"].to_numpy(float), bg20)
    res["block_groups"] = {
        "bg2020": len(bg20),
        "bg2010": len(bgs["2010"]),
        "bg2010_mapped_to_2020": len(map10),
        "release_rows": len(rel),
        "release_rows_not_in_a_block_group": int(rel["bg"].isna().sum()),
    }

    # universe: block groups with a building of the page's citywide table
    bes = read_bes_points(bes_root) if bes_root else None
    if bes is not None:
        counts, info = _universe(bes, bg20)
        res["block_groups"].update(info)
        units = counts.index
    else:
        counts = per_group(rel["bg"])
        units = counts.index
        res["block_groups"]["universe_note"] = "no building table given: units are block groups "
        "with a release row"
    res["block_groups"]["units"] = len(units)
    unit_table = pd.DataFrame(index=pd.Index(units, name="bg2020"))
    unit_table["buildings"] = counts.reindex(units).fillna(0).astype(int)
    unit_table["release_rows"] = per_group(rel["bg"]).reindex(units).fillna(0).astype(int)

    # modelled rain per block group (NaN rain EAL read as 0, counted)
    res["block_groups"]["release_rain_eal_nan"] = int(rel["rain_eal_high_usd"].isna().sum())
    for end in ("high", "low"):
        unit_table[f"rain_{end}_10m"] = (
            per_group(rel["bg"], rel[f"rain_eal_{end}_usd"]).reindex(units).fillna(0.0)
        )
    unit_table["coast_eal"] = per_group(rel["bg"], rel["coast_eal_usd"]).reindex(units).fillna(0.0)

    # claims
    last = claims_last_day(root)
    frames, queries = [], {}
    for county in COUNTIES:
        f, q = read_claims(root, county, CLAIMS_FIRST, last)
        frames.append(f)
        queries[county] = q
    claims = pd.concat(frames, ignore_index=True)
    placed = place_claims(claims["censusGeoid"], g2020, map10)
    claims = pd.concat([claims, placed[["bg2020", "how"]]], axis=1)
    claims["paid"] = claims["netBuildingPaymentAmount"].fillna(0) + claims[
        "netContentsPaymentAmount"
    ].fillna(0)
    sandy = in_window(claims["day"], SANDY)
    vintage_both = claims["censusGeoid"].isin(g2020) & claims["censusGeoid"].isin(set(map10))
    res["claims"] = {
        "window": [CLAIMS_FIRST, last],
        "rows": len(claims),
        "rows_by_county": {c: int(q["rows_received"]) for c, q in queries.items()},
        "latest_date_of_loss": str(claims["day"].max()),
        "earliest_date_of_loss": str(claims["day"].min()),
        "as_of_dates": sorted({str(a) for a in claims["asOfDate"].dropna()})[-3:],
        "bytes": int(sum(p["bytes"] for q in queries.values() for p in q["pages"])),
        "placement": claims["how"].value_counts().to_dict(),
        "geoid_in_both_vintages": int(vintage_both.sum()),
        "geoid_in_both_vintages_2010_point_elsewhere": int(
            (
                vintage_both
                & (claims["censusGeoid"].map(map10).astype("string") != claims["censusGeoid"])
            ).sum()
        ),
        "sandy_window": list(SANDY),
        "sandy_window_rows": int(sandy.sum()),
        "outside_sandy_rows": int((~sandy).sum()),
        "outside_sandy_placed_in_units": int(((~sandy) & claims["bg2020"].isin(set(units))).sum()),
        "cause_outside_sandy": claims.loc[~sandy, "causeOfDamage"]
        .fillna("none")
        .value_counts()
        .to_dict(),
        "cause_sandy": claims.loc[sandy, "causeOfDamage"].fillna("none").value_counts().to_dict(),
        "paid_outside_sandy_usd": float(claims.loc[~sandy, "paid"].sum()),
        "by_year_outside_sandy": claims.loc[~sandy, "day"]
        .str[:4]
        .value_counts()
        .sort_index()
        .to_dict(),
    }
    rain_claims = claims[~sandy]
    unit_table["claims"] = per_group(rain_claims["bg2020"]).reindex(units).fillna(0)
    unit_table["claims_paid"] = (
        per_group(rain_claims["bg2020"], rain_claims["paid"]).reindex(units).fillna(0.0)
    )
    not_tidal = rain_claims["causeOfDamage"].fillna("") != "1"
    unit_table["claims_not_tidal"] = (
        per_group(rain_claims.loc[not_tidal, "bg2020"]).reindex(units).fillna(0)
    )
    unit_table["claims_sandy"] = per_group(claims.loc[sandy, "bg2020"]).reindex(units).fillna(0)

    # 311
    res["r311"] = {}
    for storm in STORMS_311:
        t, q = read_311(root, storm)
        flood = t[t["scheme"].notna()].copy()
        ok = flood["latitude"].notna() & flood["longitude"].notna()
        import geopandas as gpd

        xy = gpd.GeoSeries(
            gpd.points_from_xy(flood["longitude"].fillna(0), flood["latitude"].fillna(0)),
            crs="EPSG:4326",
        ).to_crs(UTM)
        x = pd.Series(np.where(ok, xy.x, np.nan), index=flood.index)
        y = pd.Series(np.where(ok, xy.y, np.nan), index=flood.index)
        twins = twin_keys(flood, x, y)
        kept = flood[~flood["unique_key"].astype(str).isin(twins)]
        kept_ok = kept[kept["latitude"].notna() & kept["longitude"].notna()]
        g = points_in_groups(
            kept_ok["longitude"].to_numpy(float), kept_ok["latitude"].to_numpy(float), bg20
        )
        unit_table[f"r311_{storm}"] = per_group(pd.Series(g)).reindex(units).fillna(0)
        res["r311"][storm] = {
            "window": list(STORMS_311[storm]),
            "rows": len(t),
            "bytes": int(sum(p["bytes"] for p in q["pages"])),
            "flood_rows": len(flood),
            "twins_removed": len(twins),
            "requests": len(kept),
            "requests_without_location": int(len(kept) - len(kept_ok)),
            "requests_not_in_a_block_group": int(pd.isna(g).sum()),
            "requests_in_units": int(unit_table[f"r311_{storm}"].sum()),
            "by_kind": kept["kind"].value_counts().to_dict(),
            "by_scheme": flood["scheme"].value_counts().to_dict(),
        }
    unit_table["r311_both"] = unit_table[[f"r311_{s}" for s in STORMS_311]].sum(axis=1)

    observed = {
        "claims": "NFIP claims outside the Sandy window (count)",
        "claims_paid": "NFIP net building + contents paid outside the Sandy window (USD)",
        "claims_not_tidal": "NFIP claims outside the Sandy window, cause not tidal (count)",
        **{f"r311_{s}": f"311 flooding requests, {s}" for s in STORMS_311},
        "r311_both": "311 flooding requests, both storms",
    }
    res["observed_columns"] = observed

    # 1, 2: rain against claims and 311, counts and per building
    res["rain"] = {}
    per_b = unit_table["buildings"].replace(0, np.nan)
    for end in ("high", "low"):
        for obs in observed:
            key = f"{end}|{obs}"
            res["rain"][key] = compare(unit_table[f"rain_{end}_10m"], unit_table[obs])
            res["rain"][key]["per_building_spearman"] = spearman(
                (unit_table[f"rain_{end}_10m"] / per_b).to_numpy(),
                (unit_table[obs] / per_b).to_numpy(),
            )
    # reference rankings that know nothing of rain: buildings, and buildings in FEMA's coastal area
    unit_table["ref_buildings"] = unit_table["buildings"].astype(float)
    unit_table["ref_coast_area_buildings"] = (
        per_group(rel.loc[rel["coast_area"].fillna(0) > 0, "bg"]).reindex(units).fillna(0)
    )
    res["reference"] = {
        ref: {obs: compare(unit_table[ref], unit_table[obs]) for obs in observed}
        for ref in ("ref_buildings", "ref_coast_area_buildings")
    }
    res["rain_vs_reference"] = {
        obs: rho_difference(
            unit_table["rain_high_10m"].to_numpy(),
            unit_table["ref_buildings"].to_numpy(),
            unit_table[obs].to_numpy(),
        )
        for obs in observed
    }
    # the model's "wet" (any rain loss) against observed, a context line
    res["rain_any_loss"] = {
        obs: {
            "units_with_loss": int((unit_table["rain_high_10m"] > 0).sum()),
            "of_which_observed": int(
                ((unit_table["rain_high_10m"] > 0) & (unit_table[obs] > 0)).sum()
            ),
            "units_without_loss_observed": int(
                ((unit_table["rain_high_10m"] == 0) & (unit_table[obs] > 0)).sum()
            ),
            "observed_in_units_without_loss": float(
                unit_table.loc[unit_table["rain_high_10m"] == 0, obs].sum()
            ),
            "observed_total": float(unit_table[obs].sum()),
        }
        for obs in ("claims", "r311_ida_2021", "r311_sep29_2023")
    }
    res["timing_s"] = {"inputs_and_rain": round(time.time() - t0, 1)}

    # 3: radius
    res["radius"] = run_radius_bg(release, rel, unit_table, maps_root, observed)
    res["timing_s"]["radius"] = round(time.time() - t0 - sum(res["timing_s"].values()), 1)

    # 4: tiers
    area = nfip.load_study_area()
    bgt = nfip.block_group_table(bg20, area)
    study = set(bgt.loc[bgt["rep_inside"], "geoid"].astype(str))
    res["tiers"] = run_tiers_bg(rel, unit_table, study, observed)

    # 5: storm tide against Sandy
    res["sandy"] = run_sandy(root, rel, bes, unit_table)
    res["timing_s"]["tiers_sandy"] = round(time.time() - t0 - sum(res["timing_s"].values()), 1)

    for obs in ("claims", "r311_both"):
        unit_table[f"cat_high|{obs}"] = categories(
            unit_table["rain_high_10m"].to_numpy(), unit_table[obs].to_numpy()
        )
    unit_table["cat_coast|claims_sandy"] = categories(
        unit_table["coast_eal"].to_numpy(), unit_table["claims_sandy"].to_numpy()
    )
    res["unit_table"] = unit_table
    res["meta"] = meta
    res["bg2020"] = bg20
    res["claims_frame"] = claims
    return res


def run_radius_bg(
    release: Path,
    rel: pd.DataFrame,
    unit_table: pd.DataFrame,
    maps_root: Path | None,
    observed: dict[str, str],
) -> dict[str, Any]:
    """Rain EAL per block group at 0, 5 and 10 m: the page's rule through ``v_sensitivity``."""
    from flood_lab.checks import v_sensitivity as vs
    from flood_lab.citywide import engine

    out: dict[str, Any] = {
        "radii_m": [0.0, 5.0, 10.0],
        "larger_radii": "15 and 20 m not run: a radius above 10 m would wet buildings that have no "
        "page record (records exist only for buildings wet within 10 m, in the study area or in "
        "the coastal area), so they have no curve inputs (v_sensitivity.RADII_M)",
    }
    full = pd.read_parquet(release / TABLE)
    full["bin"] = full["bin"].astype(str)
    recs = engine.read_records()
    curves = engine.read_curves()
    joined = vs.joined(recs, full)
    del full
    radius = vs.run_radius(recs, joined, curves, maps_root)
    if radius.get("not_run"):
        out["not_run"] = radius["not_run"]
        return out
    out["route"] = {
        k: radius["numbers"][k]
        for k in ("route_10m_class_mismatch", "route_10m_tidal_mismatch", "wet_records_by_scenario")
    }
    bg = pd.Series(rel.set_index("bin")["bg"]).reindex(joined["bin"].astype(str)).to_numpy()
    keys = pd.Series(bg)
    units = unit_table.index
    for r, alt in radius["alternatives"].items():
        for end in ("high", "low"):
            unit_table[f"rain_{end}_{r:g}m"] = (
                per_group(keys, pd.Series(alt[end])).reindex(units).fillna(0.0)
            )
    table: dict[str, Any] = {}
    for obs in observed:
        for end in ("high", "low"):
            row = {}
            for r in (0.0, 5.0, 10.0):
                c = compare(unit_table[f"rain_{end}_{r:g}m"], unit_table[obs])
                row[f"{r:g}m"] = {"spearman": c["spearman"], "hit_miss": c["hit_miss"]}
            for r in (0.0, 5.0):
                row[f"diff_{r:g}m_minus_10m"] = rho_difference(
                    unit_table[f"rain_{end}_{r:g}m"].to_numpy(),
                    unit_table[f"rain_{end}_10m"].to_numpy(),
                    unit_table[obs].to_numpy(),
                )
            best = max(
                (r for r in ("0m", "5m", "10m") if row[r]["spearman"] is not None),
                key=lambda r: row[r]["spearman"],
                default=None,
            )
            row["best_rho_radius"] = best
            table[f"{end}|{obs}"] = row
    out["table"] = table
    out["totals_usd"] = {
        f"{end}_{r:g}m": float(unit_table[f"rain_{end}_{r:g}m"].sum())
        for end in ("high", "low")
        for r in (0.0, 5.0, 10.0)
    }
    return out


def run_tiers_bg(
    rel: pd.DataFrame, unit_table: pd.DataFrame, study: set[str], observed: dict[str, str]
) -> dict[str, Any]:
    """Brooklyn's two tiers per block group of the study area, over the same buildings."""
    both = rel[rel["tier"] == "both"]
    units = [u for u in unit_table.index if u in study]
    det = per_group(both["bg"], both["detailed_eal_usd"]).reindex(units).fillna(0.0)
    hi = per_group(both["bg"], both["rain_eal_high_usd"]).reindex(units).fillna(0.0)
    lo = per_group(both["bg"], both["rain_eal_low_usd"]).reindex(units).fillna(0.0)
    nb = per_group(both["bg"]).reindex(units).fillna(0)
    ub = unit_table.loc[units]
    out: dict[str, Any] = {
        "study_block_groups": len(study),
        "units": len(units),
        "both_tier_buildings": len(both),
        "both_tier_buildings_in_units": int(nb.sum()),
        "share_of_unit_buildings_in_both_tier": float(nb.sum() / ub["buildings"].sum())
        if ub["buildings"].sum()
        else None,
        "detailed_eal_nan": int(both["detailed_eal_usd"].isna().sum()),
        "totals_usd": {
            "detailed": float(det.sum()),
            "high": float(hi.sum()),
            "low": float(lo.sum()),
        },
        "tier_rank_correlation": spearman(det.to_numpy(), hi.to_numpy()),
        "table": {},
    }
    for obs in observed:
        o = ub[obs]
        row = {
            "observed_total": float(o.sum()),
            "units_with_obs": int((o > 0).sum()),
            "detailed": compare(det, o),
            "screening_high": compare(hi, o),
            "screening_low": compare(lo, o),
            "detailed_minus_high": rho_difference(det.to_numpy(), hi.to_numpy(), o.to_numpy()),
        }
        out["table"][obs] = row
    unit_table.loc[units, "tier_detailed"] = det
    unit_table.loc[units, "tier_screen_high"] = hi
    return out


def run_sandy(
    root: Path, rel: pd.DataFrame, bes: pd.DataFrame | None, unit_table: pd.DataFrame
) -> dict[str, Any]:
    zone, record, attrs = read_sandy_zone(root)
    out: dict[str, Any] = {
        "zone_features": int(record["features"]),
        "zone_bytes": int(record["bytes"]),
        "zone_area_km2": float(zone.area / 1e6),
        "zone_attributes": {
            c: attrs[c].astype(str).value_counts().to_dict()
            for c in ("status", "verified", "demsource", "sourcedata")
            if c in attrs
        },
    }
    inside = points_in_geom(rel["lon"].to_numpy(float), rel["lat"].to_numpy(float), zone)
    rel = rel.assign(in_zone=inside)
    coast = rel["coast_eal_usd"].fillna(0) > 0
    out["release"] = {
        "rows": len(rel),
        "with_storm_tide": int(coast.sum()),
        "with_storm_tide_inside_zone": int((coast & inside).sum()),
        "share_inside": float((coast & inside).sum() / coast.sum()) if coast.sum() else None,
        "coast_area_rows": int((rel["coast_area"].fillna(0) > 0).sum()),
        "coast_area_rows_inside_zone": int(((rel["coast_area"].fillna(0) > 0) & inside).sum()),
        "storm_tide_usd_total": float(rel.loc[coast, "coast_eal_usd"].sum()),
        "storm_tide_usd_inside_zone": float(rel.loc[coast & inside, "coast_eal_usd"].sum()),
        "by_borough": {
            b: {
                "with_storm_tide": int((coast & (rel["borough"] == b)).sum()),
                "inside_zone": int((coast & inside & (rel["borough"] == b)).sum()),
            }
            for b in sorted(rel["borough"].dropna().unique())
        },
    }
    if bes is not None:
        zin = points_in_geom(
            bes["longitude"].to_numpy(float), bes["latitude"].to_numpy(float), zone
        )
        zone_bins = bes.loc[zin, "bin"].astype(str)
        r = rel.set_index("bin")
        in_rel = zone_bins.isin(r.index)
        has = zone_bins.map(r["coast_eal_usd"].fillna(0) > 0).fillna(False).astype(bool)
        area = zone_bins.map(r["coast_area"].fillna(0) > 0).fillna(False).astype(bool)
        borough = zone_bins.str[0].map(
            {"1": "Manhattan", "2": "Bronx", "3": "Brooklyn", "4": "Queens", "5": "Staten Island"}
        )
        out["zone_buildings"] = {
            "buildings_in_table": int(len(bes)),
            "inside_zone": int(zin.sum()),
            "with_storm_tide": int(has.sum()),
            "without_storm_tide": int((~has).sum()),
            "share_without": float((~has).sum() / len(has)) if len(has) else None,
            "without_in_release_coast_area": int((~has & area).sum()),
            "without_outside_coast_area_in_release": int((~has & ~area & in_rel).sum()),
            "without_not_in_release": int((~in_rel).sum()),
            "without_in_coast_area_no_figure": int(
                (~has & area & zone_bins.map(r["coast_eal_usd"].isna()).fillna(False)).sum()
            ),
            "without_in_coast_area_zero": int(
                (~has & area & zone_bins.map(r["coast_eal_usd"] == 0).fillna(False)).sum()
            ),
            "without_in_coast_area_why": zone_bins[~has & area]
            .map(r["coast_why"].fillna("").replace("", "(none given)"))
            .value_counts()
            .head(8)
            .to_dict(),
            "by_borough_from_bin": {
                b: {
                    "inside_zone": int((borough == b).sum()),
                    "without_storm_tide": int(((borough == b) & ~has).sum()),
                }
                for b in sorted(borough.dropna().unique())
            },
        }
    out["claims_sandy_vs_coast"] = compare(unit_table["coast_eal"], unit_table["claims_sandy"])
    return out


# --- record and summary -------------------------------------------------------------------------


def _rho(x: Any) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def checks(res: dict[str, Any]) -> list[Check]:
    out: list[Check] = []
    for key, c in res["rain"].items():
        end, obs = key.split("|")
        if obs not in ("claims", "r311_ida_2021", "r311_sep29_2023", "r311_both"):
            continue
        h = c["hit_miss"]
        out.append(
            Check(
                f"rain_{end}_vs_{obs}",
                f"Rank agreement (Spearman) of modelled rain loss per year ({end} end) and "
                f"{res['observed_columns'][obs]} per 2020 block group",
                None,
                value=_f(c["spearman"]),
                threshold="outcome, no pass mark (plan §5.6)",
                note=f"top {TOP_SHARE:.0%}: {h['hit']} hits, {h['false_alarm']} false alarms, "
                f"{h['miss']} misses of {h['units']} block groups; lift {_f(h['lift'])}",
                unit="rho",
            )
        )
    rad = res["radius"]
    if rad.get("not_run"):
        out.append(
            Check(
                "radius", "Rain loss at 0, 5, 10 m", None, threshold="not run", note=rad["not_run"]
            )
        )
    else:
        for key in ("high|claims", "high|r311_both"):
            row = rad["table"][key]
            out.append(
                Check(
                    f"radius_{key.replace('|', '_')}",
                    f"Radius with the highest rank agreement ({key}); information, not a retuning",
                    None,
                    value={r: _f(row[r]["spearman"]) for r in ("0m", "5m", "10m")},
                    threshold="outcome, no pass mark; 10 m stays the stated placeholder",
                    note=f"best {row['best_rho_radius']}",
                    unit="rho",
                )
            )
    for obs in ("claims", "r311_both"):
        t = res["tiers"]["table"][obs]
        out.append(
            Check(
                f"tiers_{obs}",
                f"Study-area block groups: rank agreement with {obs} of the detailed tier and of "
                "the screening tier (high) over the same buildings",
                None,
                value={
                    "detailed": _f(t["detailed"]["spearman"]),
                    "screening_high": _f(t["screening_high"]["spearman"]),
                },
                threshold="outcome, no pass mark",
                note=f"difference {_f(t['detailed_minus_high']['difference'])}, 95% bootstrap "
                f"[{_f(t['detailed_minus_high']['low'])}, {_f(t['detailed_minus_high']['high'])}]",
                unit="rho",
            )
        )
    s = res["sandy"]["release"]
    out.append(
        Check(
            "sandy_storm_tide_inside_zone",
            "Share of buildings with a storm-tide loss figure whose point lies in the Sandy zone",
            None,
            value=_f(s["share_inside"]),
            threshold="outcome, no pass mark",
            note=f"{s['with_storm_tide_inside_zone']:,} of {s['with_storm_tide']:,}",
            unit="share",
        )
    )
    z = res["sandy"].get("zone_buildings")
    if z:
        out.append(
            Check(
                "sandy_zone_without_figure",
                "Share of buildings in the Sandy zone without a storm-tide figure",
                None,
                value=_f(z["share_without"]),
                threshold="outcome, no pass mark",
                note=f"{z['without_storm_tide']:,} of {z['inside_zone']:,}",
                unit="share",
            )
        )
    return out


def _jsonable(x: Any) -> Any:
    return json.loads(json.dumps(x, default=lambda v: _f(v) if np.isscalar(v) else str(v)))


def numbers_of(res: dict[str, Any]) -> dict[str, Any]:
    from flood_lab.checks import v_plausibility as vp

    keep = (
        "limits",
        "block_groups",
        "claims",
        "r311",
        "observed_columns",
        "rain",
        "reference",
        "rain_vs_reference",
        "rain_any_loss",
        "radius",
        "tiers",
        "sandy",
        "timing_s",
    )
    meta = res["meta"]
    return _jsonable(
        {
            "release": meta.get("release"),
            "release_commit": meta.get("commit"),
            "checker_commit": vp._commit(),
            **{k: res[k] for k in keep},
        }
    )


def build_record(res: dict[str, Any], release_dir: Path, root: Path) -> Record:
    meta = res["meta"]
    inputs = []
    for name in (TABLE, META, CARD):
        p = release_dir / name
        if p.is_file():
            inputs.append(
                Input(
                    f"{meta.get('release', release_dir.name)}/{name}",
                    sha256_file(p),
                    p.stat().st_size,
                )
            )
    for q in sorted(root.rglob("query.json")):
        inputs.append(Input(str(q.relative_to(root.parent)), sha256_file(q), q.stat().st_size))
    params = [
        Parameter("claims_first_day", CLAIMS_FIRST, "P", "brief of stage B4"),
        Parameter("sandy_window", list(SANDY), "P", "brief of stage B4"),
        Parameter("top_share", TOP_SHARE, "P", "brief of stage B4 (top quintile)"),
        Parameter(
            "storms_311",
            {k: list(v) for k, v in STORMS_311.items()},
            "I",
            "F5 CH-24 windows (storm days and one day after)",
        ),
        Parameter(
            "bg_2010_to_2020", "representative point of the 2010 block group", "P", "this stage"
        ),
        Parameter(
            "unit",
            "2020 block group with at least one building of the page's table",
            "P",
            "this stage",
        ),
        Parameter("bootstrap_resamples", BOOT_N, "P", "this stage"),
        Parameter(
            "study_area_rule",
            "block group representative point in the study area",
            "P",
            "sources.nfip statement step 4",
        ),
    ]
    tables = {
        "rain": [
            {
                "end": k.split("|")[0],
                "observed": k.split("|")[1],
                "spearman": v["spearman"],
                "per_building_spearman": v["per_building_spearman"],
                **{f"hm_{a}": b for a, b in v["hit_miss"].items()},
            }
            for k, v in res["rain"].items()
        ],
    }
    return Record(
        id=RECORD_ID,
        stage=STAGE,
        title=f"Outcomes analysis of the citywide flood release {meta.get('release', '')} (B4)",
        inputs=inputs,
        parameters=params,
        numbers=numbers_of(res),
        tables=_jsonable(tables),
        checks=checks(res),
        notes=[
            "No retuning: a disagreement is reported and explained, never fitted away (plan §5.6).",
            "The radius and tier comparisons are information for Yuri; the release's defaults "
            "stay.",
            *[f"Limit ({k}): {v}" for k, v in LIMITS.items()],
            "The judgement is Yuri's.",
        ],
    )


def markdown(res: dict[str, Any]) -> str:
    lines = [
        f"# B4 outcomes analysis of {res['meta'].get('release')}",
        "",
        f"Generated by `python -m flood_lab.checks.v_outcomes`; record `{RECORD_ID}.json`.",
        "",
        "| Modelled | Observed | rho | rho per building | top | hits | false alarms | misses "
        "| lift |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for k, v in res["rain"].items():
        end, obs = k.split("|")
        h = v["hit_miss"]
        lines.append(
            f"| rain {end} | {obs} | {_rho(v['spearman'])} | {_rho(v['per_building_spearman'])} "
            f"| {h['top']} | {h['hit']} | {h['false_alarm']} | {h['miss']} | {_rho(h['lift'])} |"
        )
    return "\n".join(lines) + "\n"


def write_outputs(res: dict[str, Any], out: Path) -> None:
    ut = res["unit_table"]
    write_text_atomic(out / "block_groups.csv", ut.reset_index().to_csv(index=False))
    g = res["bg2020"][["GEOID", "geometry"]].rename(columns={"GEOID": "bg2020"})
    g = g.merge(ut.reset_index(), on="bg2020", how="inner")
    write_text_atomic(out / "block_groups.geojson", g.to_json(drop_id=True))
    write_text_atomic(out / MD_NAME, markdown(res))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--release", type=Path, required=True, help="release folder")
    ap.add_argument("--downloads", type=Path, default=DOWNLOADS, help="B4's download folder")
    ap.add_argument("--fetch", action="store_true", help="fetch what is not cached yet")
    ap.add_argument(
        "--last-day",
        default=date.today().isoformat(),
        help="last day of loss asked of OpenFEMA when fetching (default today)",
    )
    ap.add_argument("--out", type=Path, default=OUT, help="folder for CSVs and the summary")
    ap.add_argument("--records", type=Path, default=paths.RECORDS, help="folder for the record")
    ap.add_argument(
        "--maps-cache",
        type=Path,
        default=None,
        help="flood cache with the City's "
        "stormwater flood maps (for the radius); default: the flood cache",
    )
    ap.add_argument(
        "--bes-cache",
        type=Path,
        default=None,
        help="flood cache with the page's citywide building table; default: the flood cache",
    )
    ap.add_argument("--fetch-only", action="store_true", help="fetch and stop")
    args = ap.parse_args(argv)
    from flood_lab import cache

    if args.fetch or args.fetch_only:
        print(json.dumps(fetch_all(args.downloads, args.last_day), indent=1))
        if args.fetch_only:
            return 0
    res = run(
        args.release,
        args.downloads,
        args.maps_cache or cache.root(),
        args.bes_cache or cache.root(),
    )
    write_outputs(res, args.out)
    record = build_record(res, args.release, args.downloads)
    path = record.write(args.records)
    print(json.dumps(record.numbers, indent=1)[:60000])
    print(f"record {path}\nfolder {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
