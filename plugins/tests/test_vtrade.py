"""Tests for the VendettaTrade plugin, run outside the game.

The plugin runs in a real Lua 5.1 interpreter (lupa) with small stand-ins
for the game's API. TCPSocket is backed by a real socket, so /vtrade ping
is tested end to end against tools/listen.py.

Run:  pip install lupa pytest  &&  pytest plugins/tests
"""

from __future__ import annotations

import contextlib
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
    lua.execute(f'ini["VendettaTrade.backend_port"] = "{port}"')
    if setup:
        lua.execute(setup)
    lua.execute((PLUGIN / "main.lua").read_text())
    return lua


@pytest.fixture
def game(monkeypatch):
    monkeypatch.chdir(PLUGIN)  # dofile("json.lua") is relative to the plugin folder
    # Nothing listens on this port, so the plugin's own connection attempt
    # at load fails quietly.
    return load_plugin(free_port(), 'ini["VendettaTrade.capture_enabled"] = "NO"')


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
    assert "VendettaTrade 0.3.0" in text
    for name in ("json.lua", "outbox.lua", "net.lua", "capture.lua", "probe.lua"):
        assert f"{name}: loaded" in text


def test_json_encoder(game):
    enc = game.eval("VendettaTrade.json.encode")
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
    assert "2 more (use /vtrade dump all)" in text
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


def test_set_validates_backend_settings(game):
    assert "[VendettaTrade] backend_port = 47701" in run(game, "set", "backend_port", "47701")
    assert any("Invalid value" in line for line in run(game, "set", "backend_port", "70000"))
    assert any("Invalid value" in line for line in run(game, "set", "backend_host", "bad host;"))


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
    from vtrade.models.messages import parse_message
except ImportError:  # the back end's dependencies are not installed
    parse_message = None


class FakeIngest:
    """A back end that records every line and replies like ingest.

    mode: "ack" (default), "nack", "silent" (no replies).
    """

    def __init__(self, mode: str = "ack") -> None:
        self.mode = mode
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
                    if self.mode == "ack":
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
    return lua.eval("VendettaTrade.outbox.Count()")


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
    assert pump(lua, lambda: lua.eval("VendettaTrade.net.client.state") == "connected")
    assert pump(lua, lambda: ingest.types() == ["hello"])
    return lua


def test_hello_on_connect_lists_systems(live, ingest):
    hello = ingest.lines[0]
    assert hello["payload"]["plugin_version"] == "0.3.0"
    assert hello["payload"]["systems"] == [
        {"system_id": 4, "name": "Deneb"},
        {"system_id": 5, "name": "Eo"},
    ]
    assert hello["char"] == "Tester" and hello["v"] == 1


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
    assert pump(live, lambda: len(ingest.lines) == 3)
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
    assert live.eval("VendettaTrade.net.client.state") == "off"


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
    assert pump(lua, lambda: lua.eval("VendettaTrade.net.client.state") == "waiting")
    assert outbox_count(lua) == 3
    warnings = [line for line in all_chat(lua) if "Back end not reachable" in line]
    assert len(warnings) == 1 and "3 waiting" in warnings[0]
    # More failed retries do not add chat lines.
    for _ in range(3):
        g.fire_timers()
        pump(lua, lambda: lua.eval("VendettaTrade.net.client.state") == "waiting")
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
    assert game.eval("VendettaTrade.outbox.Load('Other')") == 0
    ob = game.eval("VendettaTrade.outbox")
    for i in range(5001):
        ob.Add(f'{{"char":"T","id":"t-{i}"}}')
    assert outbox_count(game) == 5000
    assert game.eval("VendettaTrade.outbox.Entries()[1].id") == "t-1"
    warnings = [line for line in all_chat(game) if "were dropped" in line]
    assert len(warnings) == 1
    assert "dropped because the outbox was full: 1" in "\n".join(run(game, "status"))


def test_connect_and_disconnect_commands(live, ingest):
    assert "Disconnected." in "\n".join(run(live, "disconnect"))
    assert live.eval("VendettaTrade.net.client.state") == "off"
    live.globals().fire("ENTERED_STATION")
    live.globals().fire_timers()
    assert outbox_count(live) == 2  # kept, not sent
    run(live, "connect")
    assert pump(live, lambda: outbox_count(live) == 0)
    assert ingest.connections == 2
