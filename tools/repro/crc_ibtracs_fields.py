"""IBTrACS on crc-sdk 1.2.0: which of NOAA's columns reach the result?

crc-sdk 0.11.2's IBTrACSPlan kept NOAA's columns ("Values retain NOAA's original column names",
crc_sdk/workflows/ibtracs.py at v0.11.2). 1.2.0's IBTrACS(agency=...) returns observation rows.
This prints the result's columns and variables, the provider's inspection, and the header of the
NOAA file crc-sdk itself acquired, to show which source columns are not carried.

Reads offline from an existing crc-sdk 1.2.0 cache (no download):
    uv run --project <crc-lab> python -I crc_ibtracs_fields.py CACHE_DIR
"""

import csv
import sys
from importlib.metadata import version
from pathlib import Path

import pyarrow.compute as pc
from crc_sdk import Cache, IBTrACS, Runtime

if len(sys.argv) < 2:
    sys.exit("usage: crc_ibtracs_fields.py CACHE_DIR  (a crc-sdk 1.2.0 cache holding NOAA's IBTrACS CSV)")
CACHE = Path(sys.argv[1])

print(f"crc-sdk {version('crc-sdk')}, crc-framework {version('crc-framework')}")
print(f"cache (offline): {CACHE}")
runtime = Runtime(cache=Cache.offline(CACHE))

provider = IBTrACS(agency=IBTrACS.Agency.USA)
inspection = provider.inspect(runtime=runtime)
print("\n== inspect()")
print(str(inspection)[:1500])

print("\n== read(limit=...) columns")
read = provider.read(limit=20000, runtime=runtime)
table = read.table
print(table.schema.names)
print("variable_id values:", sorted(pc.unique(table["variable_id"]).to_pylist()))
print("example row:", {k: v for k, v in table.slice(0, 1).to_pylist()[0].items()})

# The NOAA file as crc-sdk acquired it (content-addressed object in the cache).
objects = sorted(CACHE.rglob("source-objects-1.0/*"))
src = next((p for p in objects if p.is_file() and p.stat().st_size > 100_000_000), None)
print("\n== NOAA file in crc-sdk's cache:", src)
if src is not None:
    with src.open(newline="", encoding="utf-8-sig") as handle:
        header = next(csv.reader(handle))
    print(f"NOAA columns: {len(header)}")
    wanted = [
        "NAME", "SEASON", "NATURE", "BASIN", "USA_SSHS", "USA_RMW", "USA_ROCI",
        "USA_R34_NE", "USA_R50_NE", "USA_R64_NE", "DIST2LAND", "STORM_SPEED",
    ]
    for column in wanted:
        print(f"  {column:12s} in NOAA file: {column in header}")
    present = set(table.schema.names)
    lost = [c for c in wanted if c in header and c not in present]
    print(f"\nobserved: result has {len(table.schema.names)} columns and variables "
          f"{sorted(pc.unique(table['variable_id']).to_pylist())}; "
          f"{len(lost)} of {len(wanted)} listed NOAA columns are not in the result")
    print("REPRODUCED" if lost else "NOT REPRODUCED")
