"""Tests for the EVO plugin, run outside the game.

The plugin runs in a real Lua 5.1 interpreter (lupa) with small stand-ins
for the game's API. TCPSocket is backed by a real socket, so /evod ping
is tested end to end against tools/listen.py.

Run:  pip install lupa pytest  &&  pytest plugins/tests
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import select
import socket
import sys
import threading
import time
from pathlib import Path
from typing import ClassVar

import pytest

lua51 = pytest.importorskip("lupa.lua51")

REPO = Path(__file__).resolve().parents[2]
PLUGIN = REPO / "plugins" / "EVO"
DATA = Path(__file__).parent / "data"
sys.path.insert(0, str(REPO / "tools"))
import listen

GAME_STUBS = r"""
chat = {}
function print(...)
  local parts = {}
  for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
  chat[#chat + 1] = table.concat(parts, " ")
end
function declare(name, value) _G[name] = value end

ini = {}
gkini = {
  ReadString = function(section, key, default)
    local v = ini[section .. "." .. key]
    if v == nil then return default end
    return v
  end,
  WriteString = function(section, key, value) ini[section .. "." .. key] = value end,
}

commands, events = {}, {}
function RegisterUserCommand(name, fn) commands[name] = fn end
function RegisterEvent(obj, name)
  events[name] = events[name] or {}
  table.insert(events[name], obj)
end
function fire(name, ...)
  for _, obj in ipairs(events[name] or {}) do obj:OnEvent(name, ...) end
end

notes = {}
notes_crlf = false
function SaveSystemNotes(text, id)
  if notes_crlf then text = text:gsub("\n", "\r\n") end
  notes[id] = text
end
function LoadSystemNotes(id) return notes[id] end

timers = {}
function Timer()
  local t = { active = false }
  function t:SetTimeout(ms, fn) self.fn = fn or self.fn; self.active = true; timers[#timers + 1] = self end
  function t:Kill() self.active = false end
  function t:IsActive() return self.active end
  return t
end
function fire_timers()
  local list = timers
  timers = {}
  for _, t in ipairs(list) do
    if t.active then t.active = false; t.fn() end
  end
end

iup = setmetatable({}, { __index = function() return function(t) return t end end })
Font = { H4 = 0 }
function ShowDialog() end
function HideDialog() end

-- Game data for /evod dump: docked at Deneb Meditation, Deneb K-5, with
-- the IDs and formats seen in game with plugin 0.2.0.
docked = true
function GetCurrentSystemid() return 4 end
function GetCurrentSectorid() return 843 end
SystemNames = { [4] = "Deneb", Deneb = 4, [5] = "Eo", Eo = 5 }
function SplitSectorID(id)
  local rest = id - 1
  return math.floor(rest / 256) + 1, rest % 16 + 1, math.floor((rest % 256) / 16) + 1
end
function GetSystemID(id) return SplitSectorID(id) end
local function label(id)
  local sys, h, v = SplitSectorID(id)
  return SystemNames[sys], string.char(64 + h) .. "-" .. v
end
function LocationStr(id) local n, l = label(id) return n .. " System, Sector " .. l end
function ShortLocationStr(id) local n, l = label(id) return n .. " " .. l end
function AbbrLocationStr(id) return "Den K5" end
function GetCurrentStationID() if docked then return 215809 end return nil end
-- Two stations exist: Deneb K-5 (215809) and Deneb O-3 (208641).
station_names = { [215809] = "Deneb Meditation", [208641] = "Ellias Stand" }
function GetStationName(id)
  local n = station_names[id]
  if not n then error("invalid station id") end
  return n
end
function GetSectorIDOfStation(id) return math.floor(id / 256) end
function GetStationFaction(id) return 1 end
function GetCurrentStationType() return 2 end
function GetStationLocation(id) return id end
function GetPlayerName() return "Tester" end
function GetMoney() return 12345 end
function GetActiveShipName() return "Centaur" end
function GetActiveShipCargoCount() return 10 end
function GetActiveShipMaxCargo() return 60 end
merch = {}
for i = 1, 12 do
  merch[i] = { itemid = 100 + i, itemtype = 9000 + i, name = "Item " .. i, price = 10 * i, volume = 1, mass = 0.5, type = "commodities", sortgroup = "ore" }
end
function GetNumStationMerch() return #merch end
function GetStationMerchInfo(i) return merch[i] end
sellable = { [501] = { name = "Ferric Ore", price = 30, itemtype = 9001, unitcost = 12 } }
function StationSellableInventoryPairs() return pairs(sellable) end
function GetStationSellableInventoryPriceByID(itemid, qty) return 30 * qty, 30 end
function GetInventoryItemQuantity(itemid) return 5 end
function GetInventoryItemLocation(itemid) return 777 end
function GetInventoryItemName(itemid) return "Ferric Ore" end
function GetInventoryItemUnitCost(itemid) return 12 end
function GetNumStationDesiredItems() return 2 end
function GetStationDesiredItem(i) return ({ "Water", "Food" })[i] end
function GetBestPriceInfoOfItem(itemid) return 42, 81501 end
"""


class FakeTCPSocket:
    """TCPSocket stand-in backed by a real non-blocking socket.

    lupa drops the Lua 'self' argument of sock:Method(...) calls, so the
    methods take the game API's arguments only.
    """

    instances: ClassVar[list[FakeTCPSocket]] = []

    def __init__(self) -> None:
        self.sock: socket.socket | None = None
        self.read_handler = None
        self.write_handler = None
        self.connecting = False
        self.closed = False
        FakeTCPSocket.instances.append(self)

    def Connect(self, host, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setblocking(False)
        err = self.sock.connect_ex((host, int(port)))
        if err not in (
            0,
            115,
            36,
            10035,
        ):  # 0, EINPROGRESS (Linux, macOS), WSAEWOULDBLOCK
            return None, os.strerror(err)
        self.connecting = True
        return 1, None

    def SetReadHandler(self, fn=None):
        self.read_handler = fn

    def SetWriteHandler(self, fn=None):
        self.write_handler = fn

    def Send(self, data):
        try:
            return self.sock.send(data.encode("latin-1") if isinstance(data, str) else data)
        except BlockingIOError:
            return 0

    def Recv(self):
        try:
            data = self.sock.recv(65536)
        except BlockingIOError:
            return "", None
        except OSError as exc:
            return None, exc.errno
        return data.decode("latin-1"), None

    def GetSocketError(self):
        err = self.sock.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
        return os.strerror(err) if err else None

    def Disconnect(self):
        self.closed = True
        if self.sock:
            self.sock.close()

    def pump(self) -> bool:
        """Run ready handlers once. Returns False when nothing can happen."""
        if self.closed or self.sock is None:
            return False
        r, w, _ = select.select([self.sock], [self.sock] if self.write_handler else [], [], 0.05)
        if w and self.write_handler:
            self.connecting = False
            self.write_handler()
        if r and self.read_handler and not self.closed:
            self.read_handler()
        return True


def load_plugin(port: int, setup: str = ""):
    """Start the plugin in a fresh Lua state, with the back end on port."""
    FakeTCPSocket.instances = []
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(GAME_STUBS)
    lua.globals().TCPSocket = FakeTCPSocket
    lua.execute(f'ini["EVO.backend_port"] = "{port}"')
    if setup:
        lua.execute(setup)
    lua.execute((PLUGIN / "main.lua").read_text())
    return lua


@pytest.fixture
def game(monkeypatch):
    monkeypatch.chdir(PLUGIN)  # dofile("json.lua") is relative to the plugin folder
    # Nothing listens on this port, so the plugin's own connection attempt
    # at load fails quietly.
    return load_plugin(free_port(), 'ini["EVO.capture_enabled"] = "NO"')


def run(lua, *words, command=None):
    """Type /<command> <words> and return the new chat lines.

    Without a command, the one the first word belongs to (/evo, /evot or
    /evod) is used, as a player following the help would type it.
    """
    before = len(lua.globals().chat)
    args = lua.table(*words) if words else None
    if command is None:
        command = (lua.globals().EVO.home[words[0]] if words else None) or "evo"
    lua.globals().commands[command](None, args)
    return all_chat(lua)[before:]


def run_lua(lua, code):
    """Run Lua code and return the new chat lines."""
    before = len(lua.globals().chat)
    lua.execute(code)
    return all_chat(lua)[before:]


COLOUR = re.compile("\x7f[0-9A-Fa-f]{6}")


def all_chat(lua):
    """Every chat line, without colour codes (test_colours checks those)."""
    return [COLOUR.sub("", line) for line in raw_chat(lua)]


def raw_chat(lua):
    chat = lua.globals().chat
    return [chat[i] for i in range(1, len(chat) + 1)]


def test_all_files_load(game):
    lines = run(game, "status", "files")
    text = "\n".join(lines)
    assert "EVO 0.18.0" in text
    for name in (
        "json.lua",
        "outbox.lua",
        "net.lua",
        "capture.lua",
        "missions.lua",
        "probe.lua",
        "probe_entities.lua",
        "query.lua",
    ):
        assert f"{name}: loaded" in text


def test_status_is_short(game):
    lines = [line.removeprefix("[EVO] ") for line in run(game, "status")]
    assert lines[0] == "EVO 0.18.0"
    assert lines[1] == (
        "  Lua files loaded [8]: verbose check file status with '/evo status files'"
    )
    assert lines[2].startswith("  connection: off (127.0.0.1:")
    assert lines[3] == ("  acks: 0, last: never, refused: 0, unsent updates: 0 (0 KB)")
    assert lines[4] == (
        "  capture: off, debug (dump on dock): off, events display: off, event records 0"
    )
    assert lines[5] == "  captured this session: nothing yet"
    assert len(lines) == 6


def test_status_shows_a_failed_file(game):
    game.execute('EVO.loaded["extra.lua"] = "FAILED: boom"')
    text = "\n".join(run(game, "status"))
    assert "Lua files loaded [8], FAILED [1]" in text
    assert "extra.lua: FAILED: boom" in "\n".join(run(game, "status", "files"))


def test_json_encoder(game):
    enc = game.eval("EVO.json.encode")
    assert enc(game.table(1, 2, 3)) == "[1,2,3]"
    assert enc(game.table_from({"b": 1, "a": True})) == '{"a":true,"b":1}'
    assert enc('he said "hi"\n\\') == r'"he said \"hi\"\n\\"'
    assert enc(game.eval("{}")) == "{}"
    assert enc(1.5) == "1.5"
    assert enc(3228163295) == "3228163295"
    assert enc(-7) == "-7"
    assert enc(game.eval("0/0")) == "null"
    nested = game.eval('{v=1, payload={merch={{itemid=5, name="Ore"}}}}')
    assert json.loads(enc(nested)) == {
        "v": 1,
        "payload": {"merch": [{"itemid": 5, "name": "Ore"}]},
    }


def test_dump_shows_ids_and_market(game):
    text = "\n".join(run(game, "dump"))
    assert "GetCurrentStationID(): 215809" in text
    assert "SplitSectorID(sectorid): systemid=4 h=11 v=5" in text
    assert "Computed label: Deneb K-5  (MATCHES ShortLocationStr)" in text
    assert "= 843  (MATCHES sectorid)" in text
    assert "sector 843 (Deneb K-5), n=1  (MATCHES this sector)" in text
    assert "GetNumStationMerch(): 12" in text
    assert "GetStationMerchInfo(0): nil; GetStationMerchInfo(n+1): nil" in text
    assert '[10] itemid=110 itemtype=9010 name="Item 10" price=100' in text
    assert "[11]" not in text
    assert "2 more (use /evod dump all)" in text
    assert 'itemid=501 itemtype=9001 name="Ferric Ore" qty=5' in text
    assert "unitcost=12 GetInventoryItemUnitCost=12" in text
    assert '[2] "Food"' in text
    assert "GetBestPriceInfoOfItem(501): 42, station 81501 = Deneb O-3 station 1" in text
    # A copy of the dump is saved to the log notes file.
    saved = game.eval("notes[4771]")
    assert "Deneb Meditation" in saved


def test_dump_all_and_undocked(game):
    assert any("[12] itemid=112" in line for line in run(game, "dump", "all"))
    game.execute("docked = false")
    text = "\n".join(run(game, "dump"))
    assert "Not docked" in text
    assert "GetNumStationMerch" not in text


def test_dump_survives_api_errors(game):
    game.execute("function GetNumStationMerch() error('boom') end; GetStationName = nil")
    text = "\n".join(run(game, "dump"))
    assert "GetNumStationMerch(): ERROR" in text
    assert "GetStationName(stationid): ERROR" in text
    assert "Desired items" in text  # the rest of the dump still ran


def test_dump_on_dock_only_in_debug(game):
    game.globals().fire("ENTERED_STATION")
    game.globals().fire_timers()
    assert not any("=== EVO dump" in line for line in all_chat(game))
    run(game, "set", "debug", "yes")
    game.globals().fire("ENTERED_STATION")
    game.globals().fire_timers()
    assert any("=== EVO dump" in line for line in all_chat(game))


def test_events_are_logged_and_saved(game):
    g = game.globals()
    run(game, "events", "on")
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)
    assert not any("event SYSTEM_BEST_PRICE" in line for line in all_chat(game))
    run(game, "events", "all")
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)
    assert any(
        'event SYSTEM_BEST_PRICE(501, 42, 81501) name="Ferric Ore" at Deneb O-3 station 1' in line
        for line in all_chat(game)
    )
    run(game, "events", "off")
    g.fire("TRANSACTION_COMPLETED", game.table_from({"x": 1}))
    assert not any("event TRANSACTION_COMPLETED" in line for line in all_chat(game))
    run(game, "events", "save")
    saved = game.eval("notes[4771]")
    assert "SYSTEM_BEST_PRICE(501, 42, 81501)" in saved
    assert 'TRANSACTION_COMPLETED({"x":1})' in saved


def test_events_trace_a_trade(game):
    g = game.globals()
    run(game, "events", "on")
    g.fire("ENTERED_STATION")
    game.execute("function GetMoney() return 12000 end")
    g.fire("INVENTORY_ADD", 501)
    g.fire("TRANSACTION_COMPLETED", 2)
    text = "\n".join(all_chat(game))
    assert "ENTERED_STATION() station=215809 merch=12" in text
    assert 'INVENTORY_ADD(501) name="Ferric Ore" qty=5 location=777 unitcost=12' in text
    assert "TRANSACTION_COMPLETED(2) credits=12000 change=-345" in text
    g.fire("SECTOR_CHANGED", 815)
    assert any("SECTOR_CHANGED(815) = Deneb O-3" in line for line in all_chat(game))


# /evod probe (#39, #41): goods in the ship, with a universe-wide best price.
CHECK_STUBS = """
function PlayerInventoryPairs() return pairs({ [501] = 1, [502] = 1 }) end
function GetInventoryItemType(id) return ({ [501] = 9001, [502] = 9002 })[id] end
function GetInventoryItemLocation(id) return ({ [501] = 0, [502] = 208641 })[id] end
function GetStationSellableInventoryPriceByID(id, qty) return 30 * qty, 12 end
function GetBestPriceInfoOfItem(id) return 210, 81501, 500, 108401 end
"""


def test_probe_best_prices_counts_every_value(game):
    game.execute(CHECK_STUBS)
    text = "\n".join(run(game, "probe", "best"))
    assert '"Ferric Ore" type=9001 qty=5: 4 values: 210, 81501, 500, 108401' in text
    assert "system: 42.0 each at Deneb O-3 station 1" in text
    assert "universe: 100.0 each at Eo L-4 station 1" in text
    assert "type=9002" not in text  # stored at a station, not carried
    assert "Crystal" not in text and "Account" not in text
    # Trailing nils count, so two values and "nothing found" look different.
    game.execute("function GetBestPriceInfoOfItem() return 210, 81501, nil, nil end")
    assert "4 values: 210, 81501, nil, nil" in "\n".join(run(game, "probe", "best"))
    game.execute("function GetBestPriceInfoOfItem() return 210, 81501 end")
    text = "\n".join(run(game, "probe", "best"))
    assert "2 values: 210, 81501" in text and "universe:" not in text


def test_probe_checks_a_reported_price_on_docking(game):
    game.execute(CHECK_STUBS)
    game.execute("docked = false")
    assert "CHECK" not in "\n".join(run(game, "probe", "best"))
    # Dock at the station the universe price named (Eo L-4 = 1084 * 256 + 1).
    game.execute("docked = true; function GetCurrentStationID() return 277505 end")
    text = "\n".join(run(game, "probe", "best"))
    assert "best in universe at 100.0 each; this station pays 30.0 each now (DIFFERS)" in text
    game.execute("function GetStationSellableInventoryPriceByID(id, qty) return 100 * qty end")
    assert "(MATCHES)" in "\n".join(run(game, "probe", "best"))


def test_probe_crystal_prices(game):
    game.execute(
        "for _, m in ipairs(merch) do m.price2 = 0 end; merch[2].price2 = 3;"
        ' merch[3].type = "battery"; merch[3].price2 = 5; merch[3].iapRequiredToPurchase = true'
    )
    text = "\n".join(run(game, "probe", "crystals"))
    assert "commodities: 1 of 11 cost crystals" in text
    assert "battery: 1 of 1 cost crystals" in text
    assert '"Item 2" (commodities): 20 cr, price2=3' in text
    assert '"Item 3" (battery): 30 cr, price2=5 iapRequiredToPurchase=true' in text
    assert "pay crystals for: 0 of 1" in text
    # Blair has seen trade goods that earn crystals when sold.
    game.execute("sellable[501].price2 = 2")
    text = "\n".join(run(game, "probe", "crystals"))
    assert 'SELLS FOR CRYSTALS: "Ferric Ore" type=9001 qty=5: 30 cr, price2=2' in text
    assert "price for the stack: 2 values: 150, 30" in text
    assert "pay crystals for: 1 of 1" in text
    game.execute("docked = false")
    assert "not docked" in "\n".join(run(game, "probe", "crystals"))


def test_probe_account_only_calls_readers_and_hides_names(game):
    game.execute(
        """
        called = {}
        function IsSubscriber() called.is = true return true end
        function PurchasePremium() called.buy = true end
        function GetAccountName() called.name = true return "secret" end
        gAccountName = "secret"
        Shop = { GetCrystals = function() return 12 end }
        function GetEliteGuard() called.elite = true end
        function GetMoney() return 12345, 7 end
        """
    )
    text = "\n".join(run(game, "probe", "account"))
    assert "IsSubscriber() -> 1 value: true" in text
    assert "Shop.GetCrystals() -> 1 value: 12" in text
    assert "PurchasePremium (function, not called)" in text
    assert "GetMoney() returns 2 values: 12345, 7" in text
    assert "PlayerInventoryPairs(): ERROR" in text
    game.execute(
        CHECK_STUBS + "function GetInventoryItemName(id)"
        ' return id == 501 and "Crystals" or "Ferric Ore" end'
    )
    text = "\n".join(run(game, "probe", "account"))
    assert 'item: "Crystals" qty=5 location=0' in text
    assert "with 'crystal' in the name: 1" in text
    assert "GetAccountName (function, value not shown)" in text
    assert "secret" not in text and "Elite" not in text and "Tester" not in text
    assert game.eval("called.is") and not game.eval("called.buy or called.name or called.elite")


def test_probe_records_crystal_messages_from_the_game_only(game):
    g = game.globals()
    reward = game.table_from({"msg": "\x7fFFFFFFTester received 2 Crystal."})
    g.fire("CHAT_MSG_SERVER", reward)
    assert game.eval("notes[4772]") is None  # not listening before the first run
    assert "Listening for messages about your account" in "\n".join(run(game, "probe", "account"))
    g.fire("CHAT_MSG_SERVER", reward)
    g.fire("CHAT_MSG_SERVER", game.table_from({"msg": "Someone logged on"}))
    g.fire("CHAT_MSG_SECTORD_MISSION", "Mission done: 3 crystals", 7)
    g.fire("CHAT_MSG_SERVER", "[EVO] Crystal prices")
    g.fire("CHAT_MSG_CHANNEL", game.table_from({"msg": "selling crystal", "name": "Someone"}))
    g.fire("CHAT_MSG_SERVER")
    saved = game.eval("notes[4772]")
    assert "CHAT_MSG_SERVER (argument 1 .msg): <me> received 2 Crystal." in saved
    assert "CHAT_MSG_SECTORD_MISSION (argument 1): Mission done: 3 crystals" in saved
    assert saved.count("ACCOUNT MESSAGE") == 2
    assert "Someone" not in saved and "Tester" not in saved
    text = "\n".join(run(game, "probe", "account"))
    assert "CHAT_MSG_SECTORD_MISSION=1, CHAT_MSG_SERVER=4" in text
    assert "about crystals or your account: 2" in text and "Listening" not in text


def test_probe_account_without_a_global_table(game):
    # The game has no _G (0.7.1 test): try the other ways, then likely names.
    game.execute("function IsPremium() return false end; _G = nil")
    text = "\n".join(run(game, "probe", "account"))
    assert "list of global names: getfenv(0)" in text
    assert "IsPremium() -> 1 value: false" in text
    game.execute("getfenv = nil; package = nil")
    text = "\n".join(run(game, "probe", "account"))
    assert "list of global names: not available" in text
    assert "likely names instead" in text and "names found: 1" in text
    assert "IsPremium() -> 1 value: false" in text


def test_probe_station_kind(game):
    """#42: every answer is shown, a missing function as an error."""
    game.execute("""
    function GetStationType(id) return nil end
    function IsDynamicEconomyStation(id) return id ~= nil end
    """)
    text = "\n".join(run(game, "probe", "station"))
    assert "GetStationType(): 1 value: nil" in text
    assert "IsDynamicEconomyStation(): 1 value: false" in text
    assert "IsDynamicEconomyStation(id): 1 value: true" in text
    assert "GetNumStationMerch(): 1 value: " in text and "Best prices" not in text
    game.execute("docked = false; IsDynamicEconomyStation = nil")
    text = "\n".join(run(game, "probe", "station"))
    assert "not docked" in text and "IsDynamicEconomyStation(): ERROR" in text


def test_probe_file_keeps_every_run(game):
    run(game, "probe")
    run(game, "probe", "crystals")
    saved = game.eval("notes[4772]")
    assert saved.count("=== EVO probe") == 2
    assert "Usage: /evod probe" in "\n".join(run(game, "probe", "nonsense"))
    # A game without these calls gives error lines, not a Lua error.
    game.execute("PlayerInventoryPairs = nil; GetMoney = nil; GetNumStationMerch = nil")
    text = "\n".join(run(game, "probe"))
    assert "PlayerInventoryPairs(): ERROR" in text and "returns an error" in text


# /evod probe entities (Phase 5): shapes as the wiki describes them.
ENTITY_STUBS = """
function GetPlayerName() return "Rex Tester" end
merch = {
  { itemid = 11, name = "Centaur", type = "ship", price = 9000, longdesc = "Armor: 9000|Cargo: 40" },
  { itemid = 12, name = "Centaur MkII", type = "ship", price = 12000, desc = "Centaur Heavy Transport", longdesc = "Armor: 9500",
    neededlevels = { 0, 0, 0, 3, 0 } },
  { itemid = 9001, name = "Ferric Ore", type = "commodities", sortgroup = "ore", price = 10 },
}
function GetItemFullDesc(info) return "full " .. info.longdesc end
function CanUseMerchandise(info) return info.neededlevels == nil, { "Trade 3" } end
function PlayerInventoryPairs() return pairs({ [501] = 1 }) end
function GetInventoryItemType(id) return 9001 end
function GetInventoryItemClassType(id) return 0 end
function GetInventoryItemClassSubType(id) return 10 end
FactionName = { [0] = "Unaligned", "Itani", "Serco", "UIT" }
FactionNameFull = { "Itani Nation", "Serco Dominion", "Union" }
standings = { 65535, 0, 32768 }
function GetPlayerFactionStanding(id) return standings[id] end
function FactionToSignedFaction(s) return math.floor(s / 65535 * 2000 - 1000) end
function GetFactionInfo(id) return "About faction " .. id end
levels, xp = { 1, 2, 3, 4, 5 }, { 10, 20, 30, 40, 50 }
function GetLicenseLevel(id) return levels[id] end
function GetSkillLevel(id) return xp[id], 1000 end
function GetCharacterID() return 345929 end
function GetNumAccomplishments(id) return id == 345929 and 2 or nil end
function GetAccomplishmentType(i, id) return 40 + i, 1 end
function GetAccomplishmentCategory(kind, level) return "Mining" end
function GetAccomplishmentName(kind, level) return "Miner " .. kind end
missions = {
  { name = "Basic Flight", category = 6, desc = "Welcome, Rex Tester!", active = false },
  { name = "Trade Guild", category = 5, desc = "Carry goods", active = false },
}
function GetNumAvailableMissions() return #missions end
function GetAvailableMissionInfo(i) return missions[i] end
station_log = { "Welcome to Deneb Meditation, a quiet place of study in the middle of a long war." }
function GetStationChatLog() return station_log end
crystals = 5
function GetCrystal() return crystals end
money = 1000
function GetMoney() return money end
"""


def test_probe_entities_writes_every_check(game):
    game.execute(ENTITY_STUBS)
    chat = "\n".join(run(game, "probe", "entities"))
    assert "items: 3 items for sale, 1 owned" in chat
    assert "factions: 3 of 3 standings read" in chat
    assert "licences: licences 1/2/3/4/5, 2 achievements" in chat
    assert "missions: Mission Board not found (the game's own count" in chat
    assert "Added to settings/<character>/system4773notes.txt" in chat
    assert "About faction" not in chat  # details only go to the file

    saved = game.eval("notes[4773]")
    assert "TYPE ship: 2 items" in saved
    assert "itemid 2, longdesc 2, name 2, neededlevels 1, price 2, type 2" in saved
    assert 'EXAMPLE 2 of ship: "Centaur MkII"' in saved
    assert 'SHIP "Centaur MkII": "Centaur Heavy Transport"' in saved
    assert "neededlevels (table) = [0,0,0,3,0]" in saved
    assert "GetItemFullDesc(info): 1 value: " in saved
    assert 'CanUseMerchandise(info): 2 values: false, ["Trade 3"]' in saved
    assert "class 0, subclass 10, sold here as commodities: 1" in saved
    assert '1: "Itani", full "Itani Nation", standing 65535 = 1000' in saved
    assert 'GetFactionInfo(3): 1 value: "About faction 3"' in saved
    assert "GetSkillLevel(4): 2 values: 40, 1000" in saved
    assert 'category "Mining": 2, e.g. "Miner 41", "Miner 42"' in saved
    assert '[2] name="Trade Guild" category=5' in saved
    assert "GetStationChatLog(): 1 entries" in saved
    assert "Rex" not in saved and "Tester" not in saved and "345929" not in saved
    assert "Welcome, <me>!" in saved


def test_probe_entities_survives_a_game_without_the_calls(game):
    chat = "\n".join(run(game, "probe", "entities"))
    assert "stopped by an error" not in chat
    saved = game.eval("notes[4773]")
    assert "GetNumAvailableMissions(): ERROR" in saved
    assert "faction numbers: 13" in saved
    run(game, "probe", "missions")
    saved = game.eval("notes[4773]")
    assert saved.count("=== EVO entity probe") == 2
    assert saved.count("--- Licences ---") == 1
    assert "entities|items|factions" in "\n".join(run(game, "probe", "nonsense"))


def test_probe_entities_asks_for_a_missing_mission_list(game):
    game.execute(ENTITY_STUBS)
    game.execute(
        "later, missions = missions, {}; function RequestMissionList() missions = later end"
    )
    chat = "\n".join(run(game, "probe", "missions"))
    assert "says 0)" in chat and "looking again" in chat
    chat = "\n".join(run_lua(game, "fire_timers()"))
    assert "missions, asked again: Mission Board not found" in chat and "says 2)" in chat
    assert '[2] name="Trade Guild" category=5' in game.eval("notes[4773]")
    # Separate values instead of a table are kept too.
    game.execute('function GetAvailableMissionInfo(i) return "Patrol " .. i, 3 end')
    run(game, "probe", "missions")
    assert '[2] name="Patrol 2"' in game.eval("notes[4773]")


def test_probe_entities_reads_the_mission_board_window(game):
    game.execute(ENTITY_STUBS)
    game.execute("""
    missions = {}
    function GetNumAvailableMissions(id) return id == 3 and 2 or 0 end
    function GetAvailableMissionInfo(i, id) return id == 3 and { name = "Patrol" } or nil end
    local rows = { { kind = "label", title = "Growing Nanites" }, { kind = "label", title = "Hi Rex" } }
    PDAMissionBoardTab = { kind = "vbox", kids = { { kind = "listbox", kids = rows } } }
    local function box(...) return { kind = "vbox", kids = { ... } } end
    local label = { kind = "label", title = "Missions Available: 115" }
    local function text(title) return { kind = "label", title = title } end
    local icon = { kind = "label", image = "images/mission_trade.png" }
    local list = { kind = "list", value = "1", kids = {
      box(box(icon, box(text("Trading Guild"), text("  Mixed jobs")))),
      box(box(box(text("Steel Forge"), text("  High grade steel")), box(text("Odia Mining\\nOdia C-2")))),
    } }
    local filter = { kind = "list", value = "2", "All", "Local", "General" }
    local chat = { kind = "multiline", value = "<Someone> any good missions?" }
    StationDialog = box(chat, box(box(filter, list, box(box(box(label))))))
    iup = {
      GetType = function(node) return node.kind end,
      GetNextChild = function(node, child)
        local kids = node.kids or {}
        if child == nil then return kids[1] end
        for i, kid in ipairs(kids) do if kid == child then return kids[i + 1] end end
      end,
    }
    """)
    chat = "\n".join(run(game, "probe", "missions"))
    assert "missions: 2 missions read from the Mission Board" in chat and "looking" not in chat
    saved = game.eval("notes[4773]")
    assert "GetNumAvailableMissions(3) = 2" in saved
    assert 'GetAvailableMissionInfo(1, 3): 1 value: {"name":"Patrol"}' in saved
    assert 'label: title="Growing Nanites"' in saved
    assert "4 parts (label 2, listbox 1, vbox 1), 2 with text" in saved
    assert "StationCommerceWelcomeTab: nil" in saved
    assert "Hi <me>" in saved and "Rex" not in saved
    assert "StationTabPDA: nil" in saved and "board found" in saved
    assert 'category shown: "Local", missions: 2' in saved
    assert '[1] image "images/mission_trade.png" | "Trading Guild" | "Mixed jobs"' in saved
    assert '[2] "Steel Forge" | "High grade steel" | "Odia Mining\\\nOdia C-2"' in saved
    assert "Someone" not in saved  # the rest of the station window stays out


def test_probe_entities_hides_what_may_be_player_chat(game):
    game.execute(ENTITY_STUBS)
    game.execute('station_log = { "<Someone> hello there", "x" }')
    game.execute('function GetStationType() return "trident" end')
    game.execute('function GetStationName() return "*IDV Private" end')
    run(game, "probe", "missions")
    saved = game.eval("notes[4773]")
    assert "2 entries" in saved and "[1] 21 characters: <<word>> <word> <word>" in saved
    assert "Someone" not in saved and "Private" not in saved


def test_probe_entities_traces_changes_without_names(game):
    game.execute(ENTITY_STUBS)
    g = game.globals()
    g.fire("MISSION_ADDED", 7)
    assert game.eval("notes[4773]") is None  # nothing before the first run
    run(game, "probe", "factions")

    def traced():
        g.fire_timers()
        return [x for x in game.eval("notes[4773]").split("\n") if x.startswith("TRACE")]

    game.execute("money = 400; crystals = 3")
    g.fire("INVENTORY_ADD", 501)
    g.fire("PLAYER_UPDATE_SKILLS", 345929)  # nothing changed: left out
    game.execute("xp[4] = 52; standings[2] = 100")
    g.fire("PLAYER_UPDATE_SKILLS", 345929)
    g.fire("PLAYER_RECEIVED_NEW_ACCOMPLISHMENTS", 777777)
    g.fire("CHAT_MSG_SECTORD", game.table_from({"msg": "Bob77 gave you 50 credits."}))
    g.fire("CHAT_MSG_SERVER", game.table_from({"msg": "Bob77 logged on"}))
    game.execute(r'fire("CHAT_MSG_SERVER", { msg = "9,816c + 2\128\127o added to your account." })')
    g.fire("MISSION_NOTIFICATION", "Bob77 joined your mission")
    lines = traced()
    assert len(lines) == 6
    assert 'INVENTORY_ADD (501) name="Ferric Ore" qty=5 class=0 subclass=10' in lines[0]
    assert lines[0].endswith("| credits -600, crystals -2")
    assert lines[1].endswith("PLAYER_UPDATE_SKILLS (<my id>) | xp[4] +12, standing[2] +100")
    assert "(<other id>)" in lines[2]
    assert lines[3].endswith("CHAT_MSG_SECTORD <word> gave you 50 credits.")
    assert lines[4].endswith("CHAT_MSG_SERVER 9,816c + 2\\128 added to your account.")
    assert "<word> <word> your mission" in lines[5]
    assert "Bob" not in game.eval("notes[4773]")

    g.fire("MISSION_ADDED", 8)
    g.fire("PLAYER_LOGGED_OUT")  # saves what is waiting and stops
    g.fire("MISSION_ADDED", 9)
    lines = traced()
    assert len(lines) == 7 and "MISSION_ADDED (8)" in lines[6]


def test_commands_split_by_domain(game):
    """Decision 0017: /evo core, /evot trade, /evod debug; mining and missions reserved."""
    registered = set(game.globals().commands.keys())
    assert {"evo", "evot", "evom", "evos", "evod", "vtrade"} <= registered
    core = "\n".join(run(game, "help"))
    assert "/evo status [files]" in core and "/evo stock" in core and "/evo ledger" in core
    assert "/evot routes" not in core and "/evod dump" not in core
    trade = "\n".join(run(game, "help", command="evot"))
    assert (
        "/evot routes" in trade
        and "/evot between" in trade
        and "/evot here" in trade
        and "/evot best" in trade
    )
    debug = "\n".join(run(game, "help", command="evod"))
    assert (
        "/evod dump" in debug
        and "/evod probe" in debug
        and "/evod ping" in debug
        and "/evod events" in debug
    )
    for name in ("evom", "evos"):
        assert "none yet" in "\n".join(run(game, command=name))


def test_word_under_the_wrong_command_names_the_right_one(game):
    assert run(game, "routes", "-l", command="evo") == [
        "[EVO] routes is under /evot: /evot routes -l"
    ]
    assert run(game, "dump", command="evot") == ["[EVO] dump is under /evod: /evod dump"]
    assert run(game, "status", command="evod") == ["[EVO] status is under /evo: /evo status"]


def test_old_command_still_works_and_names_the_new_one(game):
    lines = run(game, "status", command="vtrade")
    assert lines[0] == "[EVO] /vtrade status is now /evo status."
    assert lines[1] == "[EVO] EVO 0.18.0"
    lines = run(game, "events", "off", command="vtrade")
    assert lines[0] == "[EVO] /vtrade events is now /evod events."
    assert "Event display off" in lines[1]
    assert run(game, "frobnicate", command="vtrade")[0].startswith("[EVO] /vtrade is now /evo.")


def test_old_settings_are_copied_once(monkeypatch):
    monkeypatch.chdir(PLUGIN)
    lua = load_plugin(
        free_port(),
        'ini["VendettaTrade.capture_enabled"] = "NO"; '
        'ini["VendettaTrade.cargo_alert_pct"] = "75"; '
        'ini["VendettaTrade.max_price_age_days"] = "3"; '
        'ini["EVO.capture_enabled"] = nil',
    )
    assert lua.eval("EVO.settings.cargo_alert_pct") == "75"
    assert lua.eval("EVO.settings.capture_enabled") == "NO"
    assert lua.eval('ini["EVO.cargo_alert_pct"]') == "75"
    assert lua.eval('ini["EVO.copied_old_settings"]') == "YES"
    # Settings that became shared filters (0.7.0) are not copied.
    assert lua.eval('ini["EVO.max_price_age_days"]') is None
    assert lua.eval("EVO.settings.max_price_age_days") is None
    # A later change under the old name (an old copy of the plugin) is not copied again.
    lua.execute('ini["VendettaTrade.cargo_alert_pct"] = "50"')
    lua.execute("EVO.LoadSettings()")
    assert lua.eval("EVO.settings.cargo_alert_pct") == "75"


def test_new_settings_win_over_old_ones(monkeypatch):
    monkeypatch.chdir(PLUGIN)
    lua = load_plugin(
        free_port(),
        'ini["EVO.capture_enabled"] = "NO"; '
        'ini["VendettaTrade.debug"] = "YES"; ini["EVO.debug"] = "NO"',
    )
    assert lua.eval("EVO.settings.debug") == "NO"


def test_set_validates_backend_settings(game):
    assert "[EVO] backend_port = 47701" in run(game, "set", "backend_port", "47701")
    assert any("Invalid value" in line for line in run(game, "set", "backend_port", "70000"))
    assert any("Invalid value" in line for line in run(game, "set", "backend_host", "bad host;"))


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pump_until_done(lua, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline and lua.eval("EVO.ping_running"):
        busy = [s.pump() for s in FakeTCPSocket.instances]
        if not any(busy):
            lua.globals().fire_timers()  # nothing left to do: let the timeout fire
            time.sleep(0.01)


def test_ping_reaches_listener_and_gets_ack(game):
    port = free_port()
    ready = threading.Event()
    threading.Thread(target=listen.serve, args=("127.0.0.1", port, ready), daemon=True).start()
    assert ready.wait(5)
    run(game, "set", "backend_port", str(port))
    run(game, "ping")
    pump_until_done(game)
    text = "\n".join(all_chat(game))
    assert f"Connected to 127.0.0.1:{port}" in text
    assert 'listener replied: {"ack": "ping-' in text
    assert "Socket closed with: Disconnect" in text


def test_ping_reports_refused_connection(game):
    port = free_port()  # nothing listens here
    run(game, "set", "backend_port", str(port))
    run(game, "ping")
    pump_until_done(game)
    text = "\n".join(all_chat(game))
    assert "Ping FAILED at connect" in text


def test_listener_reply():
    assert json.loads(listen.make_reply('{"id": "a-1", "v": 1}')) == {"ack": "a-1"}
    assert "nack" in json.loads(listen.make_reply("not json"))


# Phase 1: capture, outbox and the back-end client ---------------------------

try:
    sys.path.insert(0, str(REPO / "backend" / "src"))
    from evo.models.messages import parse_message
except ImportError:  # the back end's dependencies are not installed
    parse_message = None


class FakeIngest:
    """A back end that records every line and replies like ingest.

    mode: "ack" (default), "nack", "silent" (no replies).
    """

    def __init__(self, mode: str = "ack") -> None:
        self.mode = mode
        self.answers: dict[str, list[str]] = {}
        self.lines: list[dict] = []
        self.connections = 0
        self.srv = socket.socket()
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen()
        self.port = self.srv.getsockname()[1]
        self.conns: list[socket.socket] = []
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self) -> None:
        while True:
            try:
                conn, _ = self.srv.accept()
            except OSError:
                return
            self.connections += 1
            self.conns.append(conn)
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        buf = b""
        with conn:
            while True:
                try:
                    data = conn.recv(65536)
                except OSError:
                    return
                if not data:
                    return
                buf += data
                while b"\n" in buf:
                    raw, buf = buf.split(b"\n", 1)
                    msg = json.loads(raw)
                    self.lines.append(msg)
                    if msg.get("type") == "query" and self.mode != "silent":
                        lines = self.answers.get(msg["payload"]["name"], ["ok"])
                        if self.mode == "nack":
                            reply = {"nack": msg["id"], "error": "unsupported protocol version: 2"}
                        else:
                            reply = {"reply": msg["id"], "lines": lines}
                    elif self.mode == "ack":
                        reply = {"ack": msg["id"]}
                    elif self.mode == "nack":
                        reply = {"nack": msg["id"], "error": "payload.x: bad"}
                    else:
                        continue
                    conn.sendall(json.dumps(reply).encode() + b"\n")

    def drop_connections(self) -> None:
        for c in self.conns:
            with contextlib.suppress(OSError):
                c.shutdown(socket.SHUT_RDWR)
        self.conns = []

    def close(self) -> None:
        self.drop_connections()
        self.srv.close()

    def types(self) -> list[str]:
        return [m["type"] for m in self.lines]


def pump(lua, until, timeout=5.0, timers=False):
    """Run socket handlers (and, if asked, timers) until until() is true."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if until():
            return True
        busy = [s.pump() for s in FakeTCPSocket.instances]
        if timers or not any(busy):
            lua.globals().fire_timers()
        time.sleep(0.005)
    return until()


def outbox_count(lua) -> int:
    return lua.eval("EVO.outbox.Count()")


@pytest.fixture
def ingest():
    srv = FakeIngest()
    yield srv
    srv.close()


@pytest.fixture
def live(monkeypatch, ingest):
    """The plugin in game, capture on, connected to FakeIngest."""
    monkeypatch.chdir(PLUGIN)
    lua = load_plugin(ingest.port)
    assert pump(lua, lambda: lua.eval("EVO.net.client.state") == "connected")
    assert pump(lua, lambda: ingest.types() == ["hello"])
    return lua


def test_hello_on_connect_lists_systems(live, ingest):
    hello = ingest.lines[0]
    assert hello["payload"]["plugin_version"] == "0.18.0"
    assert hello["payload"]["systems"] == [
        {"system_id": 4, "name": "Deneb"},
        {"system_id": 5, "name": "Eo"},
    ]
    assert hello["char"] == "Tester" and hello["v"] == 1


GEAR_STUBS = r"""
merch = {
  { itemid = 11, name = "Vulture", type = "ship", price = 2000, price2 = 3, locallyproduced = true,
    desc = "Vulture Light Fighter", extendeddesc = "Armor: 8300/8300\n\nA \127ff0000fine\127ffffff ship\128",
    longdesc = "A fine ship", neededlevels = { 2, 1, "-", "-", "-" }, volume = 150, mass = 4.2,
    prereqs = { factionstanding = { [9] = { 49151 } }, accomplishments = { mentor = 3 } }, cannotbuyreason = 12 },
  { itemid = 12, name = "Free Power Cell", type = "battery", price = 0, sortgroup = "Battery" },
  { itemid = 13, name = "Dyes", type = "commodities", price = 5, longdesc = "Colours" },
}
"""


def of_type(ingest, kind):
    return [m for m in ingest.lines if m["type"] == kind]


def test_docking_sends_ships_and_equipment(live, ingest):
    live.execute(GEAR_STUBS)
    live.globals().fire("ENTERED_STATION")
    assert pump(live, lambda: of_type(ingest, "item_details") and outbox_count(live) == 0)
    (info,) = of_type(ingest, "station_info")
    assert info["v"] == 4 and info["payload"]["station_id"] == 215809
    vulture, cell = info["payload"]["gear"]
    assert vulture == {
        "item_type_id": 11,
        "name": "Vulture",
        "kind": "ship",
        "buy_price": 2000,
        "buy_crystals": 3,
        "locally_produced": True,
        "needed_levels": [2, 1, 0, 0, 0],
        "prereqs": {"factionstanding": {"9": [49151]}, "accomplishments": {"mentor": 3}},
        "cannot_buy_reason": 12,
    }
    assert cell["cannot_buy_reason"] == 0
    assert cell["locally_produced"] is False and "needed_levels" not in cell
    (details,) = of_type(ingest, "item_details")
    items = details["payload"]["items"]
    assert [i["name"] for i in items] == ["Vulture", "Dyes"]  # the cell has no texts
    # Colour codes and bytes that are not text are gone; line breaks stay.
    assert items[0]["extendeddesc"] == "Armor: 8300/8300\n\nA fine ship"
    if parse_message:
        parse_message(info)
        parse_message(details)

    # Docking again: the offers once more, the texts not.
    live.globals().fire("ENTERED_STATION")
    assert pump(live, lambda: len(of_type(ingest, "station_info")) == 2)
    assert pump(live, lambda: outbox_count(live) == 0)
    assert len(of_type(ingest, "item_details")) == 1


def test_logging_in_docked_sends_what_the_station_sells(live, ingest):
    # The list may come later than PLAYER_ENTERED_GAME.
    live.execute(GEAR_STUBS + "ready, merch = merch, {}")
    live.globals().fire("PLAYER_ENTERED_GAME")
    assert not of_type(ingest, "station_info")
    live.execute("merch = ready")
    assert pump(live, lambda: len(of_type(ingest, "item_details")) == 1, timers=True)
    assert pump(live, lambda: outbox_count(live) == 0, timers=True)
    assert len(of_type(ingest, "station_info")) == 1
    assert "docked" not in ingest.types()


def test_logging_in_docked_stops_asking(live, ingest):
    live.execute(GEAR_STUBS + "ready, merch = merch, {}\nEVO.capture.LOGIN_TRIES = 3")
    live.globals().fire("PLAYER_ENTERED_GAME")
    for _ in range(3):
        live.globals().fire_timers()
    live.execute("merch = ready")
    live.globals().fire_timers()
    assert live.eval("EVO.outbox.Count()") == 0 and not of_type(ingest, "station_info")
    # Nothing is asked for in space, and a docking ends the asking.
    live.execute("docked = false")
    assert live.eval("EVO.capture.StationAtLogin(3)") is None
    live.execute("docked, merch = true, {}")
    live.globals().fire("PLAYER_ENTERED_GAME")
    live.execute("merch = ready")
    live.globals().fire("ENTERED_STATION")
    live.globals().fire_timers()
    assert pump(live, lambda: of_type(ingest, "item_details") and outbox_count(live) == 0)
    assert len(of_type(ingest, "station_info")) == 1


def test_item_details_come_in_batches(live, ingest):
    live.execute("for _, m in ipairs(merch) do m.longdesc = 'x' end")
    live.execute("EVO.capture.DETAILS_PER_MESSAGE = 5")
    assert live.eval("EVO.capture.ItemDetails()") == 12
    assert pump(live, lambda: len(of_type(ingest, "item_details")) == 3)
    assert [len(m["payload"]["items"]) for m in of_type(ingest, "item_details")] == [5, 5, 2]


def test_a_capital_ship_sends_no_station_info(live, ingest):
    live.execute(GEAR_STUBS + 'function GetStationType() return "trident" end')
    assert live.eval("EVO.capture.StationInfo()") is None


CHARACTER_STUBS = (
    ENTITY_STUBS
    + """
function GetPlayerName() return "Tester" end
function PlayerInventoryPairs() return pairs({}) end
function GetPlayerFaction() return 1 end
function factionfriendlyness(s) return s > 40000 and "Admire" or "Neutral" end
function GetLicenseRequirement(level) return level * 100 end
function GetAccomplishmentTitle(kind, level) return "Miner title" end
function GetAccomplishmentLevels(i) return 5, 10 end
"""
)


def characters(ingest):
    return [m for m in ingest.lines if m["type"] == "character"]


def test_docking_sends_the_character_when_it_changed(live, ingest):
    live.execute(CHARACTER_STUBS)
    live.globals().fire("ENTERED_STATION")
    assert pump(live, lambda: len(characters(ingest)) == 1 and outbox_count(live) == 0)
    msg = characters(ingest)[0]
    assert msg["v"] == 4
    p = msg["payload"]
    assert p["faction_id"] == 1
    assert p["licences"][2] == {
        "licence": 3,
        "level": 3,
        "xp": 30,
        "xp_level": 300,
        "xp_next": 1000,
    }
    assert p["standings"] == [
        {"faction_id": 1, "standing": 65535, "word": "Admire"},
        {"faction_id": 2, "standing": 0, "word": "Neutral"},
        {"faction_id": 3, "standing": 32768, "word": "Neutral"},
    ]
    assert p["achievements"][0] == {
        "type": 41,
        "level": 1,
        "name": "Miner 41",
        "title": "Miner title",
        "category": "Mining",
        "progress": 5,
        "goal": 10,
    }
    assert "345929" not in json.dumps(msg)  # the character ID stays in the game

    # The same again sends nothing; a changed standing does.
    live.globals().fire("ENTERED_STATION")
    live.globals().fire("PLAYER_UPDATE_FACTIONSTANDINGS")
    assert pump(live, lambda: ingest.types().count("docked") == 2 and outbox_count(live) == 0)
    assert len(characters(ingest)) == 1
    live.execute("standings[2] = 400")
    live.globals().fire("PLAYER_UPDATE_FACTIONSTANDINGS")
    assert pump(live, lambda: len(characters(ingest)) == 2 and outbox_count(live) == 0)


def test_character_waits_for_docking_in_space_and_for_data_at_login(live, ingest):
    live.execute(CHARACTER_STUBS + "function GetCurrentStationID() return 0 end")
    live.globals().fire("PLAYER_UPDATE_FACTIONSTANDINGS")
    assert live.eval("EVO.capture.sent.character") is None
    live.execute("xp = { 0, 0, 0, 0, 0 }")
    assert live.eval("EVO.capture.Character(true)") is None  # not loaded yet
    live.execute("xp = { 0, 0, 0, 0, 7 }")
    assert live.eval("EVO.capture.Character(true)") is not None


def test_a_new_connection_sends_the_character_again(live, ingest):
    live.execute(CHARACTER_STUBS)
    assert live.eval("EVO.capture.Character()") is not None
    assert live.eval("EVO.capture.Character()") is None
    hello = json.loads(live.eval("EVO.capture.BuildHello()"))
    assert hello["payload"]["factions"][1] == {
        "faction_id": 2,
        "name": "Serco",
        "full_name": "Serco Dominion",
        "description": "About faction 2",
    }
    assert live.eval("EVO.capture.Character()") is not None


def test_docking_sends_docked_and_snapshot(live, ingest):
    live.globals().fire("ENTERED_STATION")
    assert pump(live, lambda: len(ingest.lines) == 3 and outbox_count(live) == 0)
    docked, snap = ingest.lines[1], ingest.lines[2]
    assert docked["type"] == "docked"
    assert docked["payload"] == {
        "station_id": 215809,
        "station_name": "Deneb Meditation",
        "sector_id": 843,
        "system_id": 4,
        "faction": 1,
        "station_type": 2,
        "credits": 12345,
        "ship": "Centaur",
        "cargo_max": 60,
        "cargo_used": 10,
    }
    assert snap["type"] == "station_snapshot"
    p = snap["payload"]
    assert p["station_id"] == 215809 and p["reason"] == "dock"
    assert len(p["merch"]) == 12
    assert p["merch"][0] == {
        "item_type_id": 101,
        "name": "Item 1",
        "buy_price": 10,
        "volume": 1,
        "mass": 0.5,
        "sortgroup": "ore",
    }
    assert p["sellable"] == [
        {
            "inventory_id": 501,
            "item_type_id": 9001,
            "name": "Ferric Ore",
            "sell_price": 30,
            "quantity": 5,
            "location": 777,
            "unit_cost": 12,
        }
    ]
    assert p["desired"] == ["Water", "Food"]
    # IDs are <session>-<sequence> and unique.
    ids = [m["id"] for m in ingest.lines]
    assert len(set(ids)) == 3
    assert ids[2].rsplit("-", 1)[1] == str(int(ids[1].rsplit("-", 1)[1]) + 1)


def test_only_commodities_are_captured(live, ingest):
    live.execute('merch[3].type = "ship"; sellable[501].type = "lightweapon"')
    live.globals().fire("ENTERED_STATION")
    assert pump(live, lambda: len(ingest.lines) == 4)  # the ship goes in station_info
    p = ingest.lines[2]["payload"]
    assert len(p["merch"]) == 11 and "Item 3" not in [m["name"] for m in p["merch"]]
    assert p["sellable"] == {} or p["sellable"] == []


def test_price_update_and_sector_change(live, ingest):
    g = live.globals()
    g.fire("STATION_UPDATE_PRICE")
    g.fire("SECTOR_CHANGED", 815)
    g.fire("SECTOR_CHANGED", 815)  # no change: nothing sent
    assert pump(live, lambda: len(ingest.lines) == 3 and outbox_count(live) == 0)
    assert ingest.lines[1]["payload"]["reason"] == "price_update"
    sc = ingest.lines[2]
    assert sc["type"] == "sector_changed"
    assert sc["payload"] == {"from_sector_id": 843, "to_sector_id": 815, "system_id": 4}


@pytest.mark.skipif(parse_message is None, reason="back-end packages not installed")
def test_messages_pass_ingest_validation(live, ingest):
    g = live.globals()
    g.fire("ENTERED_STATION")
    g.fire("SECTOR_CHANGED", 815)
    live.execute("sellable = {}")  # an empty list is encoded as {}
    g.fire("STATION_UPDATE_PRICE")
    assert pump(live, lambda: len(ingest.lines) == 5)
    for m in ingest.lines:
        parse_message(m)


def test_capture_off_sends_nothing(live, ingest):
    run(live, "set", "capture_enabled", "no")
    live.globals().fire("ENTERED_STATION")
    pump(live, lambda: False, timeout=0.2)
    assert ingest.types() == ["hello"]
    assert outbox_count(live) == 0
    assert live.eval("EVO.net.client.state") == "off"


def test_nack_removes_the_message(monkeypatch):
    monkeypatch.chdir(PLUGIN)
    srv = FakeIngest("nack")
    try:
        lua = load_plugin(srv.port)
        lua.globals().fire("ENTERED_STATION")
        assert pump(lua, lambda: len(srv.lines) == 3 and outbox_count(lua) == 0)
        text = "\n".join(run(lua, "status"))
        assert "refused: 3" in text
        assert "payload.x: bad" in text
    finally:
        srv.close()


def test_outbox_waits_while_back_end_is_down(monkeypatch):
    monkeypatch.chdir(PLUGIN)
    port = free_port()
    lua = load_plugin(port)
    g = lua.globals()
    g.fire("ENTERED_STATION")
    g.fire("SECTOR_CHANGED", 815)
    assert pump(lua, lambda: lua.eval("EVO.net.client.state") == "waiting")
    assert outbox_count(lua) == 3
    warnings = [line for line in all_chat(lua) if "Back end not reachable" in line]
    assert len(warnings) == 1 and "3 waiting" in warnings[0]
    # More failed retries do not add chat lines.
    for _ in range(3):
        g.fire_timers()
        pump(lua, lambda: lua.eval("EVO.net.client.state") == "waiting")
    assert len([line for line in all_chat(lua) if "Back end not reachable" in line]) == 1

    # The back end comes up on that port: everything is sent, in order.
    srv = FakeIngest.__new__(FakeIngest)
    srv.mode, srv.lines, srv.connections, srv.conns = "ack", [], 0, []
    srv.srv = socket.socket()
    srv.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.srv.bind(("127.0.0.1", port))
    srv.srv.listen()
    srv.port = port
    threading.Thread(target=srv._accept, daemon=True).start()
    try:
        assert pump(lua, lambda: outbox_count(lua) == 0, timers=True)
        assert srv.types() == ["hello", "docked", "station_snapshot", "sector_changed"]
        assert any("Back end connected" in line and "sending 3" in line for line in all_chat(lua))
    finally:
        srv.close()


def test_unacked_messages_are_resent_after_reconnect(monkeypatch):
    monkeypatch.chdir(PLUGIN)
    srv = FakeIngest("silent")
    try:
        lua = load_plugin(srv.port)
        lua.globals().fire("ENTERED_STATION")
        assert pump(lua, lambda: len(srv.lines) == 3)
        assert outbox_count(lua) == 2
        # The back end restarts: the connection drops, and this time it acks.
        srv.mode = "ack"
        srv.drop_connections()
        assert pump(lua, lambda: outbox_count(lua) == 0, timers=True)
        assert srv.connections == 2
        assert srv.types()[3:] == ["hello", "docked", "station_snapshot"]
        assert srv.lines[1]["id"] == srv.lines[4]["id"]
    finally:
        srv.close()


def test_outbox_survives_a_restart(monkeypatch):
    monkeypatch.chdir(PLUGIN)
    port = free_port()
    lua = load_plugin(port)
    lua.globals().fire("ENTERED_STATION")
    lua.globals().fire_timers()  # the delayed save
    saved = lua.eval("notes[4770]")
    assert saved.startswith("VendettaTrade outbox 1\n")
    assert saved.count("\n") == 3

    # A new game session with the same cache file (Windows line endings).
    notes = saved.replace("\n", "\r\n")
    srv = FakeIngest()
    try:
        lua2 = load_plugin(srv.port, f"notes[4770] = {json.dumps(notes)}")
        assert any("2 unsent updates from last time" in line for line in all_chat(lua2))
        assert pump(lua2, lambda: outbox_count(lua2) == 0)
        assert srv.types() == ["hello", "docked", "station_snapshot"]
        lua2.globals().fire_timers()
        assert lua2.eval("notes[4770]") == "VendettaTrade outbox 1\n"
    finally:
        srv.close()


def test_outbox_ignores_other_files_and_caps_its_size(game):
    game.execute('notes[4770] = "something else\\n{\\"id\\":\\"x-1\\"}"')
    assert game.eval("EVO.outbox.Load('Other')") == 0
    ob = game.eval("EVO.outbox")
    for i in range(5001):
        ob.Add(f'{{"char":"T","id":"t-{i}"}}')
    assert outbox_count(game) == 5000
    assert game.eval("EVO.outbox.Entries()[1].id") == "t-1"
    warnings = [line for line in all_chat(game) if "were dropped" in line]
    assert len(warnings) == 1
    assert "dropped because the outbox was full: 1" in "\n".join(run(game, "status"))


def test_connect_and_disconnect_commands(live, ingest):
    assert "Disconnected." in "\n".join(run(live, "disconnect"))
    assert live.eval("EVO.net.client.state") == "off"
    live.globals().fire("ENTERED_STATION")
    live.globals().fire_timers()
    assert outbox_count(live) == 2  # kept, not sent
    run(live, "connect")
    assert pump(live, lambda: outbox_count(live) == 0)
    assert ingest.connections == 2


# Phase 2: inventory, trades and best prices ---------------------------------

# Round 2's trade at Ellias Stand (api-findings pattern 8): buy 3 Consumer
# Electronics at 466, sell 2 at 442, then the last one.
TRADE_STUBS = """
money = 100000
function GetMoney() return money end
qty = { [501] = 5 }
function GetInventoryItemQuantity(id) return qty[id] end
names = { [501] = "Ferric Ore", [188] = "Consumer Electronics", [108] = "Centaur" }
function GetInventoryItemName(id) return names[id] end
costs = { [501] = 12 }
function GetInventoryItemUnitCost(id) return costs[id] end
item_types = { [501] = 9001, [188] = 2700000003, [108] = 7000 }
function GetInventoryItemType(id) return item_types[id] end
"""

# As seen in game (0.4.0): the iterator gives (itemid, number), and
# GetInventoryItemType gives the item type ID.
INVENTORY_STUB = """
function PlayerInventoryPairs()
  return pairs({ [501] = 1, [108] = 1 })
end
item_types = { [501] = 9001, [108] = 7000 }
function GetInventoryItemType(id) return item_types[id] end
"""


def payloads(srv, type_):
    return [m["payload"] for m in srv.lines if m["type"] == type_]


def test_trades_become_transactions(live, ingest):
    live.execute(TRADE_STUBS)
    g = live.globals()
    g.fire("ENTERED_STATION")  # credits baseline: 100000
    # Docking without trading: TRANSACTION_COMPLETED but no credit change.
    g.fire("TRANSACTION_COMPLETED", 1)
    # Buy 3: a new stack.
    live.execute("qty[188] = 3; costs[188] = 466; money = money - 1398")
    live.execute(
        'sellable[188] = { name = "Consumer Electronics", price = 442, itemtype = 2700000003, unitcost = 466 }'
    )
    g.fire("INVENTORY_ADD", 188)
    g.fire("TRANSACTION_COMPLETED", 2)
    # Sell 2: the stack shrinks.
    live.execute("qty[188] = 1; money = money + 884")
    g.fire("INVENTORY_UPDATE", 188)
    g.fire("INVENTORY_UPDATE", 108)  # the ship: no quantity change, ignored
    g.fire("TRANSACTION_COMPLETED", 3)
    # Sell the last one: the stack is removed.
    live.execute("qty[188] = nil; names[188] = nil; money = money + 442")
    g.fire("INVENTORY_REMOVE", 188)
    g.fire("TRANSACTION_COMPLETED", 4)
    # Credits change with no item (a mission reward, say).
    live.execute("money = money + 1000")
    g.fire("TRANSACTION_COMPLETED", 5)
    assert pump(live, lambda: len(payloads(ingest, "transaction")) == 4)
    base = {
        "station_id": 215809,
        "sector_id": 843,
        "inventory_id": 188,
        "item_type_id": 2700000003,
        "item_name": "Consumer Electronics",
    }
    t = payloads(ingest, "transaction")
    assert t[0] == base | {
        "kind": "buy",
        "quantity": 3,
        "unit_price": 466,
        "credits_change": -1398,
        "credits_after": 98602,
    }
    assert t[1] == base | {
        "kind": "sell",
        "quantity": 2,
        "unit_price": 442,
        "unit_cost": 466,
        "credits_change": 884,
        "credits_after": 99486,
    }
    assert t[2] == base | {
        "kind": "sell",
        "quantity": 1,
        "unit_price": 442,
        "unit_cost": 466,
        "credits_change": 442,
        "credits_after": 99928,
    }
    assert t[3] == {
        "kind": "other",
        "station_id": 215809,
        "sector_id": 843,
        "credits_change": 1000,
        "credits_after": 100928,
    }


def test_best_price_sent_only_on_change(live, ingest):
    g = live.globals()
    g.fire("ENTERED_STATION")  # learns that inventory item 501 is item type 9001
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)  # the next burst, same price
    g.fire("SYSTEM_BEST_PRICE", 501, 45, 81501)
    g.fire("SYSTEM_BEST_PRICE", 501, "bad", None)  # ignored
    assert pump(live, lambda: len(payloads(ingest, "best_price")) == 2)
    pump(live, lambda: False, timeout=0.1)
    first, second = payloads(ingest, "best_price")
    assert first == {
        "scope": "system",
        "price": 42,
        "quantity": 5,
        "station_id": 208641,  # Deneb O-3 station 1 = Ellias Stand
        "location_id": 81501,
        "inventory_id": 501,
        "item_type_id": 9001,
        "item_name": "Ferric Ore",
        "system_id": 4,
    }
    assert second["price"] == 45
    assert len(payloads(ingest, "best_price")) == 2


def test_inventory_snapshot_on_dock_and_sync(live, ingest):
    live.execute(TRADE_STUBS + INVENTORY_STUB)
    live.execute(
        "function GetInventoryItemLocation(id) if id == 501 then return 215809 end return 0 end"
    )
    g = live.globals()
    g.fire("ENTERED_STATION")
    text = "\n".join(run(live, "sync"))
    assert "Inventory queued for the back end: 2 items." in text
    assert pump(live, lambda: len(payloads(ingest, "inventory_snapshot")) == 2)
    dock, sync = payloads(ingest, "inventory_snapshot")
    assert dock["reason"] == "dock" and sync["reason"] == "sync"
    items = sorted(sync["items"], key=lambda i: i["inventory_id"])
    assert items == [
        {"inventory_id": 108, "item_type_id": 7000, "name": "Centaur", "location": 0},
        {
            "inventory_id": 501,
            "item_type_id": 9001,
            "name": "Ferric Ore",
            "quantity": 5,
            "location": 215809,
            "unit_cost": 12,
        },
    ]


def test_sync_without_inventory_api(live, ingest):
    assert "The game gave no inventory list" in "\n".join(run(live, "sync"))
    run(live, "set", "capture_enabled", "no")
    assert "Capture is off" in "\n".join(run(live, "sync"))


def test_dump_checks_the_inventory_api(game):
    game.execute(INVENTORY_STUB)
    text = "\n".join(run(game, "dump"))
    assert "--- Inventory (PlayerInventoryPairs) ---" in text
    assert "second value of item 1: 1" in text
    assert "itemid=501 GetInventoryItemType=9001" in text
    # Five Ferric Ore, best price 42: 8.4 each if 42 is for the stack.
    assert "bestprice=42 at 81501 (8.4 per unit if it is for the stack)" in text
    assert "(MATCHES sellable itemtype)" in text
    assert "inventory items: 2" in text


@pytest.mark.skipif(parse_message is None, reason="back-end packages not installed")
def test_phase2_messages_pass_ingest_validation(live, ingest):
    live.execute(TRADE_STUBS + INVENTORY_STUB)
    g = live.globals()
    g.fire("ENTERED_STATION")
    live.execute("qty[501] = 2; money = money + 90")
    g.fire("INVENTORY_UPDATE", 501)
    g.fire("TRANSACTION_COMPLETED", 1)
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)
    assert pump(live, lambda: len(ingest.lines) == 6)
    assert ingest.types()[1:] == [
        "docked",
        "station_snapshot",
        "inventory_snapshot",
        "transaction",
        "best_price",
    ]
    for m in ingest.lines:
        parse_message(m)


# Phase 4: universe-wide best prices (#39) and crystals (#41) ---------------


def test_universe_best_price_is_sent_beside_the_system_one(live, ingest):
    live.execute(TRADE_STUBS + INVENTORY_STUB)
    live.execute("function GetBestPriceInfoOfItem(id) return 42, 81501, 60, 108401 end")
    g = live.globals()
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)  # nothing new
    assert pump(live, lambda: len(payloads(ingest, "best_price")) == 2)
    system, universe = payloads(ingest, "best_price")
    assert (system["scope"], system["price"], system["station_id"]) == ("system", 42, 208641)
    assert system["system_id"] == 4
    assert (universe["scope"], universe["price"], universe["station_id"]) == (
        "universe",
        60,
        277505,
    )
    assert universe["quantity"] == system["quantity"] and "system_id" not in universe
    # The same place is best in both: one message is enough.
    live.execute("function GetBestPriceInfoOfItem(id) return 45, 81501, 45, 81501 end")
    g.fire("SYSTEM_BEST_PRICE", 501, 45, 81501)
    # A new universe price alone is sent as well.
    live.execute("function GetBestPriceInfoOfItem(id) return 45, 81501, 70, 108401 end")
    g.fire("SYSTEM_BEST_PRICE", 501, 45, 81501)
    assert pump(live, lambda: len(payloads(ingest, "best_price")) == 4)
    assert [p["price"] for p in payloads(ingest, "best_price")] == [42, 60, 45, 70]


# The lines as Blair's client got them (2026-12-23), written as Lua strings:
# the gem is byte 128, followed by a colour reset.
@pytest.mark.parametrize(
    ("line", "expected"),
    [
        (r"9,816c + 2\128\127o added to your account.", (9816, 2)),
        (r"*** 84,997c + 10\128\127o added to your account.", (84997, 10)),
        (r"2\128\127o added to your account.", (0, 2)),
        (r"9816 credits added to your account.", (9816, 0)),
        (r"28,570c added to your account.", (28570, 0)),
        (r"4399 credits deducted from your account.", (-4399, 0)),
        (r"3\128\127o deducted from your account.", (0, -3)),
        (r"\127FFFFFF1,000c + \12733FF331,234\128\127o added to your account.", (1000, 1234)),
        (r"5x of Military Research Supplies sold for a total amount of 84,997c", None),
        (r"You are entering Verasi E-14", None),
        (r"Great work.\010\010* 70000 credits added to your account\010", None),
        (r"* 2\128\127o added to your account\010\010Bye", None),
    ],
)
def test_payment_lines(game, line, expected):
    assert game.eval(f'{{EVO.capture.ParsePayment("{line}")}}')[1] == (
        expected[0] if expected else None
    )
    assert game.eval(f'{{EVO.capture.ParsePayment("{line}")}}')[2] == (
        expected[1] if expected else None
    )


def say(lua, event, line):
    lua.execute(f'fire("{event}", {{ msg = "{line}" }})')


def test_replay_of_real_payments(live, ingest):
    """Every payment line from Blair's test sessions (2026-12-23 to 27)."""
    lines = [
        re.match(r"ACCOUNT MESSAGE (\d+) (\w+) \(argument 1 \.msg\): (.*)", line).groups()
        for line in (DATA / "payment-lines.txt").read_text().splitlines()
    ]
    live.execute("clock = 0; os.time = function() return clock end")
    for ts, event, text in lines:
        live.execute(f"clock = {ts}")
        say(live, event, text.replace('"', '\\"'))
    # The chat line tells every reward once; purchases have only the other event.
    expected = []
    for ts, event, text in lines:
        gem = re.search(r"([\d,]+)\\128", text)
        if gem and event == "CHAT_MSG_SERVER":
            expected.append((int(ts), int(gem[1])))
        elif gem and "deducted" in text:
            expected.append((int(ts), -int(gem[1])))
    # Every credits line of the other event is one payment (#63).
    credits = [
        (int(ts), int(m[1]) * (-1 if "deducted" in text else 1))
        for ts, event, text in lines
        if event == "CHAT_MSG_SECTORD_MISSION" and (m := re.match(r"(\d+) credits ", text))
    ]

    def paid():
        return [
            (m["ts"], m["payload"]["credits_change"])
            for m in ingest.lines
            if m["type"] == "crystals" and m["payload"]["credits_change"]
        ]

    assert pump(live, lambda: len(paid()) >= len(credits), timers=True)
    pump(live, lambda: False, timeout=0.1)
    assert len(credits) > 60 and sorted(paid()) == sorted(credits)
    sent = [m for m in ingest.lines if m["type"] == "crystals" and m["payload"]["crystals_change"]]
    got = [(m["ts"], m["payload"]["crystals_change"]) for m in sent]
    assert sorted(got) == sorted(expected)
    # The game's own balance: GetCrystal() was 84 before the first session and
    # 78 before the second.
    assert sum(change for ts, change in got if ts < 1798106387) == 78 - 84
    # A combat bonus right after a kill's reward keeps its credits.
    bonus = [m["payload"] for m in sent if m["ts"] == 1798115820]
    assert [(p["crystals_change"], p["credits_change"]) for p in bonus] == [(1, 0), (1, 350)]


def test_crystals_are_sent_once_per_payment(live, ingest):
    mission, server = "CHAT_MSG_SECTORD_MISSION", "CHAT_MSG_SERVER"
    live.execute("clock = 1798000000; os.time = function() return clock end")
    # A sale for credits only, told twice.
    say(live, mission, "28570 credits added to your account.")
    say(live, server, "28,570c added to your account.")
    # A procurement mission: credits and crystals, told twice.
    live.execute("clock = clock + 60")
    say(live, mission, "9816 credits added to your account.")
    say(live, mission, r"2\128\127o added to your account.")
    say(live, server, r"9,816c + 2\128\127o added to your account.")
    # Partial rewards while a mining mission goes on, two in the same second.
    live.execute("clock = clock + 60")
    for event in (mission, mission, server, server):
        say(live, event, r"1\128\127o added to your account.")
    # A reward only one of the events tells.
    live.execute("clock = clock + 60")
    say(live, server, r"1\128\127o added to your account.")
    # Buying a ship and then a battery.
    live.execute("clock = clock + 60")
    say(live, mission, "4399 credits deducted from your account.")
    say(live, mission, r"3\128\127o deducted from your account.")
    live.execute("clock = clock + 40")
    say(live, mission, "461 credits deducted from your account.")
    say(live, mission, r"1\128\127o deducted from your account.")
    # A player's words are never read.
    say(live, "CHAT_MSG_CHANNEL", r"9\128\127o added to your account.")
    assert pump(live, lambda: len(payloads(ingest, "crystals")) == 7)
    pump(live, lambda: False, timeout=0.1)
    got = payloads(ingest, "crystals")
    assert [(p["credits_change"], p["crystals_change"]) for p in got] == [
        (28570, 0),
        (9816, 2),
        (0, 1),
        (0, 1),
        (0, 1),
        (-4399, -3),
        (-461, -1),
    ]
    assert got[1] == {
        "crystals_change": 2,
        "credits_change": 9816,
        "station_id": 215809,
        "sector_id": 843,
        "event": mission,
        "text": r"2\128\127o added to your account.",
    }
    sent = [m for m in ingest.lines if m["type"] == "crystals"]
    assert all(m["v"] == 3 for m in sent)
    if parse_message is not None:
        for m in sent:
            parse_message(m)


def test_credits_alone_wait_for_crystals_then_go(live, ingest):
    """#63: a payment in space, told by one event, with nothing after it."""
    live.execute("docked = false; clock = 1798000000; os.time = function() return clock end")
    say(live, "CHAT_MSG_SECTORD_MISSION", "20000 credits added to your account.")
    assert payloads(ingest, "crystals") == []  # crystals may still follow
    live.execute("clock = clock + 2; fire_timers()")
    assert pump(live, lambda: payloads(ingest, "crystals"))
    [m] = [m for m in ingest.lines if m["type"] == "crystals"]
    assert (m["ts"], m["v"]) == (1798000000, 3)  # when it was paid, not sent
    assert m["payload"] == {
        "crystals_change": 0,
        "credits_change": 20000,
        "sector_id": 843,
        "event": "CHAT_MSG_SECTORD_MISSION",
        "text": "20000 credits added to your account.",
    }


def test_equal_payments_in_one_second_both_count(live, ingest):
    """As seen on 2026-12-27: two purchases of 2,680 in the same second."""
    for _ in range(2):
        say(live, "CHAT_MSG_SECTORD_MISSION", "2680 credits deducted from your account.")
    assert pump(live, lambda: len(payloads(ingest, "crystals")) == 2, timers=True)
    assert [p["credits_change"] for p in payloads(ingest, "crystals")] == [-2680, -2680]


def test_a_payment_without_a_transaction_is_not_in_the_next_one(live, ingest):
    """A reward paid at a station must not change the next purchase's price."""
    live.execute(TRADE_STUBS)
    live.execute("clock = 1798000000; os.time = function() return clock end")
    g = live.globals()
    g.fire("ENTERED_STATION")
    live.execute("money = money + 5000")
    say(live, "CHAT_MSG_SECTORD_MISSION", "5000 credits added to your account.")
    live.execute("clock = clock + 60; money = money - 300")
    g.fire("TRANSACTION_COMPLETED", 1)
    say(live, "CHAT_MSG_SECTORD_MISSION", "300 credits deducted from your account.")
    # The line came after its transaction, so it changes nothing later.
    live.execute("clock = clock + 60; money = money - 70")
    g.fire("TRANSACTION_COMPLETED", 2)
    assert pump(live, lambda: len(payloads(ingest, "transaction")) == 2)
    assert [t["credits_change"] for t in payloads(ingest, "transaction")] == [-300, -70]


# Phase 3: query commands (protocol v2) -------------------------------------


def test_json_decoder(game):
    decode = game.eval("EVO.json.decode")
    v = decode('{"reply":"q-1","lines":["a \\"b\\" \\u00e9","+2,592"],"n":-1.5e2,"ok":true}')
    assert v["reply"] == "q-1" and v["lines"][1] == 'a "b" \u00e9' and v["lines"][2] == "+2,592"
    assert v["n"] == -150 and v["ok"] is True
    value, err = decode("{bad")
    assert value is None and "json" in err


def test_query_without_connection(game):
    text = "\n".join(run(game, "routes"))
    assert "back end not connected; try /evo connect" in text


def test_query_sends_context_and_prints_reply(live, ingest):
    live.execute(TRADE_STUBS + INVENTORY_STUB)
    live.execute(
        "function GetInventoryItemLocation(id) if id == 501 then return 215809 end return 0 end"
    )
    ingest.answers["routes"] = ["Routes in this system (trade goods), hold 60 cu:", "[1] x"]
    run(live, "routes", "-j", "3", "-t", "or")
    assert pump(live, lambda: "[1] x" in all_chat(live))
    q = ingest.lines[-1]
    assert q["v"] == 2 and q["type"] == "query" and q["id"].startswith("q-")
    assert q["payload"]["name"] == "routes"
    assert q["payload"]["args"] == ["-j", "3", "-t", "or"]
    ctx = q["payload"]["context"]
    assert ctx["docked"] is True and ctx["station_id"] == 215809 and ctx["sector_id"] == 843
    assert ctx["credits"] == live.eval("money") and ctx["cargo_max"] == 60
    # Price age and spaces are shared filters on the back end since 0.7.0.
    assert "max_price_age_days" not in ctx and "allow_grayspace" not in ctx
    # Goods in the ship and stored at this station.
    assert sorted(h["location"] for h in ctx["held"]) == [0, 215809]
    # Not kept in the outbox, and the next outbox message still goes out.
    assert outbox_count(live) == 0


def test_colours(live, ingest):
    # Issue #40: every line starts in white, so it never takes the colour of
    # the chat line before it; the [EVO] tag is light blue; the back end's
    # colour codes are printed as they come.
    white, tag = "\x7fFFFFFF", "\x7f33CCFF[EVO]\x7fFFFFFF "
    before = len(raw_chat(live))
    run(live, "status")
    lines = raw_chat(live)[before:]
    assert lines and all(line.startswith(white + tag) for line in lines)
    coloured = "\x7f7FD4FF[1]\x7fFFFFFF \x7fFFE4A0Silksteel\x7fFFFFFF x2"
    ingest.answers["here"] = ["Ellias Stand pays for your cargo (2 cu):", coloured]
    before = len(raw_chat(live))
    run(live, "here")
    assert pump(live, lambda: "[1] Silksteel x2" in all_chat(live))
    assert raw_chat(live)[before:] == [
        white + "Ellias Stand pays for your cargo (2 cu):",
        white + coloured,
    ]
    # The window still reads filter lines that carry colour codes.
    assert live.eval("EVO.ReadFilterLines")(live.table("\x7fFFE4A0max_systems\x7fFFFFFF = 4"))
    assert live.eval("EVO.filters.max_systems") == "4"


def test_long_answers_are_paged(live, ingest):
    ingest.answers["stock"] = [f"line {i}" for i in range(1, 24)]
    before = len(all_chat(live))
    run(live, "stock")
    assert pump(live, lambda: any("more: /evo more" in x for x in all_chat(live)))
    shown = all_chat(live)[before:]
    assert shown[:9] == [f"line {i}" for i in range(1, 10)]
    assert shown[9] == "... 14 more: /evo more"
    assert run(live, "more") == [f"line {i}" for i in range(10, 19)] + ["... 5 more: /evo more"]
    assert run(live, "more") == [f"line {i}" for i in range(19, 24)]
    assert "Nothing more to show." in "\n".join(run(live, "more"))


def test_query_refused_by_an_old_back_end(monkeypatch):
    srv = FakeIngest(mode="nack")
    try:
        monkeypatch.chdir(PLUGIN)
        lua = load_plugin(srv.port)
        assert pump(lua, lambda: lua.eval("EVO.net.client.state") == "connected")
        run(lua, "ledger")
        assert pump(lua, lambda: any("refused the query" in x for x in all_chat(lua)))
        assert lua.eval("EVO.net.client.state") == "connected"
    finally:
        srv.close()


def test_query_timeout(monkeypatch):
    srv = FakeIngest(mode="silent")
    try:
        monkeypatch.chdir(PLUGIN)
        lua = load_plugin(srv.port)
        assert pump(lua, lambda: lua.eval("EVO.net.client.state") == "connected")
        run(lua, "here")
        assert pump(lua, lambda: srv.types()[-1:] == ["query"])
        lua.globals().fire_timers()
        assert any("No answer from the back end" in x for x in all_chat(lua))
    finally:
        srv.close()


def test_old_query_settings_point_to_the_filters(game):
    text = "\n".join(run(game, "set", "allow_serco", "yes"))
    assert "allow_serco is now a shared filter: /evo set spaces +Serco" in text
    # Same name as the filter: it goes to the back end, which is not up here.
    text = "\n".join(run(game, "set", "max_price_age_days", "30"))
    assert "back end not connected" in text
    text = "\n".join(run(game, "settings"))
    assert "allow_serco" not in text and "Filters (spaces, range" in text


FILTER_ANSWER = [
    "Filters for Tester (saved), used by every page and command:",
    "max_systems = 3",
    "max_jumps = any",
    "max_price_age_days = 7",
    "item_types = trade_goods, ores",
    "spaces = Itani, Serco, UIT",
    "exclude_systems = none",
    "exclude_stations = Latos M-7",
    "exclude_items = none",
    "Change one: /evo set <filter> <value> (or the Filters line in the web UI).",
]


def test_filters_without_connection(game):
    assert "back end not connected" in "\n".join(run(game, "filters"))
    assert "back end not connected" in "\n".join(run(game, "set", "spaces", "safe"))


def test_filters_command_shows_and_remembers(live, ingest):
    ingest.answers["filters"] = FILTER_ANSWER
    run(live, "filters")
    assert pump(live, lambda: "spaces = Itani, Serco, UIT" in all_chat(live))
    assert ingest.lines[-1]["payload"]["name"] == "filters"
    assert live.eval("EVO.filters.max_systems") == "3"
    assert live.eval("EVO.filters.exclude_stations") == "Latos M-7"


def test_set_sends_filters_to_the_back_end(live, ingest):
    ingest.answers["set_filter"] = ["Saved: exclude_stations = Latos M-7.", *FILTER_ANSWER[1:-1]]
    before = len(ingest.lines)
    # Words are split on spaces in game; the back end joins them again.
    run(live, "set", "EXCLUDE_STATIONS", '+"Latos', 'M-7"')
    assert pump(live, lambda: len(ingest.lines) > before)
    q = ingest.lines[-1]
    assert q["payload"]["name"] == "set_filter"
    assert q["payload"]["args"] == ["exclude_stations", '+"Latos', 'M-7"']
    assert pump(live, lambda: "Saved: exclude_stations = Latos M-7." in all_chat(live))
    assert live.eval("EVO.filters.spaces") == "Itani, Serco, UIT"
    # Plugin settings stay local: no query.
    count = len(ingest.lines)
    assert "[EVO] cargo_alert_pct = 80" in run(live, "set", "cargo_alert_pct", "80")
    assert len(ingest.lines) == count


def open_window(lua):
    lua.execute("iup.dialog = function(t) t.map = function() end return t end")
    run(lua, command="evo")


def test_window_filters_load_quietly_and_save_changes(live, ingest):
    ingest.answers["filters"] = FILTER_ANSWER
    open_window(live)
    assert pump(live, lambda: live.eval("EVO.filter_fields.max_systems.value") == "3")
    assert not any("Filters for Tester" in x for x in all_chat(live))  # quiet
    assert live.eval("EVO.filter_fields.max_jumps.readonly") == "NO"
    # Spaces and item types are check boxes, in the back end's order.
    spaces = "EVO.filter_fields.spaces.toggles"
    assert [live.eval(f"{spaces}[{i}].toggle.value") for i in range(1, 5)] == [
        "ON",
        "ON",
        "ON",
        "OFF",
    ]
    assert live.eval(f"{spaces}[4].toggle.title") == "Grayspace"
    assert live.eval(f"{spaces}[1].toggle.active") == "YES"
    types = "EVO.filter_fields.item_types.toggles"
    assert [live.eval(f"{types}[{i}].toggle.value") for i in range(1, 4)] == ["ON", "ON", "OFF"]
    assert "Shared with the web UI" in live.eval("EVO.filter_note.title")

    assert "No filter changed." in "\n".join(run_lua(live, "EVO.SaveFilters()"))
    live.execute('EVO.filter_fields.max_systems.value = " any "')
    live.execute('EVO.filter_fields.spaces.toggles[2].toggle.value = "OFF"')
    ingest.answers["set_filter"] = ["Saved: ...", "max_systems = any", "spaces = Itani, UIT"]
    before = len(ingest.lines)
    assert live.eval("EVO.SaveFilters()") == 2
    assert pump(live, lambda: len(ingest.lines) > before)
    assert ingest.lines[-1]["payload"]["args"] == ["spaces=Itani, UIT", "max_systems=any"]
    assert pump(live, lambda: live.eval("EVO.filters.spaces") == "Itani, UIT")


def test_window_filters_are_read_only_without_back_end(game):
    open_window(game)
    assert game.eval("EVO.filter_fields.max_systems.readonly") == "YES"
    assert game.eval("EVO.filter_fields.spaces.toggles[1].toggle.active") == "NO"
    assert game.eval("EVO.filter_save_button.active") == "NO"
    assert "not connected" in game.eval("EVO.filter_note.title")
    assert not any("not connected" in x for x in all_chat(game))  # the refresh is quiet


@pytest.mark.skipif(parse_message is None, reason="back-end packages not installed")
def test_query_passes_ingest_validation(live, ingest):
    live.execute(TRADE_STUBS + INVENTORY_STUB)
    run(live, "best", "silk", "-l")
    assert pump(live, lambda: ingest.types()[-1:] == ["query"])
    msg = parse_message(ingest.lines[-1])
    assert msg.payload.name == "best" and msg.payload.args == ["best", "silk", "-l"][1:]


# Capital ships and dynamic-economy stations (0.10.0, #42) -----------------------

STATION_KIND = """
function GetStationType(id) return nil end
function IsDynamicEconomyStation(id) return true end
"""
# As the probe saw it: an ID that follows no formula, and a made-up name for it.
IN_A_SHIP = """
function GetStationType(id) return "trident" end
function IsDynamicEconomyStation(id) return false end
function GetCurrentStationID() return 31064906 end
function GetStationName(id) return id and "Unknown System C-1" or "*IDV Sample" end
"""


def test_docking_at_a_station_says_its_kind(live, ingest):
    live.execute(STATION_KIND)
    live.globals().fire("ENTERED_STATION")
    assert pump(live, lambda: "station_snapshot" in ingest.types())
    [docked], [snap] = payloads(ingest, "docked"), payloads(ingest, "station_snapshot")
    assert (docked["dock_kind"], docked["dynamic_economy"]) == ("station", True)
    assert "ship_type" not in docked and docked["station_name"] == "Deneb Meditation"
    assert snap["dock_kind"] == "station"


def test_docking_in_a_capital_ship(live, ingest):
    live.execute(TRADE_STUBS + INVENTORY_STUB + IN_A_SHIP)
    live.globals().fire("ENTERED_STATION")
    assert pump(live, lambda: "station_snapshot" in ingest.types())
    [docked], [snap] = payloads(ingest, "docked"), payloads(ingest, "station_snapshot")
    assert (docked["dock_kind"], docked["ship_type"]) == ("capship", "trident")
    assert (docked["station_name"], docked["sector_id"]) == ("*IDV Sample", 843)
    assert "dynamic_economy" not in docked
    assert (snap["dock_kind"], snap["station_id"]) == ("capship", 31064906)

    live.execute("function GetMoney() return 99999 end")
    live.globals().fire("TRANSACTION_COMPLETED")
    assert pump(live, lambda: payloads(ingest, "transaction"))
    [trade] = payloads(ingest, "transaction")
    assert "station_id" not in trade and trade["sector_id"] == 843

    live.execute("function PlayerInStation() return true end")
    run(live, "here")
    assert pump(live, lambda: ingest.types()[-1:] == ["query"])
    context = ingest.lines[-1]["payload"]["context"]
    assert context["docked"] is True and context["dock_kind"] == "capship"
    assert "station_id" not in context and context["sector_id"] == 843
    for line in ingest.lines:
        parse_message(line)


def test_station_kind_unknown_when_the_call_fails(live, ingest):
    live.execute('function GetStationType() error("no") end')
    live.globals().fire("ENTERED_STATION")
    assert pump(live, lambda: "docked" in ingest.types())
    [docked] = payloads(ingest, "docked")
    assert "dock_kind" not in docked and docked["station_id"] == 215809


# Mission Board (0.16.0) -------------------------------------------------------

BOARD_STUBS = r"""
local function box(...) return { kind = "vbox", kids = { ... } } end
local function text(title) return { kind = "label", title = title } end
function mission(name, description, place)
  local icon = { kind = "label", image = "images/icon_mission_trade.dds" }
  return box(box(icon, box(text(name), text("  " .. description))), place and box(text(place)))
end
function show_board(category, rows)
  local filter = { kind = "list", value = tostring(category), "All", "Local", "Trade" }
  local list = { kind = "list", value = "1", kids = rows }
  local label = text("Missions Available: " .. #rows)
  local chat = { kind = "multiline", value = "<Someone> any good missions?" }
  StationTabPDA = box(chat, box(box(filter, list, box(box(box(label))))))
end
iup = {
  GetType = function(node) return node.kind end,
  GetNextChild = function(node, child)
    local kids = node.kids or {}
    if child == nil then return kids[1] end
    for i, kid in ipairs(kids) do if kid == child then return kids[i + 1] end end
  end,
}
rows = {
  mission("Trading Guild", "Mixed jobs"),
  mission("Steel Forge", "High grade steel", "Odia Mining\nOdia C-2"),
  mission("Race", "Every Sunday (107:59:19)"),
}
"""


def boards(ingest):
    return [m["payload"] for m in of_type(ingest, "mission_board")]


def look(lua, times=2):
    """Let the plugin look at the board: a list is used when read twice."""
    for _ in range(times):
        lua.globals().fire_timers()


def test_the_mission_board_is_sent_once_the_player_opens_it(live, ingest):
    live.execute(BOARD_STUBS)
    live.globals().fire("ENTERED_STATION")
    look(live, 3)
    live.execute("show_board(1, rows)")
    look(live, 1)
    assert live.eval("EVO.missions.waiting ~= nil and next(EVO.missions.sent) == nil")
    look(live, 3)
    assert pump(live, lambda: boards(ingest) and outbox_count(live) == 0, timers=True)
    (sent,) = boards(ingest)
    icon = "images/icon_mission_trade.dds"
    assert sent == {
        "station_id": 215809,
        "category": "All",
        "missions": [
            {"name": "Trading Guild", "description": "Mixed jobs", "icon": icon},
            {
                "name": "Steel Forge",
                "description": "High grade steel",
                "icon": icon,
                "place": "Odia Mining\nOdia C-2",
            },
            {"name": "Race", "description": "Every Sunday (107:59:19)", "icon": icon},
        ],
    }
    (msg,) = of_type(ingest, "mission_board")
    assert msg["v"] == 4 and "Someone" not in json.dumps(msg)
    if parse_message:
        parse_message(msg)


def test_only_a_changed_board_is_sent_again(live, ingest):
    live.execute(
        BOARD_STUBS + "now = 1000\nos.time = function() return now end\nshow_board(1, rows)"
    )
    live.globals().fire("ENTERED_STATION")
    look(live)
    count = "EVO.capture.sent.mission_board"
    assert live.eval(count) == 1
    # A countdown is no change; another category is, and All again is not.
    live.execute('rows[3] = mission("Race", "Every Sunday (107:58:02)"); show_board(1, rows)')
    look(live)
    assert live.eval(count) == 1
    live.execute("show_board(3, { rows[1], rows[2] })")
    look(live)
    assert live.eval(count) == 2
    live.execute("show_board(1, rows)")
    look(live)
    assert live.eval(count) == 2
    # The same category changes at most once a minute.
    live.execute('rows[3] = mission("Escort", "Escort a convoy"); show_board(1, rows)')
    look(live)
    assert live.eval(count) == 2
    live.execute("now = 1070")
    look(live)
    assert live.eval(count) == 3


def test_the_board_of_the_last_station_is_not_used_at_the_next(live, ingest):
    live.execute(BOARD_STUBS + "show_board(1, rows)")
    live.globals().fire("ENTERED_STATION")
    look(live)
    count = "EVO.capture.sent.mission_board"
    assert live.eval(count) == 1
    live.execute("function GetCurrentStationID() return 208641 end")
    look(live)  # the timer of the first station ends
    live.globals().fire("ENTERED_STATION")
    look(live, 4)
    assert live.eval(count) == 1
    live.execute('show_board(1, { mission("Growing Nanites", "NanoFeed") })')
    look(live)
    assert live.eval(count) == 2
    # In space and in a capital ship nothing is read.
    live.execute("docked = false; function GetCurrentStationID() return nil end")
    look(live)
    assert live.eval("EVO.missions.timer:IsActive()") is False
    live.execute("function GetCurrentStationID() return 99 end")
    live.execute('function GetStationType() return "trident" end')
    live.globals().fire("ENTERED_STATION")
    assert live.eval("EVO.missions.timer") is None


def test_a_missing_or_broken_board_is_no_problem(live, ingest):
    live.globals().fire("ENTERED_STATION")
    look(live)
    live.execute("StationTabPDA = setmetatable({}, { __index = function() error('gone') end })")
    look(live)
    live.execute(BOARD_STUBS + "show_board(1, {})")
    look(live)
    assert live.eval("EVO.capture.sent.mission_board") is None
    assert live.eval("EVO.missions.timer:IsActive()") is True


# Ledger categories (0.18.0) ----------------------------------------------------

SHIPS = """
function GetInventoryItemClassType(id) return ({ [300] = 1, [301] = 2, [302] = 2 })[id] or 0 end
item_types = item_types or {}
local before_type, before_name = GetInventoryItemType, GetInventoryItemName
local gear = { [300] = "Vulture", [301] = "Engine", [302] = "Plasma Cannon" }
function GetInventoryItemType(id)
    if gear[id] then return gone ~= true and 7000 + id or nil end
    return before_type and before_type(id)
end
function GetInventoryItemName(id)
    if gear[id] then return gone ~= true and gear[id] or nil end
    return before_name(id)
end
"""


@pytest.mark.parametrize("quantity", ["1", "nil"])
def test_a_ship_is_traded_with_its_engine(live, ingest, quantity):
    """Pattern 25: INVENTORY_ADD for the engine and the ship, one transaction."""
    live.execute(TRADE_STUBS + SHIPS)
    g = live.globals()
    g.fire("ENTERED_STATION")
    live.execute(f"qty[300] = {quantity}; qty[301] = 1; costs[300] = 9000; money = money - 10000")
    g.fire("INVENTORY_ADD", 301)
    g.fire("INVENTORY_ADD", 300)
    g.fire("TRANSACTION_COMPLETED", 1)
    live.execute("gone = true; qty[300] = nil; qty[301] = nil; money = money + 8000")
    g.fire("INVENTORY_REMOVE", 301)
    g.fire("INVENTORY_REMOVE", 300)
    g.fire("TRANSACTION_COMPLETED", 2)
    assert pump(live, lambda: len(payloads(ingest, "transaction")) == 2)
    bought, sold = payloads(ingest, "transaction")
    for t in (bought, sold):
        assert (t["category"], t["item_name"], t["item_type_id"]) == ("ships", "Vulture", 7300)
        assert (t["inventory_id"], t["quantity"]) == (300, 1)
    assert (bought["kind"], bought["unit_price"]) == ("buy", 10000)
    assert (sold["kind"], sold["unit_price"]) == ("sell", 8000)


def test_equipment_is_in_the_ships_category(live, ingest):
    live.execute(TRADE_STUBS + SHIPS)
    g = live.globals()
    g.fire("ENTERED_STATION")
    live.execute("qty[302] = 1; money = money - 500")
    g.fire("INVENTORY_ADD", 302)
    g.fire("TRANSACTION_COMPLETED", 1)
    # Equipment that came while credits were received was not sold.
    live.execute("qty[301] = 1; money = money + 700")
    g.fire("INVENTORY_ADD", 301)
    g.fire("TRANSACTION_COMPLETED", 2)
    assert pump(live, lambda: len(payloads(ingest, "transaction")) == 2)
    bought, paid = payloads(ingest, "transaction")
    assert (bought["kind"], bought["item_name"]) == ("buy", "Plasma Cannon")
    assert bought["category"] == "ships" and "category" not in paid


def test_a_payment_during_a_mission_names_it(live, ingest):
    line = "35000 credits added to your account."
    say(live, "CHAT_MSG_SECTORD_MISSION", line)  # no mission runs
    live.execute("""
        function GetNumActiveMissions() return 1 end
        function GetActiveMissionInfo(i) if i == 1 then return "Escort Duty", {}, 5, {} end end
    """)
    say(live, "CHAT_MSG_SECTORD_MISSION", line)
    say(live, "CHAT_MSG_SECTORD_MISSION", "300 credits deducted from your account.")
    assert pump(live, lambda: len(payloads(ingest, "crystals")) == 3, timers=True)
    got = [(p.get("reason"), p.get("mission")) for p in payloads(ingest, "crystals")]
    assert got == [(None, None), ("mission", "Escort Duty"), (None, None)]


def test_credits_given_away_are_a_donation(live, ingest):
    say(live, "CHAT_MSG_SECTORD", "Bob77 says 25000 credits is nothing")  # never read
    say(live, "CHAT_MSG_SECTORD", "25000 credits successfully transferred.")
    for _ in range(2):
        say(live, "CHAT_MSG_SECTORD_MISSION", "25000 credits deducted from your account.")
    assert pump(live, lambda: len(payloads(ingest, "crystals")) == 2, timers=True)
    given, spent = payloads(ingest, "crystals")
    assert given["reason"] == "donation" and "reason" not in spent
    assert "Bob77" not in json.dumps(ingest.lines)
