"""Capital ships and dynamic-economy stations (issue #42)."""

from __future__ import annotations

import importlib.util

import pytest
from conftest import REPO, SEED_DIR, needs_db
from sqlalchemy import func, insert, select, text
from test_api import api, get, loaded, message  # noqa: F401 - fixtures
from test_queries import DOCKED_ELLIAS, ask, ask_coloured

from evo.db.schema import (
    best_price_observations,
    crystal_changes,
    price_observations,
    raw_events,
    sectors,
    stations,
    transactions,
)
from evo.ingest.server import IngestServer

pytestmark = needs_db

# From the 0.9.0 probe: the ID the game gave in a Trident in Deneb A-9, and the
# sector and system that plugins before 0.10.0 worked out from it.
SHIP, SHIP_SECTOR, WRONG_SECTOR, WRONG_SYSTEM = 31064906, 897, 121347, 475
LATOS_MINING = 1842689
TS = 1797300000

JUMP = {"from_sector_id": 843, "to_sector_id": SHIP_SECTOR, "system_id": 4}
DOCKED = {
    "station_id": SHIP,
    "station_name": "*IDV Sample",
    "dock_kind": "capship",
    "ship_type": "trident",
    "sector_id": SHIP_SECTOR,
    "system_id": 4,
    "credits": 500,
    "cargo_max": 60,
}
OLD_DOCKED = {
    "station_id": SHIP,
    "station_name": "Unknown System C-1",
    "sector_id": WRONG_SECTOR,
    "system_id": WRONG_SYSTEM,
    "credits": 500,
    "cargo_max": 60,
}
SNAPSHOT = {
    "station_id": SHIP,
    "merch": [{"item_type_id": 1119407124, "name": "NanoFeed", "buy_price": 1}],
    "sellable": [
        {"inventory_id": 9, "item_type_id": 1119407124, "name": "NanoFeed", "sell_price": 99999}
    ],
}
SALE = {"kind": "sell", "credits_change": 50, "quantity": 1, "item_name": "NanoFeed"}


async def send(engine, *messages):
    server = IngestServer(engine, SEED_DIR)
    for n, (type_, payload) in enumerate(messages):
        v = 3 if type_ == "crystals" else 1
        reply = await server.handle_line(message(f"cs-{n}", type_, payload, v=v, ts=TS + n))
        assert "ack" in reply, reply


def migration(name):
    path = REPO / "backend/src/evo/db/migrations/versions" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


async def count(conn, table, *where):
    return (await conn.execute(select(func.count()).select_from(table).where(*where))).scalar()


@pytest.mark.parametrize("old", [False, True], ids=["0.10.0", "older plugin"])
async def test_docking_in_a_ship_adds_no_station(api, loaded, old):  # noqa: F811
    async with loaded.connect() as conn:
        before = await count(conn, stations), await count(conn, price_observations)
    crystals = {"crystals_change": 1, "sector_id": SHIP_SECTOR}
    if old:
        sale, crystals = {**SALE, "station_id": SHIP}, {**crystals, "station_id": SHIP}
    else:
        sale = {**SALE, "sector_id": SHIP_SECTOR}
    await send(
        loaded,
        ("sector_changed", JUMP),
        ("docked", OLD_DOCKED if old else DOCKED),
        ("station_snapshot", SNAPSHOT if old else {**SNAPSHOT, "dock_kind": "capship"}),
        ("transaction", sale),
        ("crystals", crystals),
        ("best_price", {"price": 9, "quantity": 1, "station_id": SHIP, "item_name": "NanoFeed"}),
    )
    async with loaded.connect() as conn:
        assert (await count(conn, stations), await count(conn, price_observations)) == before
        assert await count(conn, best_price_observations, best_price_observations.c.price == 9) == 0
        assert await count(conn, sectors, sectors.c.sector_id == WRONG_SECTOR) == 0
        # Nothing is lost: every message is still there.
        assert await count(conn, raw_events, raw_events.c.msg_id.like("cs-%")) == 6

    state = await get(api, "/state")
    assert state["docked"] is True and state["dock_kind"] == "capship"
    assert state["station"] == {
        "station_id": None,
        "name": "Capital ship" if old else "*IDV Sample",
        "location": "Deneb A-9",
        "dynamic_economy": False,
    }
    assert (state["sector"], state["station_space"]) == ("Deneb A-9", None)
    r = await api.get("/routes", params={"buy_here": "true"})
    assert r.status_code == 422 and "capital ship" in r.text

    rows = (await get(api, "/ledger"))["transactions"][-2:]
    assert {r["kind"] for r in rows} == {"sell", "crystals"}
    assert all(r["station"] is None for r in rows)
    if not old:  # an older plugin did not send where a trade was
        assert [r["sector"] for r in rows] == ["Deneb A-9", "Deneb A-9"]


async def test_state_at_a_station(api):  # noqa: F811
    state = await get(api, "/state")
    assert state["dock_kind"] == "station" and state["station"]["station_id"]


async def test_goods_stored_in_a_ship(api, loaded):  # noqa: F811
    goods = [{"inventory_id": 7, "name": "NanoFeed", "quantity": 1, "location": SHIP}]
    await send(loaded, ("inventory_snapshot", {"reason": "sync", "items": goods}))
    [row] = (await get(api, "/stockpile"))["items"]
    assert row["location"]["name"] == "Capital ship"


@pytest.mark.parametrize(
    "where",
    [{"station_id": None, "dock_kind": "capship"}, {"station_id": SHIP}],
    ids=["0.10.0", "older plugin"],
)
async def test_commands_in_a_ship(loaded, where):  # noqa: F811
    context = {**DOCKED_ELLIAS, "sector_id": SHIP_SECTOR, **where}
    out = await ask(loaded, "here", context=context)
    assert out[0].startswith("Capital ship: no prices kept here. Best for your cargo")
    assert "Metals x2: Deneb Meditation (Deneb K-5) 340" in out[2]
    assert not any("not bought" in line or "Station 3" in line for line in out)
    [line] = await ask(loaded, "routes", "-bl", context=context)
    assert "capital ship" in line
    [line] = await ask(loaded, "between", "Ellias", "Stand", context=context)
    assert "capital ship" in line and "name both" in line
    assert "0 sys" in "\n".join(await ask(loaded, "routes", context=context))


async def test_dynamic_economy(api, loaded):  # noqa: F811
    docked = {
        "station_id": LATOS_MINING,
        "station_name": "Latos Mining",
        "sector_id": 7198,
        "system_id": 29,
        "dock_kind": "station",
        "dynamic_economy": True,
    }
    prices = [
        {"inventory_id": 1, "item_type_id": 1119407124, "name": "NanoFeed", "sell_price": 900}
    ]
    await send(
        loaded,
        ("docked", docked),
        ("station_snapshot", {"station_id": LATOS_MINING, "sellable": prices}),
    )
    by_id = {s["station_id"]: s for s in await get(api, "/stations")}
    assert by_id[LATOS_MINING]["dynamic_economy"] is True
    assert by_id[215809]["dynamic_economy"] is False
    assert (await get(api, "/state"))["station"]["dynamic_economy"] is True
    routes = (await get(api, "/routes", cargo_cu=60, max_age_days=100000))["routes"]
    assert {r["sell_at"]["dynamic_economy"] for r in routes if r["item_name"] == "NanoFeed"} >= {
        True
    }
    out = await ask_coloured(loaded, "best", "NanoFeed")
    assert "Latos Mining \x7fFFA500D\x7fFFFFFF" in "\n".join(out)
    # A plugin that cannot tell does not undo it.
    old = {k: v for k, v in docked.items() if k not in ("dock_kind", "dynamic_economy")}
    server = IngestServer(loaded, SEED_DIR)
    await server.handle_line(message("cs-again", "docked", old, ts=TS + 50))
    by_id = {s["station_id"]: s for s in await get(api, "/stations")}
    assert by_id[LATOS_MINING]["dynamic_economy"] is True


async def test_migration_removes_ships_stored_as_stations(api, loaded):  # noqa: F811
    """0009, on rows as 0.9.1 left them."""
    m0009 = migration("0009_capital_ships")
    await send(loaded, ("sector_changed", JUMP), ("docked", OLD_DOCKED))
    at = select(func.now()).scalar_subquery()
    async with loaded.begin() as conn:
        good = await count(conn, stations), await count(conn, price_observations)
        kept = await count(conn, best_price_observations), await count(conn, sectors)
        when = (
            await conn.execute(select(raw_events.c.ts).where(raw_events.c.msg_id == "cs-1"))
        ).scalar_one()
        for sid, sector, system in ((SHIP, WRONG_SECTOR, WRONG_SYSTEM), (0, 0, 0)):
            await conn.execute(
                insert(stations).values(
                    station_id=sid, name="x", sector_id=sector, system_id=system
                )
            )
        await conn.execute(
            insert(sectors).values(
                sector_id=WRONG_SECTOR,
                system_id=WRONG_SYSTEM,
                grid="C-1",
                first_seen=at,
                last_seen=at,
            )
        )
        both = {"char": "Sample", "msg_id": "cs-1"}
        price = {"station_id": SHIP, "item_type_id": 1119407124, "observed_at": when}
        await conn.execute(
            insert(price_observations).values(**both, **price, sell_price=1, source="dock")
        )
        await conn.execute(insert(best_price_observations).values(**both, **price, price=1))
        row = {**both, "station_id": SHIP, "ts": when}
        await conn.execute(insert(transactions).values(**row, kind="sell", credits_change=77))
        await conn.execute(
            insert(crystal_changes).values(**row, crystals_change=1, credits_change=0)
        )

        await conn.execute(text(m0009.NOT_STATIONS))
        for statement in m0009.CLEAN_UP:
            await conn.execute(text(statement))

        assert (await count(conn, stations), await count(conn, price_observations)) == good
        assert (await count(conn, best_price_observations), await count(conn, sectors)) == kept
        trade = (
            await conn.execute(select(transactions).where(transactions.c.credits_change == 77))
        ).one()
        assert (trade.station_id, trade.sector_id) == (None, SHIP_SECTOR)
        assert await count(conn, crystal_changes, crystal_changes.c.station_id.is_not(None)) == 0


@pytest.mark.parametrize("corrected", [False, True], ids=["seed IDs", "the game's IDs"])
async def test_migration_marks_latos(loaded, corrected):  # noqa: F811
    """0010, also after hello has moved Latos to the game's system ID, 23."""
    m0010 = migration("0010_latos_dynamic_economy")
    if corrected:
        names = [{"system_id": 23, "name": "Latos"}]
        await send(loaded, ("hello", {"plugin_version": "0.10.1", "systems": names}))
    async with loaded.begin() as conn:
        await conn.execute(
            text("UPDATE stations SET dynamic_economy = true WHERE station_id = 1839873")
        )
        await conn.execute(text(m0010.WRONGLY_MARKED))
        await conn.execute(text(m0010.KNOWN_DYNAMIC))
        marked = (
            await conn.execute(select(stations).where(stations.c.dynamic_economy.is_(True)))
        ).all()
    assert {s.name for s in marked} == {"Epsilon Hold", "Latos Mining", "Remley Orbital"}
    if corrected:  # as the 0.9.0 probe read them in game
        assert {s.station_id for s in marked} == {1446657, 1449473, 1502721}
