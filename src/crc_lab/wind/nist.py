"""W5 check: NIST's standardized extreme wind speed database, one Excel file per station.

Page: https://www.itl.nist.gov/div898/winds/NIST_TN/final_qc_data.htm ("Stations in Non-Special
Wind Regions", about 1,180 files ``station_matrix_<USAF>.xlsx``). Each file states the station's
ASOS commissioning and sonic-anemometer dates, anemometer heights, and every peak with its raw
speed (kt), standardized speed (3-s gust, 10 m, open terrain; mph), and the flags thunderstorm,
non-thunderstorm, independent, and annual maximum (T, NT, ALL).

Report 7a found only three Texas stations on the database's older page; this page lists many more,
including stations in the focus box. Read with the standard library (the files are Office Open
XML: a zip of XML parts), so no spreadsheet package is needed.
"""

from __future__ import annotations

import csv
import datetime as dt
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

from crc_lab.wind.ghcnh import fetch
from lab_common.io import write_json_atomic

PAGE = "https://www.itl.nist.gov/div898/winds/NIST_TN/final_qc_data.htm"
FILE = "https://www.itl.nist.gov/div898/winds/NIST_TN/Final_QC_Data/station_matrix_{usaf}.xlsx"
ISD_HISTORY = "https://www.ncei.noaa.gov/pub/data/noaa/isd-history.csv"
MPH_MS = 0.44704
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
_EXCEL_EPOCH = dt.datetime(1899, 12, 30)
COLUMNS = (
    "time",
    "raw_kt",
    "std_mph",
    "direction_deg",
    "NT",
    "NT_independent",
    "T",
    "T_independent",
    "all_independent",
    "tropical",
    "annual_max_NT",
    "annual_max_T",
    "annual_max_ALL",
)


@dataclass
class NistStation:
    usaf: str
    header: dict[str, str] = field(default_factory=dict)
    header_values: dict[str, list[float]] = field(default_factory=dict)
    rows: list[dict[str, Any]] = field(default_factory=list)

    def date(self, key: str) -> dt.date | None:
        text = self.header.get(key, "")
        match = re.search(r"(\d{2}-[A-Za-z]{3}-\d{4})", text)
        return dt.datetime.strptime(match.group(1), "%d-%b-%Y").date() if match else None

    def height_m(self, when: dt.date) -> float | None:
        """Anemometer height at a date, from the header's change dates and heights (ft)."""
        dates = self.header_values.get("Anemometer Height Change Dates", [])
        heights = self.header_values.get("Anemometer Heights (ft)", [])
        current = None
        for serial, feet in zip(dates, heights, strict=False):
            if (_EXCEL_EPOCH + dt.timedelta(days=serial)).date() <= when:
                current = feet * 0.3048
        return current

    def annual_maxima(self, cls: str) -> dict[int, float]:
        """Year -> standardized annual maximum (m/s) of class T, NT or ALL."""
        flag = f"annual_max_{cls}"
        return {r["time"].year: r["std_mph"] * MPH_MS for r in self.rows if r.get(flag) == 1}


def _cell_index(ref: str) -> int:
    letters = re.match(r"[A-Z]+", ref).group(0)  # type: ignore[union-attr]
    index = 0
    for ch in letters:
        index = index * 26 + (ord(ch) - 64)
    return index - 1


def read_xlsx(path: Path, usaf: str) -> NistStation:
    with zipfile.ZipFile(path) as archive:
        strings = [
            "".join(t.text or "" for t in si.iter(f"{{{_NS['m']}}}t"))
            for si in ElementTree.fromstring(archive.read("xl/sharedStrings.xml")).findall(
                "m:si", _NS
            )
        ]
        sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    station = NistStation(usaf=usaf)
    for row in sheet.find("m:sheetData", _NS):  # type: ignore[union-attr]
        cells: dict[int, Any] = {}
        for c in row.findall("m:c", _NS):
            v = c.find("m:v", _NS)
            if v is None or v.text is None:
                continue
            cells[_cell_index(c.get("r", "A"))] = (
                strings[int(v.text)] if c.get("t") == "s" else float(v.text)
            )
        first = cells.get(0)
        if isinstance(first, str):
            if ":" in first:
                key, _, value = first.partition(":")
                station.header[key.strip()] = value.strip()
                station.header_values[key.strip()] = [
                    v for i, v in sorted(cells.items()) if i > 0 and isinstance(v, float)
                ]
            continue
        if isinstance(first, float) and len(cells) >= 4:
            record = {"time": _EXCEL_EPOCH + dt.timedelta(days=first)}
            for i, name in enumerate(COLUMNS[1:], start=1):
                value = cells.get(i)
                record[name] = (
                    int(value) if name not in ("std_mph",) and value is not None else value
                )
            station.rows.append(record)
    return station


def usaf_for(history: Path, wban: str) -> str | None:
    """USAF id of a WBAN station from NOAA's ISD history (the most recent row wins)."""
    best = None
    with history.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["WBAN"] == wban and row["USAF"] != "999999":
                if best is None or row["END"] > best["END"]:
                    best = row
    return best["USAF"] if best else None


def fetch_station(cache: Path, usaf: str) -> NistStation | None:
    cache.mkdir(parents=True, exist_ok=True)
    path = cache / f"station_matrix_{usaf}.xlsx"
    sidecar = path.with_suffix(".json")
    if not sidecar.exists():
        tmp = path.with_suffix(".part")
        record = fetch(FILE.format(usaf=usaf), tmp)
        if not record["missing"] and tmp.read_bytes()[:2] != b"PK":
            record["missing"] = True  # the site answers an unknown station with an HTML page
            record["note"] = "answer was not a spreadsheet (HTML page)"
        if record["missing"]:
            tmp.unlink(missing_ok=True)
        else:
            tmp.replace(path)
        write_json_atomic(sidecar, record, indent=1)
    if not path.exists():
        return None
    return read_xlsx(path, usaf)


def isd_history(cache: Path) -> Path:
    path = cache / "isd-history.csv"
    if not path.exists():
        cache.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        record = fetch(ISD_HISTORY, tmp)
        tmp.replace(path)
        write_json_atomic(path.with_suffix(".json"), record, indent=1)
    return path
