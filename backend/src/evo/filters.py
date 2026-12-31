"""Shared filters: set once, used by every page and every in-game command.

One set per character, kept in the preferences table (migration 0005). A
character with no row uses the defaults. Every analysis answer applies the
stored filters; a request can override single filters for that answer, or
turn them all off (docs/specs/shared-filters.md, decision 0016).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncConnection

from evo import config, ids
from evo.analysis import routes
from evo.db.schema import preferences

SPACES: tuple[str, ...] = routes.SPACES
ITEM_TYPES = ("trade_goods", "ores", "gear")
DEFAULT_ITEM_TYPES = ("trade_goods", "ores")
DEFAULT_MAX_AGE_DAYS = 7.0

Space = Literal["Itani", "Serco", "UIT", "Grayspace"]
ItemType = Literal["trade_goods", "ores", "gear"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


def _in_order(values: list[str], order: tuple[str, ...]) -> list[str]:
    return [v for v in order if v in values]


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for v in values:
        if v.lower() not in seen:
            seen.add(v.lower())
            out.append(v)
    return out


class Filters(BaseModel):
    """The shared filters. Every field has a default, so {} is valid."""

    model_config = ConfigDict(extra="forbid")

    max_systems: int | None = Field(
        None, ge=0, le=99, description="Only stations within this many systems of you"
    )
    max_jumps: int | None = Field(
        None,
        ge=0,
        le=999,
        description="Only routes whose stations are at most this many jumps apart",
    )
    max_price_age_days: float = Field(
        DEFAULT_MAX_AGE_DAYS, gt=0, description="Ignore prices older than this"
    )
    item_types: list[ItemType] = Field(
        default_factory=lambda: list(DEFAULT_ITEM_TYPES),
        min_length=1,
        description="Kinds of goods that count: trade_goods, ores, gear",
    )
    spaces: list[Space] = Field(
        default_factory=lambda: list(SPACES),
        min_length=1,
        description="Spaces a station you trade at may be in",
    )
    exclude_systems: list[Name] = Field(default_factory=list, max_length=200)
    exclude_stations: list[Name] = Field(default_factory=list, max_length=200)
    exclude_items: list[Name] = Field(default_factory=list, max_length=500)

    @field_validator("item_types")
    @classmethod
    def _item_order(cls, v: list[str]) -> list[str]:
        return _in_order(v, ITEM_TYPES)

    @field_validator("spaces")
    @classmethod
    def _space_order(cls, v: list[str]) -> list[str]:
        return _in_order(v, SPACES)

    @field_validator("exclude_systems", "exclude_stations", "exclude_items")
    @classmethod
    def _dedupe(cls, v: list[str]) -> list[str]:
        return _unique(v)


DEFAULTS = Filters()
# filters=none: every type, every space, no range; prices still go stale.
NO_FILTERS = Filters(item_types=list(ITEM_TYPES))


class UnknownNames(ValueError):
    """Excluded systems, stations or items that match nothing known."""


def canonical(filters: Filters, names) -> Filters:
    """The filters with every excluded name spelled as the game spells it.

    Systems match by name; stations by name, by location ("Latos M-7") or by
    station ID; items by name or item type ID. Case does not matter. Raises
    UnknownNames listing what matched nothing. names is an evo.data.Names.
    """
    systems = {n.lower(): n for n in names.system_names.values()}
    stations: dict[str, str] = {}
    for st in names.stations.values():
        for key in (st.name, st.label, str(st.station_id)):
            if key:
                stations[key.lower()] = st.name
    items: dict[str, str] = {}
    for it in names.items.values():
        items[it.name.lower()] = it.name
        items[str(it.item_type_id)] = it.name

    unknown: list[str] = []

    def fix(values: list[str], known: dict[str, str], what: str) -> list[str]:
        out = []
        for v in values:
            found = known.get(v.lower())
            if found is None:
                unknown.append(f"no {what} called {v!r}")
            else:
                out.append(found)
        return _unique(out)

    fixed = filters.model_copy(
        update={
            "exclude_systems": fix(filters.exclude_systems, systems, "system"),
            "exclude_stations": fix(filters.exclude_stations, stations, "station"),
            "exclude_items": fix(filters.exclude_items, items, "item"),
        }
    )
    if unknown:
        raise UnknownNames("; ".join(unknown))
    return fixed


# Storage -----------------------------------------------------------------------


async def load(conn: AsyncConnection, char: str | None) -> tuple[Filters, datetime | None]:
    """The character's stored filters and when they were saved, or the defaults."""
    if char is None:
        return DEFAULTS, None
    row = (
        await conn.execute(
            select(preferences.c.filters, preferences.c.updated_at).where(
                preferences.c.char == char
            )
        )
    ).first()
    if row is None:
        return DEFAULTS, None
    # Keys from a newer or older version are dropped; bad values fall back to defaults.
    known = {k: v for k, v in (row.filters or {}).items() if k in Filters.model_fields}
    try:
        return Filters.model_validate(known), row.updated_at
    except ValueError:
        return DEFAULTS, row.updated_at


async def save(conn: AsyncConnection, char: str, filters: Filters) -> datetime:
    """Store the filters and tell open pages (WS /live: {"type": "preferences"}).

    Run inside a transaction: the notice is sent when it commits.
    """
    data = filters.model_dump(mode="json")
    stmt = insert(preferences).values(char=char, filters=data, updated_at=func.now())
    stmt = stmt.on_conflict_do_update(
        index_elements=[preferences.c.char],
        set_={"filters": stmt.excluded.filters, "updated_at": func.now()},
    ).returning(preferences.c.updated_at)
    updated_at = (await conn.execute(stmt)).scalar_one()
    event = {"type": "preferences", "char": char, "ts": updated_at.isoformat()}
    await conn.execute(select(func.pg_notify(config.LIVE_CHANNEL, json.dumps(event))))
    return updated_at


# Applying them -------------------------------------------------------------------


@dataclass
class Scope:
    """The filters for one answer, resolved against the known names."""

    filters: Filters
    char: str | None = None
    off: bool = False
    from_request: list[str] = field(default_factory=list)
    updated_at: datetime | None = None
    excluded_stations: frozenset[int] = frozenset()
    excluded_items: frozenset[int] = frozenset()
    unsafe_stations: frozenset[int] = frozenset()  # set for -s only (data.unsafe_stations)
    goods_type: Callable[[int | None], str] = lambda _i: "trade_goods"

    @property
    def max_age_days(self) -> float:
        return self.filters.max_price_age_days

    @property
    def spaces(self) -> frozenset[str] | None:
        """For RouteParams: None when every space is on."""
        s = frozenset(self.filters.spaces)
        return None if s >= set(SPACES) else s

    def item_ok(self, item_type_id: int | None) -> bool:
        if item_type_id in self.excluded_items:
            return False
        return self.goods_type(item_type_id) in self.filters.item_types

    def station_ok(self, st: routes.Station | None) -> bool:
        if st is None:
            return True
        if st.station_id in self.excluded_stations:
            return False
        return st.space is None or st.space in self.filters.spaces

    def route_params(self, **kw) -> routes.RouteParams:
        """RouteParams with the spaces, exclusions and max_jumps of these filters."""
        kw.setdefault("max_jumps", self.filters.max_jumps)
        return routes.RouteParams(
            spaces=self.spaces,
            exclude_stations=self.excluded_stations,
            unsafe_stations=self.unsafe_stations,
            **kw,
        )

    def describe(self) -> dict[str, Any]:
        """The `filters` part of an answer: what was applied and where it came from."""
        return {
            "char": self.char,
            "off": self.off,
            "applied": self.filters.model_dump(mode="json"),
            "from_request": self.from_request,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


def make_scope(
    stored: Filters,
    names,
    *,
    char: str | None = None,
    updated_at: datetime | None = None,
    off: bool = False,
    **overrides: Any,
) -> Scope:
    """Stored filters (or none) with this request's overrides on top.

    overrides use the Filters field names; None means "not given". Raises
    pydantic's ValidationError for a bad override.
    """
    given = {k: v for k, v in overrides.items() if v is not None}
    base = NO_FILTERS if off else stored
    filters = Filters.model_validate({**base.model_dump(), **given})

    systems = {n.lower() for n in filters.exclude_systems}
    stations = {n.lower() for n in filters.exclude_stations}
    excluded_stations = frozenset(
        st.station_id
        for st in names.stations.values()
        if st.name.lower() in stations
        or names.system_names.get(ids.split_sector_id(st.sector_id)[0], "").lower() in systems
    )
    items = {n.lower() for n in filters.exclude_items}
    excluded_items = frozenset(
        it.item_type_id for it in names.items.values() if it.name.lower() in items
    )
    return Scope(
        filters=filters,
        char=char,
        off=off,
        from_request=sorted(given),
        updated_at=None if off else updated_at,
        excluded_stations=excluded_stations,
        excluded_items=excluded_items,
        goods_type=names.goods_type,
    )


async def resolve(
    conn: AsyncConnection, names, char: str | None, *, off: bool = False, **overrides: Any
) -> Scope:
    """Load the character's filters and apply this request's overrides."""
    stored, updated_at = await load(conn, char)
    return make_scope(stored, names, char=char, updated_at=updated_at, off=off, **overrides)


def with_spaces(base: list[str], *, grayspace: bool | None, serco: bool | None) -> list[str]:
    """Spaces after the old allow_grayspace / allow_serco switches (0.5 plugins,
    the 0.6 web UI): True adds the space, False takes it out."""
    out = set(base)
    for space, on in (("Grayspace", grayspace), ("Serco", serco)):
        if on is True:
            out.add(space)
        elif on is False:
            out.discard(space)
    return _in_order(list(out), SPACES)


# Changing one filter from a command (/evo set <filter> <value>) -------------------

FILTER_NAMES = tuple(Filters.model_fields)
_CLEAR = {"any", "none", "all", "off", "-", ""}
_TYPE_WORDS = {
    "tg": "trade_goods",
    "trade_goods": "trade_goods",
    "trade": "trade_goods",
    "or": "ores",
    "ore": "ores",
    "ores": "ores",
    "gear": "gear",
}
SAFE_SPACES = ["Itani", "Serco", "UIT"]


class BadValue(ValueError):
    """A value typed for a filter that cannot be used; the message says why."""


def strip_quotes(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1].strip()
    return v


def _change_list(current: list[str], value: str, word=None) -> list[str]:
    """+x adds, -x removes, none clears, anything else replaces (comma list).
    word maps a typed word to the stored one, or raises BadValue."""
    value = value.strip()
    word = word or (lambda w: w)
    if value.lower() in ("none", "clear"):
        return []
    if value[:1] in "+-" and len(value) > 1:
        names = [word(strip_quotes(v)) for v in value[1:].split(",") if v.strip()]
        if value[0] == "+":
            return current + [n for n in names if n.lower() not in {c.lower() for c in current}]
        drop = {n.lower() for n in names}
        return [c for c in current if c.lower() not in drop]
    return [word(strip_quotes(v)) for v in value.split(",") if v.strip()]


def change(filters: Filters, key: str, value: str) -> Filters:
    """The filters with one of them changed as typed after /evo set.

    Numbers take "any" (or "none") to clear. Lists take a comma list to
    replace, "+name" to add, "-name" to remove and "none" to clear; spaces
    also take "all" and "safe" (every space but Grayspace). Raises BadValue.
    Names are not checked here: canonical() does that.
    """
    key = key.strip().lower()
    if key not in FILTER_NAMES:
        raise BadValue(f"{key} is not a filter. Filters: {', '.join(FILTER_NAMES)}")
    value = strip_quotes(value)
    data = filters.model_dump()
    if key in ("max_systems", "max_jumps"):
        if value.lower() in _CLEAR:
            data[key] = None
        elif value.isdigit():
            data[key] = int(value)
        else:
            raise BadValue(f"{key} takes a whole number, or any")
    elif key == "max_price_age_days":
        try:
            data[key] = float(value)
        except ValueError:
            raise BadValue(f"{key} takes a number of days, such as 7 or 0.5") from None
    elif key == "spaces":
        known = {s.lower(): s for s in SPACES}

        def space(w: str) -> str:
            if w.lower() not in known:
                raise BadValue(f"no space called {w!r}; spaces: {', '.join(SPACES)}")
            return known[w.lower()]

        if value.lower() == "all":
            data[key] = list(SPACES)
        elif value.lower() == "safe":
            data[key] = list(SAFE_SPACES)
        else:
            data[key] = _change_list(filters.spaces, value, space)
        if not data[key]:
            raise BadValue("spaces needs at least one space ticked")
    elif key == "item_types":

        def kind(w: str) -> str:
            if w.lower() not in _TYPE_WORDS:
                raise BadValue(
                    f"no item type called {w!r}; types: trade_goods (tg), ores (or), gear"
                )
            return _TYPE_WORDS[w.lower()]

        data[key] = _change_list(filters.item_types, value, kind)
    else:
        data[key] = _change_list(getattr(filters, key), value)
    try:
        return Filters.model_validate(data)
    except ValueError as exc:
        first = exc.errors()[0] if hasattr(exc, "errors") else None
        raise BadValue(f"{key}: {first['msg'] if first else exc}") from None


def as_text(key: str, value: Any) -> str:
    """One filter's value as the commands show it."""
    if value is None:
        return "any"
    if isinstance(value, list):
        return ", ".join(value) if value else "none"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)
