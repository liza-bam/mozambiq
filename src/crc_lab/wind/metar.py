# ruff: noqa: E501  (long strings and docstrings read better on one line)
"""The parts of a METAR that W.1 needs: peak-wind remarks and thunderstorm marks.

- ``PK WND dddff(f)/(hh)mm``: the highest 5-second wind since the last routine report, reported
  from 25 kt (Lombardo et al. 2009 §2, read at source; checked note #6). Without ``hh`` the
  minute belongs to the report's hour, or to the hour before when it is later than the report's
  minute.
- Thunderstorm marks: ``TS`` in the present weather of the report body (``TS``, ``+TSRA``,
  ``VCTS`` ...), and thunderstorm begin/end times in the remarks (``TSB22E50``, ``TSE1415``), as
  in the NIST database's classification (its page: TSB/TSE, manual weather codes and other TS
  codes, each windowed by 1.5 h).
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

KNOT_MS = 0.514444
_PK = re.compile(r"PK WND (\d{3})(\d{2,3})/(\d{2,4})\b")
_TS_REMARK = re.compile(r"(?<![A-Z])TS((?:[BE]\d{2,4})+)")
_BE = re.compile(r"([BE])(\d{2,4})")
_WX_TS = re.compile(r"^(?:[-+]|VC)?(?:VC)?TS[A-Z]*$")


@dataclass(frozen=True)
class Peak:
    time: dt.datetime
    direction_deg: int
    speed_kt: int

    @property
    def speed_ms(self) -> float:
        return self.speed_kt * KNOT_MS


def _at(report: dt.datetime, digits: str) -> dt.datetime:
    """A remark time (``mm`` or ``hhmm``) placed at or before the report time."""
    if len(digits) == 4:
        hour, minute = int(digits[:2]), int(digits[2:])
        if hour > 23 or minute > 59:
            raise ValueError(digits)
        moment = report.replace(hour=hour, minute=minute, second=0)
        if moment > report:
            moment -= dt.timedelta(days=1)
        return moment
    if len(digits) == 2:
        minute = int(digits)
        if minute > 59:
            raise ValueError(digits)
        moment = report.replace(minute=minute, second=0)
        if moment > report:
            moment -= dt.timedelta(hours=1)
        return moment
    raise ValueError(digits)


def body(text: str) -> str:
    """The report before its remarks."""
    return text.split(" RMK", 1)[0]


def remarks(text: str) -> str:
    parts = text.split(" RMK ", 1)
    return parts[1] if len(parts) == 2 else ""


def peak_wind(text: str, report: dt.datetime) -> Peak | None:
    match = _PK.search(remarks(text))
    if not match:
        return None
    try:
        moment = _at(report, match.group(3))
    except ValueError:
        return None
    return Peak(moment, int(match.group(1)), int(match.group(2)))


def thunder_in_body(text: str) -> bool:
    return any(_WX_TS.match(token) for token in body(text).split()[2:])


#: present-weather codes of a thunderstorm or precipitation (FMH-1 Table 12-6 groups); [D] 2026-12-15
#: blowing dust or sand (DU, SA, as in BLDU, BLSA) and haze (HZ) also count: dry thunderstorm
#: outflow raises them (Lubbock 15 April 2003, Holloman)
WEATHER_CODES = tuple("TS RA SN GR GS DZ PL UP SH FC DS SS DU SA HZ".split())


def weather_in_body(text: str) -> bool:
    """The report body names a thunderstorm, precipitation, a funnel cloud, dust, sand or haze."""
    return any(code in token for token in body(text).split()[2:] for code in WEATHER_CODES)


#: [D] 2026-12-15: a begin or end time of a thunderstorm or of rain in the remarks (FMH-1 12.7.1.e:
#: ``TSB45``, ``RAB0355E20``, ``SHRAE39``) shows weather at the station since the last routine report,
#: even when the body names none (Lubbock 22 April 2001: ``TSE45RAB0355E20``)
_WX_REMARK = re.compile(r"(?<![A-Z])(?:TS|(?:TS|SH|FZ)?RA)(?:[BE]\d{2,4})+")


def weather_in_remarks(text: str) -> bool:
    """The remarks give a begin or end time of a thunderstorm or of rain."""
    return bool(_WX_REMARK.search(remarks(text)))


def weather_named(text: str) -> bool:
    """The report names weather: in the body (``weather_in_body``) or as a begin or end time in the remarks."""
    return weather_in_body(text) or weather_in_remarks(text)


def thunder_times(text: str, report: dt.datetime) -> list[dt.datetime]:
    """Begin and end times of thunderstorms written in the remarks."""
    times = []
    for group in _TS_REMARK.finditer(remarks(text)):
        for _, digits in _BE.findall(group.group(1)):
            try:
                times.append(_at(report, digits))
            except ValueError:
                continue
    return times


def thunder_in_codes(pres_wx: str | None) -> bool:
    """GHCNh present-weather columns (``MW1:TS:95``, ``AU1:VCTS``, ``AW1:TS:90``) name a thunderstorm."""
    return bool(pres_wx) and any(
        "TS" in token.split(":")[1] for token in pres_wx.split() if token.count(":") >= 1
    )
