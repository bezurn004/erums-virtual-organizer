"""Phase 5: missions read from the Mission Board (mission_board, protocol v4)."""

from __future__ import annotations

import copy
import json
import sys
from datetime import UTC, datetime, timedelta

import pytest
from conftest import REPO, needs_db
from test_character import get, send

from evo import data
from evo.missions import mission_type, offer_text, read_place
from evo.models.messages import MessageError, parse_message

sys.path.insert(0, str(REPO / "tools"))
import fake_client  # noqa: E402

(BOARD,) = (json.loads(x) for x in fake_client.read_lines([str(REPO / "samples/missions.ndjson")]))
CORVUS_HOLD, ODIA_MINING, ORO_MINING = 1826049, 1774337, 799745


@pytest.fixture(autouse=True)
def clock(monkeypatch):
    """Convoys and battles age: the sample's boards were read an hour ago."""
    now = datetime.fromtimestamp(BOARD["ts"] + 3600, UTC)
    monkeypatch.setattr(data, "_now", lambda: now)
    return lambda hours: monkeypatch.setattr(data, "_now", lambda: now + timedelta(hours=hours))


def board(msg_id: str, later: int, rows=lambda missions: missions, **changes) -> dict:
    """The sample again, some seconds later, with other rows or fields."""
    msg = copy.deepcopy(BOARD)
    msg["id"], msg["ts"] = msg_id, BOARD["ts"] + later
    msg["char"] = changes.pop("char", msg["char"])
    msg["payload"]["missions"] = rows(msg["payload"]["missions"])
    msg["payload"]["total"] = len(msg["payload"]["missions"])
    msg["payload"].update(changes)
    return msg


def without(*names):
    return lambda missions: [m for m in missions if m["name"] not in names]


async def listed(engine, **params):
    rows = await get(engine, "/missions", **params)
    return {(m["name"], (m["station"] or {}).get("station_id")): m for m in rows}


def test_texts_of_the_board():
    assert mission_type("images/icon_mission_combat.dds") == "combat"
    assert mission_type(None) is None and mission_type("images/other.dds") is None
    assert offer_text("Begin at 10:00 (59:52)") == "Begin at 10:00"
    assert offer_text("Every Sunday (107:59:19)") == "Every Sunday"
    assert offer_text("Offering 350/cu (fresh)") == "Offering 350/cu (fresh)"
    systems = {"odia": 28, "setalli shinas": 9}
    assert read_place("Odia Mining\nOdia C-2", systems) == ("Odia Mining", ODIA_MINING // 256)
    assert read_place("A\nSetalli Shinas C-3", systems)[1] == 8 * 256 + 2 * 16 + 3
    assert read_place("Somewhere\nNowhere C-2", systems) == ("Somewhere", None)
    assert read_place("Somewhere\nOdia C-99", systems) == ("Somewhere", None)
    assert read_place(None, systems) == (None, None)


def test_mission_board_needs_protocol_v4():
    with pytest.raises(MessageError, match="mission_board needs protocol v4"):
        parse_message({**BOARD, "v": 3})


@needs_db
async def test_missions_belong_to_the_station_that_offers_them(engine):
    await send(engine, BOARD)
    found = await listed(engine)
    assert found["Scrap Yard", CORVUS_HOLD]["type"] == "general"
    ferric = found["Premium Ferric wanted", ODIA_MINING]
    assert ferric["station"]["location"] == "Odia C-2" and ferric["yours"] is True
    assert ferric["description"].startswith("Offering 350/cu") and ferric["offers"] == 1
    # After the other stations' missions, no place means no station.
    assert found["Escort", None]["offers"] == 2
    assert found["Race - The Corporate Sector Run", None]["description"].endswith("every Sunday")
    assert found["Hive Skirmish", ORO_MINING]["offers"] == 3
    assert all(m["place"] is None for m in found.values())  # every sector is known

    one = await get(engine, f"/missions/{ferric['mission_id']}")
    (offer,) = one["offer_list"]
    assert offer["char"] == "Sample" and offer["board"]["station_id"] == CORVUS_HOLD
    await get(engine, "/missions/99999", status=404)
    assert (await listed(engine, char="Other"))["Scrap Yard", CORVUS_HOLD]["yours"] is False


@needs_db
async def test_a_changed_amount_is_a_new_offer_of_the_same_mission(engine):
    def pays_more(missions):
        for m in missions:
            m["description"] = m["description"].replace("350/cu", "400/cu")
        return missions

    await send(engine, BOARD, board("m2", 600, pays_more))
    ferric = (await listed(engine))["Premium Ferric wanted", ODIA_MINING]
    assert ferric["offers"] == 1 and ferric["description"].startswith("Offering 400/cu")
    now, before = (await get(engine, f"/missions/{ferric['mission_id']}"))["offer_list"]
    assert now["gone_at"] is None and before["gone_at"] is not None
    # A countdown is no change.
    race = (await listed(engine))["Race - The Corporate Sector Run", None]
    assert race["offers"] == 1

    # Back to the first amount: that offer is open again.
    await send(engine, board("m3", 1200))
    ferric = (await listed(engine))["Premium Ferric wanted", ODIA_MINING]
    assert ferric["description"].startswith("Offering 350/cu")


@needs_db
@pytest.mark.parametrize(
    ("changes", "offers"),
    [
        ({}, 0),  # the whole board, without it
        ({"category": "Combat"}, 1),  # it may be behind the filter
        ({"total": 99}, 1),  # not every row was read
        ({"char": "Other"}, 1),  # another character's board
        ({"station_id": 1817345}, 1),  # another station's board
    ],
)
async def test_only_a_full_board_tells_what_is_gone(engine, changes, offers):
    rows = without("Scrap Yard", "Hive Skirmish")
    await send(engine, BOARD, board("m2", 600, rows, **changes))
    found = await listed(engine)
    assert found["Scrap Yard", CORVUS_HOLD]["offers"] == offers
    assert found["Hive Skirmish", ORO_MINING]["offers"] == 3 * offers


@needs_db
async def test_an_old_board_sent_late_changes_nothing_newer(engine):
    await send(engine, board("m1", 0), board("m2", 600, without("Scrap Yard")))
    await send(engine, board("m3", 300), board("m4", 200, without("Trading Guild")))
    found = await listed(engine)
    assert found["Scrap Yard", CORVUS_HOLD]["offers"] == 0
    assert found["Trading Guild", CORVUS_HOLD]["offers"] == 1


@needs_db
async def test_an_unknown_place_is_kept_as_text(engine):
    def moved(missions):
        missions[-1]["place"] = "New Station\nNew System A-1"
        return missions

    await send(engine, board("m1", 0, moved))
    last = (await listed(engine))["Upcoming Border Engagement(s)", None]
    assert last["place"] == "New Station\nNew System A-1"


@needs_db
@pytest.mark.parametrize("changes", [{}, {"category": "Combat"}, {"total": 99}])
async def test_a_finished_convoy_is_gone_while_others_run(engine, changes):
    def one_ended(missions):
        return [m for m in missions if m.get("description") != "Escort a convoy to Sedina D-14"]

    await send(engine, BOARD, board("m2", 600, one_ended, **changes))
    escort = (await listed(engine))["Escort", None]
    assert escort["offers"] == 1 and escort["description"] == "Escort a convoy to Bractus D-9"
    # Boards show different convoys: another station's says nothing about it.
    await send(engine, board("m3", 900), board("m4", 1200, one_ended, station_id=1817345))
    assert (await listed(engine))["Escort", None]["offers"] == 2


@needs_db
async def test_convoys_and_battles_unseen_for_a_day_are_finished(engine, clock):
    await send(engine, BOARD)
    clock(22)
    assert (await listed(engine))["Escort", None]["offers"] == 2
    clock(24)
    found = await listed(engine)
    assert found["Escort", None]["offers"] == found["Hive Skirmish", ORO_MINING]["offers"] == 0
    assert found["Race - The Corporate Sector Run", None]["offers"] == 1
    assert found["Scrap Yard", CORVUS_HOLD]["offers"] == 1
    one = await get(engine, f"/missions/{found['Escort', None]['mission_id']}")
    assert all(o["gone_at"] for o in one["offer_list"])


@needs_db
async def test_convoys_and_races_never_belong_to_the_station(engine):
    # A filtered board may have no other station's mission before them.
    def few(missions):
        return [m for m in missions if m["name"].startswith(("Escort", "Race", "Scrap"))]

    await send(engine, board("m1", 0, few, category="Local"))
    assert {k[1] for k in await listed(engine)} == {None, CORVUS_HOLD}
    assert ("Escort", None) in await listed(engine)
