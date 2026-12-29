--[[
  EVO - debug probes (from Phase 0).

  These commands show what the game's API really returns, so the results
  can be written into docs/api-findings.md:

    /evod dump              station, IDs, market, sellable and desired items
    /evod events on|off     print game events and their arguments to chat
    /evod events save       save the recent event log to a file
    /evod probe             station kind, best and crystal prices, account
    /evod probe entities    Phase 5: see probe_entities.lua

  The Phase 0 cache file test and station ID scan were removed in 0.3.0:
  the cache file is now the outbox (outbox.lua), and the scan could not
  find real stations (docs/api-findings.md, pattern 11).

  Function signatures come from the Vendetta Lua wiki (API_Index2 and
  Eventtype pages). Anything the wiki does not state is marked GUESS.
  Every game call goes through try(), so a missing function or a Lua
  error becomes a line of text instead of an error in the game.
]]

local EVO = EVO

local probe = {}

-- Reserved "system" IDs for files written with SaveSystemNotes. They are
-- far above the real system IDs (about 1-30), so they should never clash
-- with the player's own system notes.
-- Confirmed in game (0.2.0): SaveSystemNotes accepts these IDs.
-- 4770 is the outbox cache file (outbox.lua).
probe.LOG_NOTES_ID = 4771   -- copy of the last dump / event log

local function msg(text)
	EVO.Msg(text)
end

-- Calls f() in protected mode. Returns true and f's results, or false and
-- the error text. Use a closure so that a missing global is caught too.
local function try(f)
	local r = { pcall(f) }
	if r[1] then
		return true, unpack(r, 2, table.maxn(r))
	end
	return false, tostring(r[2])
end
probe.try = try

-- Seconds of CPU time, or 0 if os.clock is not available.
local function clock()
	local ok, t = pcall(function() return os.clock() end)
	return ok and t or 0
end

-- Short text form of any value, for chat.
local function show(v, limit)
	limit = limit or 120
	local s
	if type(v) == "table" then
		local ok, enc = pcall(EVO.json.encode, v)
		s = ok and enc or tostring(v)
	elseif type(v) == "string" then
		s = string.format("%q", v)
	else
		s = tostring(v)
	end
	if #s > limit then
		s = s:sub(1, limit) .. "...(" .. #s .. " chars)"
	end
	return s
end
probe.show = show

-- Sorted list of the keys of a table, as one string.
local function keys_of(t)
	if type(t) ~= "table" then return "(not a table: " .. type(t) .. ")" end
	local keys = {}
	for k in pairs(t) do keys[#keys + 1] = tostring(k) end
	table.sort(keys)
	return table.concat(keys, ", ")
end

-- Writes text to settings/<character>/system<id>notes.txt.
-- Returns true, or false and the error.
local function save_notes(text, id)
	return try(function() return SaveSystemNotes(text, id) end)
end

local function load_notes(id)
	return try(function() return LoadSystemNotes(id) end)
end

-- Grid label from SplitSectorID's h and v. Confirmed in game (0.2.0):
-- h is the column (1 = A ... 16 = P) and v is the row (1 ... 16).
function probe.GridLabel(h, v)
	if type(h) ~= "number" or type(v) ~= "number" then return nil end
	if h < 1 or h > 26 then return nil end
	return string.char(64 + h) .. "-" .. tostring(v)
end

-- Sector ID from system and grid position. Confirmed in game (0.2.0) in
-- Eo and Deneb: a 16x16 grid per system, numbered row by row from 1.
function probe.SectorIDFormula(systemid, h, v)
	if type(systemid) ~= "number" or type(h) ~= "number" or type(v) ~= "number" then
		return nil
	end
	return (systemid - 1) * 256 + (v - 1) * 16 + h
end

-- Station IDs seen in game: sectorid * 256 + n (Esta Outpost 277505 =
-- 1084 * 256 + 1). Returns sectorid, n.
function probe.DecodeStationID(id)
	if type(id) ~= "number" then return nil end
	return math.floor(id / 256), id % 256
end

-- The station argument of SYSTEM_BEST_PRICE and GetBestPriceInfoOfItem is a
-- different number: sectorid * 100 + n (84301 = Deneb K-5, station 1).
-- Confirmed in game for 84301, 81501 and 369501. Returns sectorid, n.
function probe.DecodeLocationID(id)
	if type(id) ~= "number" then return nil end
	return math.floor(id / 100), id % 100
end

-- Short sector name such as "Deneb K-5", or "sector <id>".
function probe.SectorName(sectorid)
	local ok, name = try(function() return ShortLocationStr(sectorid) end)
	if ok and type(name) == "string" then return name end
	return "sector " .. tostring(sectorid)
end

-- Dump ----------------------------------------------------------------------

--[[
  Collects everything /evod dump shows. Returns a list of lines.
  max_items limits the merch and sellable lists (nil = 10).
]]
function probe.CollectDump(max_items)
	max_items = max_items or 10
	local out = {}
	local function add(s) out[#out + 1] = s end

	add("=== EVO dump, plugin " .. EVO.version .. " ===")
	local okt, now = try(function() return os.time() end)
	add("os.time(): " .. (okt and tostring(now) or ("ERROR " .. now)))

	-- Location and IDs
	local _, sysid = try(function() return GetCurrentSystemid() end)
	local _, secid = try(function() return GetCurrentSectorid() end)
	add("GetCurrentSystemid(): " .. show(sysid))
	add("GetCurrentSectorid(): " .. show(secid))

	local sname_ok, sname = try(function() return SystemNames[sysid] end)
	add("SystemNames[systemid]: " .. (sname_ok and show(sname) or ("ERROR " .. sname)))

	local loc_ok, loc = try(function() return LocationStr(secid) end)
	add("LocationStr(sectorid): " .. (loc_ok and show(loc) or ("ERROR " .. loc)))
	local sloc_ok, sloc = try(function() return ShortLocationStr(secid) end)
	add("ShortLocationStr(sectorid): " .. (sloc_ok and show(sloc) or ("ERROR " .. sloc)))
	local aloc_ok, aloc = try(function() return AbbrLocationStr(secid) end)
	add("AbbrLocationStr(sectorid): " .. (aloc_ok and show(aloc) or ("ERROR " .. aloc)))

	local split_ok, s_sys, s_h, s_v = try(function() return SplitSectorID(secid) end)
	if split_ok then
		add("SplitSectorID(sectorid): systemid=" .. show(s_sys) .. " h=" .. show(s_h) .. " v=" .. show(s_v))
		local label = probe.GridLabel(s_h, s_v)
		local name = (sname_ok and type(sname) == "string") and sname or ("system " .. tostring(s_sys))
		if label then
			local computed = name .. " " .. label
			local verdict = "compare with the grid label on your nav map"
			if sloc_ok and type(sloc) == "string" then
				verdict = (sloc == computed) and "MATCHES ShortLocationStr" or "DIFFERS from ShortLocationStr"
			end
			add("Computed label: " .. computed .. "  (" .. verdict .. ")")
		end
		local formula = probe.SectorIDFormula(s_sys, s_h, s_v)
		if formula then
			add("Formula (sys-1)*256+(v-1)*16+h = " .. formula .. "  (" ..
				(formula == secid and "MATCHES sectorid" or "does not match sectorid") .. ")")
		end
	else
		add("SplitSectorID(sectorid): ERROR " .. tostring(s_sys))
	end
	local gs_ok, gs = try(function() return GetSystemID(secid) end)
	add("GetSystemID(sectorid): " .. (gs_ok and show(gs) or ("ERROR " .. gs)))

	-- Station identity
	local st_ok, stid = try(function() return GetCurrentStationID() end)
	add("GetCurrentStationID(): " .. (st_ok and show(stid) or ("ERROR " .. stid)))
	if st_ok and stid then
		local function station_line(label, f)
			local ok, a, b = try(f)
			add(label .. ": " .. (ok and (show(a) .. (b ~= nil and (", " .. show(b)) or "")) or ("ERROR " .. a)))
		end
		station_line("GetStationName(stationid)", function() return GetStationName(stid) end)
		station_line("GetSectorIDOfStation(stationid)", function() return GetSectorIDOfStation(stid) end)
		station_line("GetStationFaction(stationid)", function() return GetStationFaction(stid) end)
		station_line("GetCurrentStationType()", function() return GetCurrentStationType() end)
		station_line("GetStationLocation(stationid)", function() return GetStationLocation(stid) end)
		local dsec, dn = probe.DecodeStationID(stid)
		if dsec then
			add("Station ID as sectorid*256+n: sector " .. dsec .. " (" .. probe.SectorName(dsec) .. "), n=" .. dn ..
				((dsec == secid) and "  (MATCHES this sector)" or "  (does not match this sector)"))
		end
	else
		add("(Not docked: station and market lines skipped.)")
	end

	-- Player and ship
	local function simple(label, f)
		local ok, a = try(f)
		add(label .. ": " .. (ok and show(a) or ("ERROR " .. a)))
	end
	simple("GetPlayerName()", function() return GetPlayerName() end)
	simple("GetMoney()", function() return GetMoney() end)
	simple("GetActiveShipName()", function() return GetActiveShipName() end)
	simple("GetActiveShipCargoCount()", function() return GetActiveShipCargoCount() end)
	simple("GetActiveShipMaxCargo()", function() return GetActiveShipMaxCargo() end)

	if not (st_ok and stid) then
		return out
	end

	-- What the station sells (buy_price for the player)
	local n_ok, n = try(function() return GetNumStationMerch() end)
	add("--- Merch (what the station sells; price = buy_price) ---")
	add("GetNumStationMerch(): " .. (n_ok and show(n) or ("ERROR " .. n)))
	if n_ok and type(n) == "number" then
		-- Round 2 check: is there an item at index 0 or n+1? 0.2.0 showed
		-- 1..n holds all n items.
		local z_ok, zero = try(function() return GetStationMerchInfo(0) end)
		local x_ok, extra = try(function() return GetStationMerchInfo(n + 1) end)
		add("GetStationMerchInfo(0): " .. (z_ok and show(type(zero) == "table" and zero.name or zero) or ("ERROR " .. zero)) ..
			"; GetStationMerchInfo(n+1): " .. (x_ok and show(type(extra) == "table" and extra.name or extra) or ("ERROR " .. extra)))
		for i = 1, math.min(n, max_items) do
			local ok, info = try(function() return GetStationMerchInfo(i) end)
			if not ok then
				add("  [" .. i .. "] ERROR " .. info)
			elseif type(info) ~= "table" then
				add("  [" .. i .. "] " .. show(info))
			else
				if i == 1 then
					add("  fields of item 1: " .. keys_of(info))
				end
				add(string.format("  [%d] itemid=%s itemtype=%s name=%s price=%s price2=%s vol=%s mass=%s type=%s group=%s local=%s",
					i, show(info.itemid), show(info.itemtype), show(info.name), show(info.price), show(info.price2),
					show(info.volume), show(info.mass), show(info.type), show(info.sortgroup), show(info.locallyproduced)))
			end
		end
		if n > max_items then
			add("  ... " .. (n - max_items) .. " more (use /evod dump all)")
		end
	end

	-- What the station pays for items the player has (sell_price)
	add("--- Sellable (what the station pays you; sell_price) ---")
	local count = 0
	local s_ok, s_err = try(function()
		for itemid, info in StationSellableInventoryPairs() do
			count = count + 1
			if count <= max_items then
				if count == 1 then
					add("  fields of sellable 1: " .. keys_of(info))
				end
				local _, value, unit = try(function() return GetStationSellableInventoryPriceByID(itemid, 1) end)
				local _, qty = try(function() return GetInventoryItemQuantity(itemid) end)
				local _, where = try(function() return GetInventoryItemLocation(itemid) end)
				local _, iname = try(function() return GetInventoryItemName(itemid) end)
				local _, cost = try(function() return GetInventoryItemUnitCost(itemid) end)
				local t = (type(info) == "table") and info or {}
				add(string.format("  itemid=%s itemtype=%s name=%s qty=%s location=%s price(1)=%s,%s info.price=%s price2=%s unitcost=%s GetInventoryItemUnitCost=%s",
					show(itemid), show(t.itemtype), show(iname or t.name), show(qty), show(where),
					show(value), show(unit), show(t.price), show(t.price2), show(t.unitcost), show(cost)))
			end
		end
	end)
	if not s_ok then
		add("StationSellableInventoryPairs(): ERROR " .. s_err)
	else
		add("  sellable items: " .. count .. (count > max_items and " (first " .. max_items .. " shown)" or ""))
	end

	-- Desired items (shortages)
	add("--- Desired items ---")
	local d_ok, dn = try(function() return GetNumStationDesiredItems() end)
	add("GetNumStationDesiredItems(): " .. (d_ok and show(dn) or ("ERROR " .. dn)))
	if d_ok and type(dn) == "number" then
		for i = 1, dn do
			local ok, item = try(function() return GetStationDesiredItem(i) end)
			add("  [" .. i .. "] " .. (ok and show(item) or ("ERROR " .. item)))
		end
	end

	-- Best price in this system for cargo items (jettison screen data)
	add("--- Best sell price in system for cargo (first 3 sellable) ---")
	local b = 0
	try(function()
		for itemid in StationSellableInventoryPairs() do
			b = b + 1
			if b > 3 then break end
			local ok, price, station = try(function() return GetBestPriceInfoOfItem(itemid) end)
			local where = ""
			if ok and type(station) == "number" then
				local lsec, ln = probe.DecodeLocationID(station)
				where = " = " .. probe.SectorName(lsec) .. " station " .. ln
			end
			add("  GetBestPriceInfoOfItem(" .. tostring(itemid) .. "): " ..
				(ok and (show(price) .. ", station " .. show(station) .. where) or ("ERROR " .. price)))
		end
	end)
	if b == 0 then add("  (no cargo to check)") end

	-- Phase 2: the whole inventory, for inventory_snapshot. Checks what
	-- PlayerInventoryPairs gives and whether its itemtype matches the
	-- sellable list's (GUESS in capture.lua).
	add("--- Inventory (PlayerInventoryPairs) ---")
	local sell_types = {}
	try(function()
		for itemid, info in StationSellableInventoryPairs() do
			if type(info) == "table" then sell_types[itemid] = info.itemtype end
		end
	end)
	local n = 0
	local i_ok, i_err = try(function()
		for itemid, info in PlayerInventoryPairs() do
			n = n + 1
			if n == 1 then add("  second value of item 1: " .. show(info)) end
			if n <= max_items then
				local t = (type(info) == "table") and info or {}
				local _, gtype = try(function() return GetInventoryItemType(itemid) end)
				local _, iname = try(function() return GetInventoryItemName(itemid) end)
				local _, qty = try(function() return GetInventoryItemQuantity(itemid) end)
				local _, where = try(function() return GetInventoryItemLocation(itemid) end)
				local check = ""
				if sell_types[itemid] ~= nil then
					check = (sell_types[itemid] == gtype) and "  (MATCHES sellable itemtype)"
						or ("  (sellable itemtype " .. show(sell_types[itemid]) .. ")")
				end
				local _, bprice, bloc = try(function() return GetBestPriceInfoOfItem(itemid) end)
				local best = ""
				if type(bprice) == "number" then
					best = " bestprice=" .. show(bprice) .. " at " .. show(bloc)
					if type(qty) == "number" and qty > 1 then
						best = best .. " (" .. string.format("%.1f", bprice / qty) .. " per unit if it is for the stack)"
					end
				end
				add(string.format("  itemid=%s GetInventoryItemType=%s name=%s qty=%s location=%s%s%s",
					show(itemid), show(gtype), show(iname or t.name),
					show(qty), show(where), best, check))
			end
		end
	end)
	if not i_ok then
		add("PlayerInventoryPairs(): ERROR " .. i_err)
	else
		add("  inventory items: " .. n .. (n > max_items and " (first " .. max_items .. " shown)" or ""))
	end

	return out
end

function probe.Dump(all)
	local ok, lines = pcall(probe.CollectDump, all and 1000 or 10)
	if not ok then
		msg("Dump failed: " .. tostring(lines))
		return
	end
	for _, line in ipairs(lines) do msg(line) end
	local text = table.concat(lines, "\n")
	local saved, err = save_notes(text, probe.LOG_NOTES_ID)
	if saved then
		msg("A copy is saved in settings/<character>/system" .. probe.LOG_NOTES_ID .. "notes.txt")
	else
		msg("Could not save a copy: " .. tostring(err))
	end
end

-- Phase 4 checks (#39, #41) ---------------------------------------------------

--[[
  /evod probe [station|best|crystals|account]: questions the wiki does not
  answer, asked of the game itself.

    station   is this a fixed station, a capital ship or a station with a
              dynamic economy? What do GetStationType() and
              IsDynamicEconomyStation() return for each (#42)?
    best      does GetBestPriceInfoOfItem return four values (best price and
              place in this system, then in the whole universe), as Trade
              Assistant 2 reads it? The wiki lists two.
    crystals  which goods have a crystal price (price2), to buy or to sell?
    account   does the game tell plugins how many crystals the player has,
              and whether they subscribe?

  After the first run it also listens for the game's own messages about
  crystals and payments, until the player logs out or reloads.

  Every run is added to one file, so a whole trip can be copied at once.
  It never writes the character or account name: the results go into a
  public repository.
]]
probe.CHECK_NOTES_ID = 4772 -- settings/<character>/system4772notes.txt
local CHECK_FILE_MAX = 200000 -- characters kept; the oldest go first

-- Best prices seen by earlier runs, to compare on docking at that station:
-- item type ID .. "@" .. location ID -> { total, qty, scope }.
probe.reported = {}

-- Adds text to the end of the check file. Returns true, or false and the error.
local function add_to_file(text)
	local _, before = load_notes(probe.CHECK_NOTES_ID)
	if type(before) == "string" and before ~= "" then text = before .. "\n" .. text end
	if #text > CHECK_FILE_MAX then text = text:sub(-CHECK_FILE_MAX) end
	return save_notes(text, probe.CHECK_NOTES_ID)
end

-- Calls f() in protected mode. Returns ok, a list of its results and how
-- many there were: nils count, so "42, 81501, nil, nil" is 4 values.
local function call_all(f)
	local function pack(ok, ...)
		return ok, { ... }, select("#", ...)
	end
	return pack(pcall(f))
end
probe.call_all = call_all

local function show_all(values, n)
	local parts = {}
	for i = 1, n do parts[i] = show(values[i]) end
	return n .. " value" .. (n == 1 and "" or "s") .. (n > 0 and (": " .. table.concat(parts, ", ")) or "")
end

local function per_unit(total, qty)
	if type(qty) == "number" and qty > 0 then return total / qty end
	return total
end

local function place(location)
	local sector, n = probe.DecodeLocationID(location)
	return probe.SectorName(sector) .. " station " .. n
end

-- The current station as a best-price location ID, or nil in space.
local function docked_location()
	local ok, station = try(function() return GetCurrentStationID() end)
	if not ok or type(station) ~= "number" or station == 0 then return nil end
	local sector, n = probe.DecodeStationID(station)
	return sector * 100 + n
end

-- #42, confirmed 2026-12-27 (api-findings 17 and 18): GetStationType() is nil at a fixed station
-- and set on a capital ship; IsDynamicEconomyStation() is true at stations
-- whose stock follows what players sell (Latos). The wiki does not say
-- whether they take the station ID, so both ways are shown.
local function check_station(add)
	add("--- Station kind: capital ship or dynamic economy? ---")
	local _, id = try(function() return GetCurrentStationID() end)
	local function line(label, f)
		local got, values, n = call_all(f)
		add("  " .. label .. ": " .. (got and show_all(values, n) or ("ERROR " .. tostring(values[1]))))
	end
	line("GetCurrentStationID()", function() return GetCurrentStationID() end)
	if not docked_location() then
		add("  not docked; run this at a station or in a capital ship")
	end
	line("GetStationName()", function() return GetStationName() end)
	line("GetStationName(id)", function() return GetStationName(id) end)
	line("GetStationFaction()", function() return GetStationFaction() end)
	line("GetStationType()", function() return GetStationType() end)
	line("GetStationType(id)", function() return GetStationType(id) end)
	line("IsDynamicEconomyStation()", function() return IsDynamicEconomyStation() end)
	line("IsDynamicEconomyStation(id)", function() return IsDynamicEconomyStation(id) end)
	line("GetNumStationMerch()", function() return GetNumStationMerch() end)
end

local function check_best(add)
	add("--- Best prices: GetBestPriceInfoOfItem for goods in the ship ---")
	local here = docked_location()
	local carried = 0
	local ok, err = try(function()
		for id in PlayerInventoryPairs() do
			local _, where = try(function() return GetInventoryItemLocation(id) end)
			if where == 0 then
				carried = carried + 1
				local _, name = try(function() return GetInventoryItemName(id) end)
				local _, item_type = try(function() return GetInventoryItemType(id) end)
				local _, qty = try(function() return GetInventoryItemQuantity(id) end)
				local got, values, n = call_all(function() return GetBestPriceInfoOfItem(id) end)
				add("  " .. show(name) .. " type=" .. show(item_type) .. " qty=" .. show(qty) .. ": " ..
					(got and show_all(values, n) or ("ERROR " .. tostring(values[1]))))

				-- What this station pays for the same stack, and whether that
				-- agrees with what an earlier run said about this station.
				local pays
				if here then
					local p_ok, value = try(function() return GetStationSellableInventoryPriceByID(id, qty) end)
					if p_ok and type(value) == "number" then pays = value end
					local seen = probe.reported[tostring(item_type) .. "@" .. here]
					if pays and seen then
						local now_each, then_each = per_unit(pays, qty), per_unit(seen.total, seen.qty)
						add(string.format("    CHECK: reported earlier as best in %s at %.1f each; this station pays %.1f each now (%s)",
							seen.scope, then_each, now_each,
							math.abs(now_each - then_each) < 1 and "MATCHES" or "DIFFERS"))
					end
				end
				if pays then
					add(string.format("    this station pays %s for the stack, %.1f each", show(pays), per_unit(pays, qty)))
				end

				-- GUESS (Trade Assistant 2): values 1-2 are this system's best,
				-- 3-4 the universe's, both for the whole stack.
				for i, scope in ipairs({ "system", "universe" }) do
					local total, location = values[i * 2 - 1], values[i * 2]
					if got and type(total) == "number" and type(location) == "number" then
						add(string.format("    %s: %.1f each at %s", scope, per_unit(total, qty), place(location)))
						probe.reported[tostring(item_type) .. "@" .. location] = { total = total, qty = qty, scope = scope }
					end
				end
			end
		end
	end)
	if not ok then
		add("  PlayerInventoryPairs(): ERROR " .. err)
	elseif carried == 0 then
		add("  nothing in the ship; carry a few trade goods and run this again")
	end
end

-- The iapRequired... fields that are set on an item, as one string.
local function iap_fields(info)
	local parts = {}
	for k, v in pairs(info) do
		if tostring(k):find("^iapRequired") and v and v ~= 0 then
			parts[#parts + 1] = tostring(k) .. "=" .. show(v)
		end
	end
	table.sort(parts)
	return #parts > 0 and (" " .. table.concat(parts, " ")) or ""
end

local function check_crystals(add)
	add("--- Crystal prices (price2) at this station ---")
	if not docked_location() then
		add("  not docked; run this at a station")
		return
	end
	local ok, n = try(function() return GetNumStationMerch() end)
	if not ok or type(n) ~= "number" then
		add("  GetNumStationMerch(): " .. show(n))
		return
	end
	local kinds, order, goods, examples = {}, {}, {}, {}
	for i = 1, n do
		local _, info = try(function() return GetStationMerchInfo(i) end)
		if type(info) == "table" then
			local kind = tostring(info.type)
			if not kinds[kind] then
				kinds[kind] = { items = 0, crystals = 0 }
				order[#order + 1] = kind
			end
			kinds[kind].items = kinds[kind].items + 1
			local crystals = info.price2
			local line = "  " .. show(info.name) .. " (" .. kind .. "): " .. show(info.price) ..
				" cr, price2=" .. show(crystals) .. iap_fields(info)
			if type(crystals) == "number" and crystals ~= 0 then
				kinds[kind].crystals = kinds[kind].crystals + 1
				if kind == "commodities" then
					goods[#goods + 1] = line
				elseif #examples < 3 then
					examples[#examples + 1] = line
				end
			elseif kind == "commodities" and iap_fields(info) ~= "" then
				goods[#goods + 1] = line
			end
		end
	end
	table.sort(order)
	for _, kind in ipairs(order) do
		add("  " .. kind .. ": " .. kinds[kind].crystals .. " of " .. kinds[kind].items .. " cost crystals")
	end
	add("  trade goods that cost crystals or need a purchase: " .. (#goods == 0 and "none" or #goods))
	for _, line in ipairs(goods) do add("  " .. line) end
	add("  other examples: " .. (#examples == 0 and "none" or #examples))
	for _, line in ipairs(examples) do add("  " .. line) end

	local sellable, paid = 0, 0
	local s_ok, s_err = try(function()
		for id, info in StationSellableInventoryPairs() do
			sellable = sellable + 1
			if type(info) == "table" and type(info.price2) == "number" and info.price2 ~= 0 then
				paid = paid + 1
				-- All values of the price call, for the whole stack: is price2
				-- per unit, and does the call report the crystals too?
				local _, qty = try(function() return GetInventoryItemQuantity(id) end)
				local got, values, count = call_all(function() return GetStationSellableInventoryPriceByID(id, qty) end)
				add("  SELLS FOR CRYSTALS: " .. show(info.name) .. " type=" .. show(info.itemtype) ..
					" qty=" .. show(qty) .. ": " .. show(info.price) .. " cr, price2=" .. show(info.price2) ..
					"; price for the stack: " .. (got and show_all(values, count) or ("ERROR " .. tostring(values[1]))))
			end
		end
	end)
	add(s_ok and ("  your items the station would pay crystals for: " .. paid .. " of " .. sellable)
		or ("  StationSellableInventoryPairs(): ERROR " .. s_err))
end

-- Words that may name a subscription or crystal function.
local ACCOUNT_WORDS = {
	"subscri", "premium", "trial", "crystal", "iap", "price2", "freetoplay", "f2p", "paid", "lite", "account",
	"money", "currency",
}
-- Tried by name, since the game does not let a plugin list its globals.
-- GetCrystal is real and gives the balance (0.8.0); the rest found nothing.
local ACCOUNT_GUESSES = {
	"GetCrystals", "GetCrystal", "GetCrystalCount", "GetNumCrystals", "GetPlayerCrystals", "GetMoney2",
	"GetPrice2", "GetCurrency", "GetSecondaryCurrency", "GetPremiumCurrency", "IsSubscriber", "IsSubscribed",
	"IsPremium", "IsPremiumSubscriber", "IsLite", "IsTrial", "IsFreeToPlay", "GetSubscriptionType",
	"GetSubscriptionLevel",
}
-- Never call or show the value of anything with these in its name.
local PRIVATE_WORDS = {
	"account", "user", "login", "email", "mail", "password", "name", "token", "session", "receipt",
}

local function has_word(name, words)
	name = name:lower():gsub("satellite", ""):gsub("elite", "")
	for _, word in ipairs(words) do
		if name:find(word, 1, true) then return true end
	end
	return false
end

-- Describes one global whose name matched. Only functions that read
-- something by name (Is..., Has..., Get...) are called, without arguments;
-- anything else, such as a purchase function, is listed and left alone.
local function describe(path, name, value)
	local kind = type(value)
	if has_word(path, PRIVATE_WORDS) then
		return path .. " (" .. kind .. ", value not shown)"
	elseif kind == "function" then
		local lower = name:lower()
		if not (lower:find("^is") or lower:find("^has") or lower:find("^get")) then
			return path .. " (function, not called)"
		end
		local ok, values, n = call_all(value)
		return path .. "() -> " .. (ok and show_all(values, n) or ("ERROR " .. tostring(values[1])))
	elseif kind == "number" or kind == "boolean" then
		return path .. " = " .. tostring(value)
	end
	return path .. " (" .. kind .. ")"
end

-- The table of global names, and how it was reached. The game has no _G
-- ("attempt to read from undeclared variable _G", 0.7.1).
-- None of these worked in 0.8.0 either, so the likely names are tried.
local function global_table()
	for _, way in ipairs({
		{ "_G", function() return _G end },
		{ "getfenv(0)", function() return getfenv(0) end },
		{ "getfenv(1)", function() return getfenv(1) end },
		{ "getfenv(print)", function() return getfenv(print) end },
		{ "package.loaded._G", function() return package.loaded._G end },
	}) do
		local ok, t = try(way[2])
		if ok and type(t) == "table" and next(t) ~= nil then return t, way[1] end
	end
	return nil, "not available"
end

local function check_account(add)
	add("--- Account: your crystals, and names that may tell a subscriber from a free player ---")
	-- The wiki says GetMoney() returns credits only; a second value could
	-- be the crystals.
	local ok, money, n = call_all(function() return GetMoney() end)
	add("  GetMoney() returns " .. (ok and show_all(money, n) or "an error"))
	-- Crystals might also be kept as an item the player owns.
	local items = 0
	local i_ok, i_err = try(function()
		for id in PlayerInventoryPairs() do
			local _, name = try(function() return GetInventoryItemName(id) end)
			if type(name) == "string" and name:lower():find("crystal", 1, true) then
				items = items + 1
				local _, qty = try(function() return GetInventoryItemQuantity(id) end)
				local _, where = try(function() return GetInventoryItemLocation(id) end)
				add("  item: " .. show(name) .. " qty=" .. show(qty) .. " location=" .. show(where))
			end
		end
	end)
	add(i_ok and ("  items you own with 'crystal' in the name: " .. items)
		or ("  PlayerInventoryPairs(): ERROR " .. i_err))
	local heard = {}
	for event, count in pairs(probe.chat_counts) do heard[#heard + 1] = event .. "=" .. count end
	table.sort(heard)
	add("  game messages heard: " .. (#heard > 0 and table.concat(heard, ", ") or "none") ..
		"; about crystals or your account: " .. probe.crystal_lines)
	local found = {}
	local globals, source = global_table()
	add("  list of global names: " .. source)
	if globals then
		local g_ok, g_err = try(function()
			for name, value in pairs(globals) do
				if type(name) == "string" then
					if has_word(name, ACCOUNT_WORDS) then
						found[#found + 1] = { name, name, value }
					end
					-- One level into tables too, e.g. Something.IsPremium.
					if type(value) == "table" and value ~= globals and value ~= EVO then
						pcall(function()
							for key, inner in pairs(value) do
								if type(key) == "string" and has_word(key, ACCOUNT_WORDS) then
									found[#found + 1] = { name .. "." .. key, key, inner }
								end
							end
						end)
					end
				end
			end
		end)
		if not g_ok then add("  reading the global names: ERROR " .. g_err) end
	else
		for _, name in ipairs(ACCOUNT_GUESSES) do
			local ok, value = try(function() return assert(loadstring("return " .. name))() end)
			if ok and value ~= nil then found[#found + 1] = { name, name, value } end
		end
		add("  tried " .. #ACCOUNT_GUESSES .. " likely names instead")
	end
	table.sort(found, function(a, b) return a[1] < b[1] end)
	add("  names found: " .. #found)
	-- Called after the search: a call could change the tables being read.
	for i = 1, math.min(#found, 80) do
		add("  " .. describe(found[i][1], found[i][2], found[i][3]))
	end
	if #found > 80 then add("  ... " .. (#found - 80) .. " more") end
end

-- Payments are announced in chat ("... added to your account."), by the
-- events in capture.CHAT_EVENTS: the game's own messages, never what players
-- say. Lines about crystals or your account are kept, with the event's name
-- and the gem picture's bytes, to see how each source and cost is worded.
probe.listening = false -- turned on by the first /evod probe
probe.chat_counts = {}  -- event -> messages heard, to see which ones fire
probe.crystal_lines = 0
probe.chat_listener = probe.chat_listener or {}

function probe.chat_listener:OnEvent(event, ...)
	if not probe.listening then return end
	pcall(function(...)
		probe.chat_counts[event] = (probe.chat_counts[event] or 0) + 1
		local text, where = EVO.capture.ChatText(...)
		if not text then return end
		text = EVO.Plain(text)
		local lower = text:lower()
		if not (lower:find("crystal", 1, true) or lower:find("your account", 1, true))
			or text:find("[EVO]", 1, true) then
			return
		end
		-- The file may be shared, so the player's own name is taken out.
		local _, me = try(function() return GetPlayerName() end)
		if type(me) == "string" and me ~= "" then
			local from, to = text:find(me, 1, true)
			while from do
				text = text:sub(1, from - 1) .. "<me>" .. text:sub(to + 1)
				from, to = text:find(me, from + 4, true)
			end
		end
		probe.crystal_lines = probe.crystal_lines + 1
		local ok, now = try(function() return os.time() end)
		add_to_file("ACCOUNT MESSAGE " .. (ok and tostring(now) or "?") .. " " .. event ..
			" (" .. where .. "): " .. EVO.capture.Printable(text):sub(1, 300))
	end, ...)
end

probe.CHECKS = {
	{ "station", check_station },
	{ "best", check_best },
	{ "crystals", check_crystals },
	{ "account", check_account },
}

-- Runs one check, or all of them. Returns a list of lines.
function probe.CollectChecks(only)
	local out = {}
	local function add(s) out[#out + 1] = s end
	local ok, now = try(function() return os.time() end)
	local s_ok, sector = try(function() return GetCurrentSectorid() end)
	add("=== EVO probe, plugin " .. EVO.version .. ", time " .. (ok and tostring(now) or "?") .. ", " ..
		(s_ok and probe.SectorName(sector) or "sector ?") .. (docked_location() and ", docked" or ", in space") .. " ===")
	for _, check in ipairs(probe.CHECKS) do
		if only == nil or only == check[1] then
			local c_ok, err = pcall(check[2], add)
			if not c_ok then add("  check stopped: " .. tostring(err)) end
		end
	end
	return out
end

function probe.Check(only)
	if only and EVO.probe_entities and EVO.probe_entities.Knows(only) then
		EVO.probe_entities.Check(only)
		return
	end
	local known = only == nil
	for _, check in ipairs(probe.CHECKS) do known = known or only == check[1] end
	if not known then
		msg("Usage: " .. EVO.Cmd("probe") .. " [station|best|crystals|account], or " ..
			EVO.Cmd("probe") .. " entities|items|factions|licences|missions")
		return
	end
	local lines = probe.CollectChecks(only)
	for _, line in ipairs(lines) do msg(line) end
	local saved, err = add_to_file(table.concat(lines, "\n"))
	if not probe.listening then
		probe.listening = true
		msg("Listening for messages about your account until you log out or reload; they go to the same file.")
	end
	if saved then
		msg("Added to settings/<character>/system" .. probe.CHECK_NOTES_ID .. "notes.txt")
	else
		msg("Could not save a copy: " .. tostring(err))
	end
end

-- Event log -----------------------------------------------------------------

-- Events from the capture spec, plus a few neighbours worth seeing.
-- Names from the wiki's Eventtype page.
probe.EVENTS = {
	"ENTERING_STATION", "ENTERED_STATION", "LEAVING_STATION",
	"STATION_UPDATED", "STATION_UPDATE_PRICE", "STATION_UPDATE_DESIREDITEMS",
	"SYSTEM_BEST_PRICE",
	"TRANSACTION_COMPLETED", "TRANSACTION_FAILED",
	"INVENTORY_ADD", "INVENTORY_UPDATE", "INVENTORY_REMOVE", "INVENTORY_RECEIVED",
	"SECTOR_CHANGED", "SHIP_CHANGED",
	"PLAYER_ENTERED_GAME",
	-- Rewards other than trades (#41).
	"PLAYER_RECEIVED_NEW_ACCOMPLISHMENTS", "PLAYER_UPDATE_SKILLS",
}

probe.events_on = false
probe.events_all = false -- also show SYSTEM_BEST_PRICE in chat
probe.event_log = {}
local EVENT_LOG_MAX = 1000

probe.listener = probe.listener or {}

-- Names of inventory items seen, so INVENTORY_REMOVE can still name an
-- item the game has already forgotten.
local item_names = {}
local last_money

-- Extra facts worth logging beside an event's own arguments. Round 2
-- checks whether a trade can be worked out from INVENTORY_* events plus the
-- change in credits, since TRANSACTION_COMPLETED only carries a counter.
local function event_context(event, a, b, c)
	if event == "TRANSACTION_COMPLETED" or event == "TRANSACTION_FAILED" then
		local ok, money = try(function() return GetMoney() end)
		if not ok then return "" end
		local delta = (type(last_money) == "number" and type(money) == "number") and (money - last_money) or nil
		last_money = money
		return " credits=" .. show(money) .. (delta and (" change=" .. (delta >= 0 and "+" or "") .. delta) or "")
	elseif event == "INVENTORY_ADD" or event == "INVENTORY_UPDATE" or event == "INVENTORY_REMOVE" then
		local _, name = try(function() return GetInventoryItemName(a) end)
		local _, qty = try(function() return GetInventoryItemQuantity(a) end)
		local _, where = try(function() return GetInventoryItemLocation(a) end)
		local _, cost = try(function() return GetInventoryItemUnitCost(a) end)
		if type(name) == "string" then item_names[a] = name end
		return " name=" .. show(name or item_names[a]) .. " qty=" .. show(qty) ..
			" location=" .. show(where) .. " unitcost=" .. show(cost)
	elseif event == "SYSTEM_BEST_PRICE" then
		local _, name = try(function() return GetInventoryItemName(a) end)
		local lsec, ln = probe.DecodeLocationID(c)
		return " name=" .. show(name) .. (lsec and (" at " .. probe.SectorName(lsec) .. " station " .. ln) or "")
	elseif event == "SECTOR_CHANGED" then
		return " = " .. probe.SectorName(a)
	elseif event == "ENTERED_STATION" then
		local _, money = try(function() return GetMoney() end)
		last_money = money
		local _, stid = try(function() return GetCurrentStationID() end)
		local _, n = try(function() return GetNumStationMerch() end)
		return " station=" .. show(stid) .. " merch=" .. show(n)
	end
	return ""
end
probe.event_context = event_context

function probe.listener:OnEvent(event, ...)
	local ok, err = pcall(function(...)
		local n = select("#", ...)
		local parts = {}
		for i = 1, n do
			parts[#parts + 1] = show(select(i, ...), 200)
		end
		local line = event .. "(" .. table.concat(parts, ", ") .. ")" .. event_context(event, ...)
		local okt, stamp = pcall(function() return os.time() end)
		if not okt then stamp = 0 end
		table.insert(probe.event_log, stamp .. " " .. line)
		if #probe.event_log > EVENT_LOG_MAX then
			table.remove(probe.event_log, 1)
		end
		-- SYSTEM_BEST_PRICE arrives in bursts, one line per cargo item about
		-- once a minute, so chat shows it only with /evod events all.
		if probe.events_on and (event ~= "SYSTEM_BEST_PRICE" or probe.events_all) then
			msg("event " .. line)
		end
	end, ...)
	if not ok and probe.events_on then
		msg("event " .. tostring(event) .. ": could not show arguments (" .. tostring(err) .. ")")
	end
end

function probe.RegisterEvents()
	local failed = {}
	for _, name in ipairs(probe.EVENTS) do
		if not pcall(RegisterEvent, probe.listener, name) then
			failed[#failed + 1] = name
		end
	end
	for _, name in ipairs(EVO.capture and EVO.capture.CHAT_EVENTS or {}) do
		if not pcall(RegisterEvent, probe.chat_listener, name) then
			failed[#failed + 1] = name
		end
	end
	return failed
end

function probe.SaveEventLog()
	if #probe.event_log == 0 then
		msg("No events recorded yet.")
		return
	end
	local ok, err = save_notes(table.concat(probe.event_log, "\n"), probe.LOG_NOTES_ID)
	if ok then
		msg("Saved the last " .. #probe.event_log .. " events to settings/<character>/system" .. probe.LOG_NOTES_ID .. "notes.txt")
	else
		msg("Could not save the event log: " .. tostring(err))
	end
end

EVO.probe = probe
