"""Phase 5: ships and equipment (station_info and item_details, protocol v4)."""

from __future__ import annotations

import copy
import importlib.util
import json
import sys

import pytest
from conftest import REPO, needs_db
from sqlalchemy import delete, select, text
from test_character import LINES as CHARACTER
from test_character import get, send

from evo.db.schema import commodities, gear_offers, gear_prices, stations
from evo.gear import read_texts, requirements
from evo.models.messages import MessageError, parse_message

sys.path.insert(0, str(REPO / "tools"))
import fake_client  # noqa: E402

INFO, DETAILS = (json.loads(x) for x in fake_client.read_lines([str(REPO / "samples/gear.ndjson")]))
VULTURE, CANNON, CELL, METALS = (i["item_type_id"] for i in DETAILS["payload"]["items"])
TEXTS = {i["item_type_id"]: (i["extendeddesc"], i["longdesc"]) for i in DETAILS["payload"]["items"]}


def shop(msg_id: str, later: int, change=lambda gear: gear) -> dict:
    """The sample's station_info again, some seconds later and changed."""
    msg = copy.deepcopy(INFO)
    msg["id"], msg["ts"] = msg_id, INFO["ts"] + later
    msg["payload"]["gear"] = change(msg["payload"]["gear"])
    return msg


def test_statistics_of_a_ship():
    stats, story = read_texts(*TEXTS[VULTURE])
    by_label = {s["label"]: s for s in stats}
    assert len(stats) == 12 and story.startswith("The Vulture is one of")
    assert by_label["Armor"] == {
        "label": "Armor",
        "text": "8300/8300",
        "number": 8300,
        "unit": None,
    }
    assert (by_label["Max Speed"]["number"], by_label["Max Speed"]["unit"]) == (55, "m/s")
    assert (by_label["Turbo Energy"]["number"], by_label["Turbo Energy"]["unit"]) == (54, "/sec")
    assert by_label["Weapons"]["number"] is None  # ports, not an amount


def test_statistics_of_equipment_and_goods():
    stats, story = read_texts(*TEXTS[CANNON])
    assert stats[1] == {
        "label": "Auto Aim",
        "text": "11.5 degrees",
        "number": 11.5,
        "unit": "degrees",
    }
    # A line that is no statistic stays in its place, as text.
    assert stats[-1]["label"] is None and stats[-1]["text"] == "Good auto-targeting"
    assert story == "Devastator-CX housing with oversized PR-27 plasma cells"
    assert read_texts(*TEXTS[CELL])[0][0]["text"] == "Small Class Power Cell"
    assert read_texts(*TEXTS[METALS])[1] == "Extracted in small quantities from other ores"
    assert read_texts(None, None) == ([], None)


def test_requirements_in_every_shape_the_game_uses():
    # All seen in game (api-findings pattern 21).
    none = {"licences": [], "standings": [], "missions": []}
    assert requirements([0] * 5, {}, 9) == none
    assert requirements([], [], 9) == none
    local = requirements([6, 6, 5, 0, 0], {"localstanding": [32768]}, 9)
    assert local["licences"] == [(1, 6), (2, 6), (3, 5)] and local["standings"] == [(9, 32768)]
    assert requirements([], {"factionstanding": {"12": [45874]}}, 9)["standings"] == [(12, 45874)]
    # Lua makes {[1] = ..} a list.
    assert requirements([], {"factionstanding": [[45874]]}, 9)["standings"] == [(1, 45874)]
    assert requirements([], {"accomplishments": {"mentor": 3}}, 9)["missions"] == [("mentor", 3)]
    names = requirements([], {"accomplishments": ["masterprospector"]}, 9)["missions"]
    assert names == [("masterprospector", None)]


@pytest.mark.parametrize("msg", [INFO, DETAILS])
def test_gear_needs_protocol_v4(msg):
    with pytest.raises(MessageError, match="needs protocol v4"):
        parse_message({**msg, "v": 3})


async def offers(engine, item: int) -> list:
    async with engine.connect() as conn:
        q = select(gear_offers).where(gear_offers.c.item_type_id == item)
        return (await conn.execute(q.order_by(gear_offers.c.observed_at))).all()


@needs_db
async def test_only_changes_add_offers(engine):
    await send(engine, INFO, DETAILS, shop("same", 60))
    (row,) = await offers(engine, VULTURE)
    assert (row.last_seen_at - row.observed_at).total_seconds() == 60

    def dearer(gear):
        gear[0]["buy_price"] = 2500
        return gear

    await send(engine, shop("dearer", 120, dearer))
    assert [r.buy_price for r in await offers(engine, VULTURE)] == [2000, 2500]
    assert len(await offers(engine, CELL)) == 1
    # A message that waited in the outbox changes nothing that is newer.
    await send(engine, shop("late", 90))
    assert [r.buy_price for r in await offers(engine, VULTURE)] == [2000, 2500]


@needs_db
async def test_an_item_no_longer_sold_and_back_again(engine):
    await send(engine, INFO, DETAILS, shop("without", 60, lambda gear: gear[1:]))
    assert (await get(engine, f"/gear/{VULTURE}"))["offers"] == []
    listed = await get(engine, "/gear", kind="ship")
    assert listed[0]["stations"] == 0 and listed[0]["buy_price"] is None
    assert [g["name"] for g in await get(engine, "/gear", station_id=215809)] == [
        "Plasma Devastator MkII",
        "Ultra Charge Power Cell",
    ]
    await send(engine, shop("back", 120))
    assert len((await get(engine, f"/gear/{VULTURE}"))["offers"]) == 1


@needs_db
async def test_the_list_finds_by_words_and_names_the_station(engine):
    await send(engine, INFO, DETAILS)
    (cannon,) = await get(engine, "/gear", q="mkii plasma")
    assert cannon["group"] == "Laser" and cannon["mass_kg"] == 1200
    assert cannon["buy_price"] == 2168 and cannon["station"]["name"] == "Deneb Meditation"
    (ship,) = await get(engine, "/gear", kind="ship")
    assert ship["group"] is None  # the game's "29.5" is no group


@needs_db
async def test_detail_compares_requirements_with_the_character(engine):
    await send(engine, INFO, DETAILS)
    needs = (await get(engine, f"/gear/{CANNON}"))["offers"][0]["needs"]
    assert needs["met"] is None  # nothing known about the character yet
    await send(engine, *CHARACTER)
    needs = (await get(engine, f"/gear/{CANNON}"))["offers"][0]["needs"]
    assert needs["licences"] == [
        {"licence": 3, "name": "Heavy Weapons", "level": 2, "have": 2, "met": True}
    ]
    assert needs["standings"] == [
        {"faction_id": 5, "name": "BioCom", "standing": 499, "have": -200, "met": False}
    ]
    assert needs["met"] is False
    # Licences are met, but the mission counts as missing (issue #80).
    needs = (await get(engine, f"/gear/{VULTURE}"))["offers"][0]["needs"]
    assert needs["missions"] == [{"name": "keypromo0", "level": None, "met": False}]
    assert needs["met"] is False
    assert (await get(engine, f"/gear/{CELL}"))["offers"][0]["needs"]["met"] is True
    await get(engine, "/gear/1", status=404)


@needs_db
async def test_goods_get_their_description_and_are_no_gear(engine):
    await send(engine, DETAILS)
    async with engine.connect() as conn:
        c = commodities.c
        q = select(c.description).where(c.item_name == "Precious Metals")
        row = (await conn.execute(q)).scalar()
    assert row == "Extracted in small quantities from other ores"
    await get(engine, f"/gear/{METALS}", status=404)
    # Texts without an offer: the item is known, sold nowhere yet.
    assert (await get(engine, f"/gear/{CELL}"))["offers"] == []


@needs_db
async def test_every_sample_is_accepted_in_turn(engine):
    # The Deneb sample prices Precious Metals under a made-up item type.
    lines = fake_client.read_lines([str(REPO / "samples/*.ndjson")])
    await send(engine, *(json.loads(x) for x in lines))
    assert len(await get(engine, "/gear")) == 3


@needs_db
async def test_a_capital_ship_is_not_a_station(engine):
    msg = copy.deepcopy(INFO)
    msg["payload"]["station_id"] = 3_000_000_00
    await send(engine, msg)
    assert await get(engine, "/gear") == []


@needs_db
async def test_ships_have_a_class_and_equipment_has_none(engine):
    await send(engine, INFO, DETAILS, *CHARACTER)
    listed = {g["item_type_id"]: g for g in await get(engine, "/gear")}
    ship = listed[VULTURE]["ship"]
    assert ship["ship_class"] == "Fighter" and ship["type"] == "Light Fighter"
    assert ship["cargo_cu"] == 2 and ship["fight_score"] == 50  # the only ship known
    assert listed[CANNON]["ship"] is None and listed[CANNON]["met"] is False
    assert listed[CELL]["met"] is True and listed[VULTURE]["met"] is False
    assert (await get(engine, f"/gear/{VULTURE}"))["ship"] == ship
    # No longer sold, still the same ship.
    await send(engine, shop("without", 60, lambda gear: gear[1:]))
    again = (await get(engine, "/gear", kind="ship"))[0]
    assert again["ship"] == ship and again["met"] is None
    found = await get(engine, "/ships/to-find")
    assert found["seen"] == 1 and found["expected"] == 75 and len(found["missing"]) == 74


def reason(why: int):
    def change(gear):
        return [{**g, "cannot_buy_reason": why} for g in gear]

    return change


@needs_db
async def test_the_game_says_whether_a_mission_is_done(engine):
    await send(engine, *CHARACTER, INFO, DETAILS)

    async def met():
        return (await get(engine, "/gear", kind="ship"))[0]["met"]

    assert await met() is False
    await send(engine, shop("done", 60, reason(0)))
    assert await met() is True
    # Refused for standing: that says nothing about the mission.
    await send(engine, shop("standing", 120, reason(14)))
    assert await met() is True
    await send(engine, shop("mission", 180, reason(12)))
    assert await met() is False


def seen_by(msg: dict, char: str, station: int | None = None) -> dict:
    msg = copy.deepcopy(msg)
    msg["char"], msg["id"] = char, f"{char}-{msg['id']}"
    if station:
        msg["payload"]["station_id"] = station
    return msg


def price(n: int):
    return lambda gear: [{**g, "buy_price": n} for g in gear]


ELLIAS = 208641


async def two_characters(engine):
    """Sample and Friend, each charged differently at Deneb Meditation."""
    await send(engine, *CHARACTER, INFO, DETAILS)
    await send(engine, seen_by(shop("dear", 60, price(3000)), "Friend"))
    await send(engine, seen_by(shop("ellias", 60, price(2500)), "Friend", ELLIAS))
    await send(engine, shop("again", 120))


@needs_db
async def test_each_character_sees_their_own_price(engine):
    await two_characters(engine)
    mine = await get(engine, f"/gear/{VULTURE}", char="Sample")
    assert [(o["buy_price"], o["yours"]) for o in mine["offers"]] == [(2000, True), (2500, False)]
    theirs = await get(engine, f"/gear/{VULTURE}", char="Friend")
    assert [(o["buy_price"], o["yours"]) for o in theirs["offers"]] == [(2500, True), (3000, True)]
    (ship,) = await get(engine, "/gear", kind="ship", char="Friend")
    assert ship["buy_price"] == 2500 and ship["yours"] is True
    # Every price seen, with the standing of the character then.
    seen = {(p["char"], p["buy_price"]): p for p in mine["prices"]}
    assert set(seen) == {("Sample", 2000), ("Friend", 3000), ("Friend", 2500)}
    assert seen["Sample", 2000]["standing"] is not None
    assert seen["Friend", 3000]["standing"] is None  # nothing known of them
    assert seen["Sample", 2000]["observed_at"] < seen["Sample", 2000]["last_seen_at"]


@needs_db
async def test_a_changed_standing_starts_a_new_row(engine):
    await send(engine, *CHARACTER, INFO)
    async with engine.connect() as conn:
        owner = (
            await conn.execute(select(stations.c.faction_id).where(stations.c.station_id == 215809))
        ).scalar()
    better = {**CHARACTER[-1], "id": "better", "ts": INFO["ts"] + 30}
    better["payload"] = copy.deepcopy(better["payload"])
    better["payload"]["standings"] = [{"faction_id": owner or 1, "standing": 65000, "word": "x"}]
    await send(engine, better, shop("later", 60))
    prices = (await get(engine, f"/gear/{VULTURE}"))["prices"]
    assert len(prices) == 2 and prices[0]["standing"] == 983
    assert prices[0]["buy_price"] == prices[1]["buy_price"]


@needs_db
async def test_hiding_what_i_cannot_use_drops_the_stations_too(engine):
    # Issue #79: the ship is for sale twice, once out of reach.
    def strict(gear):
        return [{**g, "needed_levels": [16, 0, 0, 0, 0], "prereqs": {}} for g in price(1000)(gear)]

    await two_characters(engine)
    await send(engine, seen_by(shop("strict", 90, strict), "Friend", ELLIAS))
    cell = next(g for g in await get(engine, "/gear", char="Sample") if g["item_type_id"] == CELL)
    assert cell["stations"] == 2 and cell["buy_price"] == 1000
    assert cell["usable"]["stations"] == 1 and cell["usable"]["buy_price"] == 2208
    assert cell["usable"]["station"]["station_id"] == 215809
    cannon = (await get(engine, "/gear", q="plasma", char="Sample"))[0]
    assert cannon["usable"]["stations"] == 0 and cannon["usable"]["buy_price"] is None


@needs_db
async def test_migration_fills_prices_from_raw_events(engine):
    path = REPO / "backend/src/evo/db/migrations/versions/0014_gear_prices.py"
    spec = importlib.util.spec_from_file_location("m0014", path)
    m0014 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m0014)
    await two_characters(engine)
    await send(engine, shop("reason", 180, reason(12)), shop("back", 240))

    async def stored():
        async with engine.connect() as conn:
            rows = (await conn.execute(select(gear_prices))).all()
        return sorted(tuple(map(str, r)) for r in rows)

    before = await stored()
    assert len(before) == 3 * 5  # Sample at one station three times, Friend at two
    async with engine.begin() as conn:
        await conn.execute(delete(gear_prices))
        await conn.execute(text(m0014.REFILL))
    assert await stored() == before


@needs_db
async def test_goods_with_their_text_and_prices(engine):
    lines = fake_client.read_lines([str(REPO / "samples/*.ndjson")])
    await send(engine, *(json.loads(x) for x in lines))
    listed = {g["name"]: g for g in await get(engine, "/goods")}
    metals = listed["Precious Metals"]
    assert metals["sell_price"] and metals["sell_at"]["name"]
    assert "Vulture - Anniversary Edition" not in listed
    one = await get(engine, f"/goods/{metals['item_type_id']}")
    assert one["description"] == "Extracted in small quantities from other ores"
    assert one["prices"][0]["sell_price"] == metals["sell_price"]
    await get(engine, f"/goods/{VULTURE}", status=404)
