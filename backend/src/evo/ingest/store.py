"""Store one validated message: raw_events first, then the working tables.

Everything for one message runs in one transaction, committed before the
ack is sent (docs/specs/ingest-and-database.md).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import case, delete, func, null, select, update
from sqlalchemy.dialects.postgresql import distinct_on, insert
from sqlalchemy.ext.asyncio import AsyncConnection

from evo import config, ids, seed
from evo import gear as gear_texts
from evo import missions as mission_texts
from evo.db.schema import (
    best_price_observations,
    character_achievements,
    character_licences,
    character_standings,
    characters,
    commodities,
    crystal_changes,
    desired_items,
    factions,
    gear,
    gear_offers,
    gear_prices,
    inventory_items,
    inventory_snapshots,
    mission_offers,
    missions,
    price_observations,
    raw_events,
    sector_links,
    sectors,
    stations,
    system_links,
    systems,
    transactions,
)
from evo.models.messages import (
    BestPrice,
    Character,
    Crystals,
    Docked,
    GearOffer,
    Hello,
    InventorySnapshot,
    ItemDetails,
    Message,
    MissionBoard,
    SectorChanged,
    StationInfo,
    StationSnapshot,
    Transaction,
)

log = logging.getLogger("evo.ingest")


def _time(ts: int) -> datetime:
    return datetime.fromtimestamp(ts, UTC)


async def store_message(conn: AsyncConnection, msg: Message, seed_dir: Path | None = None) -> bool:
    """Store msg. Returns False when it was already stored (a duplicate)."""
    result = await conn.execute(
        insert(raw_events)
        .values(
            msg_id=msg.id,
            type=msg.type,
            char=msg.char,
            protocol_v=msg.v,
            plugin_version=msg.plugin,
            ts=_time(msg.ts),
            message=msg.model_dump(mode="json"),
        )
        .on_conflict_do_nothing(index_elements=["msg_id"])
        .returning(raw_events.c.id)
    )
    if result.first() is None:
        return False

    at = _time(msg.ts)
    await conn.execute(
        insert(characters)
        .values(char=msg.char, first_seen=at, last_seen=at)
        .on_conflict_do_update(
            index_elements=["char"],
            set_={"last_seen": func.greatest(characters.c.last_seen, at)},
        )
    )
    match msg:
        case Hello():
            await _hello(conn, msg, seed_dir or config.seed_dir())
        case Docked():
            await _docked(conn, msg)
        case StationSnapshot():
            await _station_snapshot(conn, msg)
        case SectorChanged():
            await _sector_changed(conn, msg)
        case Transaction():
            await _transaction(conn, msg)
        case InventorySnapshot():
            await _inventory_snapshot(conn, msg)
        case BestPrice():
            await _best_price(conn, msg)
        case Crystals():
            await _crystals(conn, msg)
        case Character():
            await _character(conn, msg)
        case StationInfo():
            await _station_info(conn, msg)
        case ItemDetails():
            await _item_details(conn, msg)
        case MissionBoard():
            await _mission_board(conn, msg)
    return True


# hello ---------------------------------------------------------------------


async def _hello(conn: AsyncConnection, msg: Hello, seed_dir: Path) -> None:
    """Check the seed list's system IDs against the game's SystemNames table.

    A wrong system ID is corrected, and the stations not yet docked at in
    that system are placed again with the right sector and station IDs.
    """
    await _factions(conn, msg)
    game = {s.system_id: s.name for s in msg.payload.systems}
    if not game:
        return
    rows = (await conn.execute(select(systems.c.system_id, systems.c.name, systems.c.space))).all()
    ours = {r.system_id: r.name for r in rows}
    space = {r.name: r.space for r in rows}
    by_name = {r.name: r.system_id for r in rows}
    now = _time(msg.ts)

    wrong = {sid: name for sid, name in game.items() if ours.get(sid) != name}
    if wrong:
        for sid, name in sorted(wrong.items()):
            if name in by_name:
                log.warning(
                    "seed list has system %s as ID %s, the game says %s; corrected. "
                    "Update db-batch/seed/systems.csv to match.",
                    name,
                    by_name[name],
                    sid,
                )
            else:
                log.warning("system %s (ID %s) is not in the seed list; added", name, sid)
        # Rows that clash with the game's list: same name or same ID.
        old_ids = {by_name[n] for n in wrong.values() if n in by_name} | (set(wrong) & set(ours))
        displaced = {sid: ours[sid] for sid in old_ids if ours[sid] not in game.values()}
        await conn.execute(
            delete(stations).where(
                stations.c.system_id.in_(old_ids), stations.c.confirmed_at.is_(None)
            )
        )
        await conn.execute(delete(systems).where(systems.c.system_id.in_(old_ids)))
        await conn.execute(
            insert(systems),
            [
                {"system_id": sid, "name": name, "space": space.get(name), "confirmed_at": now}
                for sid, name in wrong.items()
            ],
        )
        for sid, name in displaced.items():
            log.warning("system %s (seed ID %s) is not in the game's list", name, sid)
            await conn.execute(
                insert(systems)
                .values(system_id=sid, name=name, space=space.get(name))
                .on_conflict_do_nothing()
            )
        await seed.load_stations(conn, seed_dir, only_system_ids=set(wrong) | set(displaced))
        # The new rows have no map position, and the links point at old IDs:
        # fill both in again from the seed list, by name.
        await seed.load_map_positions(conn, seed_dir)
        await conn.execute(delete(system_links))
        await seed.load_system_links(conn, seed_dir)

    await conn.execute(
        update(systems)
        .where(systems.c.system_id.in_(list(game)), systems.c.confirmed_at.is_(None))
        .values(confirmed_at=now)
    )


async def _factions(conn: AsyncConnection, msg: Hello) -> None:
    """The game's factions. A text the game left out keeps its stored value."""
    for f in msg.payload.factions:
        new = {"name": f.name, "full_name": f.full_name, "description": f.description}
        await conn.execute(
            insert(factions)
            .values(faction_id=f.faction_id, **new)
            .on_conflict_do_update(
                index_elements=["faction_id"],
                set_={k: v for k, v in new.items() if v is not None},
            )
        )


# character -----------------------------------------------------------------


async def _add_changes(conn, table, key: str, char: str, at: datetime, rows: list[dict]) -> None:
    """Add the rows that differ from the character's newest ones."""
    newest = (
        select(table)
        .where(table.c.char == char)
        .ext(distinct_on(table.c[key]))
        .order_by(table.c[key], table.c.observed_at.desc())
    )
    before = {r[key]: r for r in (await conn.execute(newest)).mappings()}
    for row in rows:
        old = before.get(row[key])
        if old is not None and all(old[k] == v for k, v in row.items()):
            continue
        values = {k: v for k, v in row.items() if k != key}
        await conn.execute(
            insert(table)
            .values(char=char, observed_at=at, **row)
            .on_conflict_do_update(index_elements=["char", key, "observed_at"], set_=values)
        )


async def _character(conn: AsyncConnection, msg: Character) -> None:
    p, at = msg.payload, _time(msg.ts)
    licences = [i.model_dump(include=set(_LICENCE_FIELDS)) for i in p.licences]
    await _add_changes(conn, character_licences, "licence", msg.char, at, licences)
    standings = [i.model_dump(include={"faction_id", "standing", "word"}) for i in p.standings]
    await _add_changes(conn, character_standings, "faction_id", msg.char, at, standings)
    for a in p.achievements:
        row = a.model_dump(include=set(_ACHIEVEMENT_FIELDS))
        await conn.execute(
            insert(character_achievements)
            .values(char=msg.char, **row)
            .on_conflict_do_update(index_elements=["char", "type"], set_=row)
        )


_LICENCE_FIELDS = ("licence", "level", "xp", "xp_level", "xp_next")
_ACHIEVEMENT_FIELDS = ("type", "level", "name", "title", "category", "progress", "goal")


# docked ------------------------------------------------------------------


async def _is_station(conn: AsyncConnection, station_id: int, dock_kind: str | None = None) -> bool:
    """False for a capital ship, which must not become a station (issue #42).

    The plugin says so since 0.10.0. Without its word the ID tells: a capital
    ship's points at a system that does not exist (api-findings pattern 17).
    """
    if dock_kind is not None:
        return dock_kind == "station"
    return (
        await conn.execute(
            select(systems.c.system_id).where(
                systems.c.system_id == ids.system_of_station(station_id)
            )
        )
    ).first() is not None


async def _touch_sector(conn: AsyncConnection, sector_id: int, at: datetime, **extra) -> None:
    system_id, _, _ = ids.split_sector_id(sector_id)
    values = {
        "sector_id": sector_id,
        "system_id": system_id,
        "grid": ids.grid_label(sector_id),
        "first_seen": at,
        "last_seen": at,
        **extra,
    }
    set_ = {"last_seen": func.greatest(sectors.c.last_seen, at), **extra}
    await conn.execute(
        insert(sectors)
        .values(values)
        .on_conflict_do_update(index_elements=["sector_id"], set_=set_)
    )


async def _docked(conn: AsyncConnection, msg: Docked) -> None:
    """Confirm the station against the seed list (decision 0009)."""
    p = msg.payload
    at = _time(msg.ts)
    if not await _is_station(conn, p.station_id, p.dock_kind):
        # Nothing to confirm: the ship moves and its ID is no station's. Where
        # you are docked is read from the message itself (data.whereabouts).
        # Plugins before 0.10.0 worked the sector out from the ID, wrongly.
        if p.dock_kind is not None:
            await _touch_sector(conn, p.sector_id, at)
        return
    await _touch_sector(conn, p.sector_id, at)
    if ids.sector_of_station(p.station_id) != p.sector_id:
        log.warning(
            "station %s (%s) does not follow the ID formula for sector %s",
            p.station_name,
            p.station_id,
            p.sector_id,
        )

    row = (
        await conn.execute(select(stations).where(stations.c.station_id == p.station_id))
    ).first()
    if row is not None:
        values = {"faction_id": p.faction, "last_docked_at": at}
        if p.dynamic_economy is not None:
            values["dynamic_economy"] = p.dynamic_economy
        if row.confirmed_at is None:
            values["confirmed_at"] = at
        if row.name != p.station_name:
            log.warning(
                "station %s: seed list says %r, the game says %r; using the game's name",
                p.station_id,
                row.name,
                p.station_name,
            )
            values["name"] = p.station_name
            values["seed_name"] = row.seed_name or row.name
        await conn.execute(
            update(stations).where(stations.c.station_id == p.station_id).values(values)
        )
        return

    # Not under this ID: look for the seed row by sector, then by name.
    seed_row = (
        await conn.execute(
            select(stations)
            .where(stations.c.confirmed_at.is_(None))
            .where((stations.c.sector_id == p.sector_id) | (stations.c.name == p.station_name))
            .order_by((stations.c.sector_id == p.sector_id).desc())
            .limit(1)
        )
    ).first()
    values = {
        "station_id": p.station_id,
        "name": p.station_name,
        "sector_id": p.sector_id,
        "system_id": p.system_id,
        "faction_id": p.faction,
        "confirmed_at": at,
        "last_docked_at": at,
        "dynamic_economy": p.dynamic_economy,
    }
    if seed_row is None:
        log.warning(
            "station %s (%s) in %s is not in the seed list; added",
            p.station_name,
            p.station_id,
            p.sector_id,
        )
    else:
        log.warning(
            "seed list has %s as station ID %s, the game says %s (%s); corrected",
            seed_row.name,
            seed_row.station_id,
            p.station_id,
            p.station_name,
        )
        await conn.execute(delete(stations).where(stations.c.station_id == seed_row.station_id))
        values |= {
            "station_type": seed_row.station_type,
            "faction": seed_row.faction,
            "from_seed": True,
            "seed_name": seed_row.name if seed_row.name != p.station_name else None,
        }
    await conn.execute(insert(stations).values(values))


# station_snapshot ----------------------------------------------------------


async def _ensure_station(conn: AsyncConnection, station_id: int) -> None:
    """Snapshots follow a docked message, but never fail if one went missing."""
    sector = ids.sector_of_station(station_id)
    system_id, _, _ = ids.split_sector_id(sector)
    await conn.execute(
        insert(stations)
        .values(
            station_id=station_id,
            name=f"Station {station_id}",
            sector_id=sector,
            system_id=system_id,
        )
        .on_conflict_do_nothing(index_elements=["station_id"])
    )


async def _fixed_station(conn: AsyncConnection, station_id: int | None) -> int | None:
    """The station of a payment, added if needed; None for a capital ship."""
    if station_id is None or not await _is_station(conn, station_id):
        return None
    await _ensure_station(conn, station_id)
    return station_id


async def _ensure_commodity(conn: AsyncConnection, item_type_id: int, name: str, extra: dict):
    """Link an item type ID to its commodity row, adding the row if needed."""
    existing = (
        await conn.execute(
            select(commodities.c.item_name, commodities.c.item_type_id).where(
                (commodities.c.item_type_id == item_type_id) | (commodities.c.item_name == name)
            )
        )
    ).all()
    by_id = next((r for r in existing if r.item_type_id == item_type_id), None)
    by_name = next((r for r in existing if r.item_name == name), None)
    if by_id is not None:
        if by_id.item_name != name:
            log.warning(
                "item type %s was called %r, the game now says %r",
                item_type_id,
                by_id.item_name,
                name,
            )
        return
    if by_name is not None:
        if by_name.item_type_id is not None:
            log.warning(
                "commodity %r had item type %s, the game says %s; using the game's",
                name,
                by_name.item_type_id,
                item_type_id,
            )
        await conn.execute(
            update(commodities)
            .where(commodities.c.item_name == name)
            .values(item_type_id=item_type_id)
        )
        return
    log.warning("commodity %r (item type %s) is not in the seed list; added", name, item_type_id)
    await conn.execute(
        insert(commodities).values(item_name=name, item_type_id=item_type_id, **extra)
    )


async def _station_snapshot(conn: AsyncConnection, msg: StationSnapshot) -> None:
    p = msg.payload
    at = _time(msg.ts)
    if not await _is_station(conn, p.station_id, p.dock_kind):
        return  # a capital ship's prices are kept in raw_events only
    await _ensure_station(conn, p.station_id)

    prices: dict[int, dict] = {}
    for item in p.merch:
        await _ensure_commodity(
            conn, item.item_type_id, item.name, {"volume_cu": item.volume, "mass_kg": item.mass}
        )
        prices.setdefault(item.item_type_id, {})["buy_price"] = item.buy_price
    for item in p.sellable:
        await _ensure_commodity(conn, item.item_type_id, item.name, {})
        prices.setdefault(item.item_type_id, {})["sell_price"] = item.sell_price

    if prices:
        await conn.execute(
            insert(price_observations),
            [
                {
                    "station_id": p.station_id,
                    "item_type_id": item_type_id,
                    "observed_at": at,
                    "buy_price": v.get("buy_price"),
                    "sell_price": v.get("sell_price"),
                    "source": p.reason,
                    "char": msg.char,
                    "msg_id": msg.id,
                }
                for item_type_id, v in prices.items()
            ],
        )

    await _desired(conn, msg, at)


async def _desired(conn: AsyncConnection, msg: StationSnapshot, at: datetime) -> None:
    """Store a station's shortage list when it differs from its last one.

    The same list again only moves its last_seen_at. An empty list is skipped:
    it can also mean that the game had not loaded the list yet.
    """
    names, station_id = msg.payload.desired, msg.payload.station_id
    if not names:
        return
    di = desired_items
    newest = (
        select(di.c.msg_id)
        .where(di.c.station_id == station_id)
        .order_by(di.c.id.desc())
        .limit(1)
        .scalar_subquery()
    )
    last = (
        await conn.execute(
            select(di.c.item_name, di.c.last_seen_at, di.c.msg_id)
            .where(di.c.msg_id == newest)
            .order_by(di.c.rank)
        )
    ).all()
    if last:
        if at < last[0].last_seen_at:
            return  # late, from the outbox: a newer list is already stored
        if [r.item_name for r in last] == names:
            await conn.execute(
                update(di).where(di.c.msg_id == last[0].msg_id).values(last_seen_at=at)
            )
            return
    await conn.execute(
        insert(di),
        [
            {
                "station_id": station_id,
                "observed_at": at,
                "last_seen_at": at,
                "rank": i,
                "item_name": name,
                "msg_id": msg.id,
            }
            for i, name in enumerate(names, start=1)
        ],
    )


# sector_changed ------------------------------------------------------------


async def _sector_changed(conn: AsyncConnection, msg: SectorChanged) -> None:
    p = msg.payload
    at = _time(msg.ts)
    extra = {}
    if p.monitored_status is not None:
        extra["monitored_status"] = str(p.monitored_status)
    await _touch_sector(conn, p.to_sector_id, at, **extra)
    if p.from_sector_id is None or p.from_sector_id == p.to_sector_id:
        return
    await _touch_sector(conn, p.from_sector_id, at)
    await conn.execute(
        insert(sector_links)
        .values(
            from_sector_id=p.from_sector_id,
            to_sector_id=p.to_sector_id,
            first_seen=at,
            last_seen=at,
        )
        .on_conflict_do_update(
            index_elements=["from_sector_id", "to_sector_id"],
            set_={
                "last_seen": func.greatest(sector_links.c.last_seen, at),
                "times_seen": sector_links.c.times_seen + 1,
            },
        )
    )


# Ships and equipment (Phase 5) ------------------------------------------------


async def _see_gear(
    conn: AsyncConnection, at: datetime, item_type_id: int, name: str, kind: str, **texts
) -> None:
    """Add or update one item. Texts the message leaves out keep their value."""
    known = {k: v for k, v in texts.items() if v is not None}
    await conn.execute(
        insert(gear)
        .values(
            item_type_id=item_type_id, name=name, kind=kind, first_seen=at, last_seen=at, **known
        )
        .on_conflict_do_update(
            index_elements=["item_type_id"],
            set_={
                "name": name,
                "kind": kind,
                "last_seen": func.greatest(gear.c.last_seen, at),
                **known,
            },
        )
    )


async def _item_details(conn: AsyncConnection, msg: ItemDetails) -> None:
    at = _time(msg.ts)
    for i in msg.payload.items:
        if i.kind == "commodities":
            _, story = gear_texts.read_texts(i.extendeddesc, i.longdesc)
            if story:
                # The docking's station_snapshot, sent first, has linked the ID
                # to the row. This message only adds a text, so it never does.
                await conn.execute(
                    update(commodities)
                    .where(
                        (commodities.c.item_type_id == i.item_type_id)
                        | (commodities.c.item_name == i.name)
                    )
                    .values(description=story)
                )
            continue
        await _see_gear(
            conn,
            at,
            i.item_type_id,
            i.name,
            i.kind,
            sortgroup=i.sortgroup,
            short_desc=i.desc,
            extended_desc=i.extendeddesc,
            long_desc=i.longdesc,
            volume_cu=i.volume,
            mass_kg=round(i.mass * 1000, 3) if i.mass is not None else None,
            icon=i.icon,
        )


async def _gear_prices(
    conn: AsyncConnection, station_id: int, char: str, at: datetime, offers: dict[int, GearOffer]
) -> None:
    """What this character is charged, with their standing with the owner."""
    gp, cs = gear_prices, character_standings
    s = (
        await conn.execute(
            select(stations.c.faction_id, factions.c.faction_id.label("named"))
            .outerjoin(factions, factions.c.name == stations.c.faction)
            .where(stations.c.station_id == station_id)
        )
    ).first()
    owner = s.faction_id if s.faction_id is not None else s.named
    standing = (
        await conn.execute(
            select(cs.c.standing)
            .where(cs.c.char == char, cs.c.faction_id == owner, cs.c.observed_at <= at)
            .order_by(cs.c.observed_at.desc())
            .limit(1)
        )
    ).scalar()
    newest = (
        select(gp)
        .where(gp.c.station_id == station_id, gp.c.char == char)
        .ext(distinct_on(gp.c.item_type_id))
        .order_by(gp.c.item_type_id, gp.c.observed_at.desc())
    )
    before = {r.item_type_id: r for r in (await conn.execute(newest)).all()}
    for item_type_id, i in offers.items():
        values = {
            "buy_price": i.buy_price,
            "buy_crystals": i.buy_crystals or 0,
            "standing": standing,
            "cannot_buy_reason": i.cannot_buy_reason,
        }
        old = before.get(item_type_id)
        if old and old.last_seen_at > at:
            continue  # an old message, sent late
        key = {"station_id": station_id, "item_type_id": item_type_id, "char": char}
        if old and all(getattr(old, k) == v for k, v in values.items()):
            mine = [gp.c[k] == v for k, v in key.items()]
            await conn.execute(
                update(gp).where(*mine, gp.c.observed_at == old.observed_at).values(last_seen_at=at)
            )
            continue
        row = {**values, "last_seen_at": at}
        await conn.execute(
            insert(gp)
            .values(**key, observed_at=at, **row)
            .on_conflict_do_update(index_elements=[*key, "observed_at"], set_=row)
        )


async def _station_info(conn: AsyncConnection, msg: StationInfo) -> None:
    """What a station sells: a new row per change, and gone_at for what it dropped."""
    p, at, go = msg.payload, _time(msg.ts), gear_offers
    station_id = await _fixed_station(conn, p.station_id)
    if station_id is None or not p.gear:
        return
    offers = {i.item_type_id: i for i in p.gear}
    for i in offers.values():
        await _see_gear(conn, at, i.item_type_id, i.name, i.kind)
    await _gear_prices(conn, station_id, msg.char, at, offers)
    newest = (
        select(go)
        .where(go.c.station_id == station_id)
        .ext(distinct_on(go.c.item_type_id))
        .order_by(go.c.item_type_id, go.c.observed_at.desc())
    )
    before = {r.item_type_id: r for r in (await conn.execute(newest)).all()}
    if any(r.last_seen_at > at for r in before.values()):
        return  # an old message, sent late: what is stored is newer
    for item_type_id, i in offers.items():
        values = {
            "buy_price": i.buy_price,
            "buy_crystals": i.buy_crystals or 0,
            "locally_produced": i.locally_produced,
            "needed_levels": i.needed_levels,
            "prereqs": i.prereqs or {},
        }
        old = before.get(item_type_id)
        if old and old.gone_at is None and all(getattr(old, k) == v for k, v in values.items()):
            await conn.execute(
                update(go)
                .where(
                    go.c.station_id == station_id,
                    go.c.item_type_id == item_type_id,
                    go.c.observed_at == old.observed_at,
                )
                .values(last_seen_at=at)
            )
            continue
        row = {**values, "last_seen_at": at, "gone_at": None, "char": msg.char}
        await conn.execute(
            insert(go)
            .values(station_id=station_id, item_type_id=item_type_id, observed_at=at, **row)
            .on_conflict_do_update(
                index_elements=["station_id", "item_type_id", "observed_at"], set_=row
            )
        )
    dropped = [i for i, r in before.items() if r.gone_at is None and i not in offers]
    if dropped:
        await conn.execute(
            update(go)
            .where(
                go.c.station_id == station_id,
                go.c.item_type_id.in_(dropped),
                go.c.gone_at.is_(None),
            )
            .values(gone_at=at)
        )


# Missions (Phase 5) ----------------------------------------------------------


async def _mission_places(
    conn: AsyncConnection, station_id: int, msg: MissionBoard
) -> list[tuple[int | None, str]]:
    """Whose each mission is: a station, or the board's text for the place."""
    system_ids = {r.name.lower(): r.system_id for r in (await conn.execute(select(systems))).all()}
    by_sector: dict[int, list] = {}
    for s in (await conn.execute(select(stations).order_by(stations.c.station_id))).all():
        by_sector.setdefault(s.sector_id, []).append(s)
    out: list[tuple[int | None, str]] = []
    others = False  # the board has reached the missions of other stations
    for m in msg.payload.missions:
        if not m.place:
            # GUESS: the board lists its own station's missions first, then
            # other stations' by distance. Races and convoys come in between
            # those, without a place: they belong to no station.
            nobody = others or mission_texts.has_no_station(m.name)
            out.append((None if nobody else station_id, ""))
            continue
        others = True
        name, sector = mission_texts.read_place(m.place, system_ids)
        here = by_sector.get(sector, [])
        found = next((s for s in here if s.name == name), here[0] if len(here) == 1 else None)
        out.append((found.station_id, "") if found else (None, m.place))
    return out


async def _mission_board(conn: AsyncConnection, msg: MissionBoard) -> None:
    """What the board shows, and which of its earlier offers it no longer has."""
    p, at, mo = msg.payload, _time(msg.ts), mission_offers
    station_id = await _fixed_station(conn, p.station_id)
    if station_id is None or not p.missions:
        return
    listed: set[int] = set()
    for m, (owner, place) in zip(
        p.missions, await _mission_places(conn, station_id, msg), strict=True
    ):
        row = insert(missions).values(
            station_id=owner,
            place=place,
            name=m.name,
            type=mission_texts.mission_type(m.icon),
            first_seen_at=at,
            last_seen_at=at,
        )
        mission_id = (
            await conn.execute(
                row.on_conflict_do_update(
                    constraint="uq_missions",
                    set_={
                        "type": func.coalesce(row.excluded.type, missions.c.type),
                        "first_seen_at": func.least(missions.c.first_seen_at, at),
                        "last_seen_at": func.greatest(missions.c.last_seen_at, at),
                    },
                ).returning(missions.c.mission_id)
            )
        ).scalar_one()
        listed.add(mission_id)
        newer = mo.c.last_seen_at <= at
        await conn.execute(
            insert(mo)
            .values(
                mission_id=mission_id,
                description=mission_texts.offer_text(m.description),
                char=msg.char,
                board_station_id=station_id,
                first_seen_at=at,
                last_seen_at=at,
            )
            .on_conflict_do_update(
                index_elements=["mission_id", "description", "char"],
                set_={
                    "board_station_id": case((newer, station_id), else_=mo.c.board_station_id),
                    "first_seen_at": func.least(mo.c.first_seen_at, at),
                    "last_seen_at": func.greatest(mo.c.last_seen_at, at),
                    # An old message, sent late, brings nothing back.
                    "gone_at": case((mo.c.gone_at <= at, null()), else_=mo.c.gone_at),
                },
            )
        )
    # Only what this board showed before, or offers itself: another station's
    # board may list other missions, and so may another character's.
    own = select(missions.c.mission_id).where(missions.c.station_id == station_id)
    gone = (
        update(mo)
        .where(
            mo.c.char == msg.char,
            mo.c.gone_at.is_(None),
            mo.c.last_seen_at < at,
            (mo.c.board_station_id == station_id) | mo.c.mission_id.in_(own),
        )
        .values(gone_at=at)
    )
    if p.category != "All":
        # Part of the board: a mission that is missing may be behind the
        # filter. One that is listed comes with all its offers, such as each
        # convoy of Escort, because the filter hides whole categories.
        gone = gone.where(mo.c.mission_id.in_(listed))
    await conn.execute(gone)


# Phase 2: transaction, inventory_snapshot, best_price -----------------------


async def _item_type_by_name(conn: AsyncConnection, name: str | None) -> int | None:
    """The plugin may not know an inventory item's type; the name usually does."""
    if not name:
        return None
    return (
        await conn.execute(
            select(commodities.c.item_type_id).where(commodities.c.item_name == name)
        )
    ).scalar()


async def _transaction(conn: AsyncConnection, msg: Transaction) -> None:
    p = msg.payload
    item_type_id = p.item_type_id or await _item_type_by_name(conn, p.item_name)
    station_id = await _fixed_station(conn, p.station_id)
    await conn.execute(
        insert(transactions).values(
            char=msg.char,
            ts=_time(msg.ts),
            kind=p.kind,
            station_id=station_id,
            sector_id=p.sector_id,
            inventory_id=p.inventory_id,
            item_type_id=item_type_id,
            item_name=p.item_name,
            quantity=p.quantity,
            unit_price=p.unit_price,
            unit_cost=p.unit_cost,
            credits_change=p.credits_change,
            credits_after=p.credits_after,
            category=p.category,
            msg_id=msg.id,
        )
    )


async def _inventory_snapshot(conn: AsyncConnection, msg: InventorySnapshot) -> None:
    p = msg.payload
    snapshot_id = (
        await conn.execute(
            insert(inventory_snapshots)
            .values(char=msg.char, taken_at=_time(msg.ts), reason=p.reason, msg_id=msg.id)
            .returning(inventory_snapshots.c.id)
        )
    ).scalar_one()
    if not p.items:
        return
    names = {i.name for i in p.items if i.item_type_id is None and i.name}
    by_name: dict[str, int] = {}
    if names:
        rows = await conn.execute(
            select(commodities.c.item_name, commodities.c.item_type_id).where(
                commodities.c.item_name.in_(names), commodities.c.item_type_id.is_not(None)
            )
        )
        by_name = {r.item_name: r.item_type_id for r in rows}
    await conn.execute(
        insert(inventory_items),
        [
            {
                "snapshot_id": snapshot_id,
                "inventory_id": i.inventory_id,
                "item_type_id": i.item_type_id or by_name.get(i.name or ""),
                "item_name": i.name,
                "item_kind": i.type,
                "quantity": i.quantity,
                "location_station_id": i.location or None,  # 0 = in the ship
                "unit_cost": i.unit_cost,
            }
            for i in p.items
        ],
    )


async def _best_price(conn: AsyncConnection, msg: BestPrice) -> None:
    p = msg.payload
    if p.location_id is not None and ids.station_of_location(p.location_id) != p.station_id:
        log.warning("best price location %s does not match station %s", p.location_id, p.station_id)
    if not await _is_station(conn, p.station_id):
        log.warning("best price at %s, which is no station; not used", p.station_id)
        return
    await _ensure_station(conn, p.station_id)
    item_type_id = p.item_type_id or await _item_type_by_name(conn, p.item_name)
    system_id = p.system_id or ids.split_sector_id(ids.sector_of_station(p.station_id))[0]
    # The game's price covers the whole stack (Phase 2 finding), so store the
    # price per unit. Without a quantity (plugin 0.4.0) it stays as sent,
    # and latest_prices leaves the row out.
    price = round(p.price / p.quantity) if p.quantity and p.quantity > 0 else p.price
    await conn.execute(
        insert(best_price_observations).values(
            observed_at=_time(msg.ts),
            system_id=system_id,
            station_id=p.station_id,
            item_type_id=item_type_id,
            item_name=p.item_name,
            price=price,
            quantity=p.quantity,
            total_price=p.price,
            scope=p.scope,
            char=msg.char,
            msg_id=msg.id,
        )
    )


# Phase 4: crystals -----------------------------------------------------------


# The gem picture in a payment line, as the plugin writes its byte.
GEM = r"\128"


async def _crystals(conn: AsyncConnection, msg: Crystals) -> None:
    p = msg.payload
    # Plugin 0.8.0 also sent credits as crystals, and a payment of both twice:
    # "2<gem> added ..." and then "9,816c + 2<gem> added ...". The message stays
    # in raw_events; here only the crystals count, once.
    # A credits-only payment from 0.11.0 has no crystals and is kept (#63).
    if p.crystals_change and p.text is not None and GEM not in p.text:
        return
    if not p.crystals_change and not p.credits_change:
        return
    if p.text is not None and "c + " in p.text:
        cc = crystal_changes
        window = timedelta(seconds=2)
        same = (
            await conn.execute(
                select(cc.c.id)
                .where(
                    cc.c.char == msg.char,
                    cc.c.crystals_change == p.crystals_change,
                    cc.c.credits_change == 0,
                    cc.c.ts.between(_time(msg.ts) - window, _time(msg.ts) + window),
                )
                .order_by(cc.c.id.desc())
                .limit(1)
            )
        ).scalar()
        if same is not None:
            await conn.execute(
                update(cc)
                .where(cc.c.id == same)
                .values(credits_change=p.credits_change, reason=p.reason, mission=p.mission)
            )
            return
    station_id = await _fixed_station(conn, p.station_id)
    await conn.execute(
        insert(crystal_changes).values(
            char=msg.char,
            ts=_time(msg.ts),
            crystals_change=p.crystals_change,
            credits_change=p.credits_change,
            station_id=station_id,
            sector_id=p.sector_id,
            text=p.text,
            reason=p.reason,
            mission=p.mission,
            msg_id=msg.id,
        )
    )
