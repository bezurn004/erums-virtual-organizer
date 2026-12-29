"""Phase 5: licences, standings, achievements and factions (protocol v4)."""

from __future__ import annotations

import json
import sys

import httpx
import pytest
from conftest import REPO, SEED_DIR, needs_db
from sqlalchemy import func, select

from evo.api.app import create_app
from evo.data import shown_standing
from evo.db.schema import character_licences, character_standings
from evo.ingest.server import IngestServer
from evo.models.messages import MessageError, parse_message

sys.path.insert(0, str(REPO / "tools"))
import fake_client  # noqa: E402

LINES = [json.loads(x) for x in fake_client.read_lines([str(REPO / "samples/character.ndjson")])]


def test_standing_is_the_number_the_game_shows():
    # Seen in game on 2026-12-29 (api-findings pattern 23).
    seen = {62188: 897, 3347: -898, 39321: 200, 26214: -200, 33135: 11, 32768: 0, 45874: 399}
    assert {raw: shown_standing(raw) for raw in seen} == seen
    assert (shown_standing(0), shown_standing(65535)) == (-1000, 1000)


def test_character_needs_protocol_v4():
    with pytest.raises(MessageError, match="character needs protocol v4"):
        parse_message({**LINES[1], "v": 3})


def test_empty_lua_tables_are_empty_lists():
    msg = {**LINES[1], "payload": {"licences": {}, "standings": {}, "achievements": {}}}
    assert parse_message(msg).payload.licences == []


async def send(engine, *lines):
    server = IngestServer(engine, SEED_DIR)
    for line in lines:
        reply = await server.handle_line(json.dumps(line).encode())
        assert "ack" in reply, reply


async def get(engine, path, status=200, **params):
    transport = httpx.ASGITransport(app=create_app(engine))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get(path, params=params)
    assert r.status_code == status, r.text
    return r.json()


@needs_db
async def test_only_changes_add_rows(engine):
    async def rows():
        async with engine.connect() as conn:
            return [
                (await conn.execute(select(func.count()).select_from(t))).scalar()
                for t in (character_licences, character_standings)
            ]

    await send(engine, *LINES[:2])
    assert await rows() == [5, 5]
    await send(engine, {**LINES[1], "id": "again", "ts": LINES[1]["ts"] + 60})
    assert await rows() == [5, 5]
    await send(engine, LINES[2])  # combat experience and TPG standing changed
    assert await rows() == [6, 6]


@needs_db
async def test_character_shows_the_newest_values(engine):
    assert (await get(engine, "/character"))["checked_at"] is None
    await send(engine, *LINES)
    d = await get(engine, "/character")
    assert d["char"] == "Sample" and d["faction"] == "Itani Nation"
    assert d["licences"][0] == {
        "licence": 1,
        "name": "Combat",
        "level": 3,
        "xp": 11113,
        "xp_level": 8500,
        "xp_next": 16250,
    }
    assert [x["level"] for x in d["licences"]] == [3, 3, 2, 3, 2]
    tpg = next(s for s in d["standings"] if s["name"] == "TPG")
    assert (tpg["standing"], tpg["standing_word"]) == (200, "Neutral")
    assert [a["name"] for a in d["achievements"]] == ["First Kill", "Basic Trader II"]
    # Another character has its own.
    assert (await get(engine, "/character", char="Other"))["licences"] == []


@needs_db
async def test_factions_and_their_stations(engine):
    assert await get(engine, "/factions") == []
    await send(engine, *LINES)
    everyone = {f["name"]: f for f in await get(engine, "/factions")}
    assert everyone["Serco"]["standing"] == -898 and everyone["Serco"]["stations"] == 29
    tpg = await get(engine, "/factions/4")
    assert tpg["description"].startswith("Sample") and len(tpg["station_list"]) == 9
    assert all(s["location"] for s in tpg["station_list"])
    await get(engine, "/factions/77", status=404)


@needs_db
async def test_a_docked_station_belongs_to_the_faction_the_game_gives(engine):
    await send(engine, *LINES)
    before = (await get(engine, "/factions/1"))["stations"]
    dock = {
        "station_id": 215809,
        "station_name": "Deneb Meditation",
        "sector_id": 843,
        "system_id": 4,
        "faction": 4,
    }
    docked = {**LINES[0], "id": "dock", "type": "docked", "payload": dock}
    await send(engine, docked)
    assert (await get(engine, "/factions/1"))["stations"] == before - 1
    names = [s["name"] for s in (await get(engine, "/factions/4"))["station_list"]]
    assert "Deneb Meditation" in names


@needs_db
async def test_a_faction_keeps_a_text_the_game_left_out(engine):
    await send(engine, *LINES)
    short = {"plugin_version": "0.12.0", "factions": [{"faction_id": 1, "name": "Itani"}]}
    await send(engine, {**LINES[0], "id": "short", "payload": short})
    assert (await get(engine, "/factions/1"))["full_name"] == "Itani Nation"
