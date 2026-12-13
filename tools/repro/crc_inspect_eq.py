"""crc-sdk 1.2.0: share of CRCOpen().inspect() spent in crc_framework Measurement.__eq__.

Measurement.__eq__ (crc_framework/_measurement.py:672) serialises both sides to canonical JSON on
every comparison. This times inspect() as shipped, then with a test-only __eq__ that remembers
each object's canonical text (Measurement is immutable: __slots__, __setattr__ refuses), and
counts how many comparisons were of an object with itself. Offline, from a cached release.

    uv run --project <crc-lab> python -I crc_inspect_eq.py <input dir> [--patched-first]
"""

import sys
import time
from importlib.metadata import version
from pathlib import Path

import crc_framework._measurement as m
from crc_sdk import Cache, CRCOpen, Runtime

IN = Path(sys.argv[1])
runtime = Runtime(cache=Cache.offline(IN / "crc-open-release"))
print(f"crc-sdk {version('crc-sdk')}, crc-framework {version('crc-framework')}")

stats = {"calls": 0, "same": 0}
original = m.Measurement.__eq__


def counting(self, other):
    stats["calls"] += 1
    stats["same"] += self is other
    return original(self, other)


texts: dict[int, tuple[object, str]] = {}


def text(obj):
    hit = texts.get(id(obj))
    if hit is None or hit[0] is not obj:
        hit = (obj, m._dumps(obj._document()))
        texts[id(obj)] = hit
    return hit[1]


def cached(self, other):
    return isinstance(other, m.Measurement) and (self is other or text(self) == text(other))


def timed(label):
    results = []
    for i in range(3):
        t = time.perf_counter()
        inspection = CRCOpen().inspect(runtime=runtime)
        results.append(inspection)
        print(f"{label} call {i + 1}: {time.perf_counter() - t:.2f} s")
    return results[-1]


if "--patched-first" in sys.argv:
    # Fresh process: the test-only __eq__ from the first call, for a cold comparison.
    m.Measurement.__eq__ = cached
    timed("inspect() with remembered canonical text (test only), from a fresh process")
    sys.exit(0)
timed("inspect() as shipped")
m.Measurement.__eq__ = counting
stats.update(calls=0, same=0)
base = CRCOpen().inspect(runtime=runtime)
print(f"Measurement.__eq__ calls in one inspect(): {stats['calls']}, of an object with itself: {stats['same']}")
m.Measurement.__eq__ = cached
patched = timed("inspect() with remembered canonical text (test only)")
print(f"same series as shipped: {base.series == patched.series}; series: {len(base.series)}")
