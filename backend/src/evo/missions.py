"""Reading the texts of the Mission Board (docs/specs/entity-data.md, Missions)."""

from __future__ import annotations

import re
from datetime import datetime, timedelta

from evo import ids

_ICON = re.compile(r"icon_mission_([a-z]+)", re.IGNORECASE)
_COUNTDOWN = re.compile(r"\s*\(\d+(?::\d\d)+\)")
_SECTOR = re.compile(r"^(?P<system>.+) (?P<grid>[A-P]-\d{1,2})$")


# Convoys and battles come and go all day, and a station's board only shows
# some of them. Nobody may look at that board again, so an offer not seen for
# this long counts as finished. An educated guess: on 2026-12-30 convoys were
# offered for between 4 minutes and over 13 hours.
SHORT_LIVED_HOURS = 24
_CONVOY = "Escort"
_SHORT_LIVED = re.compile(rf"^{_CONVOY}$|Skirmish$|Border Engagement")
# On the board without a place, though no station offers them.
_NO_STATION = re.compile(rf"^{_CONVOY}$|^Race\b")


def has_no_station(name: str) -> bool:
    return _NO_STATION.search(name) is not None


def offer_end(
    name: str, last_seen_at: datetime, gone_at: datetime | None, now: datetime
) -> datetime | None:
    """When an offer ended: the board told, or it has not been seen for too long."""
    if gone_at is None and _SHORT_LIVED.search(name):
        limit = last_seen_at + timedelta(hours=SHORT_LIVED_HOURS)
        return limit if limit <= now else None
    return gone_at


def mission_type(icon: str | None) -> str | None:
    """The game's own category, from the icon: "images/icon_mission_combat.dds"."""
    m = _ICON.search(icon or "")
    return m.group(1).lower() if m else None


def offer_text(description: str | None) -> str:
    """The description without its countdown ("(59:52)"), which changes every second."""
    return _COUNTDOWN.sub("", description or "").strip()


def read_place(place: str | None, systems: dict[str, int]) -> tuple[str | None, int | None]:
    """A board's place, "Odia Mining\\nOdia C-2", as station name and sector ID."""
    lines = [x.strip() for x in (place or "").splitlines() if x.strip()]
    if not lines:
        return None, None
    m = _SECTOR.match(lines[-1])
    system_id = systems.get(m["system"].lower()) if m else None
    name = lines[0] if len(lines) > 1 else None
    if system_id is None:
        return name, None
    try:
        return name, ids.sector_id(system_id, *ids.parse_grid(m["grid"]))
    except ValueError:
        return name, None
