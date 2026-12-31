"""Answers to the in-game query commands (/evot routes, between, here, best; /evo stock, ledger) (protocol v2, decision 0013).

The plugin sends the words typed after the command and where the player
is; this module parses the flags, asks the same analysis code as the API,
and returns chat lines ready to print (docs/specs/in-game-commands.md).
The plugin pages long answers itself (/evo more).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncConnection

from evo import filters as flt
from evo import ids
from evo.analysis import routes
from evo.analysis.markets import CATEGORIES
from evo.data import (
    Names,
    ledger_data,
    load_links,
    load_quotes,
    load_system_links,
    stockpile_data,
    unsafe_stations,
)
from evo.ingest import chat
from evo.ingest.chat import choice, gain, item, price
from evo.models.messages import HeldItem, Query, QueryContext

MAX_LINES = 60  # the plugin shows 10 at a time
LIST_LIMIT = 30

TYPE_NAMES = {"tg": "trade goods", "or": "ores", "sc": "ship components"}
GOODS_NAMES = {"trade_goods": "trade goods", "ores": "ores", "gear": "gear"}

USAGE = {
    "routes": "Usage: /evot routes [-j N] [-l] [-bl] [-s] [-t tg,or]",
    "between": "Usage: /evot between <station A> to <station B> [-t tg,or]"
    " (one station: from where you are docked)",
    "here": "Usage: /evot here [-j N] [-l] [-s] [-t tg,or] [-a]",
    "best": "Usage: /evot best <item> [-j N] [-l] [-s]",
    "stock": "Usage: /evo stock [-l N] [-sn [asc|desc] | -sq [asc|desc]]",
    "ledger": "Usage: /evo ledger [-d N] [-t] [-f " + ",".join(CATEGORIES) + "]",
}

LATER = {
    "sc": "-t sc (ship components) comes in Phase 5.",
    "stock -t": "Filtering stock by type (-t) comes in Phase 5, with the item-class probe.",
}


class Refusal(Exception):
    """Ends a query with one line, such as a usage line."""


# Flags -----------------------------------------------------------------------


@dataclass
class Flag:
    names: tuple[str, ...]
    kind: str  # "switch" | "int" | "types" | "order" | "categories"
    later: str | None = None  # a flag of a later phase: say so instead of running


FLAGS: dict[str, list[tuple[str, Flag]]] = {
    "routes": [
        ("jumps", Flag(("-j", "--jumps"), "int")),
        ("local", Flag(("-l", "--local"), "switch")),
        ("buy_local", Flag(("-bl", "--buy-local"), "switch")),
        ("safe", Flag(("-s", "--safe"), "switch")),
        ("types", Flag(("-t", "--type"), "types")),
    ],
    "between": [
        ("types", Flag(("-t", "--type"), "types")),
    ],
    "here": [
        ("jumps", Flag(("-j", "--jumps"), "int")),
        ("local", Flag(("-l", "--local"), "switch")),
        ("all", Flag(("-a", "--all"), "switch")),
        ("safe", Flag(("-s", "--safe"), "switch")),
        ("types", Flag(("-t", "--type"), "types")),
    ],
    "best": [
        ("jumps", Flag(("-j", "--jumps"), "int")),
        ("local", Flag(("-l", "--local"), "switch")),
        ("safe", Flag(("-s", "--safe"), "switch")),
        ("types", Flag(("-t", "--type"), "types")),  # ignored: the item is named
    ],
    "stock": [
        ("limit", Flag(("-l", "--limit"), "int")),
        ("sort_name", Flag(("-sn", "--sort-name"), "order")),
        ("sort_qty", Flag(("-sq", "--sort-quantity"), "order")),
        ("types", Flag(("-t", "--type"), "switch", LATER["stock -t"])),
    ],
    "ledger": [
        ("days", Flag(("-d", "--duration"), "int")),
        ("totals", Flag(("-t", "--time"), "switch")),
        ("filter", Flag(("-f", "--filter"), "categories")),
    ],
}


@dataclass
class Args:
    words: list[str] = field(default_factory=list)  # what is not a flag
    flags: dict[str, object] = field(default_factory=dict)


def parse_args(command: str, words: Iterable[str]) -> Args:
    """Flags in any order, each with a short and a long form. Raises Refusal."""
    table = {n: (key, f) for key, f in FLAGS[command] for n in f.names}
    out = Args()
    words = list(words)
    i = 0
    while i < len(words):
        w = words[i]
        lw = w.lower()
        if not lw.startswith("-"):
            out.words.append(w)
            i += 1
            continue
        if lw not in table:
            raise Refusal(USAGE[command])
        key, f = table[lw]
        if f.later:
            raise Refusal(f.later)
        i += 1
        if f.kind == "switch":
            out.flags[key] = True
        elif f.kind == "int":
            if i >= len(words) or not words[i].isdigit():
                raise Refusal(USAGE[command])
            out.flags[key] = int(words[i])
            i += 1
        elif f.kind == "order":
            order = "default"
            if i < len(words) and words[i].lower() in ("asc", "desc"):
                order = words[i].lower()
                i += 1
            out.flags[key] = order
        elif f.kind == "categories":
            left_out = words[i].lower().split(",") if i < len(words) else []
            left_out = [c for c in left_out if c]
            if not left_out or any(c not in CATEGORIES for c in left_out):
                raise Refusal(USAGE[command])
            out.flags[key] = left_out
            i += 1
        elif f.kind == "types":
            if i >= len(words):
                raise Refusal(USAGE[command])
            kinds = [t for t in words[i].lower().split(",") if t]
            if not kinds or any(t not in TYPE_NAMES for t in kinds):
                raise Refusal(USAGE[command])
            if "sc" in kinds:
                raise Refusal(LATER["sc"])
            out.flags[key] = kinds
            i += 1
    return out


# Formatting ------------------------------------------------------------------


def num(n: float | None) -> str:
    return "?" if n is None else f"{round(n):,}"


def signed(n: float) -> str:
    return ("+" if n > 0 else "") + f"{round(n):,}"


def age(observed_at: datetime, now: datetime) -> str:
    """ " (5 h old)" for prices older than an hour, else nothing."""
    hours = (now - observed_at).total_seconds() / 3600
    if hours < 1:
        return ""
    if hours < 48:
        return f" ({round(hours)} h old)"
    return f" ({round(hours / 24)} d old)"


def plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def sys_text(hops: int | None) -> str:
    return f"{'?' if hops is None else hops} sys"


# Shared context ----------------------------------------------------------------


@dataclass
class Ctx:
    conn: AsyncConnection
    char: str
    c: QueryContext
    names: Names
    now: datetime
    # The character's shared filters. The plugin's own max_price_age_days,
    # allow_grayspace and allow_serco (0.5 and 0.6 plugins) are ignored.
    scope: flt.Scope = field(default_factory=lambda: flt.Scope(flt.DEFAULTS))

    @property
    def max_age_days(self) -> float:
        return self.scope.max_age_days

    def station_ok(self, station_id: int) -> bool:
        return self.scope.station_ok(self.names.stations.get(station_id))

    @property
    def since(self) -> datetime:
        return self.now - timedelta(days=self.max_age_days)

    @property
    def here_station(self) -> int | None:
        """The fixed station you are docked at; None in space and in a capital ship."""
        return self.c.station_id if self.c.docked and not self.at_capship else None

    @property
    def at_capship(self) -> bool:
        if not self.c.docked:
            return False
        if self.c.station_id is None:
            return self.c.dock_kind == "capship"
        return self.names.is_capship(self.c.station_id, self.c.dock_kind)

    @property
    def here_sector(self) -> int | None:
        if self.here_station:
            return ids.sector_of_station(self.here_station)
        return self.c.sector_id

    def station_name(self, station_id: int | None, with_location: bool = False) -> str:
        st = self.names.stations.get(station_id) if station_id is not None else None
        if st is None:
            return f"Station {station_id}"
        name = chat.station(st.name, st.dynamic)
        return f"{name} ({st.label})" if with_location else name

    def type_of(self, item_type_id: int) -> str:
        return self.names.command_type(item_type_id)

    def volume(self, item_type_id: int | None) -> float | None:
        it = self.names.items.get(item_type_id) if item_type_id is not None else None
        return it.volume_cu if it else None

    def price(self, unit_price: float | None, item_type_id: int | None) -> str:
        """A unit price, coloured by credits per cu (chat.PRICE_SCALE)."""
        return price(num(unit_price), unit_price, self.volume(item_type_id))


def range_params(ctx: Ctx, args: Args, **extra) -> tuple[routes.RouteParams, str]:
    """RouteParams for -j / -l (or the max_systems filter), and the words for
    the header ("within 3 systems")."""
    jumps = args.flags.get("jumps")
    stored_range = False
    if jumps is None and not args.flags.get("local"):
        jumps = ctx.scope.filters.max_systems
        stored_range = jumps is not None
    if args.flags.get("local"):
        jumps = 0
        sector = ctx.here_sector
        if sector is None:
            raise Refusal("Where you are is not known yet: dock or jump once, then try again.")
        system = ids.split_sector_id(sector)[0]
        in_system = [
            s for s in ctx.names.stations.values() if ids.split_sector_id(s.sector_id)[0] == system
        ]
        if len(in_system) < 2:
            raise Refusal("-l needs at least two stations in this system; try -j 1")
    if jumps is not None and ctx.here_sector is None:
        if not stored_range:
            raise Refusal("Where you are is not known yet: dock or jump once, then try again.")
        jumps = None  # the stored range waits until your position is known
    params = ctx.scope.route_params(
        cargo_cu=extra.pop("cargo_cu", 1.0),
        max_systems=jumps,
        near_sector=ctx.here_sector if jumps is not None else None,
        **extra,
    )
    if jumps is None:
        scope = "the whole known universe"
    elif jumps == 0:
        scope = "this system"
    else:
        scope = f"{plural(jumps, 'system')}"
    return params, scope


def type_filter(ctx: Ctx, args: Args) -> tuple[Callable[[int], bool], str]:
    """Which goods count: -t if given, else the item_types filter. Excluded
    items never count."""
    kinds = args.flags.get("types")
    excluded = ctx.scope.excluded_items
    if kinds:
        return (lambda tid: tid not in excluded and ctx.type_of(tid) in kinds), ", ".join(
            TYPE_NAMES[k] for k in kinds
        )
    return ctx.scope.item_ok, ", ".join(GOODS_NAMES[t] for t in ctx.scope.filters.item_types)


async def ship_cargo(ctx: Ctx) -> list[HeldItem]:
    """Goods in the ship: from the plugin, or the newest inventory as a fallback."""
    held = [h for h in ctx.c.held if h.location in (0, None) and h.item_type_id]
    if held or ctx.c.held:
        return held
    data = await stockpile_data(ctx.conn, ctx.char, ctx.max_age_days, ctx.station_ok, now=ctx.now)
    return [
        HeldItem(
            item_type_id=i["item_type_id"],
            name=i["item_name"],
            quantity=i["quantity"],
            unit_cost=i["unit_cost"],
            location=0,
        )
        for i in data["items"]
        if i["location"]["station_id"] is None and i["item_type_id"] is not None
    ]


def skipped_line(skipped: dict[str, int]) -> str | None:
    parts = [f"{n} {k.replace('_', ' ')}" for k, n in skipped.items() if n]
    return f"Left out: {', '.join(parts)}." if parts else None


def free_hold(ctx: Ctx) -> tuple[int, int]:
    """Cargo space left and in total, in cu."""
    total = ctx.c.cargo_max
    if not total:
        raise Refusal("Your ship's cargo size is not known yet: dock once, then try again.")
    return max(total - (ctx.c.cargo_used or 0), 0), total


def hold_text(free: int, total: int) -> str:
    return f"hold {num(total)} cu" if free == total else f"free {num(free)} of {num(total)} cu"


# /evot routes ---------------------------------------------------------------


async def q_routes(ctx: Ctx, args: Args) -> list[str]:
    if args.words:
        raise Refusal(USAGE["routes"])
    buy_local = bool(args.flags.get("buy_local"))
    if buy_local and ctx.at_capship:
        raise Refusal("You are docked in a capital ship: -bl needs a station's market.")
    if buy_local and not ctx.here_station:
        raise Refusal("Dock first: -bl uses this station's market.")
    keep, kinds = type_filter(ctx, args)
    free, cargo_max = free_hold(ctx)
    credits = ctx.c.credits
    params, scope = range_params(
        ctx,
        args,
        cargo_cu=float(max(free, 0.0001)),
        credits=credits,
        from_station=ctx.here_station if buy_local else None,
        limit=LIST_LIMIT,
    )
    buys, sells = await load_quotes(ctx.conn, ctx.since)
    buys = [q for q in buys if keep(q.item_type_id)]
    sells = [q for q in sells if keep(q.item_type_id)]
    links = await load_links(ctx.conn)
    sys_links = await load_system_links(ctx.conn)

    lines: list[str] = []
    candidates: list[tuple[int, str]] = []
    skipped: dict[str, int] = {}

    if free > 0 and (credits is None or credits > 0):
        found, sk = routes.rank_routes(
            buys, sells, ctx.names.items, ctx.names.stations, links, params, ctx.now, sys_links
        )
        skipped.update({k: v for k, v in sk.items() if k != "no_volume"})
        for r in found:
            sell_station = ctx.station_name(r.sell_station.station_id)
            if r.systems != 0:  # another system (or unknown): say where
                sell_station = ctx.station_name(r.sell_station.station_id, True)
            cu = r.units * (r.item.volume_cu or 0)
            vol = r.item.volume_cu
            text = (
                f"{item(r.item.name)}: buy {ctx.station_name(r.buy_station.station_id)}"
                f" {price(num(r.buy.price), r.buy.price, vol)}"
                f"{age(r.buy.observed_at, ctx.now)} -> {sell_station}"
                f" {price(num(r.sell.price), r.sell.price, vol)}"
                f"{age(r.sell.observed_at, ctx.now)},"
                f" {gain(signed(r.profit_per_hold), r.profit_per_hold)}"
                f" ({num(cu)} cu, {sys_text(r.systems)})"
            )
            candidates.append((r.profit_per_hold, text))
    elif credits is not None and credits <= 0:
        lines.append("Not enough credits to buy; showing goods you own")

    if not buy_local:
        here = ctx.here_station
        holdings = [
            routes.Holding(
                h.item_type_id,
                h.quantity or 0,
                h.unit_cost,
                None if h.location in (0, None) else h.location,
            )
            for h in ctx.c.held
            if h.item_type_id
            and keep(h.item_type_id)
            and (h.location in (0, None) or (here and h.location == here))
        ]
        reach = routes.Reach(links, params, sys_links)
        owned, sk = routes.rank_owned(
            holdings, sells, ctx.names.items, ctx.names.stations, reach, here, ctx.here_sector
        )
        for k, v in sk.items():
            skipped[k] = skipped.get(k, 0) + v
        for o in owned:
            where = "in your hold" if o.holding.station_id is None else "here"
            text = (
                f"{item(o.item.name)}: own {o.holding.quantity} {where} -> "
                f"{ctx.station_name(o.sell_station.station_id, True)}"
                f" {price(num(o.sell.price), o.sell.price, o.item.volume_cu)}"
                f"{age(o.sell.observed_at, ctx.now)}, {gain(signed(o.profit), o.profit)}"
                f" ({num(o.cu)} cu, {sys_text(o.systems)})"
            )
            candidates.append((o.profit, text))

    candidates.sort(key=lambda c: -c[0])
    candidates = candidates[:LIST_LIMIT]
    within = "in " + scope if scope.startswith("th") else "within " + scope
    hold = hold_text(free, cargo_max)
    money = f", {num(credits)} cr" if credits is not None else ""
    from_here = f" from {ctx.station_name(ctx.here_station)}" if buy_local else ""
    if not candidates:
        hint = "widen with -j" if args.flags.get("jumps") is not None else "check -t"
        if args.flags.get("local"):
            hint = "try -j 1"
        return [
            *lines,
            f"No routes{from_here} {within} ({kinds}). Dock at more stations, or {hint}.",
        ]
    out = [f"Routes{from_here} {within} ({kinds}), {hold}{money}:", *lines]
    out += [f"{choice(n)} {text}" for n, (_, text) in enumerate(candidates, start=1)]
    if line := skipped_line(skipped):
        out.append(line)
    return out


# /evot between <station A> to <station B> ---------------------------------------


def plain_name(text: str) -> str:
    """A station name or location as compared: no capitals, punctuation,
    colour codes or extra spaces, so "AERONS patience" is "Aeron's Patience"
    and "latos m7" is "Latos M-7"."""
    text = re.sub(r"[^\w\s]", "", chat.plain(text).casefold())
    return " ".join(text.split())


def match_stations(names: Names, query: str) -> tuple[bool, list[routes.Station]]:
    """(exact, stations) for a name or a location ("Latos M-7"), compared with
    plain_name: an exact match, else the names and locations that start with the query."""
    q = plain_name(query)
    if not q:
        return False, []
    known = sorted(names.stations.values(), key=lambda s: (s.name, s.label))
    exact = [s for s in known if q in (plain_name(s.name), plain_name(s.label))]
    if exact:
        return True, exact
    return False, [
        s for s in known if plain_name(s.name).startswith(q) or plain_name(s.label).startswith(q)
    ]


def station_pair(ctx: Ctx, words: list[str]) -> tuple[routes.Station, routes.Station]:
    """The two stations typed after /evot between.

    Names have spaces, and the game may or may not keep the quotes around
    them, so every place to split the words is tried ("to" between them is
    optional). Exact names win over starts of names. Raises Refusal.
    """
    text = " ".join(words)
    if not text:
        raise Refusal(USAGE["between"])

    def pick(found: list[routes.Station], typed: str) -> routes.Station:
        if len(found) == 1:
            return found[0]
        shown = ", ".join(f"{s.name} ({s.label})" for s in found[:6])
        more = f" (+{len(found) - 6} more)" if len(found) > 6 else ""
        raise Refusal(f'Several stations match "{flt.strip_quotes(typed)}": {shown}{more}')

    _, one = match_stations(ctx.names, text)
    if one:
        to = pick(one, text)
        here = ctx.names.stations.get(ctx.here_station) if ctx.here_station else None
        if ctx.at_capship:
            raise Refusal(
                "You are docked in a capital ship, so name both stations: /evot between <A> to <B>"
            )
        if here is None:
            raise Refusal(
                "Dock first to go from where you are, or name both: /evot between <A> to <B>"
            )
        pair = here, to
    else:
        parts = text.split()
        splits = []
        for i in range(1, len(parts)):
            left, right = parts[:i], parts[i:]
            if right[0].lower() in ("to", "->") and len(right) > 1:
                right = right[1:]
            a_text, b_text = " ".join(left).rstrip(","), " ".join(right)
            a_exact, a = match_stations(ctx.names, a_text)
            b_exact, b = match_stations(ctx.names, b_text)
            if a and b:
                # Best first: exact names, then the fewest stations to choose from.
                rank = (-(a_exact + b_exact), len(a) * len(b))
                splits.append((rank, i, a, a_text, b, b_text))
        if not splits:
            raise Refusal(
                f'No two stations found in "{text}". Use names or locations as the game shows'
                " them: /evot between Kannik Hold to Latos M-7"
            )
        _, _, a, a_text, b, b_text = min(splits, key=lambda s: s[:2])
        pair = pick(a, a_text), pick(b, b_text)
    if pair[0].station_id == pair[1].station_id:
        raise Refusal("Name two different stations.")
    return pair


async def q_between(ctx: Ctx, args: Args) -> list[str]:
    a, b = station_pair(ctx, args.words)
    keep, kinds = type_filter(ctx, args)
    free, cargo_max = free_hold(ctx)
    # A full hold would leave nothing to compare: plan for an empty one.
    space = free or cargo_max
    params = ctx.scope.route_params(
        cargo_cu=float(space),
        credits=ctx.c.credits,
        from_station=a.station_id,
        to_station=b.station_id,
        limit=LIST_LIMIT,
    )
    buys, sells = await load_quotes(ctx.conn, ctx.since)
    buys = [q for q in buys if q.station_id == a.station_id and keep(q.item_type_id)]
    sells = [q for q in sells if q.station_id == b.station_id and keep(q.item_type_id)]
    days = flt.as_text("max_price_age_days", ctx.max_age_days)
    for st, quotes, what in ((a, buys, "for sale at"), (b, sells, "bought by")):
        if not quotes:
            return [f"No {kinds} known {what} {st.name} ({st.label}) in the last {days} days."]
    links, sys_links = await load_links(ctx.conn), await load_system_links(ctx.conn)
    found, skipped = routes.rank_routes(
        buys, sells, ctx.names.items, ctx.names.stations, links, params, ctx.now, sys_links
    )
    hops = routes.Reach(links, params, sys_links).system_hops(a.sector_id, b.sector_id)
    trip = (
        f"{ctx.station_name(a.station_id, True)} to {ctx.station_name(b.station_id, True)},"
        f" {sys_text(hops)}"
    )
    if not found:
        if skipped["unaffordable"]:
            return [f"{trip}: not enough credits or cargo space for any profitable goods."]
        return [f"{trip}: no {kinds} known to make a profit."]
    money = f", {num(ctx.c.credits)} cr" if ctx.c.credits is not None else ""
    out = [f"{trip} ({kinds}), {hold_text(space, cargo_max)}{money}:"]
    for n, r in enumerate(found, start=1):
        tid = r.item.item_type_id
        out.append(
            f"{choice(n)} {item(r.item.name)} x{r.units}:"
            f" buy {ctx.price(r.buy.price, tid)}{age(r.buy.observed_at, ctx.now)},"
            f" sell {ctx.price(r.sell.price, tid)}{age(r.sell.observed_at, ctx.now)},"
            f" {gain(signed(r.profit_per_hold), r.profit_per_hold)}"
        )
    return out


# /evot here --------------------------------------------------------------------


async def q_here(ctx: Ctx, args: Args) -> list[str]:
    if args.words:
        raise Refusal(USAGE["here"])
    station = ctx.here_station
    if not station and not ctx.at_capship:
        raise Refusal("Dock first: /evot here shows what this station pays.")
    keep, _ = type_filter(ctx, args) if args.flags.get("types") else (lambda _i: True, "")
    held = await ship_cargo(ctx)
    gear = 0
    if not args.flags.get("all"):
        # The ship, its weapons and equipment are not trade goods.
        gear = sum(1 for h in held if not ctx.names.is_trade_good(h.item_type_id))
        held = [h for h in held if ctx.names.is_trade_good(h.item_type_id)]
    cargo = [h for h in held if keep(h.item_type_id)]
    gear_line = (
        f"Left out: {gear} ship and equipment item{'s' if gear != 1 else ''}"
        " (/evot here -a shows them)."
    )
    if not cargo:
        out = ["Your ship carries no cargo. /evot routes suggests what to buy."]
        return out + [gear_line] if gear else out
    params, scope = range_params(ctx, args)
    reach = routes.Reach(await load_links(ctx.conn), params, await load_system_links(ctx.conn))
    _, sells = await load_quotes(ctx.conn, ctx.since)
    by_item: dict[int, list[routes.Quote]] = {}
    for q in sells:
        by_item.setdefault(q.item_type_id, []).append(q)

    used = sum(
        (h.quantity or 0) * (ctx.names.items[h.item_type_id].volume_cu or 0)
        for h in cargo
        if h.item_type_id in ctx.names.items
    )
    if station:
        out = [f"{ctx.station_name(station)} pays for your cargo ({num(used)} cu):"]
    else:
        out = [f"Capital ship: no prices kept here. Best for your cargo ({num(used)} cu):"]
    for n, h in enumerate(cargo, start=1):
        qty = h.quantity or 0
        name = h.name or ctx.names.item_name(h.item_type_id) or f"Item {h.item_type_id}"
        quotes = by_item.get(h.item_type_id, [])
        here_q = next((q for q in quotes if q.station_id == station), None)
        best_q, best_st = None, None
        for q in sorted(quotes, key=lambda q: -q.price):
            st = ctx.names.stations.get(q.station_id)
            if q.station_id == station or st is None:
                continue
            if reach.allowed(st) and reach.in_range(st):
                best_q, best_st = q, st
                break
        if here_q:
            text = f"here {ctx.price(here_q.price, h.item_type_id)} = {num(here_q.price * qty)}"
        else:
            text = "here: not bought" if station else ""
        here_price = here_q.price if here_q else 0
        if best_q and best_q.price > here_price:
            hops = (
                reach.system_hops(ctx.here_sector, best_st.sector_id) if ctx.here_sector else None
            )
            more = (best_q.price - here_price) * qty
            old = age(best_q.observed_at, ctx.now).strip(" ()")
            text += (
                f" | {ctx.station_name(best_st.station_id, True)}"
                f" {ctx.price(best_q.price, h.item_type_id)}"
                f" ({gain(signed(more), more)}, {sys_text(hops)}{', ' + old if old else ''})"
            )
        elif here_q:
            text += " | best here"
        else:
            text += f" | no other buyer known in {scope}"
        out.append(f"{choice(n)} {item(name)} x{qty}: {text.removeprefix(' | ')}")
    if gear:
        out.append(gear_line)
    return out


# /evot best <item> ------------------------------------------------------------


def match_items(names: Names, query: str) -> list[tuple[int, str]]:
    """Exact name first, else names that start with the query (case ignored)."""
    q = query.strip().lower()
    if q in names.item_ids:
        tid = names.item_ids[q]
        return [(tid, names.items[tid].name)]
    found = [(tid, names.items[tid].name) for n, tid in names.item_ids.items() if n.startswith(q)]
    return sorted(found, key=lambda x: x[1])


async def q_best(ctx: Ctx, args: Args) -> list[str]:
    query = " ".join(args.words)
    if not query:
        raise Refusal(USAGE["best"])
    matches = match_items(ctx.names, query)
    if not matches:
        return [
            f'No item called "{query}". Check the spelling, or dock where it is sold so its'
            " name is recorded."
        ]
    if len(matches) > 1:
        shown = " ".join(
            f"{choice(n)} {item(name)}" for n, (_, name) in enumerate(matches[:8], start=1)
        )
        more = f" (+{len(matches) - 8} more)" if len(matches) > 8 else ""
        return [f"Did you mean: {shown}{more}? /evot best <full name>"]
    tid, name = matches[0]
    params, scope = range_params(ctx, args)
    reach = routes.Reach(await load_links(ctx.conn), params, await load_system_links(ctx.conn))
    buys, sells = await load_quotes(ctx.conn, ctx.since)

    def usable(q: routes.Quote) -> bool:
        st = ctx.names.stations.get(q.station_id)
        return st is not None and reach.allowed(st) and reach.in_range(st)

    sellers = sorted(
        (q for q in buys if q.item_type_id == tid and usable(q)), key=lambda q: q.price
    )
    payers = sorted(
        (q for q in sells if q.item_type_id == tid and usable(q)), key=lambda q: -q.price
    )
    within = "in " + scope if scope.startswith("th") else "within " + scope
    if not sellers and not payers:
        return [f"No prices for {item(name)} {within}."]

    def quote(n: int, q: routes.Quote) -> str:
        return (
            f"{choice(n)} {ctx.station_name(q.station_id)} {ctx.price(q.price, tid)}"
            f"{age(q.observed_at, ctx.now)}"
        )

    out = [f"{item(name)}, {within}:"]
    n = 0
    parts = []
    for q in sellers[:2]:
        n += 1
        parts.append(quote(n, q))
    out.append("Cheapest: " + ("  ".join(parts) if parts else "no seller known"))
    parts = []
    for q in payers[:2]:
        n += 1
        parts.append(quote(n, q))
    out.append("Best pay: " + ("  ".join(parts) if parts else "no buyer known"))
    best = None
    for b in sellers[: routes.PAIRS_PER_ITEM]:
        for s in payers[: routes.PAIRS_PER_ITEM]:
            if s.station_id == b.station_id or s.price <= b.price:
                continue
            if best is None or s.price - b.price > best[1].price - best[0].price:
                best = (b, s)
    if best:
        b, s = best
        hops = reach.system_hops(
            ctx.names.stations[b.station_id].sector_id, ctx.names.stations[s.station_id].sector_id
        )
        n += 1
        out.append(
            f"Best trade: {choice(n)} buy {ctx.station_name(b.station_id)}, sell "
            f"{ctx.station_name(s.station_id)}, {gain(signed(s.price - b.price), s.price - b.price)}"
            f" per unit ({sys_text(hops)})"
        )
    return out


# /evo stock -----------------------------------------------------------------


async def q_stock(ctx: Ctx, args: Args) -> list[str]:
    if args.words:
        raise Refusal(USAGE["stock"])
    if "sort_name" in args.flags and "sort_qty" in args.flags:
        raise Refusal("Choose one sort")
    limit = args.flags.get("limit")
    if limit == 0:
        raise Refusal(USAGE["stock"])
    data = await stockpile_data(ctx.conn, ctx.char, ctx.max_age_days, ctx.station_ok, now=ctx.now)
    if not data["taken_at"]:
        return ["No inventory recorded yet. /evo sync sends it."]
    items = data["items"]
    if not items:
        return ["You own nothing, as of the last inventory."]
    if "sort_name" in args.flags:
        desc = args.flags["sort_name"] == "desc"
        items = sorted(items, key=lambda i: (i["item_name"] or "").lower(), reverse=desc)
    else:
        asc = args.flags.get("sort_qty") == "asc"
        items = sorted(items, key=lambda i: i["quantity"] or 0, reverse=not asc)
    total = len(items)
    if limit:
        items = items[:limit]
    taken = datetime.fromisoformat(data["taken_at"])
    stale = (ctx.now - taken).total_seconds() > 3600
    count = f"{len(items)} of {total}" if len(items) < total else plural(total, "item")
    head = f"Your stock ({count})"
    if stale:
        head += f", as of {age(taken, ctx.now).strip(' ()').replace(' old', '')} ago"
        head += "; /evo sync to update"
    out = [head + ":"]
    for i in items:
        loc = i["location"]
        where = (
            "in your ship"
            if loc["station_id"] is None
            else f"at {loc['name'] or 'Station ' + str(loc['station_id'])}"
            + (f" ({loc['location']})" if loc["location"] else "")
        )
        best = i["best_sell_price"]
        worth = "?"
        if best:
            # The total, coloured by what the station pays per cu.
            worth = price(num(best * (i["quantity"] or 0)), best, ctx.volume(i["item_type_id"]))
        out.append(f"{item(i['item_name'] or '?')} x{i['quantity'] or 0} {where}, worth {worth}")
    return out


# /evo ledger ----------------------------------------------------------------


async def q_ledger(ctx: Ctx, args: Args) -> list[str]:
    if args.words:
        raise Refusal(USAGE["ledger"])
    days = args.flags.get("days", 1)
    if days < 1:
        raise Refusal(USAGE["ledger"])
    period = "Last day" if days == 1 else f"Last {days} days"
    data = await ledger_data(ctx.conn, ctx.char, ctx.now - timedelta(days=days), None)
    left_out = args.flags.get("filter", [])
    rows = [r for r in data["transactions"] if r["category"] not in left_out]
    without = f" without {', '.join(left_out)}" if left_out else ""
    if not rows:
        return [f"Nothing recorded in the {period.lower()}{without}."]
    t = data["totals"]
    by_category = {c: v for c, v in t["by_category"].items() if c not in left_out}
    net = sum(by_category.values())
    out = [f"{period}{without}: {gain(signed(net), net)} cr"]
    if args.flags.get("totals"):
        return out
    goods = [r for r in rows if r["category"] == "trade"]
    sales = [r for r in goods if r["kind"] == "sell"]
    buys = [r for r in goods if r["kind"] == "buy"]
    by_item: dict[str, int] = {}
    for r in sales:
        if r["profit"] is not None:
            key = r["item_name"] or "?"
            by_item[key] = by_item.get(key, 0) + r["profit"]
    best = max(by_item.items(), key=lambda kv: kv[1], default=None)
    best_text = (
        f"; best {item(best[0])} {gain(signed(best[1]), best[1])}" if best and best[1] > 0 else ""
    )
    if "trade" in by_category:
        trade = by_category.pop("trade")
        out.append(
            f"Trade: {gain(signed(trade), trade)} ({plural(len(sales), 'sale')},"
            f" {plural(len(buys), 'buy')}{best_text})"
        )
    if "trade" not in left_out and (t["realized_profit"] or t["sales_with_unknown_cost"]):
        unknown = t["sales_with_unknown_cost"]
        note = f", {plural(unknown, 'sale')} with unknown cost left out" if unknown else ""
        profit = t["realized_profit"]
        out.append(f"Profit on sales: {gain(signed(profit), profit)}{note}")
    others = [f"{c.capitalize()}: {gain(signed(v), v)}" for c, v in by_category.items() if v]
    if others:
        out.append("   ".join(others))
    if crystals := sum(r["crystals_change"] for r in rows):
        out.append(f"Crystals: {gain(signed(crystals), crystals)}")
    return out


# /evo filters and /evo set <filter> <value> --------------------------------------


def filter_lines(char: str, filters: flt.Filters, updated_at: datetime | None) -> list[str]:
    """The filters as "key = value" lines; the plugin's settings window reads them."""
    saved = "saved" if updated_at else "the defaults"
    out = [f"Filters for {char} ({saved}), used by every page and command:"]
    for key in flt.FILTER_NAMES:
        out.append(f"{key} = {flt.as_text(key, getattr(filters, key))}")
    out.append("Change one: /evo set <filter> <value> (or the Filters line in the web UI).")
    return out


async def q_filters(ctx: Ctx, words: list[str]) -> list[str]:
    if words:
        raise Refusal("Usage: /evo filters")
    stored, updated_at = await flt.load(ctx.conn, ctx.char)
    return filter_lines(ctx.char, stored, updated_at)


SET_USAGE = (
    "Usage: /evo set <filter> <value>, e.g. /evo set max_systems 3, /evo set spaces safe, "
    '/evo set exclude_stations +"Latos M-7". Filters: ' + ", ".join(flt.FILTER_NAMES)
)


async def q_set_filter(ctx: Ctx, words: list[str]) -> list[str]:
    """Change filters and save them. The words are a filter and its value
    (from /evo set), or several filter=value words (from the settings window)."""
    if not words:
        raise Refusal(SET_USAGE)
    if all("=" in w for w in words):
        pairs = [tuple(w.split("=", 1)) for w in words]
    else:
        if len(words) < 2:
            raise Refusal(SET_USAGE)
        pairs = [(words[0], " ".join(words[1:]))]
    stored, _ = await flt.load(ctx.conn, ctx.char)
    new = stored
    try:
        for key, value in pairs:
            new = flt.change(new, key, value)
        new = flt.canonical(new, ctx.names)
    except (flt.BadValue, flt.UnknownNames) as exc:
        return [f"Not saved: {exc}."]
    keys = [k.strip().lower() for k, _ in pairs]
    updated_at = await flt.save(ctx.conn, ctx.char, new)
    await ctx.conn.commit()
    done = ", ".join(f"{k} = {flt.as_text(k, getattr(new, k))}" for k in dict.fromkeys(keys))
    return [f"Saved: {done}.", *filter_lines(ctx.char, new, updated_at)[1:-1]]


# The words after these are values, not flags: they skip parse_args.
FILTER_COMMANDS = {"filters": q_filters, "set_filter": q_set_filter}


# Entry point -------------------------------------------------------------------

COMMANDS = {
    "routes": q_routes,
    "between": q_between,
    "here": q_here,
    "best": q_best,
    "stock": q_stock,
    "ledger": q_ledger,
}


async def answer(conn: AsyncConnection, msg: Query, now: datetime | None = None) -> list[str]:
    """Chat lines answering one query. Never raises for bad input."""
    name = msg.payload.name.lower()
    if name not in COMMANDS and name not in FILTER_COMMANDS:
        return [f"Unknown query: {name}. Try /evo help."]
    try:
        args = None if name in FILTER_COMMANDS else parse_args(name, msg.payload.args)
        names = await Names(conn).load()
        scope = await flt.resolve(conn, names, msg.char)
        ctx = Ctx(conn, msg.char, msg.payload.context, names, now or datetime.now(UTC), scope)
        if args and args.flags.get("safe"):
            unsafe = await unsafe_stations(conn, msg.char, names)
            if unsafe is None:
                raise Refusal("-s needs your faction standings: dock once, then try again.")
            scope.unsafe_stations = unsafe
        if args is None:
            lines = await FILTER_COMMANDS[name](ctx, list(msg.payload.args))
        else:
            lines = await COMMANDS[name](ctx, args)
    except Refusal as r:
        lines = [str(r)]
    if len(lines) > MAX_LINES:
        lines = lines[: MAX_LINES - 1] + [f"... and {len(lines) - MAX_LINES + 1} more lines."]
    return lines
