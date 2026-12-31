"""Loading data for answers: shared by the API and the in-game queries.

Both read the same tables through these functions, so the browser, /docs
and the /evo commands give the same numbers (docs/specs/web-ui.md).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import and_, desc, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncConnection

from evo import config, ids, ships
from evo import gear as gear_texts
from evo import missions as mission_texts
from evo.analysis import markets, routes
from evo.db.schema import (
    character_achievements,
    character_licences,
    character_standings,
    characters,
    commodities,
    crystal_changes,
    factions,
    gear,
    gear_offers,
    gear_prices,
    inventory_items,
    inventory_snapshots,
    latest_prices,
    mission_offers,
    missions,
    raw_events,
    sector_links,
    stations,
    system_links,
    systems,
    transactions,
)


class UnknownItem(LookupError):
    """An item name that matches no commodity with a known item type."""


class Names:
    """Station and item names, loaded once per request."""

    def __init__(self, conn: AsyncConnection):
        self.conn = conn
        self.stations: dict[int, routes.Station] = {}
        self.items: dict[int, routes.Item] = {}
        self.item_ids: dict[str, int] = {}
        self.system_names: dict[int, str] = {}
        self.item_class: dict[int, str | None] = {}
        # Goods a station sells as cargo. Ships, weapons and equipment only ever
        # appear in a station's sellable list, so their rows have no class
        # (not in the seed list) and no volume (never station merch).
        self.trade_goods: set[int] = set()

    async def load(self) -> Names:
        system_rows = (await self.conn.execute(select(systems))).all()
        sys_name = {r.system_id: r.name for r in system_rows}
        self.system_names = sys_name
        sys_space = {r.system_id: r.space for r in system_rows}
        for r in (await self.conn.execute(select(stations))).all():
            label = f"{sys_name.get(r.system_id, f'System {r.system_id}')} " + ids.grid_label(
                r.sector_id
            )
            self.stations[r.station_id] = routes.Station(
                r.station_id,
                r.name,
                r.sector_id,
                label,
                sys_space.get(r.system_id),
                bool(r.dynamic_economy),
            )
        for r in (
            await self.conn.execute(
                select(commodities).where(commodities.c.item_type_id.is_not(None))
            )
        ).all():
            self.items[r.item_type_id] = routes.Item(r.item_type_id, r.item_name, r.volume_cu)
            self.item_ids[r.item_name.lower()] = r.item_type_id
            self.item_class[r.item_type_id] = r._mapping["class"]
            if r._mapping["class"] is not None or r.volume_cu is not None:
                self.trade_goods.add(r.item_type_id)
        return self

    def is_trade_good(self, item_type_id: int | None) -> bool:
        return item_type_id in self.trade_goods

    def command_type(self, item_type_id: int | None) -> str:
        """The in-game -t code: or (seed class Ores), sc (Ship and Station
        Components) or tg (everything else)."""
        cls = self.item_class.get(item_type_id)
        if cls == "Ores":
            return "or"
        if cls == "Ship and Station Components":
            return "sc"
        return "tg"

    def goods_type(self, item_type_id: int | None) -> str:
        """trade_goods, ores or gear (docs/specs/shared-filters.md, item_types).

        Ores: the seed class Ores. Trade goods: any other seed item or station
        merch. Gear: everything else (ships, weapons, equipment). The Phase 5
        item-class probe will replace this with the game's own classes.
        """
        if self.item_class.get(item_type_id) == "Ores":
            return "ores"
        return "trade_goods" if self.is_trade_good(item_type_id) else "gear"

    def space(self, station_id: int | None) -> str | None:
        s = self.stations.get(station_id) if station_id is not None else None
        return s.space if s else None

    def station(self, station_id: int | None) -> dict | None:
        if station_id is None:
            return None
        s = self.stations.get(station_id)
        if s is None:
            # Goods stored in a capital ship carry its ID as their location.
            name = "Capital ship" if self.is_capship(station_id) else None
            return {"station_id": station_id, "name": name, "location": None}
        return {
            "station_id": s.station_id,
            "name": s.name,
            "location": s.label,
            "dynamic_economy": s.dynamic,
        }

    def is_capship(self, station_id: int, dock_kind: str | None = None) -> bool:
        """Whether an ID the game gave for a dock is a capital ship's (issue #42).

        The plugin says so since 0.10.0. Without its word, an ID that points at
        a system that does not exist is no station's (api-findings pattern 17).
        """
        if dock_kind is not None:
            return dock_kind == "capship"
        return (
            station_id not in self.stations
            and ids.system_of_station(station_id) not in self.system_names
        )

    def sector_label(self, sector_id: int | None) -> str | None:
        if sector_id is None:
            return None
        system_id = ids.split_sector_id(sector_id)[0]
        name = self.system_names.get(system_id, f"System {system_id}")
        return f"{name} {ids.grid_label(sector_id)}"

    def item_name(self, item_type_id: int | None) -> str | None:
        item = self.items.get(item_type_id) if item_type_id is not None else None
        return item.name if item else None

    def item_id(self, item: str | None) -> int | None:
        """An item given as its type ID or its name."""
        if item is None:
            return None
        if item.strip().isdigit():
            return int(item)
        found = self.item_ids.get(item.strip().lower())
        if found is None:
            raise UnknownItem(f"no commodity called {item!r} with a known item type")
        return found


async def default_char(conn: AsyncConnection, char: str | None) -> str | None:
    if char:
        return char
    return (
        await conn.execute(
            select(characters.c.char).order_by(desc(characters.c.last_seen)).limit(1)
        )
    ).scalar()


async def load_quotes(
    conn: AsyncConnection, since: datetime
) -> tuple[list[routes.Quote], list[routes.Quote]]:
    """Fresh buy quotes (what stations charge) and sell quotes (what they pay)."""
    lp = latest_prices
    rows = (
        await conn.execute(
            select(lp).where(or_(lp.c.buy_observed_at >= since, lp.c.sell_observed_at >= since))
        )
    ).all()
    buys, sells = [], []
    for r in rows:
        if r.buy_price is not None and r.buy_observed_at >= since:
            buys.append(routes.Quote(r.station_id, r.item_type_id, r.buy_price, r.buy_observed_at))
        if r.sell_price is not None and r.sell_observed_at >= since:
            sells.append(
                routes.Quote(
                    r.station_id, r.item_type_id, r.sell_price, r.sell_observed_at, r.sell_source
                )
            )
    return buys, sells


async def load_links(conn: AsyncConnection) -> list[tuple[int, int]]:
    """Recorded jumps between sectors."""
    rows = await conn.execute(select(sector_links.c.from_sector_id, sector_links.c.to_sector_id))
    return [(a, b) for a, b in rows.all()]


async def load_system_links(conn: AsyncConnection) -> list[tuple[int, int]]:
    """Which systems border each other, from the seed list's universe map."""
    rows = await conn.execute(select(system_links.c.system_a_id, system_links.c.system_b_id))
    return [(a, b) for a, b in rows.all()]


async def last_event(conn: AsyncConnection, char: str | None, type_: str):
    if char is None:
        return None
    return (
        await conn.execute(
            select(raw_events.c.id, raw_events.c.ts, raw_events.c.message)
            .where(raw_events.c.type == type_, raw_events.c.char == char)
            .order_by(desc(raw_events.c.ts), desc(raw_events.c.id))
            .limit(1)
        )
    ).first()


async def last_cargo_max(conn: AsyncConnection, char: str | None) -> float | None:
    """Cargo space of the ship at the last dock, from the docked messages."""
    if char is None:
        return None
    value = (
        await conn.execute(
            select(raw_events.c.message["payload"]["cargo_max"].astext)
            .where(
                raw_events.c.type == "docked",
                raw_events.c.char == char,
                raw_events.c.message["payload"].has_key("cargo_max"),
            )
            .order_by(desc(raw_events.c.ts), desc(raw_events.c.id))
            .limit(1)
        )
    ).scalar()
    return float(value) if value else None


def _now() -> datetime:
    return datetime.now(UTC)


def _iso(t: datetime | None) -> str | None:
    return t.isoformat() if t else None


async def stockpile_data(
    conn: AsyncConnection,
    char: str | None,
    max_age_days: float,
    station_ok: Callable[[int], bool] | None = None,
    now: datetime | None = None,
) -> dict:
    """What you own and where, from the newest inventory snapshot (the /stockpile JSON).

    Everything you own is listed. station_ok (from the shared filters) limits
    where the best sell price may come from.
    """
    snap = (
        await conn.execute(
            select(inventory_snapshots)
            .where(inventory_snapshots.c.char == char)
            .order_by(desc(inventory_snapshots.c.taken_at), desc(inventory_snapshots.c.id))
            .limit(1)
        )
    ).first()
    if snap is None:
        return {"char": char, "taken_at": None, "items": [], "totals": {}}
    names = await Names(conn).load()
    since = (now or _now()) - timedelta(days=max_age_days)
    items = (
        await conn.execute(select(inventory_items).where(inventory_items.c.snapshot_id == snap.id))
    ).all()
    type_ids = {i.item_type_id for i in items if i.item_type_id is not None}
    prices = (
        await conn.execute(
            select(latest_prices).where(
                latest_prices.c.item_type_id.in_(type_ids),
                latest_prices.c.sell_observed_at >= since,
            )
        )
    ).all()
    here = {(p.station_id, p.item_type_id): p.sell_price for p in prices}
    best: dict[int, tuple[int, int]] = {}
    for p in prices:
        if station_ok is not None and not station_ok(p.station_id):
            continue
        if p.sell_price and p.sell_price > best.get(p.item_type_id, (0, 0))[0]:
            best[p.item_type_id] = (p.sell_price, p.station_id)

    out, total_cost, total_best = [], 0, 0
    for i in items:
        qty = i.quantity or 0
        best_price, best_station = best.get(i.item_type_id, (None, None))
        price_here = here.get((i.location_station_id, i.item_type_id))
        if i.unit_cost is not None:
            total_cost += i.unit_cost * qty
        if best_price:
            total_best += best_price * qty
        out.append(
            {
                "inventory_id": i.inventory_id,
                "item_type_id": i.item_type_id,
                "item_name": i.item_name or names.item_name(i.item_type_id),
                "kind": i.item_kind,
                "type": names.goods_type(i.item_type_id),
                "quantity": i.quantity,
                "location": (
                    names.station(i.location_station_id)
                    if i.location_station_id
                    else {"station_id": None, "name": "In your ship", "location": None}
                ),
                "unit_cost": i.unit_cost,
                "sell_price_here": price_here,
                "best_sell_price": best_price,
                "best_sell_at": names.station(best_station),
            }
        )
    out.sort(key=lambda r: ((r["location"]["name"] or ""), r["item_name"] or ""))
    return {
        "char": char,
        "taken_at": _iso(snap.taken_at),
        "reason": snap.reason,
        "items": out,
        "totals": {"cost": total_cost, "value_at_best_price": total_best},
    }


async def dock_times(
    conn: AsyncConnection, char: str | None, from_: datetime | None, to: datetime | None
) -> list[datetime]:
    """When the character docked, oldest first, a little beyond the time range."""
    raw = raw_events
    q = select(raw.c.ts).where(raw.c.type == "docked", raw.c.char == char)
    if from_ is not None:
        q = q.where(raw.c.ts >= from_ - markets.DOCK_WINDOW)
    if to is not None:
        q = q.where(raw.c.ts <= to + markets.DOCK_WINDOW)
    return list((await conn.execute(q.order_by(raw.c.ts))).scalars())


# The ledger kind of credits spent on repairs.
REPAIR = "ship repair"
# What the plugin says a payment was for, and the category that belongs to.
REASONS = {"mission": "missions", "donation": "donations"}


async def ledger_data(
    conn: AsyncConnection, char: str | None, from_: datetime | None, to: datetime | None
) -> dict:
    """Your trades in a time range, with totals (the /ledger JSON)."""
    names = await Names(conn).load()
    q = select(transactions).where(transactions.c.char == char)
    conds = []
    if from_ is not None:
        conds.append(transactions.c.ts >= from_)
    if to is not None:
        conds.append(transactions.c.ts <= to)
    if conds:
        q = q.where(and_(*conds))
    rows = (await conn.execute(q.order_by(transactions.c.ts, transactions.c.id))).all()
    is_gear = set((await conn.execute(select(gear.c.item_type_id))).scalars())
    # Ships and equipment: bought or sold, but not goods you trade in.
    ships = {n for n, r in enumerate(rows) if r.category == "ships" or r.item_type_id in is_gear}
    trades = [
        markets.Trade(
            "other" if n in ships else r.kind,
            r.quantity,
            r.unit_price,
            r.unit_cost,
            r.credits_change,
        )
        for n, r in enumerate(rows)
    ]
    cc = crystal_changes
    qc = select(cc).where(cc.c.char == char)
    if from_ is not None:
        qc = qc.where(cc.c.ts >= from_)
    if to is not None:
        qc = qc.where(cc.c.ts <= to)
    paid = (await conn.execute(qc.order_by(cc.c.ts, cc.c.id))).all()
    changes = [(r.ts, r.credits_change) for r in rows]
    payments = [
        markets.CrystalPayment(p.ts, p.crystals_change, p.credits_change, p.reason, p.mission)
        for p in paid
    ]
    matched, alone = markets.match_crystals(changes, payments)
    crystals = {n: payments[i].crystals for n, i in matched.items()}
    # A transaction that is several payments added together: show those instead.
    mixed = [
        (n, r.ts, r.credits_change)
        for n, r in enumerate(rows)
        if r.kind == "other" and n not in crystals and n not in ships
    ]
    split = markets.split_mixed(mixed, payments, alone)
    parts = {n for some in split.values() for n in some}
    alone = [n for n in alone if n not in parts]
    docks = await dock_times(conn, char, from_, to)
    missing = markets.unrecorded_credits(
        [payments[n] for n in alone], changes, crystals.keys() | split.keys()
    )
    with_them = dict(zip(alone, missing, strict=True))
    with_them |= {n: payments[n].credits for n in parts}
    trades = [t for n, t in enumerate(trades) if n not in split]
    trades += [markets.Trade("other", None, None, None, c) for c in with_them.values() if c]

    def sort_trade(n: int, r) -> tuple[str, str, str | None]:
        """The kind, category and mission of a transaction."""
        if n in ships:
            return r.kind, "ships", None
        if r.kind != "other":
            return r.kind, "trade", None
        p = payments[matched[n]] if n in matched else None
        if p is not None and p.reason in REASONS:
            return p.reason, REASONS[p.reason], p.mission
        if (
            r.inventory_id is None
            and not crystals.get(n)
            and markets.is_repair(r.ts, r.credits_change, docks)
        ):
            return REPAIR, "repairs", None
        return "other", "other", None

    def sort_payment(p: markets.CrystalPayment, credits: int) -> tuple[str, str, str | None]:
        """The same for a payment without a transaction; credits is what it adds."""
        # Without credits of its own it came with a trade: not the mission's.
        category = REASONS.get(p.reason, "other") if credits else "other"
        mission = p.mission if category == "missions" else None
        if p.crystals:
            return "crystals", category, mission
        if category != "other":
            return p.reason, category, mission
        if markets.is_repair(p.ts, credits, docks):
            return REPAIR, "repairs", None
        return "payment", "other", None

    entries = []
    for n, r in enumerate(rows):
        if n in split:
            continue
        kind, category, mission = sort_trade(n, r)
        known_cost = None not in (r.unit_cost, r.unit_price) and r.quantity
        entries.append(
            {
                "ts": _iso(r.ts),
                "kind": kind,
                "category": category,
                "mission": mission,
                "item_type_id": r.item_type_id,
                "item_name": r.item_name or names.item_name(r.item_type_id),
                "quantity": r.quantity,
                "unit_price": r.unit_price,
                "unit_cost": r.unit_cost,
                # Not for ships: the price paid leaves out the parts sold with it.
                "profit": (
                    (r.unit_price - r.unit_cost) * r.quantity
                    if kind == "sell" and category == "trade" and known_cost
                    else None
                ),
                "credits_change": r.credits_change,
                "credits_after": r.credits_after,
                "crystals_change": crystals.get(n, 0),
                "station": names.station(r.station_id),
                "sector": (names.station(r.station_id) or {}).get("location")
                or names.sector_label(r.sector_id),
            }
        )
    # Payments that no transaction shows: a kill, mining, a mission paid in space.
    for n, credits in with_them.items():
        if not paid[n].crystals_change and not credits:
            continue
        kind, category, mission = sort_payment(payments[n], credits)
        entries.append(
            {
                "ts": _iso(paid[n].ts),
                "kind": kind,
                "category": category,
                "mission": mission,
                "item_type_id": None,
                "item_name": None,
                "quantity": None,
                "unit_price": None,
                "unit_cost": None,
                "profit": None,
                "credits_change": credits,
                "credits_after": None,
                "crystals_change": paid[n].crystals_change,
                "station": names.station(paid[n].station_id),
                "sector": names.sector_label(paid[n].sector_id),
            }
        )
    entries.sort(key=lambda e: e["ts"])
    return {
        "char": char,
        "from": _iso(from_),
        "to": _iso(to),
        "totals": {
            **markets.ledger_totals(trades),
            "net_crystals": sum(p.crystals_change for p in paid),
            "by_category": markets.category_totals(
                (e["category"], e["credits_change"]) for e in entries
            ),
        },
        "transactions": entries,
    }


# Character and factions (Phase 5) --------------------------------------------

# The game's licence numbers (api-findings pattern 24).
LICENCE_NAMES = {
    1: "Combat",
    2: "Light Weapons",
    3: "Heavy Weapons",
    4: "Trading/Commerce",
    5: "Mining",
}


def shown_standing(raw: int) -> int:
    """The number the game shows for a standing: -1000 to 1000 (pattern 23)."""
    return raw * 2000 // 65535 - 1000


async def _newest(conn: AsyncConnection, table, key: str, char: str | None) -> list:
    q = (
        select(table)
        .where(table.c.char == char)
        .ext(distinct_on(table.c[key]))
        .order_by(table.c[key], desc(table.c.observed_at))
    )
    return list((await conn.execute(q)).all())


async def factions_data(conn: AsyncConnection, char: str | None) -> list[dict]:
    """Every faction with the character's standing, and how many stations it has."""
    known = {r.faction_id: r for r in (await conn.execute(select(factions))).all()}
    standings = {
        r.faction_id: r for r in await _newest(conn, character_standings, "faction_id", char)
    }
    names = {r.name: r.faction_id for r in known.values()}
    counts: dict[int, int] = {}
    for s in (await conn.execute(select(stations.c.faction_id, stations.c.faction))).all():
        owner = station_faction(s, names)
        if owner is not None:
            counts[owner] = counts.get(owner, 0) + 1
    out = []
    for fid in sorted(known.keys() | standings.keys()):
        f, s = known.get(fid), standings.get(fid)
        out.append(
            {
                "faction_id": fid,
                "name": f.name if f else f"Faction {fid}",
                "full_name": f.full_name if f else None,
                "description": f.description if f else None,
                "standing": shown_standing(s.standing) if s else None,
                "standing_word": s.word if s else None,
                "standing_since": _iso(s.observed_at) if s else None,
                "stations": counts.get(fid, 0),
            }
        )
    return out


def station_faction(station, faction_ids: dict[str, int]) -> int | None:
    """Who owns a station: the game's number once docked there, else the seed's name."""
    if station.faction_id is not None:
        return station.faction_id
    return faction_ids.get(station.faction)


# At this standing or below, a faction's stations refuse docking and its ships
# shoot on sight (Blair, 2026-12-30).
KILL_ON_SIGHT = -600


async def unsafe_stations(
    conn: AsyncConnection, char: str | None, names: Names
) -> frozenset[int] | None:
    """Stations the -s flag leaves out: those whose owner attacks this
    character, and all of Grayspace. None when no standing is known yet.

    A station whose owner or standing is unknown counts as safe.
    """
    everyone = await factions_data(conn, char)
    if all(f["standing"] is None for f in everyone):
        return None
    hostile = {
        f["faction_id"]
        for f in everyone
        if f["standing"] is not None and f["standing"] <= KILL_ON_SIGHT
    }
    numbers = {f["name"]: f["faction_id"] for f in everyone}
    rows = (await conn.execute(select(stations))).all()
    return frozenset(
        s.station_id
        for s in rows
        if station_faction(s, numbers) in hostile or names.space(s.station_id) == "Grayspace"
    )


async def character_data(conn: AsyncConnection, char: str | None) -> dict:
    """Licences, standings and achievements, as the game last gave them."""
    last = await last_event(conn, char, "character")
    known = await factions_data(conn, char)
    own = last.message["payload"].get("faction_id") if last else None
    a = character_achievements
    achievements = (
        await conn.execute(select(a).where(a.c.char == char).order_by(a.c.category, a.c.name))
    ).all()
    return {
        "char": char,
        "checked_at": _iso(last.ts) if last else None,
        "faction": next(
            (f["full_name"] or f["name"] for f in known if f["faction_id"] == own), None
        ),
        "licences": [
            {
                "licence": r.licence,
                "name": LICENCE_NAMES.get(r.licence, f"Licence {r.licence}"),
                "level": r.level,
                "xp": r.xp,
                "xp_level": r.xp_level,
                "xp_next": r.xp_next,
            }
            for r in await _newest(conn, character_licences, "licence", char)
        ],
        "standings": [f for f in known if f["standing"] is not None],
        "achievements": [
            {
                "type": r.type,
                "level": r.level,
                "name": r.name,
                "title": r.title,
                "category": r.category,
                "progress": r.progress,
                "goal": r.goal,
            }
            for r in achievements
        ],
    }


# Ships and equipment (Phase 5) ------------------------------------------------


async def _current_offers(conn: AsyncConnection, item_type_id: int | None = None) -> list:
    """What each station sells now: the newest row per station and item."""
    go = gear_offers
    q = (
        select(go)
        .ext(distinct_on(go.c.station_id, go.c.item_type_id))
        .order_by(go.c.station_id, go.c.item_type_id, desc(go.c.observed_at))
    )
    if item_type_id is not None:
        q = q.where(go.c.item_type_id == item_type_id)
    return [r for r in (await conn.execute(q)).all() if r.gone_at is None]


@dataclass
class _Priced:
    """An offer at the price of the chosen character, else of the last one there."""

    offer: Any
    buy_price: int
    buy_crystals: int
    last_seen_at: datetime
    yours: bool


async def _priced_offers(
    conn: AsyncConnection, char: str | None, item_type_id: int | None = None
) -> list[_Priced]:
    """What each station sells now, and at what price (issue #78)."""
    gp = gear_prices
    q = (
        select(gp)
        .ext(distinct_on(gp.c.station_id, gp.c.item_type_id))
        .where(gp.c.char == char)
        .order_by(gp.c.station_id, gp.c.item_type_id, desc(gp.c.observed_at))
    )
    if item_type_id is not None:
        q = q.where(gp.c.item_type_id == item_type_id)
    mine = {(r.station_id, r.item_type_id): r for r in (await conn.execute(q)).all()}
    out = []
    for o in await _current_offers(conn, item_type_id):
        p = mine.get((o.station_id, o.item_type_id))
        seen = p or o
        out.append(_Priced(o, seen.buy_price, seen.buy_crystals, seen.last_seen_at, p is not None))
    return out


# The game's cannotbuyreason for a missing mission (api-findings pattern 21).
NEEDS_MISSION = 12


class _Character:
    """What a character may use, to judge requirements."""

    def __init__(
        self,
        licences: dict[int, int],
        standings: dict[int, int],
        names: dict[int, str],
        missions_done: dict[int, bool] | None = None,
    ):
        self.licences, self.standings, self.names = licences, standings, names
        # By item: whether the game let the character past its missions.
        self.missions_done = missions_done or {}

    @classmethod
    async def load(cls, conn: AsyncConnection, char: str | None) -> _Character:
        licences = await _newest(conn, character_licences, "licence", char)
        standings = await _newest(conn, character_standings, "faction_id", char)
        known = (await conn.execute(select(factions.c.faction_id, factions.c.name))).all()
        gp = gear_prices
        # Another reason, such as standing, says nothing about the missions.
        reasons = (
            select(gp.c.item_type_id, gp.c.cannot_buy_reason)
            .where(gp.c.char == char, gp.c.cannot_buy_reason.in_([0, NEEDS_MISSION]))
            .ext(distinct_on(gp.c.item_type_id))
            .order_by(gp.c.item_type_id, desc(gp.c.last_seen_at))
        )
        done = {
            r.item_type_id: r.cannot_buy_reason == 0 for r in (await conn.execute(reasons)).all()
        }
        return cls(
            {r.licence: r.level for r in licences},
            {r.faction_id: r.standing for r in standings},
            {r.faction_id: r.name for r in known},
            done,
        )

    def judge(self, offer, station_faction_id: int | None) -> dict:
        """The offer's requirements, each with what the character has.

        met is null where EVO cannot tell: nothing known about the character.
        A mission counts as missing until the game says otherwise (issue #80).
        """
        needs = gear_texts.requirements(offer.needed_levels, offer.prereqs, station_faction_id)
        licences = [
            {
                "licence": n,
                "name": LICENCE_NAMES.get(n, f"Licence {n}"),
                "level": level,
                "have": self.licences.get(n),
                "met": self.licences[n] >= level if n in self.licences else None,
            }
            for n, level in needs["licences"]
        ]
        standings = [
            {
                "faction_id": f,
                "name": self.names.get(f, "the station's faction" if f is None else f"Faction {f}"),
                "standing": shown_standing(least),
                "have": shown_standing(self.standings[f]) if f in self.standings else None,
                "met": self.standings[f] >= least if f in self.standings else None,
            }
            for f, least in needs["standings"]
        ]
        done = self.missions_done.get(offer.item_type_id, False) if self.licences else None
        missions = [{"name": n, "level": level, "met": done} for n, level in needs["missions"]]
        met = [x["met"] for x in licences + standings + missions]
        return {
            "licences": licences,
            "standings": standings,
            "missions": missions,
            "met": False if False in met else None if None in met else True,
        }


def _gear_row(r) -> dict:
    # Ships have no group in the game; a few carry a number there.
    group = None if r.kind == "ship" else r.sortgroup
    return {
        "item_type_id": r.item_type_id,
        "name": r.name,
        "kind": r.kind,
        "group": group,
        "short_desc": r.short_desc,
        "volume_cu": r.volume_cu,
        "mass_kg": r.mass_kg,
    }


async def _ship_info(conn: AsyncConnection) -> dict[int, dict]:
    """Class, type, cargo and fight score of every ship seen."""
    go = gear_offers
    # Also of ships no longer sold anywhere: their licences stay true.
    q = (
        select(go.c.item_type_id, go.c.needed_levels)
        .ext(distinct_on(go.c.item_type_id))
        .order_by(go.c.item_type_id, desc(go.c.observed_at))
    )
    levels = {r.item_type_id: r.needed_levels for r in (await conn.execute(q)).all()}
    rows = (await conn.execute(select(gear).where(gear.c.kind == "ship"))).all()
    fleet = {
        r.item_type_id: ships.Ship(
            r.name,
            gear_texts.read_texts(r.extended_desc, r.long_desc)[0],
            levels.get(r.item_type_id) or [],
            r.mass_kg,
        )
        for r in rows
    }
    overrides = ships.read_overrides(config.seed_dir())
    fight = ships.fight_scores(fleet)
    return {
        r.item_type_id: {
            "type": ships.ship_type(r.short_desc),
            **ships.classify(fleet[r.item_type_id], overrides),
            "cargo_cu": fleet[r.item_type_id].cargo_cu,
            "fight_score": fight.get(r.item_type_id),
        }
        for r in rows
    }


async def ships_to_find(conn: AsyncConnection) -> dict:
    """The ships of the expected list that no station visited so far sells."""
    q = select(gear.c.name).where(gear.c.kind == "ship")
    seen = (await conn.execute(q)).scalars().all()
    expected, missing = ships.still_to_find(config.seed_dir(), seen)
    return {"seen": len(seen), "expected": expected, "missing": missing}


async def _station_owners(conn: AsyncConnection, me: _Character) -> dict[int, int | None]:
    numbers = {name: fid for fid, name in me.names.items()}
    rows = (await conn.execute(select(stations))).all()
    return {s.station_id: station_faction(s, numbers) for s in rows}


async def gear_list(
    conn: AsyncConnection,
    kind: str | None,
    q: str | None,
    station_id: int | None,
    char: str | None = None,
) -> list[dict]:
    """Ships and equipment by name, each with its cheapest current offer."""
    names = await Names(conn).load()
    me = await _Character.load(conn, char)
    owners = await _station_owners(conn, me)
    ship_info = await _ship_info(conn)
    offers: dict[int, list[_Priced]] = {}
    for p in await _priced_offers(conn, char):
        if station_id is None or p.offer.station_id == station_id:
            offers.setdefault(p.offer.item_type_id, []).append(p)

    def summary(sold: list[_Priced]) -> dict:
        best = min(sold, key=lambda p: (p.buy_price, p.offer.station_id), default=None)
        return {
            "stations": len(sold),
            "buy_price": best.buy_price if best else None,
            "buy_crystals": best.buy_crystals if best else None,
            "station": names.station(best.offer.station_id) if best else None,
            "last_seen_at": _iso(best.last_seen_at) if best else None,
            "yours": best.yours if best else None,
        }

    words = (q or "").lower().split()
    out = []
    for r in (await conn.execute(select(gear).order_by(gear.c.name))).all():
        if (kind and r.kind != kind) or not all(w in r.name.lower() for w in words):
            continue
        sold = offers.get(r.item_type_id, [])
        if station_id is not None and not sold:
            continue
        met = [me.judge(p.offer, owners.get(p.offer.station_id))["met"] for p in sold]
        # One station that lets you is enough.
        any_met = True if True in met else None if None in met or not met else False
        out.append(
            {
                **_gear_row(r),
                "ship": ship_info.get(r.item_type_id),
                "met": any_met,
                **summary(sold),
                # The same, without the stations that would refuse you (#79).
                "usable": summary([p for p, m in zip(sold, met, strict=True) if m is not False]),
            }
        )
    return out


async def gear_detail(conn: AsyncConnection, item_type_id: int, char: str | None) -> dict | None:
    """Everything known about one ship or component, and where it is sold."""
    r = (await conn.execute(select(gear).where(gear.c.item_type_id == item_type_id))).first()
    if r is None:
        return None
    names = await Names(conn).load()
    me = await _Character.load(conn, char)
    owners = await _station_owners(conn, me)
    ship = (await _ship_info(conn)).get(item_type_id) if r.kind == "ship" else None
    stats, story = gear_texts.read_texts(r.extended_desc, r.long_desc)
    offers = [
        {
            "station": names.station(p.offer.station_id),
            "buy_price": p.buy_price,
            "buy_crystals": p.buy_crystals,
            "yours": p.yours,
            "locally_produced": p.offer.locally_produced,
            "last_seen_at": _iso(p.last_seen_at),
            "needs": me.judge(p.offer, owners.get(p.offer.station_id)),
        }
        for p in await _priced_offers(conn, char, item_type_id)
    ]
    offers.sort(key=lambda o: (o["buy_price"], o["station"]["name"] or ""))
    gp = gear_prices
    q = select(gp).where(gp.c.item_type_id == item_type_id).order_by(desc(gp.c.last_seen_at))
    prices = [
        {
            "station": names.station(s.station_id),
            "char": s.char,
            "standing": shown_standing(s.standing) if s.standing is not None else None,
            "buy_price": s.buy_price,
            "buy_crystals": s.buy_crystals,
            "observed_at": _iso(s.observed_at),
            "last_seen_at": _iso(s.last_seen_at),
        }
        for s in (await conn.execute(q)).all()
    ]
    return {
        **_gear_row(r),
        "ship": ship,
        "stats": stats,
        "story": story,
        "offers": offers,
        "prices": prices,
    }


# Trade goods and ores (Phase 5) -------------------------------------------------


def _goods_row(r, names: Names) -> dict:
    return {
        "item_type_id": r.item_type_id,
        "name": r.item_name,
        "kind": names.goods_type(r.item_type_id),
        "category": r._mapping["class"],
        "volume_cu": r.volume_cu,
        "mass_kg": r.mass_kg,
    }


async def goods_list(conn: AsyncConnection) -> list[dict]:
    """Every trade good and ore the game has shown, with its best known prices.

    Prices of any age, each with its time: this is a reference page. Your
    filters apply where they matter, on Routes and Market.
    """
    names = await Names(conn).load()
    low: dict[int, Any] = {}
    high: dict[int, Any] = {}
    for p in (await conn.execute(select(latest_prices))).all():
        if p.buy_price is not None:
            old = low.get(p.item_type_id)
            if old is None or p.buy_price < old.buy_price:
                low[p.item_type_id] = p
        if p.sell_price is not None:
            old = high.get(p.item_type_id)
            if old is None or p.sell_price > old.sell_price:
                high[p.item_type_id] = p
    q = select(commodities).where(commodities.c.item_type_id.is_not(None))
    out = []
    for r in (await conn.execute(q.order_by(commodities.c.item_name))).all():
        if not names.is_trade_good(r.item_type_id):
            continue
        a, b = low.get(r.item_type_id), high.get(r.item_type_id)
        out.append(
            {
                **_goods_row(r, names),
                "buy_price": a.buy_price if a else None,
                "buy_observed_at": _iso(a.buy_observed_at) if a else None,
                "buy_at": names.station(a.station_id) if a else None,
                "sell_price": b.sell_price if b else None,
                "sell_observed_at": _iso(b.sell_observed_at) if b else None,
                "sell_source": b.sell_source if b else None,
                "sell_at": names.station(b.station_id) if b else None,
            }
        )
    return out


async def goods_detail(conn: AsyncConnection, item_type_id: int) -> dict | None:
    """One trade good or ore, with each station's newest price."""
    q = select(commodities).where(commodities.c.item_type_id == item_type_id)
    r = (await conn.execute(q)).first()
    names = await Names(conn).load()
    if r is None or not names.is_trade_good(item_type_id):
        return None
    lp = latest_prices
    prices = [
        {
            "station": names.station(p.station_id),
            "buy_price": p.buy_price,
            "buy_observed_at": _iso(p.buy_observed_at),
            "sell_price": p.sell_price,
            "sell_observed_at": _iso(p.sell_observed_at),
            "sell_source": p.sell_source,
        }
        for p in (await conn.execute(select(lp).where(lp.c.item_type_id == item_type_id))).all()
    ]
    prices.sort(key=lambda p: (-(p["sell_price"] or 0), p["station"]["name"] or ""))
    return {
        **_goods_row(r, names),
        "trade_xp": r.trade_xp,
        "description": r.description,
        "prices": prices,
    }


# Missions ---------------------------------------------------------------------


async def _missions(
    conn: AsyncConnection, char: str | None, mission_id: int | None = None
) -> list[tuple[dict, list]]:
    """Missions with their offers, those on offer first, then the newest."""
    names = await Names(conn).load()
    q, oq = select(missions), select(mission_offers)
    if mission_id is not None:
        q = q.where(missions.c.mission_id == mission_id)
        oq = oq.where(mission_offers.c.mission_id == mission_id)
    offers: dict[int, list] = {}
    for o in (await conn.execute(oq)).all():
        offers.setdefault(o.mission_id, []).append(o)
    now = _now()
    out = []
    for m in (await conn.execute(q.order_by(missions.c.name, missions.c.mission_id))).all():
        mine = [
            {
                "description": o.description,
                "char": o.char,
                "board": names.station(o.board_station_id),
                "first_seen_at": _iso(o.first_seen_at),
                "last_seen_at": _iso(o.last_seen_at),
                "gone_at": _iso(mission_texts.offer_end(m.name, o.last_seen_at, o.gone_at, now)),
            }
            for o in sorted(
                offers.get(m.mission_id, []),
                key=lambda o: (-o.last_seen_at.timestamp(), o.description),
            )
        ]
        mine.sort(key=lambda o: o["gone_at"] is not None)
        row = {
            "mission_id": m.mission_id,
            "name": m.name,
            "type": m.type,
            "station": names.station(m.station_id),
            "place": m.place or None,
            "offers": len({o["description"] for o in mine if o["gone_at"] is None}),
            "description": mine[0]["description"] or None if mine else None,
            "last_seen_at": _iso(m.last_seen_at),
            "yours": any(o["char"] == char for o in mine),
        }
        out.append((row, mine))
    return out


async def missions_list(conn: AsyncConnection, char: str | None) -> list[dict]:
    """Every mission a Mission Board showed, also those no longer offered."""
    return [row for row, _ in await _missions(conn, char)]


async def mission_detail(conn: AsyncConnection, mission_id: int, char: str | None) -> dict | None:
    """One mission, with every text it was offered with."""
    for row, offers in await _missions(conn, char, mission_id):
        return {**row, "offer_list": offers}
    return None
