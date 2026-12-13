"""GHCNh: an annual maximum of 61.0 degC passes crc-sdk's quality and range rules (USW00000230, 2016).

crc-sdk keeps a GHCNh temperature whose quality code is accepted and which lies within -93.2 to
61.8 degC (crc_sdk/_observed_decoders.py:422-433 at v1.2.0). The WMO world record is 56.7 degC.
This reads one station-year through crc-sdk (annual maximum with Coverage.minimum_fraction(0.9),
then the quality-filtered hourly observations), and prints NOAA's codes for the reports above
56.7 degC from NOAA's own file (about 1.1 MB, checked against crc-sdk's recorded SHA-256).

    uv run python -I crc_043_ghcnh_61c.py [CACHE_DIR]     # default: a new temporary folder
"""

import hashlib
import sys
import tempfile
import time
import urllib.request
from importlib.metadata import version
from pathlib import Path

import pyarrow.parquet as pq
from crc_sdk import Cache, Coverage, GHCNh, Period, Runtime

STATION, YEAR, RECORD = "USW00000230", 2016, 56.7
cache = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="crc043-"))
runtime = Runtime(cache=Cache.reuse(cache))
print(f"crc-sdk {version('crc-sdk')}, crc-framework {version('crc-framework')}; cache {cache}")


def read(recipe):
    for attempt in range(3):
        try:
            return recipe.read(runtime=runtime)
        except OSError as error:  # NOAA reset or timeout
            if attempt == 2:
                print(f"COULD NOT RUN: NOAA did not answer: {error}")
                sys.exit(2)
            time.sleep(5 * (attempt + 1))


where = {"stations": [STATION], "time": Period.window(YEAR, YEAR)}
indicator = GHCNh.Indicator.ANNUAL_MAXIMUM_DAILY_MAXIMUM_TEMPERATURE
annual = read(GHCNh(indicator=indicator, coverage=Coverage.minimum_fraction(0.9)).select(**where))
print(f"\n== GHCNh(indicator={indicator.name}, coverage=Coverage.minimum_fraction(0.9))")
for row in annual.table.select(["station_id", "time", "value", "failure"]).to_pylist():
    print(f"  {row}")
print(f"  diagnostics: {sorted({d.code for d in annual.report.diagnostics}) or 'none'}")

hourly = read(GHCNh().observations().select(**where)).table
kept = [r for r in hourly.select(["time", "value"]).to_pylist() if (r["value"] or -999) > RECORD]
print(f"\n== GHCNh().observations(): {hourly.num_rows} reports; kept with a value above {RECORD} degC: {len(kept)}")
for row in sorted(kept, key=lambda r: r["time"]):
    print(f"  {row['time']}  {row['value']:.1f}")

name = f"GHCNh_{STATION}_{YEAR}.parquet"
resources = [r for r in annual.metadata.source.resources if r.uri.split("#")[0].endswith(name)]
resource = resources[0]
local = Path(tempfile.mkdtemp(prefix="crc043-noaa-")) / name
urllib.request.urlretrieve(resource.uri.split("#")[0], local)
digest = "sha256:" + hashlib.sha256(local.read_bytes()).hexdigest()
print(f"\n== NOAA's file {resource.uri}")
print(f"  sha256 recorded by crc-sdk {resource.sha256[:23]}..., of this download {digest[:23]}...: "
      f"{'same' if digest == resource.sha256 else 'DIFFERENT'}")
columns = ["DATE", "temperature", "temperature_Quality_Code", "temperature_Source_Code",
           "dew_point_temperature"]
noaa = [r for r in pq.read_table(local, columns=columns).to_pylist()
        if r["temperature"] is not None and r["temperature"] > RECORD]
print(f"  reports above {RECORD} degC: {len(noaa)}  (DATE, temperature, quality code, source code, dew point)")
for r in sorted(noaa, key=lambda r: r["DATE"]):
    print(f"  {r['DATE']}  {r['temperature']:5.1f}  q={r['temperature_Quality_Code']!s:2} "
          f"src={r['temperature_Source_Code']!s:4} dew={r['dew_point_temperature']}")

maximum = max((row["value"] for row in annual.table.to_pylist() if row["value"] is not None), default=None)
print(f"\nobserved: annual maximum {maximum} degC; world record {RECORD} degC")
print("REPRODUCED" if maximum is not None and maximum > RECORD else "NOT REPRODUCED")
