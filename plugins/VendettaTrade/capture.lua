--[[
  VendettaTrade - capture (Phase 1): turns game events into protocol v1
  messages (docs/protocol.md) and adds them to the outbox.

  Phase 1 messages:
    hello             on every connect (built here, sent by net.lua)
    docked            ENTERED_STATION
    station_snapshot  ENTERED_STATION, and again on STATION_UPDATE_PRICE
    sector_changed    SECTOR_CHANGED

  What the game's calls return is in docs/api-findings.md. Nothing here may
  raise an error into the game: every read is wrapped in pcall, and a failed
  read leaves the field out.
]]

local VT = VendettaTrade

local capture = {
	seq = 0,
	session = nil,
	last_sector = nil,
	sent = {}, -- count per message type, for /vtrade status
}

-- Calls fn(...) and returns its first result, or nil if it fails.
local function get(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, v = pcall(fn, ...)
	if ok then return v end
	return nil
end

local function now()
	return get(os.time) or 0
end

local function char_name()
	local name = get(GetPlayerName)
	if type(name) == "string" and name ~= "" then return name end
	return nil
end
capture.CharName = char_name

-- Message IDs are <session>-<sequence>. The session part is new every time
-- the plugin loads, so IDs never repeat across reloads.
local function session_id()
	if capture.session then return capture.session end
	local seed = tostring(char_name() or "?") .. ":" .. tostring(now()) .. ":" ..
		tostring(get(os.clock) or 0) .. ":" .. tostring(math.random(1, 1000000000))
	-- GUESS: SHA1(str) returns a hex string (Vendetta Lua wiki); fall back
	-- to time and a random number when it is missing.
	local h = get(SHA1, seed)
	if type(h) == "string" and #h >= 12 then
		capture.session = h:sub(1, 12):lower():gsub("[^%w]", "x")
	else
		capture.session = string.format("%x%06x", now(), math.random(0, 0xffffff))
	end
	return capture.session
end

local function envelope(msg_type, payload)
	capture.seq = capture.seq + 1
	return {
		v = 1,
		id = session_id() .. "-" .. capture.seq,
		type = msg_type,
		ts = now(),
		char = char_name() or "unknown",
		plugin = VT.version,
		payload = payload,
	}
end

-- Encodes a message and adds it to the outbox. Returns the line.
local function emit(msg_type, payload)
	if VT.settings.capture_enabled ~= "YES" then return nil end
	local line = VT.json.encode(envelope(msg_type, payload))
	VT.outbox.Add(line)
	capture.sent[msg_type] = (capture.sent[msg_type] or 0) + 1
	return line
end
capture.Emit = emit

-- hello -------------------------------------------------------------------

-- The game's SystemNames table maps IDs to names and names to IDs; send
-- the ID-to-name half so ingest can check the seed list's system IDs.
local function system_list()
	local list = {}
	if type(SystemNames) ~= "table" then return list end
	for k, v in pairs(SystemNames) do
		if type(k) == "number" and type(v) == "string" then
			list[#list + 1] = { system_id = k, name = v }
		end
	end
	table.sort(list, function(a, b) return a.system_id < b.system_id end)
	return list
end

-- Built fresh on each connect and not kept in the outbox.
function capture.BuildHello()
	return VT.json.encode(envelope("hello", {
		plugin_version = VT.version,
		systems = system_list(),
	}))
end

-- docked and station_snapshot ---------------------------------------------

function capture.Docked()
	local station = get(GetCurrentStationID)
	if not station then return nil end
	local sector = get(GetSectorIDOfStation, station) or get(GetCurrentSectorid)
	return emit("docked", {
		station_id = station,
		station_name = get(GetStationName, station) or ("Station " .. station),
		sector_id = sector,
		system_id = get(GetSystemID, sector) or get(GetCurrentSystemid),
		faction = get(GetStationFaction, station),
		station_type = get(GetCurrentStationType),
		credits = get(GetMoney),
		ship = get(GetActiveShipName),
		cargo_max = get(GetActiveShipMaxCargo),
		cargo_used = get(GetActiveShipCargoCount),
	})
end

local function merch_list()
	local list = {}
	local n = get(GetNumStationMerch) or 0
	for i = 1, n do
		local info = get(GetStationMerchInfo, i)
		-- Only commodities: ships and weapons are in the same list.
		if type(info) == "table" and info.type == "commodities" and info.itemid and info.price then
			list[#list + 1] = {
				item_type_id = info.itemid,
				name = info.name,
				buy_price = info.price,
				volume = info.volume,
				mass = info.mass,
				sortgroup = info.sortgroup,
			}
		end
	end
	return list
end

local function sellable_list()
	local list = {}
	local ok = pcall(function()
		for id, info in StationSellableInventoryPairs() do
			-- GUESS: sellable info.type uses the same names as merch
			-- ("commodities"). Items without a type are kept.
			if type(info) == "table" and info.itemtype and info.price
				and (info.type == nil or info.type == "commodities") then
				list[#list + 1] = {
					inventory_id = id,
					item_type_id = info.itemtype,
					name = info.name or get(GetInventoryItemName, id),
					sell_price = info.price,
					quantity = get(GetInventoryItemQuantity, id),
					location = get(GetInventoryItemLocation, id),
					unit_cost = info.unitcost,
				}
			end
		end
	end)
	if not ok then return {} end
	return list
end

local function desired_list()
	local list = {}
	local n = get(GetNumStationDesiredItems) or 0
	for i = 1, n do
		local name = get(GetStationDesiredItem, i)
		if type(name) == "string" then list[#list + 1] = name end
	end
	return list
end

function capture.Snapshot(reason)
	local station = get(GetCurrentStationID)
	if not station then return nil end
	return emit("station_snapshot", {
		station_id = station,
		reason = reason or "dock",
		merch = merch_list(),
		sellable = sellable_list(),
		desired = desired_list(),
	})
end

-- sector_changed ----------------------------------------------------------

function capture.SectorChanged(sector)
	sector = sector or get(GetCurrentSectorid)
	if not sector then return nil end
	local from = capture.last_sector
	capture.last_sector = sector
	if from == sector then return nil end
	return emit("sector_changed", {
		from_sector_id = from,
		to_sector_id = sector,
		system_id = get(GetSystemID, sector) or get(GetCurrentSystemid),
		-- GUESS: GetSectorMonitoredStatus(sectorid) per the wiki; not yet
		-- checked in game. Left out if it fails.
		monitored_status = get(GetSectorMonitoredStatus, sector),
	})
end

-- Events ------------------------------------------------------------------

capture.listener = {}

function capture.listener:OnEvent(event, a)
	local ok, err = pcall(function()
		if event == "ENTERED_STATION" then
			-- Confirmed in Phase 0: the market is ready when this fires.
			capture.Docked()
			capture.Snapshot("dock")
		elseif event == "STATION_UPDATE_PRICE" then
			capture.Snapshot("price_update")
		elseif event == "SECTOR_CHANGED" then
			capture.SectorChanged(tonumber(a))
		end
	end)
	if not ok and VT.settings.debug == "YES" then
		print("[VendettaTrade] capture error in " .. tostring(event) .. ": " .. tostring(err))
	end
end

function capture.RegisterEvents()
	for _, name in ipairs({ "ENTERED_STATION", "STATION_UPDATE_PRICE", "SECTOR_CHANGED" }) do
		RegisterEvent(capture.listener, name)
	end
end

-- Called when the player enters the game (or the plugin reloads in game).
function capture.Start()
	capture.last_sector = get(GetCurrentSectorid)
end

VT.capture = capture
