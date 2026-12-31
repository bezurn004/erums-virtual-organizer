"""Phase 2: ingest of the new message types, and the API over the result.

Uses the database from conftest.py. Both sample files are replayed through
ingest, then the API is called in process (httpx, no network).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import UTC, datetime

import httpx
import pytest
from conftest import REPO, SEED_DIR, needs_db
from sqlalchemy import func, insert, select, text

from evo.api.app import create_app
from evo.db.schema import (
    best_price_observations,
    crystal_changes,
    gear,
    inventory_items,
    inventory_snapshots,
    raw_events,
    transactions,
)
from evo.ingest.server import IngestServer

pytestmark = needs_db

sys.path.insert(0, str(REPO / "tools"))
import fake_client  # noqa: E402

SAMPLES = [
    str(REPO / "samples" / "deneb-session.ndjson"),
    str(REPO / "samples" / "deneb-trading.ndjson"),
]
# The samples are from December 2026; keep them "fresh" whenever tests run.
OLD = {"max_age_days": 100000}


@pytest.fixture
async def loaded(engine):
    server = IngestServer(engine, SEED_DIR)
    for line in fake_client.read_lines(SAMPLES):
        reply = await server.handle_line(line.encode())
        assert "ack" in reply, reply
    return engine


@pytest.fixture
async def api(loaded):
    app = create_app(loaded)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


async def get(api, path, **params):
    r = await api.get(path, params=params)
    assert r.status_code == 200, r.text
    return r.json()


async def test_phase2_messages_are_stored(loaded):
    async with loaded.connect() as conn:
        snaps = (await conn.execute(select(inventory_snapshots))).all()
        assert [(s.char, s.reason) for s in snaps] == [("Sample", "dock")]
        items = {r.inventory_id: r for r in (await conn.execute(select(inventory_items))).all()}
        assert items[108].item_kind == "ship" and items[108].item_type_id is None
        assert items[159].location_station_id is None  # in the ship
        # Optics came without an item type: found by name.
        assert items[170].item_type_id == 2700000001
        assert items[170].location_station_id == 215809
        trades = (await conn.execute(select(transactions).order_by(transactions.c.ts))).all()
        assert [(t.kind, t.quantity, t.unit_price, t.credits_change) for t in trades] == [
            ("buy", 3, 466, -1398),
            ("sell", 10, 131, 1310),
        ]
        best = (
            await conn.execute(
                select(best_price_observations).order_by(best_price_observations.c.price)
            )
        ).all()
        assert [(b.station_id, b.item_type_id, b.price) for b in best] == [
            (215809, 2700000002, 340),
            # Named only; the type came from Ellias Stand's merch list.
            (243969, 2700000003, 520),
        ]


async def test_best_price_is_stored_per_unit(loaded):
    async with loaded.connect() as conn:
        rows = (
            await conn.execute(
                select(best_price_observations).order_by(best_price_observations.c.price)
            )
        ).all()
    # 680 for a stack of 2; 1560 for a stack of 3.
    assert [(r.price, r.quantity, r.total_price) for r in rows] == [(340, 2, 680), (520, 3, 1560)]


async def test_best_price_without_quantity_is_not_used(api, loaded):
    # Plugin 0.4.0 sent no quantity, so its price may be a stack total.
    server = IngestServer(loaded, SEED_DIR)
    line = (
        '{"v":1,"id":"old-1","type":"best_price","ts":1797220600,"char":"Sample",'
        '"payload":{"price":19557,"station_id":208641,"item_type_id":2700000003}}'
    )
    assert "ack" in await server.handle_line(line.encode())
    prices = await get(api, "/prices/latest", item="Consumer Electronics", **OLD)
    assert 19557 not in [p["sell_price"] for p in prices]
    hist = await get(api, "/prices/history", item="Consumer Electronics", **OLD)
    assert 19557 not in [h["sell_price"] for h in hist]


async def test_best_price_with_unknown_item_is_kept(engine):
    server = IngestServer(engine, SEED_DIR)
    line = (
        '{"v":1,"id":"b-1","type":"best_price","ts":1797220000,"char":"T",'
        '"payload":{"price":5,"station_id":215809,"item_name":"Not A Real Item"}}'
    )
    assert "ack" in await server.handle_line(line.encode())
    async with engine.connect() as conn:
        row = (await conn.execute(select(best_price_observations))).one()
        assert row.item_type_id is None and row.system_id == 4
        assert (
            await conn.execute(select(func.count()).select_from(best_price_observations))
        ).scalar() == 1


def message(id_, type_, payload, v=1, ts=1797220500):
    return json.dumps(
        {"v": v, "id": id_, "type": type_, "ts": ts, "char": "Sample", "payload": payload}
    ).encode()


async def test_universe_best_price(api, loaded):
    """#39: a price from a system you are not in, usable for routes at once."""
    server = IngestServer(loaded, SEED_DIR)
    best = {"price": 1200, "quantity": 2, "station_id": 277505, "item_name": "Optics"}
    reply = await server.handle_line(
        message("uni-1", "best_price", {**best, "scope": "universe"}, ts=1797220500)
    )
    assert reply == {"ack": "uni-1"}
    async with loaded.connect() as conn:
        row = (
            await conn.execute(
                select(best_price_observations).where(best_price_observations.c.msg_id == "uni-1")
            )
        ).one()
    assert (row.scope, row.price, row.system_id) == ("universe", 600, 5)
    history = await get(api, "/prices/history", item="Optics", station=277505, max_age_days=100000)
    assert [(h["sell_price"], h["source"]) for h in history][-1] == (600, "best_price")
    # Older plugins send no scope: this system's best.
    await server.handle_line(message("sys-1", "best_price", best))
    async with loaded.connect() as conn:
        assert (
            await conn.execute(
                select(best_price_observations.c.scope).where(
                    best_price_observations.c.msg_id == "sys-1"
                )
            )
        ).scalar_one() == "system"


async def test_crystals_in_the_ledger(api, loaded):
    """#41: crystals go with the sale they came with, or on a line of their own."""
    server = IngestServer(loaded, SEED_DIR)
    before = await get(api, "/ledger")
    assert before["totals"]["net_crystals"] == 0
    sale = before["transactions"][1]
    ts = int(datetime.fromisoformat(sale["ts"]).timestamp())
    paid = {"crystals_change": 10, "credits_change": sale["credits_change"], "station_id": 208641}
    assert await server.handle_line(message("c-1", "crystals", paid, v=3, ts=ts + 1)) == {
        "ack": "c-1"
    }
    mission = {"crystals_change": 1, "credits_change": 17774, "sector_id": 843}
    await server.handle_line(message("c-2", "crystals", mission, v=3, ts=ts + 60))
    after = await get(api, "/ledger")
    assert [(t["kind"], t["crystals_change"]) for t in after["transactions"]] == [
        ("buy", 0),
        ("sell", 10),
        ("crystals", 1),
    ]
    totals = before["totals"]
    assert after["totals"] == {
        **totals,
        "net_crystals": 11,
        "other_credit_changes": totals["other_credit_changes"] + 17774,
        "net_credits": totals["net_credits"] + 17774,
        "by_category": {**totals["by_category"], "other": 17774},
    }
    # The message type came with protocol v3.
    reply = await server.handle_line(message("c-3", "crystals", paid, v=1))
    assert reply == {"nack": "c-3", "error": "crystals needs protocol v3"}


# What plugin 0.8.0 sent: crystals, credits, text, second. Blair's sale and
# mission, a reward alone, and a kill with a mission bonus in the same second.
FROM_0_8_0 = [
    (9447, 0, "9447 credits added to your account.", 0),
    (9816, 0, "9816 credits added to your account.", 100),
    (2, 0, r"2\128\127o added to your account.", 100),
    (2, 9816, r"9,816c + 2\128\127o added to your account.", 100),
    (1, 0, r"1\128\127o added to your account.", 200),
    (1, 0, r"1\128\127o added to your account.", 300),
    (350, 0, "350 credits added to your account.", 300),
    (1, 0, r"1\128\127o added to your account.", 300),
    (1, 350, r"350c + 1\128\127o added to your account.", 300),
]
PAID = [(1, 0), (1, 0), (1, 350), (2, 9816)]


async def crystal_rows(conn) -> list[tuple[int, int]]:
    rows = (await conn.execute(select(crystal_changes))).all()
    return sorted((r.crystals_change, r.credits_change) for r in rows)


async def test_ingest_corrects_crystals_from_0_8_0(loaded):
    server = IngestServer(loaded, SEED_DIR)
    for n, (crystals, credits, line, at) in enumerate(FROM_0_8_0):
        payload = {"crystals_change": crystals, "credits_change": credits, "text": line}
        reply = await server.handle_line(
            message(f"old-{n}", "crystals", payload, v=3, ts=1797220500 + at)
        )
        assert reply == {"ack": f"old-{n}"}
    async with loaded.connect() as conn:
        assert await crystal_rows(conn) == PAID


async def test_migration_removes_wrong_crystal_rows(loaded):
    """0008 keeps one row per payment from what 0.8.0 stored."""
    server = IngestServer(loaded, SEED_DIR)
    async with loaded.begin() as conn:
        for n, (crystals, credits, line, at) in enumerate(FROM_0_8_0):
            # A stored message for the row to refer to; the row as 0.8.0 left it.
            await conn.execute(
                insert(raw_events).values(
                    msg_id=f"old-{n}",
                    type="crystals",
                    char="Sample",
                    protocol_v=3,
                    ts=datetime.fromtimestamp(1797220500 + at, UTC),
                    message={},
                )
            )
            await conn.execute(
                insert(crystal_changes).values(
                    char="Sample",
                    ts=datetime.fromtimestamp(1797220500 + at, UTC),
                    crystals_change=crystals,
                    credits_change=credits,
                    text=line,
                    msg_id=f"old-{n}",
                )
            )
    # A row from 0.8.1 or later has the credits on the crystals' own line.
    new = {
        "crystals_change": 2,
        "credits_change": 500,
        "text": r"2\128\127o added to your account.",
    }
    await server.handle_line(message("new-1", "crystals", new, v=3, ts=1797220900))
    path = REPO / "backend/src/evo/db/migrations/versions/0008_repair_crystal_changes_again.py"
    spec = importlib.util.spec_from_file_location("m0008", path)
    m0008 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m0008)
    async with loaded.begin() as conn:
        await conn.execute(text(m0008.NOT_CRYSTALS))
        await conn.execute(text(m0008.TOLD_TWICE))
        assert await crystal_rows(conn) == sorted([*PAID, (2, 500)])


async def test_crystals_in_space(api, loaded):
    """A mission bonus in space: the sector, and credits no transaction shows."""
    server = IngestServer(loaded, SEED_DIR)
    before = await get(api, "/ledger")
    bonus = {"crystals_change": 1, "credits_change": 350, "sector_id": 843}
    await server.handle_line(message("b-1", "crystals", bonus, v=3, ts=1797300000))
    after = await get(api, "/ledger")
    [row] = [t for t in after["transactions"] if t["kind"] == "crystals"]
    assert (row["credits_change"], row["station"], row["sector"]) == (350, None, "Deneb K-5")
    assert after["totals"]["net_credits"] == before["totals"]["net_credits"] + 350


async def test_credits_alone(api, loaded):
    """#63: credits without a transaction get a row; the others count once."""
    server = IngestServer(loaded, SEED_DIR)
    before = await get(api, "/ledger")
    ts = [int(datetime.fromisoformat(t["ts"]).timestamp()) for t in before["transactions"]]
    lines = [(t["credits_change"], at) for t, at in zip(before["transactions"], ts, strict=True)]
    lines += [(20000, 1797300000), (-4, 1797300100)]
    for n, (credits, at) in enumerate(lines):
        paid = {"crystals_change": 0, "credits_change": credits, "sector_id": 843}
        paid["text"] = f"{abs(credits)} credits added to your account."
        reply = await server.handle_line(message(f"p-{n}", "crystals", paid, v=3, ts=at))
        assert reply == {"ack": f"p-{n}"}
    after = await get(api, "/ledger")
    new = after["transactions"][len(ts) :]
    assert after["transactions"][: len(ts)] == before["transactions"]
    assert [(t["kind"], t["credits_change"], t["sector"]) for t in new] == [
        ("payment", 20000, "Deneb K-5"),
        ("payment", -4, "Deneb K-5"),
    ]
    assert after["totals"]["net_credits"] == before["totals"]["net_credits"] + 19996
    assert after["totals"]["net_crystals"] == 0


async def test_mission_paid_while_the_ship_is_repaired(api, loaded):
    """Blair, 2026-12-28: +50,000 and -948 on docking gave one transaction."""
    server = IngestServer(loaded, SEED_DIR)
    before = await get(api, "/ledger")
    at = 1797300000
    here = {"station_id": 208641, "sector_id": 815}
    events = [
        ("docked", 1, at, {**here, "station_name": "Test", "system_id": 4}),
        ("crystals", 3, at, {**here, "crystals_change": 0, "credits_change": 50000}),
        ("crystals", 3, at, {**here, "crystals_change": 0, "credits_change": -948}),
        ("transaction", 1, at + 1, {**here, "kind": "other", "credits_change": 49052}),
        # A later docking where the repair has its own transaction, then a ship.
        ("docked", 1, at + 900, {**here, "station_name": "Test", "system_id": 4}),
        ("transaction", 1, at + 901, {**here, "kind": "other", "credits_change": -989}),
        ("crystals", 3, at + 901, {**here, "crystals_change": 0, "credits_change": -989}),
        ("transaction", 1, at + 960, {**here, "kind": "other", "credits_change": -7499}),
    ]
    for n, (type_, v, ts, payload) in enumerate(events):
        reply = await server.handle_line(message(f"m-{n}", type_, payload, v=v, ts=ts))
        assert reply == {"ack": f"m-{n}"}
    after = await get(api, "/ledger")
    new = after["transactions"][len(before["transactions"]) :]
    assert [(t["kind"], t["credits_change"]) for t in new] == [
        ("payment", 50000),
        ("ship repair", -948),
        ("ship repair", -989),
        ("other", -7499),
    ]
    gained = 50000 - 948 - 989 - 7499
    assert after["totals"]["net_credits"] == before["totals"]["net_credits"] + gained


async def test_ledger_categories(api, loaded):
    """What the plugin tells from 0.18.0 sorts credits; trades come first."""
    server = IngestServer(loaded, SEED_DIR)
    async with loaded.begin() as conn:
        await conn.execute(
            insert(gear).values(
                item_type_id=77,
                name="Ion Blaster",
                kind="lightweapon",
                first_seen=datetime(2026, 12, 15, tzinfo=UTC),
                last_seen=datetime(2026, 12, 15, tzinfo=UTC),
            )
        )
    before = (await get(api, "/ledger"))["totals"]
    at = 1797300000
    here = {"station_id": 208641, "sector_id": 815}
    ran = {"reason": "mission", "mission": "Escort Duty"}
    ship = {**here, "category": "ships", "item_type_id": 78, "item_name": "Vulture", "quantity": 1}
    sold = {**here, "kind": "sell", "item_type_id": 2700000003, "quantity": 1, "unit_price": 400}

    def pay(credits, **more):
        return {**here, "crystals_change": 0, "credits_change": credits, **more}

    events = [
        # A ship with its parts: a payment line each, one transaction.
        ("transaction", 1, 0, {**ship, "kind": "buy", "unit_price": 900, "credits_change": -900}),
        ("crystals", 3, 0, pay(-600)),
        ("crystals", 3, 0, pay(-300)),
        # Sold during a mission: a sale all the same.
        (
            "transaction",
            1,
            100,
            {**ship, "kind": "sell", "unit_price": 800, "unit_cost": 600, "credits_change": 800},
        ),
        ("crystals", 3, 100, pay(800, **ran)),
        ("transaction", 1, 200, {**sold, "credits_change": 400}),
        ("crystals", 3, 200, pay(400, **ran)),
        # Equipment, recorded by an older plugin.
        (
            "transaction",
            1,
            300,
            {
                **here,
                "kind": "buy",
                "item_type_id": 77,
                "quantity": 1,
                "unit_price": 50,
                "credits_change": -50,
            },
        ),
        # A mission paid with and without a transaction, and a gift.
        ("transaction", 1, 400, {**here, "kind": "other", "credits_change": 35000}),
        ("crystals", 3, 400, pay(35000, **ran)),
        ("crystals", 3, 500, pay(350, **ran)),
        ("crystals", 3, 600, pay(-25000, reason="donation")),
        ("crystals", 3, 700, pay(5)),
    ]
    for n, (type_, v, ts, payload) in enumerate(events):
        reply = await server.handle_line(message(f"k-{n}", type_, payload, v=v, ts=at + ts))
        assert reply == {"ack": f"k-{n}"}
    body = await get(api, "/ledger", **{"from": "2026-12-15T00:00:00+00:00"})
    rows = [
        (t["kind"], t["category"], t["mission"], t["credits_change"], t["profit"])
        for t in body["transactions"]
    ]
    assert rows == [
        ("buy", "ships", None, -900, None),
        ("sell", "ships", None, 800, None),
        ("sell", "trade", None, 400, None),
        ("buy", "ships", None, -50, None),
        ("mission", "missions", "Escort Duty", 35000, None),
        ("mission", "missions", "Escort Duty", 350, None),
        ("donation", "donations", None, -25000, None),
        ("payment", "other", None, 5, None),
    ]
    totals = body["totals"]
    assert totals["by_category"] == {
        "trade": 400, "ships": -150, "repairs": 0, "missions": 35350, "donations": -25000, "other": 5,
    }  # fmt: skip
    assert totals["net_credits"] == sum(totals["by_category"].values())
    assert (totals["earned_from_sales"], totals["spent_on_buys"]) == (400, 0)
    after = (await get(api, "/ledger"))["totals"]
    assert after["realized_profit"] == before["realized_profit"]


async def test_health(api):
    body = await get(api, "/health")
    assert body["status"] == "ok" and body["schema_revision"] == "0016"
    assert body["raw_events"] == 12


async def test_stations(api):
    body = await get(api, "/stations", confirmed="true")
    assert [s["name"] for s in body] == ["Ellias Stand", "Deneb Meditation"]
    assert body[1]["location"] == "Deneb K-5" and body[1]["space"] == "Itani"
    assert len(await get(api, "/stations")) == 111
    detail = await get(api, "/stations/215809")
    market = {m["item_name"]: m for m in detail["market"]}
    assert market["NanoFeed"]["buy_price"] == 125
    # The best-price message is newer than the dock, so it wins.
    assert market["Precious Metals"]["sell_price"] == 340
    assert market["Precious Metals"]["sell_source"] == "best_price"
    assert (await api.get("/stations/1")).status_code == 404


async def test_prices_latest_and_history(api):
    nano = await get(api, "/prices/latest", item="nanofeed", **OLD)
    assert {(p["station"]["name"], p["buy_price"], p["sell_price"]) for p in nano} == {
        ("Deneb Meditation", 125, 118),
        ("Ellias Stand", None, 131),
    }
    assert await get(api, "/prices/latest", item="NanoFeed", max_age_days=0.001) == []
    assert (await api.get("/prices/latest", params={"item": "Unobtainium"})).status_code == 404
    hist = await get(api, "/prices/history", item="2700000002", **OLD)
    assert [(h["sell_price"], h["source"]) for h in hist] == [(322, "dock"), (340, "best_price")]


async def test_routes_from_captured_data(api):
    body = await get(api, "/routes", **OLD)
    # Cargo space defaults to the ship at the last dock: 60 cu.
    assert body["params"]["cargo_cu"] == 60
    got = [
        (r["item_name"], r["buy_at"]["name"], r["sell_at"]["name"], r["profit_per_hold"])
        for r in body["routes"]
    ]
    # By hand: Consumer Electronics 466 at Ellias Stand, 520 at Aeron's
    # Patience: 60 x 54 = 3,240. NanoFeed 125 at Deneb Meditation, 131 at
    # Ellias Stand: 60 x 6 = 360.
    assert got == [
        ("Consumer Electronics", "Ellias Stand", "Aeron's Patience", 3240),
        ("NanoFeed", "Deneb Meditation", "Ellias Stand", 360),
    ]
    # Deneb Meditation (K-5) to Ellias Stand (O-3): recorded K-5 -> O-3.
    assert body["routes"][1]["jumps"] == 1
    limited = await get(api, "/routes", cargo_cu=10, credits=1000, **OLD)
    assert [(r["item_name"], r["units"]) for r in limited["routes"]] == [
        ("Consumer Electronics", 2),
        ("NanoFeed", 8),
    ]
    assert (await api.get("/routes", params={"sort": "bogus"})).status_code == 422


async def test_routes_grouped_by_item(api):
    body = await get(api, "/routes", group="item", **OLD)
    items = body["items"]
    assert [(g["item_name"], len(g["routes"])) for g in items] == [
        ("Consumer Electronics", 1),
        ("NanoFeed", 1),
    ]
    assert items[0]["best"] == items[0]["routes"][0] == body["routes"][0]
    # limit counts items when grouping.
    one = await get(api, "/routes", group="item", limit=1, **OLD)
    assert [g["item_name"] for g in one["items"]] == ["Consumer Electronics"]
    assert (await get(api, "/routes", **OLD))["items"] is None
    assert (await api.get("/routes", params={"group": "station"})).status_code == 422


async def test_routes_command_filters(api):
    # Docked at Ellias Stand (Deneb O-3) in the samples.
    here = await get(api, "/routes", buy_here="true", **OLD)
    assert here["params"]["from_station"] == 208641
    assert {r["buy_at"]["name"] for r in here["routes"]} == {"Ellias Stand"}
    local = await get(api, "/routes", this_system="true", **OLD)
    assert local["params"]["max_systems"] == 0 and local["routes"]
    assert (await get(api, "/routes", types="or", **OLD))["routes"] == []
    assert (await api.get("/routes", params={"types": "xx"})).status_code == 422


async def test_routes_need_cargo_size_without_docking(engine):
    app = create_app(engine)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/routes")
        assert r.status_code == 422 and "cargo_cu" in r.text
        r = await client.get("/routes", params={"cargo_cu": 50})
        assert r.status_code == 200 and r.json()["routes"] == []


async def test_producer_map(api):
    rows = await get(api, "/producer-map", item="NanoFeed", **OLD)
    got = {r["station"]["name"]: r["class"] for r in rows}
    assert got == {"Deneb Meditation": "produces (cheap)", "Ellias Stand": "buys"}


async def test_stockpile(api):
    body = await get(api, "/stockpile", **OLD)
    assert body["char"] == "Sample" and body["reason"] == "dock"
    items = {i["item_name"]: i for i in body["items"]}
    assert items["Optics"]["location"]["name"] == "Deneb Meditation"
    assert items["NanoFeed"]["location"]["name"] == "In your ship"
    assert items["NanoFeed"]["best_sell_price"] == 131
    assert items["NanoFeed"]["best_sell_at"]["name"] == "Ellias Stand"
    assert items["Precious Metals"]["best_sell_price"] == 340
    # Precious Metals is in the seed class Ores; the ship is gear.
    assert {n: i["type"] for n, i in items.items()} == {
        "Centaur": "gear",
        "NanoFeed": "trade_goods",
        "Optics": "trade_goods",
        "Precious Metals": "ores",
    }
    # Cost: 10 x 110 + 2 x 63 + 5 x 700 = 4,726. Value: 10 x 131 + 2 x 340 = 1,990
    # (no station is known to buy Optics).
    assert body["totals"] == {"cost": 4726, "value_at_best_price": 1990}
    assert (await get(api, "/stockpile", char="Nobody"))["items"] == []


async def test_ledger(api):
    body = await get(api, "/ledger")
    assert body["totals"]["spent_on_buys"] == 1398
    assert body["totals"]["earned_from_sales"] == 1310
    assert body["totals"]["realized_profit"] == 210  # 10 x (131 - 110)
    assert [t["profit"] for t in body["transactions"]] == [None, 210]
    assert body["transactions"][0]["station"]["name"] == "Ellias Stand"
    later = await get(api, "/ledger", **{"from": "2026-12-14T03:53:30+00:00"})
    assert [t["kind"] for t in later["transactions"]] == ["sell"]
