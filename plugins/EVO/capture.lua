--[[
  EVO - capture: turns game events into protocol v1 messages
  (docs/protocol.md) and adds them to the outbox.

  Phase 1 messages:
    hello             on every connect (built here, sent by net.lua)
    docked            ENTERED_STATION
    station_snapshot  ENTERED_STATION, and again on STATION_UPDATE_PRICE
                      (reason "price_update"; decision 0011)
    sector_changed    SECTOR_CHANGED

  Phase 2 messages (0.4.0, fixed in 0.4.1):
    inventory_snapshot  entering the game, ENTERED_STATION, /evo sync
    transaction         TRANSACTION_COMPLETED with a change in credits,
                        described by the INVENTORY_* event before it
    best_price          SYSTEM_BEST_PRICE, only when a price or station changes;
                        since 0.8.0 the universe-wide best price as well (#39)

  Phase 4 message (0.8.0, protocol v3):
    crystals            the game's "added to your account" and "deducted from
                        your account" lines: crystals (#41) and, since
                        0.11.0, credits alone (#63)

  Phase 5 message (0.12.0, protocol v4):
    character           licences, standings and achievements: entering the game,
                        ENTERED_STATION, and PLAYER_UPDATE_FACTIONSTANDINGS
                        while docked; only when something changed
  Phase 5 messages (0.13.0, protocol v4), on ENTERED_STATION, and since 0.14.0
  when entering the game docked:
    station_info        ships and equipment a fixed station sells, with prices
                        and requirements
    item_details        texts of everything on sale, once per item and session

  mission_board, the station's missions (0.16.0), is in missions.lua.

  What the game's calls return is in docs/api-findings.md. Nothing here may
  raise an error into the game: every read is wrapped in pcall, and a failed
  read leaves the field out.
]]

local EVO = EVO

local capture = {
	seq = 0,
	session = nil,
	last_sector = nil,
	sent = {}, -- count per message type, for /evo status
	-- What the plugin knows about the player's own items, by inventory ID.
	-- Inventory IDs belong to one stack of goods (api-findings pattern 4).
	item_type = {}, -- inventory ID -> item type ID (the merch itemid)
	quantity = {},  -- inventory ID -> last quantity seen
	unit_cost = {}, -- inventory ID -> price paid per unit
	item_name = {}, -- inventory ID -> name, kept after the item is gone
	class = {},     -- inventory ID -> item class: 1 a ship, 2 equipment (pattern 22)
	money = nil,    -- credits after the last trade or dock
	pending = {},   -- quantity changes since the last TRANSACTION_COMPLETED
	gear = {},      -- ships and equipment that came or went since then
	unclaimed = {}, -- payments told in chat since then: { credits, at }
	CLAIM_SECONDS = 10, -- the back end's PAYMENT_WINDOW
	detailed = {},  -- item type ID -> true once item_details told of it
	best = {},      -- scope .. inventory ID -> "price@station" last sent
}

-- Calls fn(...) and returns its first result, or nil if it fails.
local function get(fn, ...)
	if type(fn) ~= "function" then return nil end
	local ok, v = pcall(fn, ...)
	if ok then return v end
	return nil
end

-- What the player is docked at: { id, kind, ship_type }, or nil in space.
-- GetStationType() is nil at a fixed station and names the ship ("trident")
-- in a capital ship, whose ID does not follow the station ID formula
-- (api-findings pattern 17, #42). kind is left out when the call is missing
-- or fails; ingest then judges by the ID.
local function dock()
	local id = get(GetCurrentStationID)
	if not id or id == 0 then return nil end
	if type(GetStationType) ~= "function" then return { id = id } end
	local ok, ship_type = pcall(GetStationType)
	if not ok then return { id = id } end
	if ship_type == nil then return { id = id, kind = "station" } end
	return { id = id, kind = "capship", ship_type = tostring(ship_type) }
end

-- The ID of the fixed station the player is docked at; nil in a capital ship.
local function fixed_station()
	local at = dock()
	if at and at.kind ~= "capship" then return at.id end
	return nil
end

capture.FixedStation = fixed_station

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

local function envelope(msg_type, payload, version, at)
	capture.seq = capture.seq + 1
	return {
		v = version or 1,
		id = session_id() .. "-" .. capture.seq,
		type = msg_type,
		ts = at or now(),
		char = char_name() or "unknown",
		plugin = EVO.version,
		payload = payload,
	}
end

-- Encodes a message and adds it to the outbox. Returns the line. at is the
-- time it happened, when that is not now.
local function emit(msg_type, payload, version, at)
	if EVO.settings.capture_enabled ~= "YES" then return nil end
	local line = EVO.json.encode(envelope(msg_type, payload, version, at))
	EVO.outbox.Add(line)
	capture.sent[msg_type] = (capture.sent[msg_type] or 0) + 1
	return line
end
capture.Emit = emit
capture.Envelope = envelope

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

-- The numbers in the game's FactionName table (api-findings pattern 23). 0 is
-- "Unaligned", and numbers above 100 are not factions.
local function faction_ids()
	local list = {}
	if type(FactionName) ~= "table" then return list end
	pcall(function()
		for id in pairs(FactionName) do
			if type(id) == "number" and id >= 1 and id <= 100 then list[#list + 1] = id end
		end
	end)
	table.sort(list)
	return list
end

local function text(v)
	if type(v) == "string" and v ~= "" then return v end
	return nil
end

local function number(v)
	if type(v) == "number" then return v end
	return nil
end

local function faction_list()
	local list = {}
	local full = type(FactionNameFull) == "table" and FactionNameFull or {}
	for _, id in ipairs(faction_ids()) do
		local name = text(FactionName[id])
		if name then
			list[#list + 1] = {
				faction_id = id,
				name = name,
				full_name = text(full[id]),
				description = text(get(GetFactionInfo, id)),
			}
		end
	end
	return list
end

-- Built fresh on each connect and not kept in the outbox.
function capture.BuildHello()
	-- This may be another back end than before, or an updated one that now
	-- accepts the character message: let the next docking send it again.
	capture.character_sent = nil
	return EVO.json.encode(envelope("hello", {
		plugin_version = EVO.version,
		systems = system_list(),
		factions = faction_list(),
	}))
end

-- docked and station_snapshot ---------------------------------------------

function capture.Docked()
	local at = dock()
	if not at then return nil end
	local station, capship = at.id, at.kind == "capship"
	-- A capital ship's ID says nothing about where it is or what it is called:
	-- take the sector you are in, and the name the game gives without an ID.
	local sector = not capship and get(GetSectorIDOfStation, station) or get(GetCurrentSectorid)
	local name
	if capship then
		name = get(GetStationName) or "Capital ship"
	else
		name = get(GetStationName, station) or ("Station " .. station)
	end
	local dynamic
	if not capship then dynamic = get(IsDynamicEconomyStation) end
	if type(dynamic) ~= "boolean" then dynamic = nil end
	return emit("docked", {
		station_id = station,
		station_name = name,
		dock_kind = at.kind,
		ship_type = at.ship_type,
		dynamic_economy = dynamic,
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
			if type(info) == "table" and info.itemtype then
				-- Remember the link from inventory ID to item type, for
				-- transaction and best_price messages.
				capture.item_type[id] = info.itemtype
				if info.name then capture.item_name[id] = info.name end
				if info.unitcost then capture.unit_cost[id] = info.unitcost end
				capture.quantity[id] = get(GetInventoryItemQuantity, id) or capture.quantity[id]
			end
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
	local at = dock()
	if not at then return nil end
	return emit("station_snapshot", {
		station_id = at.id,
		dock_kind = at.kind,
		reason = reason or "dock",
		merch = merch_list(),
		sellable = sellable_list(),
		desired = desired_list(),
	})
end

-- station_info and item_details -------------------------------------------

capture.DETAILS_PER_MESSAGE = 20 -- about 20 kB; a station sells about 130 things

-- A text of the game without colour codes and bytes that are not plain text,
-- which JSON could not carry. Line breaks stay: they separate the statistics.
local function clean(v)
	v = text(v)
	return v and text((EVO.Plain(v):gsub("[^\n\32-\126]", "")))
end

capture.Clean = clean

-- The five licence levels an item needs, 0 for none (the game says "-").
local function needed_levels(info)
	if type(info.neededlevels) ~= "table" then return nil end
	local list = {}
	for i = 1, 5 do list[i] = tonumber(info.neededlevels[i]) or 0 end
	return list
end

-- Everything on sale here, goods included. fn(info) is called for each.
local function each_merch(fn)
	for i = 1, get(GetNumStationMerch) or 0 do
		local info = get(GetStationMerchInfo, i)
		if type(info) == "table" and number(info.itemid) and text(info.name) and text(info.type) then
			fn(info)
		end
	end
end

-- The ships and equipment on sale. Not sent in a capital ship, which moves,
-- and not without any: the list may not have been ready.
function capture.StationInfo()
	local station = fixed_station()
	if not station then return nil end
	local gear = {}
	each_merch(function(info)
		if info.type ~= "commodities" and number(info.price) then
			gear[#gear + 1] = {
				item_type_id = info.itemid,
				name = info.name,
				kind = info.type,
				buy_price = info.price,
				buy_crystals = number(info.price2),
				locally_produced = info.locallyproduced == true,
				needed_levels = needed_levels(info),
				prereqs = type(info.prereqs) == "table" and info.prereqs or nil,
				-- 12 a mission, 14 standing (api-findings pattern 21).
				cannot_buy_reason = number(info.cannotbuyreason) or 0,
			}
		end
	end)
	if #gear == 0 then return nil end
	return emit("station_info", { station_id = station, gear = gear }, 4)
end

-- The texts and statistics of what is on sale, for the items not told of yet.
function capture.ItemDetails()
	local batch, ids, sent = {}, {}, 0
	local function flush()
		if #batch == 0 then return end
		if emit("item_details", { items = batch }, 4) then
			for _, id in ipairs(ids) do capture.detailed[id] = true end
			sent = sent + #batch
		end
		batch, ids = {}, {}
	end
	each_merch(function(info)
		local extended, long = clean(info.extendeddesc), clean(info.longdesc)
		if capture.detailed[info.itemid] or not (extended or long) then return end
		ids[#ids + 1] = info.itemid
		batch[#batch + 1] = {
			item_type_id = info.itemid,
			name = info.name,
			kind = info.type,
			sortgroup = text(info.sortgroup),
			desc = clean(info.desc),
			extendeddesc = extended,
			longdesc = long,
			volume = number(info.volume),
			mass = number(info.mass),
			icon = text(info.icon),
		}
		if #batch >= capture.DETAILS_PER_MESSAGE then flush() end
	end)
	flush()
	return sent
end

-- character ---------------------------------------------------------------

-- The five licences by number: combat, light weapons, heavy weapons, trade,
-- mining (api-findings pattern 24). The second result is all experience added
-- up. xp_level is what the current level took, so progress can be shown.
local function licence_list()
	local list, total = {}, 0
	for id = 1, 5 do
		local level = number(get(GetLicenseLevel, id))
		if level then
			local xp, xp_next
			pcall(function() xp, xp_next = GetSkillLevel(id) end)
			xp, xp_next = number(xp), number(xp_next)
			total = total + (xp or 0)
			list[#list + 1] = {
				licence = id,
				level = level,
				xp = xp,
				xp_level = level > 0 and number(get(GetLicenseRequirement, level)) or 0,
				xp_next = xp_next,
			}
		end
	end
	return list, total
end

local function standing_list()
	local list = {}
	for _, id in ipairs(faction_ids()) do
		local standing = number(get(GetPlayerFactionStanding, id))
		if standing then
			list[#list + 1] = {
				faction_id = id,
				standing = standing,
				word = text(get(factionfriendlyness, standing)), -- "Admire"
			}
		end
	end
	return list
end

local function achievement_list()
	local list = {}
	local id = get(GetCharacterID) -- needed by the calls, never sent
	local n = id and number(get(GetNumAccomplishments, id)) or 0
	for i = 1, math.min(n, 500) do
		local kind, level
		pcall(function() kind, level = GetAccomplishmentType(i, id) end)
		if number(kind) and number(level) then
			local progress, goal
			pcall(function() progress, goal = GetAccomplishmentLevels(i) end)
			list[#list + 1] = {
				type = kind,
				level = level,
				name = text(get(GetAccomplishmentName, kind, level)),
				title = text(get(GetAccomplishmentTitle, kind, level)),
				category = text(get(GetAccomplishmentCategory, kind, level)),
				progress = number(progress),
				goal = number(goal),
			}
		end
	end
	return list
end

-- Sends the character's licences, standings and achievements when they differ
-- from the last ones sent. at_login: GUESS, the game may not have them yet when
-- PLAYER_ENTERED_GAME fires, so nothing is sent while there is no experience
-- at all; docking sends them in any case.
function capture.Character(at_login)
	local licences, xp = licence_list()
	local standings = standing_list()
	if #licences == 0 and #standings == 0 then return nil end
	if at_login and xp == 0 then return nil end
	local payload = {
		faction_id = number(get(GetPlayerFaction)),
		licences = licences,
		standings = standings,
		achievements = achievement_list(),
	}
	local key = tostring(char_name()) .. EVO.json.encode(payload)
	if key == capture.character_sent then return nil end
	local line = emit("character", payload, 4)
	if line then capture.character_sent = key end
	return line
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

-- inventory_snapshot ------------------------------------------------------

-- Reads one item with the calls confirmed in Phase 0, and remembers it.
local function read_item(id)
	local name = get(GetInventoryItemName, id)
	local qty = get(GetInventoryItemQuantity, id)
	local cost = get(GetInventoryItemUnitCost, id)
	-- Confirmed in Phase 2 (0.4.0 dump): GetInventoryItemType(id) is the
	-- item type ID, the same as the merch itemid and the sellable itemtype.
	local item_type = get(GetInventoryItemType, id) or capture.item_type[id]
	if name then capture.item_name[id] = name end
	if item_type then capture.item_type[id] = item_type end
	capture.class[id] = get(GetInventoryItemClassType, id) or capture.class[id]
	capture.quantity[id] = qty
	capture.unit_cost[id] = cost
	return {
		inventory_id = id,
		item_type_id = item_type,
		name = name,
		quantity = qty,
		location = get(GetInventoryItemLocation, id),
		unit_cost = cost,
	}
end

-- Every item the player owns, in the ship and at every station.
-- Returns the line, or nil when the game gave no inventory.
function capture.Inventory(reason)
	if type(PlayerInventoryPairs) ~= "function" then return nil end
	local items = {}
	local ok = pcall(function()
		-- Confirmed in Phase 2: PlayerInventoryPairs() iterates
		-- (itemid, number), not (itemid, iteminfo) as the wiki says, so
		-- every field is read with the GetInventoryItem* calls.
		for id in PlayerInventoryPairs() do
			if type(id) == "number" then
				items[#items + 1] = read_item(id)
			end
		end
	end)
	if not ok then return nil end
	capture.InventoryCount = #items
	return emit("inventory_snapshot", { reason = reason or "sync", items = items })
end

-- transaction ---------------------------------------------------------------

-- The item type of one of the player's items: learned from the sellable
-- list (confirmed in round 2) or from GetInventoryItemType (Phase 2).
local function type_of(id)
	if capture.item_type[id] then return capture.item_type[id] end
	local t = get(GetInventoryItemType, id)
	if t then capture.item_type[id] = t end
	return t
end

-- Notes a ship or equipment that came (added) or went. A ship comes with its
-- engine, and may have no quantity (api-findings pattern 25).
local function note_gear(id, added)
	local class = capture.class[id] or get(GetInventoryItemClassType, id)
	capture.class[id] = class
	if class ~= 1 and class ~= 2 then return end
	capture.item_name[id] = get(GetInventoryItemName, id) or capture.item_name[id]
	capture.gear[#capture.gear + 1] = {
		id = id,
		ship = class == 1,
		added = added,
		unit_cost = capture.unit_cost[id],
	}
end

-- INVENTORY_ADD / UPDATE / REMOVE: note how the quantity changed. The trade
-- itself is only known when TRANSACTION_COMPLETED shows the credits moved
-- (api-findings pattern 8).
function capture.InventoryChanged(event, id)
	if type(id) ~= "number" then return end
	local before = capture.quantity[id]
	local after
	if event == "INVENTORY_ADD" then
		before = 0
		after = get(GetInventoryItemQuantity, id)
	elseif event == "INVENTORY_REMOVE" then
		after = 0
	else
		after = get(GetInventoryItemQuantity, id)
	end
	if event ~= "INVENTORY_UPDATE" then
		note_gear(id, event == "INVENTORY_ADD")
	elseif before and after and before ~= after then
		note_gear(id, after > before)
	end
	if after == nil or before == after then return end -- e.g. the ship (no quantity change)
	local name = get(GetInventoryItemName, id) or capture.item_name[id]
	if name then capture.item_name[id] = name end
	capture.pending[#capture.pending + 1] = {
		id = id,
		before = before,
		after = after,
		unit_cost = capture.unit_cost[id], -- what was paid, before a sale
	}
	if event == "INVENTORY_REMOVE" then
		capture.quantity[id] = nil
	else
		capture.quantity[id] = after
		capture.unit_cost[id] = get(GetInventoryItemUnitCost, id) or capture.unit_cost[id]
	end
end

-- TRANSACTION_COMPLETED: if credits changed, send one transaction message.
-- It also fires when nothing was traded, with no change in credits.
function capture.TransactionCompleted()
	local money = get(GetMoney)
	local last = capture.money
	local pending = capture.pending
	local gear = capture.gear
	capture.pending = {}
	capture.gear = {}
	if type(money) ~= "number" then return nil end
	capture.money = money
	if type(last) ~= "number" then return nil end
	-- Payments the game gave no transaction for are in the ledger already, so
	-- leave them out of this trade's change. Recent ones may be this very
	-- transaction; the back end matches those.
	for _, p in ipairs(capture.unclaimed) do
		if now() - p.at > capture.CLAIM_SECONDS then last = last + p.credits end
	end
	capture.unclaimed = {}
	if money == last then return nil end
	local change = money - last
	local payload = {
		kind = "other",
		credits_change = change,
		credits_after = money,
		station_id = fixed_station(),
		sector_id = get(GetCurrentSectorid),
	}
	-- One stack changed: that is the trade. Anything else stays "other".
	if #pending == 1 then
		local p = pending[1]
		payload.inventory_id = p.id
		payload.item_type_id = type_of(p.id)
		payload.item_name = capture.item_name[p.id]
		if p.before then
			local moved = p.after - p.before
			if moved > 0 and change < 0 then
				payload.kind = "buy"
			elseif moved < 0 and change > 0 then
				payload.kind = "sell"
				payload.unit_cost = p.unit_cost
			end
			if payload.kind ~= "other" then
				payload.quantity = math.abs(moved)
				payload.unit_price = math.floor(math.abs(change) / payload.quantity + 0.5)
			end
		end
	end
	-- Ships and equipment: what came was bought, what went was sold. A ship
	-- trades together with its engine and parts, so the ship is the item.
	local ships = {}
	for _, g in ipairs(gear) do
		if g.added == (change < 0) then
			payload.category = "ships"
			if g.ship then ships[#ships + 1] = g end
		end
	end
	if #ships == 1 then
		local ship = ships[1]
		payload.kind = ship.added and "buy" or "sell"
		payload.inventory_id = ship.id
		payload.item_type_id = type_of(ship.id)
		payload.item_name = capture.item_name[ship.id]
		payload.quantity = 1
		payload.unit_price = math.abs(change)
		payload.unit_cost = nil
		if not ship.added then payload.unit_cost = ship.unit_cost end
	end
	return emit("transaction", payload)
end

-- best_price ----------------------------------------------------------------

-- SYSTEM_BEST_PRICE(inventory id, price, location): the best price in this
-- system for an item in the ship. location is sectorid * 100 + n
-- (api-findings pattern 3); station IDs are sectorid * 256 + n.
-- price is for the whole stack, not one unit (confirmed in the 0.4.1
-- recheck: 10 XiRite Alloy reported 1070, 107 each). The stack's quantity
-- is sent too, and ingest works out the price per unit.
local function send_best(scope, id, price, location)
	if type(id) ~= "number" or type(price) ~= "number" or type(location) ~= "number" then
		return nil
	end
	local station = math.floor(location / 100) * 256 + location % 100
	local key = price .. "@" .. station
	if capture.best[scope .. id] == key then return nil end -- the same as last time
	capture.best[scope .. id] = key
	local name = get(GetInventoryItemName, id) or capture.item_name[id]
	if name then capture.item_name[id] = name end
	return emit("best_price", {
		scope = scope,
		price = price,
		quantity = get(GetInventoryItemQuantity, id),
		station_id = station,
		location_id = location,
		inventory_id = id,
		item_type_id = type_of(id),
		item_name = name,
		-- The universe's best station is usually in another system; ingest
		-- works that out from the station.
		system_id = scope == "system" and get(GetCurrentSystemid) or nil,
	})
end

function capture.BestPrice(id, price, location)
	local line = send_best("system", id, price, location)
	-- GetBestPriceInfoOfItem returns this system's best price and place, then
	-- the whole universe's (confirmed in the 0.7.1 probe).
	-- The universe's price is for the whole stack too, like the system's
	-- (confirmed in 0.8.0).
	pcall(function()
		local _, _, best, where = GetBestPriceInfoOfItem(id)
		if best ~= price or where ~= location then
			send_best("universe", id, best, where)
		end
	end)
	return line
end

-- crystals and credits paid ---------------------------------------------------

-- Crystals come and go only as messages (all seen in game, 2026-12-23). One
-- payment of credits and crystals gives, in the same second:
--   CHAT_MSG_SECTORD_MISSION  9816 credits added to your account.
--   CHAT_MSG_SECTORD_MISSION  2<gem> added to your account.
--   CHAT_MSG_SERVER           9,816c + 2<gem> added to your account.
-- A purchase gives only the first two, with "deducted from". <gem> is the
-- byte 128, drawn as a picture. Player chat has other events and is never read.
--
-- Credits alone give the first line, and the last when added. The game sends no
-- TRANSACTION_COMPLETED for them in space or while docking (#63), so they are
-- sent too, with crystals_change 0. At a station most have a transaction of
-- their own: the back end matches the two and counts the credits once.
capture.CHAT_EVENTS = { "CHAT_MSG_SECTORD_MISSION", "CHAT_MSG_SERVER" }
local GEM = "\128"

-- The text of a chat event: a string, or a table with the text in msg. The
-- second result says where it was found, for /evod probe.
function capture.ChatText(...)
	for i = 1, select("#", ...) do
		local v = select(i, ...)
		if type(v) == "string" then return v, "argument " .. i end
		if type(v) == "table" and type(v.msg) == "string" then
			return v.msg, "argument " .. i .. " .msg"
		end
	end
	return nil
end

-- Bytes that are not plain text (the gem) as \ddd, so they can be stored.
function capture.Printable(text)
	return (text:gsub("[^\32-\126]", function(c) return string.format("\\%03d", c:byte()) end))
end

local function amount(text)
	return text and tonumber((text:gsub(",", ""))) or 0
end

-- The credits and crystals in a payment line, negative when deducted:
--   "9,816c + 2<gem> added to your account." -> 9816, 2
--   "9816 credits added to your account."    -> 9816, 0
--   "3<gem> deducted from your account."     -> 0, -3
-- Only a number right before the gem counts as crystals. Returns nil for any
-- other text, also a mission's closing message that repeats its payment inside.
function capture.ParsePayment(text)
	text = EVO.Plain(text)
	if not text:match("^[%*%s]*%d") or text:find("\n") then return nil end
	local sign = 1
	local paid = text:match("^(.-) added to your account")
	if not paid then
		sign = -1
		paid = text:match("^(.-) deducted from your account")
	end
	if not paid then return nil end
	local crystals = amount(paid:match("(%d[%d,]*)" .. GEM))
	local credits = amount(paid:match("(%d[%d,]*)c") or paid:match("(%d[%d,]*) credits"))
	return sign * credits, sign * crystals
end

capture.HOLD_MS = 1500 -- how long a "credits" line waits for a gem line
capture.held = nil      -- that line, while it waits
capture.told_once = {}  -- payments one event has told and the other may repeat

-- True when another event already told of the same amount in the last two
-- seconds. what is a text such as "crystals 2" or "credits 9816". Each payment
-- is matched once, so two equal rewards both count.
local function repeated(event, what, at)
	local waiting, found = {}, false
	for _, p in ipairs(capture.told_once) do
		if not found and p.event ~= event and p.what == what and at - p.at <= 2 then
			found = true
		elseif at - p.at <= 2 then
			waiting[#waiting + 1] = p
		end
	end
	if not found then waiting[#waiting + 1] = { event = event, what = what, at = at } end
	capture.told_once = waiting
	return found
end

-- Remembers credits that TRANSACTION_COMPLETED has not shown yet. When it came
-- first, the credits are what they were after it.
local function note_credits(credits, at)
	if credits == 0 or get(GetMoney) == capture.money then return end
	capture.unclaimed[#capture.unclaimed + 1] = { credits = credits, at = at }
end

-- What a payment is for, when the game's state tells it (the line never does):
-- "donation" right after /givemoney, "mission" for credits received while a
-- mission runs, with its name. A mission leaves the list some seconds after its
-- payout (api-findings pattern 27). Credits from a sale get "mission" too; the
-- back end finds the sale by its transaction, which wins.
local function reason_of(credits)
	local given = capture.given
	if given and credits == -given.credits and now() - given.at <= 3 then
		capture.given = nil
		return "donation"
	end
	if credits > 0 and (tonumber(get(GetNumActiveMissions)) or 0) > 0 then
		-- GUESS: with several missions the first one is named.
		local name = get(GetActiveMissionInfo, 1)
		return "mission", type(name) == "string" and name or nil
	end
	return nil
end

local function payment(event, credits, crystals, text)
	local reason, mission = reason_of(credits)
	return {
		reason = reason,
		mission = mission,
		crystals_change = crystals,
		credits_change = credits,
		station_id = fixed_station(),
		sector_id = get(GetCurrentSectorid),
		event = event,
		text = capture.Printable(EVO.Plain(text)),
	}
end

-- Sends the credits line that was waiting: no crystals came with it.
local function release()
	local held = capture.held
	capture.held = nil
	if not held then return nil end
	return emit("crystals", held.payload, 3, held.at)
end

-- Keeps a credits line until the next line, or for HOLD_MS, to see whether
-- crystals of the same payment follow.
local function hold(event, credits, text, at)
	local held = { event = event, credits = credits, at = at, payload = payment(event, credits, 0, text) }
	capture.held = held
	local ok = pcall(function()
		local timer = Timer()
		held.timer = timer -- kept, so it is not collected before it fires
		timer:SetTimeout(capture.HOLD_MS, function()
			if capture.held == held then pcall(release) end
		end)
	end)
	if not ok then release() end
end

-- /givemoney: the game confirms it with "25000 credits successfully
-- transferred." and then sends the usual deduction line. Only the amount is
-- kept; who received it is in another event, which is never read. How the game
-- words credits received from a player is not known yet.
function capture.Transferred(...)
	local text = capture.ChatText(...)
	local credits = text and EVO.Plain(text):match("^[%*%s]*(%d[%d,]*) credits successfully transferred")
	if credits then capture.given = { credits = amount(credits), at = now() } end
end

function capture.GameMessage(event, ...)
	local text = capture.ChatText(...)
	if not text then return nil end
	local credits, crystals = capture.ParsePayment(text)
	if not credits then return nil end
	local at = now()
	if crystals == 0 then
		if credits == 0 then return nil end
		if repeated(event, "credits " .. credits, at) then return nil end
		release()
		note_credits(credits, at)
		hold(event, credits, text, at)
		return nil
	end
	-- The credits of the same payment came on a line of their own just before,
	-- or this line repeats them.
	local before = capture.held
	if before and at - before.at <= 1 and (before.credits > 0) == (crystals > 0)
		and ((credits == 0 and before.event == event) or credits == before.credits) then
		credits = before.credits
		capture.held = nil
	else
		release()
		before = nil
	end
	if repeated(event, "crystals " .. crystals, at) then return nil end
	if not before then note_credits(credits, at) end
	return emit("crystals", payment(event, credits, crystals, text), 3)
end

-- Events ------------------------------------------------------------------

capture.listener = {}

function capture.listener:OnEvent(event, a, b, c)
	local ok, err = pcall(function()
		if event == "ENTERED_STATION" then
			-- Confirmed in Phase 0: the market is ready when this fires.
			capture.money = get(GetMoney)
			capture.pending = {}
			capture.gear = {}
			capture.unclaimed = {}
			capture.login_timer = nil
			capture.Docked()
			capture.Snapshot("dock")
			capture.Inventory("dock")
			capture.Character()
			capture.StationInfo()
			capture.ItemDetails()
		elseif event == "PLAYER_UPDATE_FACTIONSTANDINGS" then
			-- In space this fires with every kill: the next docking tells.
			if dock() then capture.Character() end
		elseif event == "STATION_UPDATE_PRICE" then
			capture.Snapshot("price_update")
		elseif event == "SECTOR_CHANGED" then
			capture.SectorChanged(tonumber(a))
		elseif event == "INVENTORY_ADD" or event == "INVENTORY_UPDATE" or event == "INVENTORY_REMOVE" then
			capture.InventoryChanged(event, tonumber(a))
		elseif event == "TRANSACTION_COMPLETED" then
			capture.TransactionCompleted()
		elseif event == "SYSTEM_BEST_PRICE" then
			capture.BestPrice(tonumber(a), tonumber(b), tonumber(c))
		end
	end)
	if not ok and EVO.settings.debug == "YES" then
		EVO.Msg("capture error in " .. tostring(event) .. ": " .. tostring(err))
	end
end

capture.chat_listener = {}

function capture.chat_listener:OnEvent(event, ...)
	if event == "CHAT_MSG_SECTORD" then
		pcall(capture.Transferred, ...)
	else
		pcall(capture.GameMessage, event, ...)
	end
end

function capture.RegisterEvents()
	-- One at a time, so an event the game does not know skips only itself.
	for _, name in ipairs(capture.CHAT_EVENTS) do
		pcall(RegisterEvent, capture.chat_listener, name)
	end
	pcall(RegisterEvent, capture.chat_listener, "CHAT_MSG_SECTORD")
	pcall(RegisterEvent, capture.listener, "PLAYER_UPDATE_FACTIONSTANDINGS")
	for _, name in ipairs({
		"ENTERED_STATION", "STATION_UPDATE_PRICE", "SECTOR_CHANGED",
		"INVENTORY_ADD", "INVENTORY_UPDATE", "INVENTORY_REMOVE",
		"TRANSACTION_COMPLETED", "SYSTEM_BEST_PRICE",
	}) do
		RegisterEvent(capture.listener, name)
	end
end

-- Logging in while docked fires no ENTERED_STATION, so the ships and
-- equipment on sale are read here. GUESS: the list may not be there yet when PLAYER_ENTERED_GAME
-- fires, so it is tried again every two seconds, ten times at most.
capture.LOGIN_RETRY_MS = 2000
capture.LOGIN_TRIES = 10

function capture.StationAtLogin(tries_left)
	if not fixed_station() then return nil end
	-- First, so the prices are stored with the standing of now.
	capture.Character(true)
	if capture.StationInfo() then
		capture.ItemDetails()
		return true
	end
	if tries_left <= 1 then return nil end
	capture.login_timer = Timer()
	local mine = capture.login_timer
	mine:SetTimeout(capture.LOGIN_RETRY_MS, function()
		-- A docking since then has sent everything already.
		if capture.login_timer == mine then pcall(capture.StationAtLogin, tries_left - 1) end
	end)
end

-- Called when the player enters the game (or the plugin reloads in game).
function capture.Start()
	capture.last_sector = get(GetCurrentSectorid)
	capture.money = get(GetMoney)
	capture.pending = {}
	capture.gear = {}
	capture.unclaimed = {}
	capture.Inventory("login")
	pcall(capture.Character, true)
	pcall(capture.StationAtLogin, capture.LOGIN_TRIES)
end

-- query context (protocol v2) -----------------------------------------------

-- Where the player is and what they carry, for /evo queries. Goods are
-- those in the ship (location 0) and, when docked, stored at this station.
function capture.QueryContext()
	local at = dock()
	local station = at and at.id
	-- GUESS: PlayerInStation() is true while docked (wiki API index); when
	-- it is missing, a station ID means docked, as in /evod dump.
	local docked = get(PlayerInStation)
	if docked == nil then docked = at ~= nil end
	if not docked then at, station = nil, nil end
	local held = {}
	if type(PlayerInventoryPairs) == "function" then
		pcall(function()
			for id in PlayerInventoryPairs() do
				if type(id) == "number" then
					local loc = get(GetInventoryItemLocation, id)
					if loc == 0 or (station and loc == station) then
						held[#held + 1] = {
							item_type_id = get(GetInventoryItemType, id) or capture.item_type[id],
							name = get(GetInventoryItemName, id),
							quantity = get(GetInventoryItemQuantity, id),
							unit_cost = get(GetInventoryItemUnitCost, id),
							location = loc,
						}
					end
				end
			end
		end)
	end
	return {
		docked = docked and true or false,
		station_id = at and at.kind ~= "capship" and station or nil,
		dock_kind = at and at.kind,
		sector_id = get(GetCurrentSectorid),
		credits = get(GetMoney),
		cargo_max = get(GetActiveShipMaxCargo),
		cargo_used = get(GetActiveShipCargoCount),
		held = held,
		-- Price age and spaces come from the shared filters on the back end
		-- since 0.7.0 (decision 0016), so they are no longer sent.
	}
end

EVO.capture = capture
