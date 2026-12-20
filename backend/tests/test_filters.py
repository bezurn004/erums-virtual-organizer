"""Shared filters (docs/specs/shared-filters.md, decision 0016).

The model and its checks need no database; the rest replays the sample
data (all of it in Deneb, Itani space) and goes through the API and the
in-game query answers.
"""

from __future__ import annotations

import asyncio
import json

import psycopg
import pytest
from conftest import TEST_DB, needs_db
from pydantic import ValidationError
from test_api import OLD, api, get, loaded  # noqa: F401 - fixtures
from test_queries import AERON, ask

from evo import config
from evo import filters as flt
from evo.api.app import FILTERS_HEADER

# The model ---------------------------------------------------------------------


def test_defaults():
    f = flt.Filters()
    assert f.max_systems is None and f.max_jumps is None
    assert f.max_price_age_days == 7
    assert f.item_types == ["trade_goods", "ores"]
    assert f.spaces == ["Itani", "Serco", "UIT", "Grayspace"]
    assert f.exclude_systems == f.exclude_stations == f.exclude_items == []
    assert flt.NO_FILTERS.item_types == ["trade_goods", "ores", "gear"]


def test_values_are_checked_and_tidied():
    f = flt.Filters(
        spaces=["UIT", "Itani", "UIT"],
        item_types=["ores", "trade_goods"],
        exclude_systems=[" Latos ", "latos", "Sedina"],
    )
    assert f.spaces == ["Itani", "UIT"]  # game order, no repeats
    assert f.item_types == ["trade_goods", "ores"]
    assert f.exclude_systems == ["Latos", "Sedina"]
    for bad in (
        {"spaces": ["Mars"]},
        {"spaces": []},
        {"item_types": ["drops"]},
        {"max_systems": -1},
        {"max_price_age_days": 0},
        {"exclude_systems": [""]},
        {"allow_grayspace": True},  # gone: spaces replaces it
    ):
        with pytest.raises(ValidationError):
            flt.Filters.model_validate(bad)


def test_old_space_switches():
    assert flt.with_spaces(["Itani", "UIT"], grayspace=True, serco=None) == [
        "Itani",
        "UIT",
        "Grayspace",
    ]
    assert flt.with_spaces(list(flt.SPACES), grayspace=False, serco=False) == ["Itani", "UIT"]


# Stored filters through the API ------------------------------------------------


async def put(client, body, **params):
    return await client.put("/preferences", params=params, json=body)


@needs_db
async def test_preferences_default_then_saved(api):  # noqa: F811
    p = await get(api, "/preferences")
    assert p["char"] == "Sample" and p["stored"] is False and p["updated_at"] is None
    assert p["filters"] == p["defaults"] == flt.DEFAULTS.model_dump(mode="json")

    r = await put(
        api,
        {
            "spaces": ["UIT", "Itani"],
            "exclude_systems": ["deneb"],
            "exclude_stations": ["Deneb I-12", "215809"],
            "exclude_items": ["nanofeed"],
        },
    )
    assert r.status_code == 200, r.text
    saved = r.json()
    assert saved["filters"]["spaces"] == ["Itani", "UIT"]
    assert saved["stored"] is True and saved["updated_at"]
    # Names are stored as the game spells them; stations by name.
    assert saved["filters"]["exclude_systems"] == ["Deneb"]
    assert saved["filters"]["exclude_stations"] == ["Aeron's Patience", "Deneb Meditation"]
    assert saved["filters"]["exclude_items"] == ["NanoFeed"]
    assert saved["filters"]["max_price_age_days"] == 7  # missing: its default
    again = await get(api, "/preferences", char="Sample")
    assert again["filters"] == saved["filters"] and again["stored"] is True
    # Another character still has the defaults.
    assert (await get(api, "/preferences", char="Other"))["stored"] is False


@needs_db
async def test_preferences_refuse_bad_values(api):  # noqa: F811
    r = await put(api, {"exclude_systems": ["Nowhere"], "exclude_items": ["Unobtainium"]})
    assert r.status_code == 422
    assert "no system called 'Nowhere'" in r.text and "no item called 'Unobtainium'" in r.text
    assert (await put(api, {"spaces": ["Mars"]})).status_code == 422
    assert (await put(api, {"bogus": 1})).status_code == 422
    # A web site open in the same browser may not change them.
    r = await api.put("/preferences", json={}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    r = await api.put("/preferences", json={}, headers={"Origin": "http://127.0.0.1:8000"})
    assert r.status_code == 200


@needs_db
async def test_saving_tells_open_pages(api):  # noqa: F811
    url = TEST_DB.replace("postgresql+psycopg://", "postgresql://", 1)
    notes = []
    async with await psycopg.AsyncConnection.connect(url, autocommit=True) as conn:
        conn.add_notify_handler(notes.append)
        await conn.execute(f"LISTEN {config.LIVE_CHANNEL}")
        assert (await put(api, {"max_systems": 3})).status_code == 200
        for _ in range(50):  # each round trip lets psycopg read waiting notices
            if notes:
                break
            await conn.execute("SELECT 1")
            await asyncio.sleep(0.05)
    note = notes[0]
    event = json.loads(note.payload)
    assert event["type"] == "preferences" and event["char"] == "Sample"


# Applied to every answer ---------------------------------------------------------


def station_ids(routes):
    return {r[k]["station_id"] for r in routes for k in ("buy_at", "sell_at")}


@needs_db
async def test_routes_use_stored_filters(api):  # noqa: F811
    before = await get(api, "/routes", cargo_cu=60, **OLD)
    assert before["filters"]["updated_at"] is None
    assert before["filters"]["from_request"] == ["max_price_age_days"]
    assert before["params"]["spaces"] == list(flt.SPACES)
    assert AERON in station_ids(before["routes"])

    assert (await put(api, {"exclude_stations": ["Aeron's Patience"]})).status_code == 200
    after = await get(api, "/routes", cargo_cu=60, **OLD)
    assert after["routes"] and AERON not in station_ids(after["routes"])
    assert after["skipped"]["excluded"] > 0
    assert after["filters"]["applied"]["exclude_stations"] == ["Aeron's Patience"]

    # filters=none: today's answer again.
    off = await get(api, "/routes", cargo_cu=60, filters="none", **OLD)
    assert off["filters"]["off"] is True
    assert off["routes"] == before["routes"]

    # Deneb is in Itani space: switching Itani off leaves nothing.
    assert (await put(api, {"spaces": ["UIT", "Serco", "Grayspace"]})).status_code == 200
    none = await get(api, "/routes", cargo_cu=60, **OLD)
    assert none["routes"] == [] and none["skipped"]["space_off"] > 0
    # A request can turn a space back on for one answer.
    back = await get(api, "/routes", cargo_cu=60, spaces="itani", **OLD)
    assert back["routes"] and back["params"]["spaces"] == ["Itani"]
    assert "spaces" in back["filters"]["from_request"]
    # So can the old switches (the 0.6 Routes page).
    old = await get(api, "/routes", cargo_cu=60, allow_grayspace="true", **OLD)
    assert old["params"]["spaces"] == ["Serco", "UIT", "Grayspace"]
    assert (await api.get("/routes", params={"cargo_cu": 60, "spaces": "Mars"})).status_code == 422


@needs_db
async def test_item_types_and_excluded_items(api):  # noqa: F811
    assert (await put(api, {"item_types": ["ores"]})).status_code == 200
    ores = await get(api, "/routes", cargo_cu=60, **OLD)
    assert all(r["item_name"] == "Precious Metals" for r in ores["routes"])
    # types (the -t flag) overrides item_types for one answer.
    tg = await get(api, "/routes", cargo_cu=60, types="tg", **OLD)
    assert tg["routes"] and "item_types" in tg["filters"]["from_request"]
    assert "Precious Metals" not in {r["item_name"] for r in tg["routes"]}

    assert (await put(api, {"exclude_items": ["Consumer Electronics"]})).status_code == 200
    names = {r["item_name"] for r in (await get(api, "/routes", cargo_cu=60, **OLD))["routes"]}
    assert names and "Consumer Electronics" not in names
    # Excluded items stay out even when -t names their type.
    tg = await get(api, "/routes", cargo_cu=60, types="tg", **OLD)
    assert "Consumer Electronics" not in {r["item_name"] for r in tg["routes"]}


@needs_db
async def test_list_answers_apply_filters(api):  # noqa: F811
    assert (await put(api, {"exclude_stations": ["Ellias Stand"]})).status_code == 200
    r = await api.get("/prices/latest", params=OLD)
    applied = json.loads(r.headers[FILTERS_HEADER])
    assert applied["applied"]["exclude_stations"] == ["Ellias Stand"]
    assert "Ellias Stand" not in {p["station"]["name"] for p in r.json()}
    # Naming a station asks for it, whatever the filters.
    one = await get(api, "/prices/latest", station=208641, **OLD)
    assert one and {p["station"]["name"] for p in one} == {"Ellias Stand"}
    every = await get(api, "/prices/latest", filters="none", **OLD)
    assert "Ellias Stand" in {p["station"]["name"] for p in every}

    pm = await get(api, "/producer-map", **OLD)
    assert pm and "Ellias Stand" not in {p["station"]["name"] for p in pm}

    assert (await put(api, {"exclude_items": ["NanoFeed"]})).status_code == 200
    items = await get(api, "/items", **OLD)
    assert "NanoFeed" not in {i["item_name"] for i in items}
    assert "NanoFeed" in {i["item_name"] for i in await get(api, "/items", filters="none", **OLD)}

    stock = await get(api, "/stockpile", **OLD)
    assert stock["filters"]["applied"]["exclude_items"] == ["NanoFeed"]
    # Everything you own is still listed.
    assert "NanoFeed" in {i["item_name"] for i in stock["items"]}


@needs_db
async def test_stockpile_best_price_skips_excluded_stations(api):  # noqa: F811
    best = {
        i["item_name"]: i["best_sell_at"] for i in (await get(api, "/stockpile", **OLD))["items"]
    }
    where = best["NanoFeed"]["name"]
    assert (await put(api, {"exclude_stations": [where]})).status_code == 200
    after = {
        i["item_name"]: i["best_sell_at"] for i in (await get(api, "/stockpile", **OLD))["items"]
    }
    assert after["NanoFeed"] is None or after["NanoFeed"]["name"] != where


# In-game answers -----------------------------------------------------------------


@needs_db
async def test_queries_use_stored_filters(api, loaded):  # noqa: F811
    before = await ask(loaded, "routes")
    assert any("Aeron's Patience" in ln for ln in before)
    assert (await put(api, {"exclude_stations": ["Aeron's Patience"]})).status_code == 200
    after = await ask(loaded, "routes")
    assert not any("Aeron's Patience" in ln for ln in after[1:-1])
    assert after[-1].startswith("Left out:") and "excluded" in after[-1]

    # The stored range applies without -j, and -j still overrides it.
    assert (await put(api, {"max_systems": 2, "item_types": ["trade_goods"]})).status_code == 200
    lines = await ask(loaded, "routes")
    assert lines[0].startswith("Routes within 2 systems (trade goods),")
    lines = await ask(loaded, "routes", "-j", "4", "-t", "or")
    assert lines[0].startswith("Routes within 4 systems (ores),")

    # The plugin's own space switches are ignored: the stored spaces decide.
    assert (await put(api, {"spaces": ["Serco"]})).status_code == 200
    lines = await ask(loaded, "best", "NanoFeed")
    assert lines == ["No prices for NanoFeed in the whole known universe."]
