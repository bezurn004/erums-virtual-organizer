"""Shortage lists per station (issue #60)."""

from __future__ import annotations

import importlib.util

from conftest import REPO, SEED_DIR, needs_db
from sqlalchemy import delete, select, text
from test_api import OLD, api, get, loaded, message  # noqa: F401 - fixtures

from evo.db.schema import desired_items
from evo.ingest.server import IngestServer

pytestmark = needs_db

ELLIAS, MEDITATION = 208641, 215809  # both in the sample session
SHIP = 31064906  # a capital ship's ID, see test_capital_ships.py
SAMPLE_LIST = ["Water", "Food Rations", "Consumer Electronics"]
LATOS_MINING = 1449473  # by the game's system ID, 23; the seed list says 29
TS = 1797300000


async def snapshot(engine, n, station_id, desired, ts=None, **extra):
    server = IngestServer(engine, SEED_DIR)
    payload = {"station_id": station_id, "merch": [], "sellable": [], "desired": desired, **extra}
    line = message(f"sl-{n}", "station_snapshot", payload, v=1, ts=TS + n if ts is None else ts)
    reply = await server.handle_line(line)
    assert "ack" in reply, reply


async def stored(engine):
    """Every stored row but its id, in stored order."""
    di = desired_items.c
    async with engine.connect() as conn:
        rows = await conn.execute(
            select(
                di.station_id, di.observed_at, di.last_seen_at, di.rank, di.item_name, di.msg_id
            ).order_by(di.observed_at, di.msg_id, di.rank)
        )
        return [tuple(r) for r in rows]


async def test_same_list_at_two_stations_is_given_for_each(api):  # noqa: F811
    body = await get(api, "/shortages", **OLD)
    assert {b["station"]["station_id"]: b["items"] for b in body} == {
        ELLIAS: SAMPLE_LIST,
        MEDITATION: SAMPLE_LIST,
    }
    assert body[0]["station"]["station_id"] == ELLIAS  # docked there last


async def test_newest_list_of_each_station(api, loaded):  # noqa: F811
    await snapshot(loaded, 1, MEDITATION, ["Water"])
    await snapshot(loaded, 2, ELLIAS, ["Optics", "Water"])
    await snapshot(loaded, 3, MEDITATION, ["Water"])  # again: only seen later
    await snapshot(loaded, 4, ELLIAS, {})  # an empty Lua table
    await snapshot(loaded, 5, ELLIAS, ["Late"], ts=TS - 50)  # late, from the outbox

    body = await get(api, "/shortages", **OLD)
    assert [(b["station"]["station_id"], b["items"]) for b in body] == [
        (MEDITATION, ["Water"]),
        (ELLIAS, ["Optics", "Water"]),
    ]
    assert body[0]["observed_at"] < body[0]["last_seen_at"]
    assert body[1]["observed_at"] == body[1]["last_seen_at"]


async def test_one_station_at_any_age(api):  # noqa: F811
    # The sample session is older than the default price age.
    body = await get(api, "/shortages", station=MEDITATION)
    assert [b["station"]["name"] for b in body] == ["Deneb Meditation"]
    assert await get(api, "/shortages", station=MEDITATION, max_age_days=0.0001) == []
    assert await get(api, "/shortages", station=1) == []


async def test_migration_refills_from_raw_events(api, loaded):  # noqa: F811
    """0011 gives the same rows as ingest does, also in a system the seed list misnumbers."""
    path = REPO / "backend/src/evo/db/migrations/versions/0011_shortages_per_station.py"
    spec = importlib.util.spec_from_file_location("m0011", path)
    m0011 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m0011)

    hello = {"plugin_version": "0.10.2", "systems": [{"system_id": 23, "name": "Latos"}]}
    await IngestServer(loaded, SEED_DIR).handle_line(message("sl-hello", "hello", hello, ts=TS))
    a, b = ["Water", "Optics"], ["Optics", "Water"]
    for n, (station, names) in enumerate(
        [(ELLIAS, a), (MEDITATION, a), (ELLIAS, a), (ELLIAS, b), (ELLIAS, {}), (ELLIAS, a)]
    ):
        await snapshot(loaded, n, station, names)
    await snapshot(loaded, 6, LATOS_MINING, b)
    await snapshot(loaded, 10, SHIP, a, dock_kind="capship")
    await snapshot(loaded, 11, SHIP, a)  # from an older plugin

    before = await stored(loaded)
    assert {r[5] for r in before if r[5].startswith("sl-")} == {
        "sl-0",
        "sl-1",
        "sl-3",
        "sl-5",
        "sl-6",
    }
    async with loaded.begin() as conn:
        await conn.execute(delete(desired_items))
        await conn.execute(text(m0011.REFILL))
    assert await stored(loaded) == before
    body = await get(api, "/shortages", station=ELLIAS)
    assert body[0]["items"] == a
    body = await get(api, "/shortages", station=LATOS_MINING)
    assert [(e["station"]["name"], e["items"]) for e in body] == [("Latos Mining", b)]
