"""Reading the game's texts about ships and equipment.

The game has no fields for armour, damage and so on, only lines of text
("Cargo Capacity: 34 cu"), and lists what an item needs in a table whose shape
varies (api-findings patterns 20 and 21). Both are read here when asked for,
so a correction needs no change to stored data.
"""

from __future__ import annotations

import re
from typing import Any

# "Turbo Top Speed: 210 m/s". Short on both sides, so a sentence of the story
# that happens to have a colon is not taken for a statistic.
STAT = re.compile(r"^([A-Z][A-Za-z0-9 ./()&'-]{0,30}): (\S.{0,60})$")
# "210 m/s", "0.4s", "180%", "4,200 kg", and "8300/8300": armour left of its most.
VALUE = re.compile(r"^([\d,]+(?:\.\d+)?)(?:/[\d,.]+)? ?([^\d\s,]*(?: ?[A-Za-z]+)?)$")
WORDS_ONLY = {"Weapons"}  # "2 Small" is a list of ports, not an amount


def _stat(line: str) -> dict | None:
    m = STAT.match(line)
    if m is None:
        return None
    label, value = m.groups()
    out = {"label": label, "text": value, "number": None, "unit": None}
    v = None if label in WORDS_ONLY else VALUE.match(value)
    if v is not None:
        out["number"] = float(v[1].replace(",", ""))
        out["unit"] = v[2] or None
    return out


def _read(text: str | None) -> tuple[list[dict], str | None]:
    stats: list[dict] = []
    story: list[str] = []
    for block in re.split(r"\n\s*\n", (text or "").strip()):
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        read = [_stat(line) for line in lines]
        if any(read):
            # A line that is no "label: value" stays, as the game shows it.
            stats += [
                s or {"label": None, "text": line, "number": None, "unit": None}
                for s, line in zip(read, lines, strict=True)
            ]
        elif lines:
            story.append("\n".join(lines))
    return stats, "\n\n".join(story) or None


def read_texts(extended: str | None, long: str | None) -> tuple[list[dict], str | None]:
    """Statistics and story. For equipment the long text has more statistics
    (Auto Aim); for ships it is the story alone."""
    a, b = _read(extended), _read(long)
    stats = b[0] if len(b[0]) > len(a[0]) else a[0]
    return stats, a[1] or b[1]


def _entries(value: Any) -> list[tuple[str, Any]]:
    """Lua's {[1]=x, [2]=y} arrives as a list, {[9]=x} as an object."""
    if isinstance(value, dict):
        return list(value.items())
    if isinstance(value, list):
        return [(str(i), v) for i, v in enumerate(value, 1)]
    return []


def _least(value: Any) -> int | None:
    """The minimum in [49151], or in a plain number."""
    while isinstance(value, list) and value:
        value = value[0]
    return value if isinstance(value, int) else None


def requirements(needed_levels: list, prereqs: Any, station_faction: int | None) -> dict:
    """What an offer asks for: licences, standings (raw minimum) and missions."""
    p = prereqs if isinstance(prereqs, dict) else {}
    standings = [
        (int(fid), least)
        for fid, v in _entries(p.get("factionstanding"))
        if (least := _least(v)) is not None
    ]
    local = _least(p.get("localstanding"))
    if local is not None:
        standings.append((station_faction, local))
    missions = []
    for key, v in _entries(p.get("accomplishments")):
        # ["masterprospector"], or {"mentor": 3} with a level.
        missions.append((v, None) if isinstance(v, str) else (key, _least(v)))
    return {
        "licences": [(i, n) for i, n in enumerate(needed_levels, 1) if n],
        "standings": standings,
        "missions": missions,
    }
