"""In-game query commands (protocol v2) against the sample data.

The samples are from 2026-12-14 around 03:53 UTC; queries run "two hours
later" so ages are predictable.
"""

from __future__ import annotations

import csv
import json
import re
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from conftest import SEED_DIR, needs_db
from sqlalchemy import insert, select, update
from test_api import loaded  # noqa: F401 - fixture

from evo.analysis.routes import Station
from evo.data import Names, shown_standing, unsafe_stations
from evo.db.schema import character_standings, stations
from evo.ingest import chat, queries
from evo.ingest.queries import Refusal, parse_args
from evo.ingest.server import IngestServer
from evo.models.messages import parse_message

pytestmark = needs_db

NOW = datetime.fromtimestamp(1797220420 + 2 * 3600, UTC)
ELLIAS, MEDITATION, AERON = 208641, 215809, 243969
NANOFEED, ELECTRONICS, METALS, OPTICS = 1119407124, 2700000003, 2700000002, 2700000001

DOCKED_ELLIAS = {
    "docked": True,
    "station_id": ELLIAS,
    "sector_id": 815,
    "credits": 152252,
    "cargo_max": 60,
    "cargo_used": 12,
    "max_price_age_days": 100000,
    "held": [
        {
            "item_type_id": NANOFEED,
            "name": "NanoFeed",
            "quantity": 10,
            "unit_cost": 110,
            "location": 0,
        },
        {
            "item_type_id": METALS,
            "name": "Precious Metals",
            "quantity": 2,
            "unit_cost": 63,
            "location": 0,
        },
        {
            "item_type_id": OPTICS,
            "name": "Optics",
            "quantity": 5,
            "unit_cost": 700,
            "location": MEDITATION,
        },
    ],
}


def query(name, *args, context=None, v=2):
    return {
        "v": v,
        "id": f"q-{name}",
        "type": "query",
        "ts": 1797220420,
        "char": "Sample",
        "payload": {"name": name, "args": list(args), "context": context or DOCKED_ELLIAS},
    }


async def ask_coloured(engine, name, *args, context=None):
    msg = parse_message(query(name, *args, context=context))
    async with engine.connect() as conn:
        return await queries.answer(conn, msg, NOW)


async def ask(engine, name, *args, context=None):
    """The answer without colour codes (test_colours checks those)."""
    return [chat.plain(ln) for ln in await ask_coloured(engine, name, *args, context=context)]


def test_flags():
    a = parse_args("routes", ["-j", "3", "--type", "tg,or", "-bl"])
    assert a.flags == {"jumps": 3, "types": ["tg", "or"], "buy_local": True}
    assert parse_args("stock", ["-sq"]).flags == {"sort_qty": "default"}
    assert parse_args("stock", ["--sort-name", "desc", "-l", "3"]).flags == {
        "sort_name": "desc",
        "limit": 3,
    }
    assert parse_args("best", ["premium", "carbonic", "-l"]).words == ["premium", "carbonic"]
    for bad in (["-x"], ["-j"], ["-j", "two"], ["-t", "xx"], ["-j", "-1"]):
        with pytest.raises(Refusal, match="Usage: /evot routes"):
            parse_args("routes", bad)
    assert parse_args("here", ["--safe"]).flags == {"safe": True}
    with pytest.raises(Refusal, match="Phase 5"):
        parse_args("routes", ["-t", "tg,sc"])


async def test_routes(loaded):  # noqa: F811
    lines = await ask(loaded, "routes")
    print("\n".join(lines))
    assert lines == [
        # The default item_types filter: trade goods and ores.
        "Routes in the whole known universe (trade goods, ores), free 48 of 60 cu, 152,252 cr:",
        # 48 x (520 - 466); Aeron's price is a best-price report.
        "[1] Consumer Electronics: buy Ellias Stand 466 (2 h old) -> Aeron's Patience 520"
        " (2 h old), +2,592 (48 cu, 0 sys)",
        # Precious Metals is an ore: 2 x (340 - 63 paid).
        "[2] Precious Metals: own 2 in your hold -> Deneb Meditation (Deneb K-5) 340"
        " (2 h old), +554 (2 cu, 0 sys)",
        "[3] NanoFeed: buy Deneb Meditation 125 (2 h old) -> Ellias Stand 131 (2 h old),"
        " +288 (48 cu, 0 sys)",
        # Owned: 10 x (118 - 110 paid); not sold here, where the goods are.
        "[4] NanoFeed: own 10 in your hold -> Deneb Meditation (Deneb K-5) 118 (2 h old),"
        " +80 (10 cu, 0 sys)",
    ]
    ores = await ask(loaded, "routes", "-t", "or")
    assert ores[1] == (
        "[1] Precious Metals: own 2 in your hold -> Deneb Meditation (Deneb K-5) 340"
        " (2 h old), +554 (2 cu, 0 sys)"
    )
    broke = {**DOCKED_ELLIAS, "credits": 0}
    lines = await ask(loaded, "routes", context=broke)
    assert lines[1] == "Not enough credits to buy; showing goods you own"
    assert lines[2].startswith("[1] Precious Metals: own 2")
    full = {**DOCKED_ELLIAS, "cargo_used": 60, "held": []}
    assert await ask(loaded, "routes", context=full) == [
        "No routes in the whole known universe (trade goods, ores). Dock at more stations, or check -t."
    ]
    # -j counts systems from here; no jumps are recorded, so only Deneb is in range.
    lines = await ask(loaded, "routes", "-j", "2")
    assert lines[0].startswith("Routes within 2 systems (trade goods, ores)")
    assert len(lines) == 5


async def test_routes_buy_local_and_errors(loaded):  # noqa: F811
    lines = await ask(loaded, "routes", "-bl")
    assert lines[0].startswith("Routes from Ellias Stand in the whole known universe")
    assert all(": own " not in ln for ln in lines)
    in_space = {**DOCKED_ELLIAS, "docked": False}
    assert await ask(loaded, "routes", "-bl", context=in_space) == [
        "Dock first: -bl uses this station's market."
    ]
    assert (await ask(loaded, "routes", "-x"))[0].startswith("Usage:")
    # -l: Deneb has several stations, so this system only.
    assert (await ask(loaded, "routes", "-l"))[0].startswith("Routes in this system")


async def test_here(loaded):  # noqa: F811
    assert await ask(loaded, "here") == [
        "Ellias Stand pays for your cargo (12 cu):",
        "[1] NanoFeed x10: here 131 = 1,310 | best here",
        "[2] Precious Metals x2: here: not bought | Deneb Meditation (Deneb K-5) 340"
        " (+680, 0 sys, 2 h old)",
    ]
    in_space = {**DOCKED_ELLIAS, "docked": False}
    assert await ask(loaded, "here", context=in_space) == [
        "Dock first: /evot here shows what this station pays."
    ]
    ship = {"item_type_id": 4000000001, "name": "Centaur", "quantity": 1, "location": 0}
    with_ship = {**DOCKED_ELLIAS, "held": [*DOCKED_ELLIAS["held"], ship]}
    lines = await ask(loaded, "here", context=with_ship)
    assert len(lines) == 4 and "Centaur" not in " ".join(lines[:3])
    assert lines[3] == "Left out: 1 ship and equipment item (/evot here -a shows them)."
    lines = await ask(loaded, "here", "-a", context=with_ship)
    assert (
        lines[3]
        == "[3] Centaur x1: here: not bought | no other buyer known in the whole known universe"
    )
    assert len(lines) == 4
    empty = {**DOCKED_ELLIAS, "held": [DOCKED_ELLIAS["held"][2]]}
    assert await ask(loaded, "here", context=empty) == [
        "Your ship carries no cargo. /evot routes suggests what to buy."
    ]


async def test_best(loaded):  # noqa: F811
    assert await ask(loaded, "best", "NanoFeed") == [
        "NanoFeed, in the whole known universe:",
        "Cheapest: [1] Deneb Meditation 125 (2 h old)",
        "Best pay: [2] Ellias Stand 131 (2 h old)  [3] Deneb Meditation 118 (2 h old)",
        "Best trade: [4] buy Deneb Meditation, sell Ellias Stand, +6 per unit (0 sys)",
    ]
    assert (await ask(loaded, "best", "consumer", "elec"))[0].startswith("Consumer Electronics")
    assert await ask(loaded, "best", "nanofed") == [
        'No item called "nanofed". Check the spelling, or dock where it is sold so its name'
        " is recorded."
    ]
    lines = await ask(loaded, "best", "c")
    assert lines[0].startswith("Did you mean: [1] Carbonic Ore [2] Consumer Electronics")


async def test_stock(loaded):  # noqa: F811
    lines = await ask(loaded, "stock")
    assert lines[0].startswith("Your stock (4 items), as of 2 h ago; /evo sync to update")
    assert lines[1].startswith("NanoFeed x10 in your ship, worth 1,310")
    lines = await ask(loaded, "stock", "-sn", "-l", "2")
    assert lines[0].startswith("Your stock (2 of 4)")
    assert lines[1].startswith("Centaur x1")
    assert await ask(loaded, "stock", "-sn", "-sq") == ["Choose one sort"]


async def test_ledger(loaded):  # noqa: F811
    lines = await ask(loaded, "ledger")
    assert lines[0] == "Last day: -88 cr"
    assert lines[1] == "Trade: -88 (1 sale, 1 buy; best NanoFeed +210)"
    assert await ask(loaded, "ledger", "-t") == ["Last day: -88 cr"]
    nothing = {**DOCKED_ELLIAS}
    msg = parse_message(
        {
            **query("ledger"),
            "char": "Nobody",
            "payload": {"name": "ledger", "args": ["-d", "2"], "context": nothing},
        }
    )
    async with loaded.connect() as conn:
        assert await queries.answer(conn, msg, NOW) == ["Nothing recorded in the last 2 days."]


async def test_ledger_shows_crystals(loaded):  # noqa: F811
    server = IngestServer(loaded, SEED_DIR)
    reward = {
        **query("ledger", v=3),
        "id": "crystals-1",
        "type": "crystals",
        "ts": int(NOW.timestamp()) - 60,
        "payload": {"crystals_change": 2},
    }
    assert await server.handle_line(json.dumps(reward).encode()) == {"ack": "crystals-1"}
    assert (await ask(loaded, "ledger"))[-1] == "Crystals: +2"


async def test_query_over_the_connection(loaded):  # noqa: F811
    server = IngestServer(loaded, SEED_DIR)
    reply = await server.handle_line(json.dumps(query("ledger", "-d", "100000", "-t")).encode())
    assert reply == {"reply": "q-ledger", "lines": ["Last 100000 days: \x7fFF5A5A-88\x7fFFFFFF cr"]}
    # A query is not stored, and needs v2.
    reply = await server.handle_line(json.dumps(query("ledger", v=1)).encode())
    assert reply == {"nack": "q-ledger", "error": "query needs protocol v2"}
    reply = await server.handle_line(json.dumps(query("fly")).encode())
    assert reply["lines"] == ["Unknown query: fly. Try /evo help."]


# Colours (issue #40) ------------------------------------------------------------


def test_price_scale():
    # Trade Assistant 2's thresholds in credits per cu.
    assert chat.price_colour(8000) == "00FF7F"
    assert chat.price_colour(7500) == "00FF7F"
    assert chat.price_colour(5000) == "00D000"
    assert chat.price_colour(3500) == "FFFF00"
    assert chat.price_colour(2000) == "FFA500"
    assert chat.price_colour(1999) == "FF4040"
    # 4 cu of a 9,000 cr item is 2,250 per cu: orange.
    assert chat.price("9,000", 9000, 4) == "\x7fFFA500" + "9,000\x7fFFFFFF"
    assert chat.price("?", None, 1) == "?"
    assert chat.price("120", 120, None) == "120"
    assert chat.gain("+5", 5).startswith("\x7f" + chat.GAIN)
    assert chat.gain("-5", -5).startswith("\x7f" + chat.LOSS)
    assert chat.gain("0", 0) == "0"
    assert chat.plain("\x7fFFE4A0Silksteel\x7fffffff x2") == "Silksteel x2"


async def test_colours(loaded):  # noqa: F811
    def red(t):
        return f"\x7fFF4040{t}\x7fFFFFFF"

    def gold(t):
        return f"\x7fFFE4A0{t}\x7fFFFFFF"

    def green(t):
        return f"\x7f4CFF4C{t}\x7fFFFFFF"

    def num_(n):
        return f"\x7f7FD4FF[{n}]\x7fFFFFFF"

    lines = await ask_coloured(loaded, "routes")
    # Header lines stay white; the plugin puts them in white.
    assert "\x7f" not in lines[0]
    assert lines[1] == (
        f"{num_(1)} {gold('Consumer Electronics')}: buy Ellias Stand {red('466')} (2 h old)"
        f" -> Aeron's Patience {red('520')} (2 h old), {green('+2,592')} (48 cu, 0 sys)"
    )
    lines = await ask_coloured(loaded, "here")
    assert lines[1] == f"{num_(1)} {gold('NanoFeed')} x10: here {red('131')} = 1,310 | best here"
    lines = await ask_coloured(loaded, "ledger")
    assert lines[0] == "Last day: \x7fFF5A5A-88\x7fFFFFFF cr"
    # Filter lines stay plain: the settings window reads them as key = value.
    lines = await ask_coloured(loaded, "filters")
    assert not any("\x7f" in ln for ln in lines)


# The Routes page with the same filters lists the same routes (issue #17) ---------


async def page_routes(engine, **params):
    import httpx

    from evo.api.app import create_app

    transport = httpx.ASGITransport(app=create_app(engine))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/routes", params={"max_age_days": 100000, **params})
    assert r.status_code == 200, r.text
    return r.json()


def station(text):
    """'Aeron's Patience (Deneb I-12) 520 (2 h old)' -> "Aeron's Patience"."""
    text = re.sub(r" [\d,]+( \(.*\))?$", "", text)
    return re.sub(r" \([^)]*\)$", "", text)


def command_routes(lines):
    """(item, buy station, sell station, profit) of the buy-and-sell lines."""
    out = []
    for ln in lines[1:]:
        if not ln.startswith("[") or ": buy " not in ln:
            continue
        item, rest = ln.split("] ", 1)[1].split(": buy ", 1)
        buy, rest = rest.split(" -> ", 1)
        sell = rest.split(", +", 1)[0]
        profit = int(rest.split(", +", 1)[1].split(" ", 1)[0].replace(",", ""))
        out.append((item, station(buy), station(sell), profit))
    return out


@pytest.mark.parametrize(
    ("flags", "params"),
    [
        ((), {}),
        (("-l",), {"this_system": True}),
        (("-bl",), {"buy_here": True}),
        (("-t", "tg,or"), {"types": "tg,or"}),
        (("-l", "-bl", "-t", "or"), {"this_system": True, "buy_here": True, "types": "or"}),
    ],
)
async def test_routes_page_matches_command(loaded, flags, params):  # noqa: F811
    # The command uses the free hold and credits from the game; the page gets them
    # as boxes. The command's default type is trade goods.
    lines = await ask(loaded, "routes", *flags)
    params = {"types": "tg", **params}
    page = await page_routes(loaded, cargo_cu=48, credits=152252, limit=30, **params)
    got = [
        (r["item_name"], r["buy_at"]["name"], r["sell_at"]["name"], r["profit_per_hold"])
        for r in page["routes"]
    ]
    assert got == command_routes(lines)


async def test_between(loaded):  # noqa: F811
    """#53: the best goods from one station to another."""
    lines = await ask(loaded, "between", "Ellias", "Stand", "to", "Aeron's", "Patience")
    assert lines == [
        "Ellias Stand (Deneb O-3) to Aeron's Patience (Deneb I-12), 0 sys (trade goods, ores),"
        " free 48 of 60 cu, 152,252 cr:",
        "[1] Consumer Electronics x48: buy 466 (2 h old), sell 520 (2 h old), +2,592",
    ]
    # "to", quotes and capitals are optional; the start of a name or a location will do.
    for words in (
        ["ellias", "aeron"],
        ['"Ellias Stand"', '"Aeron\'s Patience"'],
        ["Ellias Stand", "Aeron's Patience"],
        ["Deneb", "O-3", "to", "aeron's"],
        ["ELLIAS", "STAND", "TO", "AERON'S", "PATIENCE"],
        ["ellias", "stand", "to", "aerons", "patience"],  # no apostrophe
        ["ellias stand", "to", "deneb i12"],  # no dash
        ["aeron's patience"],  # from where you are docked
    ):
        assert await ask(loaded, "between", *words) == lines, words
    # A full hold is planned as if it were empty.
    full = {**DOCKED_ELLIAS, "cargo_used": 60}
    assert "hold 60 cu" in (await ask(loaded, "between", "ellias", "aeron", context=full))[0]


async def test_between_errors(loaded):  # noqa: F811
    async def one(*words, **kw):
        lines = await ask(loaded, "between", *words, **kw)
        assert len(lines) == 1, lines
        return lines[0]

    assert (await one()).startswith("Usage: /evot between")
    assert (await one("ellias", "-j", "3")).startswith("Usage: /evot between")
    assert await one("ellias", "ellias") == "Name two different stations."
    assert 'No two stations found in "nowhere at all"' in await one("nowhere", "at", "all")
    assert (await one("deneb", "aeron")).startswith('Several stations match "deneb":')
    space = {**DOCKED_ELLIAS, "docked": False}
    assert (await one("aeron", context=space)).startswith("Dock first")
    broke = {**DOCKED_ELLIAS, "credits": 0}
    assert "not enough credits" in await one("ellias", "aeron", context=broke)
    assert "known" in await one("aeron", "ellias", "-t", "or")


async def test_between_ignores_station_filters(loaded):  # noqa: F811
    await ask(loaded, "set_filter", "exclude_stations", "+Ellias Stand")
    assert "Consumer Electronics" in (await ask(loaded, "between", "ellias", "aeron"))[1]
    await ask(loaded, "set_filter", "exclude_items", "+Consumer Electronics")
    assert "Consumer" not in "\n".join(await ask(loaded, "between", "ellias", "aeron"))


async def test_between_matches_the_page(loaded):  # noqa: F811
    page = await page_routes(
        loaded, cargo_cu=48, credits=152252, from_station=ELLIAS, to_station=AERON, group="item"
    )
    assert [(r["item_name"], r["profit_per_hold"]) for r in page["routes"]] == [
        ("Consumer Electronics", 2592)
    ]
    assert (page["params"]["from_station"], page["params"]["to_station"]) == (ELLIAS, AERON)


def test_every_station_is_found_in_any_case():
    """Each pair of seed stations, however it is typed (Blair's 0.9.0 test, step 3)."""
    with open(SEED_DIR / "stations.csv", newline="") as f:
        known = {
            int(r["station_id"]): Station(
                int(r["station_id"]),
                r["name"],
                int(r["sector_id"]),
                f"{r['system']} {r['sector']}",
                None,
            )
            for r in csv.DictReader(f)
        }
    ctx = SimpleNamespace(names=SimpleNamespace(stations=known), here_station=None)
    stations = list(known.values())
    for a, b in zip(stations, stations[1:] + stations[:1], strict=True):
        for typed in (f"{a.name} to {b.name}", f'"{a.name}" "{b.name}"', f"{a.label} {b.label}"):
            for text in (typed, typed.lower(), typed.upper(), typed.replace("'", "").lower()):
                assert queries.station_pair(ctx, text.split()) == (a, b), text


# -s: stations that are safe for your standings (0.17.0) --------------------------

ITANI, TUNGUSKA = 1, 7


async def owned_by_tunguska(engine, station_id, raw):
    """One station changes owner, and the character's standing with it is raw."""
    async with engine.begin() as conn:
        await conn.execute(
            update(stations).where(stations.c.station_id == station_id).values(faction_id=TUNGUSKA)
        )
        for faction_id, standing in ((ITANI, 40000), (TUNGUSKA, raw)):
            await conn.execute(
                insert(character_standings).values(
                    char="Pilot", faction_id=faction_id, observed_at=NOW, standing=standing
                )
            )


async def ask_pilot(engine, name, *args):
    """As a character the samples know nothing about."""
    msg = parse_message({**query(name, *args), "char": "Pilot"})
    async with engine.connect() as conn:
        return [chat.plain(ln) for ln in await queries.answer(conn, msg, NOW)]


@pytest.mark.parametrize(("raw", "shown", "safe"), [(13107, -600, False), (13140, -599, True)])
async def test_safe_leaves_out_stations_that_refuse_docking(loaded, raw, shown, safe):  # noqa: F811
    assert shown_standing(raw) == shown
    await owned_by_tunguska(loaded, AERON, raw)
    for name, args in (("routes", []), ("best", ["consumer", "electronics"]), ("here", [])):
        assert "Aeron" in "\n".join(await ask_pilot(loaded, name, *args)) or name == "here"
        assert ("Aeron" in "\n".join(await ask_pilot(loaded, name, *args, "-s"))) is (
            safe and name != "here"
        )
    lines = await ask_pilot(loaded, "routes", "-s")
    assert any("unsafe" in ln for ln in lines) is not safe
    page = await page_routes(
        loaded, cargo_cu=48, credits=152252, limit=30, types="tg", safe=True, char="Pilot"
    )
    names = {r["sell_at"]["name"] for r in page["routes"]}
    assert ("Aeron's Patience" in names) is safe and page["params"]["safe"] is True
    assert (page["skipped"]["unsafe"] == 0) is safe
    # The page and the command agree, as in test_routes_page_matches_command.
    assert len(page["routes"]) == len(
        command_routes(await ask_pilot(loaded, "routes", "-s", "-t", "tg"))
    )


async def test_safe_leaves_out_grayspace(loaded):  # noqa: F811
    await owned_by_tunguska(loaded, AERON, 40000)
    async with loaded.connect() as conn:
        names = await Names(conn).load()
        unsafe = await unsafe_stations(conn, "Pilot", names)
        known = (await conn.execute(select(stations.c.station_id))).scalars().all()
    grey = {s for s in known if names.space(s) == "Grayspace"}
    assert grey and unsafe == grey


async def test_the_station_you_buy_at_counts_even_when_unsafe(loaded):  # noqa: F811
    await owned_by_tunguska(loaded, ELLIAS, 0)
    assert not command_routes(await ask_pilot(loaded, "routes", "-s", "-t", "tg"))
    here = command_routes(await ask_pilot(loaded, "routes", "-s", "-bl", "-t", "tg"))
    assert here and {r[1] for r in here} == {"Ellias Stand"}


async def test_safe_needs_your_standings(loaded):  # noqa: F811
    assert await ask_pilot(loaded, "routes", "-s") == [
        "-s needs your faction standings: dock once, then try again."
    ]


# Ledger categories (0.18.0) --------------------------------------------------------


async def test_ledger_by_category(loaded):  # noqa: F811
    server = IngestServer(loaded, SEED_DIR)
    ts = int(NOW.timestamp()) - 60
    for n, paid in enumerate(
        (
            {"credits_change": 35000, "reason": "mission", "mission": "Escort Duty"},
            {"credits_change": -25000, "reason": "donation"},
        )
    ):
        line = {
            **query("ledger", v=3),
            "id": f"paid-{n}",
            "type": "crystals",
            "ts": ts + n,
            "payload": {"crystals_change": 0, **paid},
        }
        assert await server.handle_line(json.dumps(line).encode()) == {"ack": f"paid-{n}"}
    trade = "Trade: -88 (1 sale, 1 buy; best NanoFeed +210)"
    assert await ask(loaded, "ledger") == [
        "Last day: +9,912 cr",
        trade,
        "Profit on sales: +210",
        "Missions: +35,000   Donations: -25,000",
    ]
    assert await ask(loaded, "ledger", "-f", "donations,ships") == [
        "Last day without donations, ships: +34,912 cr",
        trade,
        "Profit on sales: +210",
        "Missions: +35,000",
    ]
    assert await ask(loaded, "ledger", "-f", "trade,missions", "-t") == [
        "Last day without trade, missions: -25,000 cr"
    ]
    assert await ask(loaded, "ledger", "-f", "trade,missions,donations") == [
        "Nothing recorded in the last day without trade, missions, donations."
    ]
    for wrong in (["-f"], ["-f", "food"]):
        [usage] = await ask(loaded, "ledger", *wrong)
        assert usage.startswith("Usage: /evo ledger") and "donations" in usage
