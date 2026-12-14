"""Tests for the VendettaTrade plugin, run outside the game.

The plugin runs in a real Lua 5.1 interpreter (lupa) with small stand-ins
for the game's API. TCPSocket is backed by a real socket, so /vtrade ping
is tested end to end against tools/listen.py.

Run:  pip install lupa pytest  &&  pytest plugins/tests
"""

from __future__ import annotations

import json
import os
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
PLUGIN = REPO / "plugins" / "VendettaTrade"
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

-- Game data for /vtrade dump: docked at Deneb Meditation, Deneb K-5, with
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
            return self.sock.send(
                data.encode("latin-1") if isinstance(data, str) else data
            )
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
        r, w, _ = select.select(
            [self.sock], [self.sock] if self.write_handler else [], [], 0.05
        )
        if w and self.write_handler:
            self.connecting = False
            self.write_handler()
        if r and self.read_handler and not self.closed:
            self.read_handler()
        return True


@pytest.fixture
def game(monkeypatch):
    monkeypatch.chdir(PLUGIN)  # dofile("json.lua") is relative to the plugin folder
    FakeTCPSocket.instances = []
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(GAME_STUBS)
    lua.globals().TCPSocket = FakeTCPSocket
    lua.execute((PLUGIN / "main.lua").read_text())
    return lua


def run(lua, *words):
    """Type /vtrade <words> and return the new chat lines."""
    before = len(lua.globals().chat)
    args = lua.table(*words) if words else None
    lua.globals().commands["vtrade"](None, args)
    chat = lua.globals().chat
    return [chat[i] for i in range(before + 1, len(chat) + 1)]


def all_chat(lua):
    chat = lua.globals().chat
    return [chat[i] for i in range(1, len(chat) + 1)]


def test_all_files_load(game):
    lines = run(game, "status")
    text = "\n".join(lines)
    assert "VendettaTrade 0.2.1" in text
    for name in ("json.lua", "net.lua", "probe.lua"):
        assert f"{name}: loaded" in text


def test_json_encoder(game):
    enc = game.eval("VendettaTrade.json.encode")
    assert enc(game.table(1, 2, 3)) == "[1,2,3]"
    assert enc(game.table_from({"b": 1, "a": True})) == '{"a":true,"b":1}'
    assert enc('he said "hi"\n\\') == r'"he said \"hi\"\n\\"'
    assert enc(game.eval("{}")) == "{}"
    assert enc(1.5) == "1.5"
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
    assert "2 more (use /vtrade dump all)" in text
    assert 'itemid=501 itemtype=9001 name="Ferric Ore" qty=5' in text
    assert "unitcost=12 GetInventoryItemUnitCost=12" in text
    assert '[2] "Food"' in text
    assert (
        "GetBestPriceInfoOfItem(501): 42, station 81501 = Deneb O-3 station 1" in text
    )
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
    game.execute(
        "function GetNumStationMerch() error('boom') end; GetStationName = nil"
    )
    text = "\n".join(run(game, "dump"))
    assert "GetNumStationMerch(): ERROR" in text
    assert "GetStationName(stationid): ERROR" in text
    assert "Desired items" in text  # the rest of the dump still ran


def test_dump_on_dock_only_in_debug(game):
    game.globals().fire("ENTERED_STATION")
    game.globals().fire_timers()
    assert not any("=== VendettaTrade dump" in line for line in all_chat(game))
    run(game, "set", "debug", "yes")
    game.globals().fire("ENTERED_STATION")
    game.globals().fire_timers()
    assert any("=== VendettaTrade dump" in line for line in all_chat(game))


def test_events_are_logged_and_saved(game):
    g = game.globals()
    run(game, "events", "on")
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)
    assert not any("event SYSTEM_BEST_PRICE" in line for line in all_chat(game))
    run(game, "events", "all")
    g.fire("SYSTEM_BEST_PRICE", 501, 42, 81501)
    assert any(
        'event SYSTEM_BEST_PRICE(501, 42, 81501) name="Ferric Ore" at Deneb O-3 station 1'
        in line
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


def test_idscan_finds_stations(game):
    g = game.globals()
    run(game, "idscan")
    for _ in range(5):
        g.fire_timers()
    text = "\n".join(all_chat(game))
    assert "Scan done: 2 stations in 2 systems." in text
    csv = game.eval("notes[4772]").splitlines()
    assert (
        csv[0]
        == "system_id,system_name,sector_id,grid,station_id,station_name,faction,sector_check"
    )
    assert '4,"Deneb",815,O-3,208641,"Ellias Stand",1,true' in csv
    assert '4,"Deneb",843,K-5,215809,"Deneb Meditation",1,true' in csv


@pytest.mark.parametrize("crlf", [False, True])
def test_cachetest_round_trip(game, crlf):
    game.globals().notes_crlf = crlf
    lines = run(game, "cachetest", "write", "16")
    text = "\n".join(lines)
    assert "Immediate read-back: OK" in text
    if crlf:
        assert "Windows line endings converted" in text
    assert "Cache read" in "\n".join(run(game, "cachetest", "read"))
    assert "OK:" in "\n".join(run(game, "cachetest", "read"))


def test_cachetest_detects_truncation(game):
    run(game, "cachetest", "write", "8")
    game.execute("notes[4770] = notes[4770]:sub(1, 767)")
    text = "\n".join(run(game, "cachetest", "read"))
    assert "DIFFERENT: got 767 bytes" in text
    assert "cut off" in text


def test_cachetest_rejects_bad_size(game):
    assert "[VendettaTrade] Size must be 1 to 8192 KB." in run(
        game, "cachetest", "write", "0"
    )


def test_set_validates_backend_settings(game):
    assert "[VendettaTrade] backend_port = 47701" in run(
        game, "set", "backend_port", "47701"
    )
    assert any(
        "Invalid value" in line for line in run(game, "set", "backend_port", "70000")
    )
    assert any(
        "Invalid value" in line
        for line in run(game, "set", "backend_host", "bad host;")
    )


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pump_until_done(lua, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline and lua.eval("VendettaTrade.ping_running"):
        busy = [s.pump() for s in FakeTCPSocket.instances]
        if not any(busy):
            lua.globals().fire_timers()  # nothing left to do: let the timeout fire
            time.sleep(0.01)


def test_ping_reaches_listener_and_gets_ack(game):
    port = free_port()
    ready = threading.Event()
    threading.Thread(
        target=listen.serve, args=("127.0.0.1", port, ready), daemon=True
    ).start()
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
