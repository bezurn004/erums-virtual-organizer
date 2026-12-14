--[[
  VendettaTrade - Phase 0 probes.

  These commands find out what the game's API really returns, so the
  results can be written into docs/api-findings.md:

    /vtrade dump              station, IDs, market, sellable and desired items
    /vtrade events on|off     print game events and their arguments to chat
    /vtrade events save       save the recent event log to a file
    /vtrade cachetest ...     test a dedicated cache file (decision 0008)
    /vtrade idscan            list every station ID the game knows (round 2)

  Function signatures come from the Vendetta Lua wiki (API_Index2 and
  Eventtype pages). Anything the wiki does not state is marked GUESS.
  Every game call goes through try(), so a missing function or a Lua
  error becomes a line of text instead of an error in the game.
]]

local VT = VendettaTrade

local probe = {}

-- Reserved "system" IDs for files written with SaveSystemNotes. They are
-- far above the real system IDs (about 1-30), so they should never clash
-- with the player's own system notes.
-- Confirmed in game (0.2.0): SaveSystemNotes accepts these IDs.
probe.CACHE_NOTES_ID = 4770 -- outbox cache file test
probe.LOG_NOTES_ID = 4771   -- copy of the last dump / event log
probe.SCAN_NOTES_ID = 4772  -- /vtrade idscan results (CSV)

local function msg(text)
	print("[VendettaTrade] " .. tostring(text))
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
		local ok, enc = pcall(VT.json.encode, v)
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
  Collects everything /vtrade dump shows. Returns a list of lines.
  max_items limits the merch and sellable lists (nil = 10).
]]
function probe.CollectDump(max_items)
	max_items = max_items or 10
	local out = {}
	local function add(s) out[#out + 1] = s end

	add("=== VendettaTrade dump, plugin " .. VT.version .. " ===")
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
			add("  ... " .. (n - max_items) .. " more (use /vtrade dump all)")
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
		-- once a minute, so chat shows it only with /vtrade events all.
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

-- Cache file test (decision 0008) ------------------------------------------

local CACHE_INI = "VendettaTrade"

-- A simple checksum: sum of bytes, kept below 2^31.
local function checksum(s)
	local sum = 0
	local len = #s
	local chunk = 4096
	for i = 1, len, chunk do
		local bytes = { string.byte(s, i, math.min(i + chunk - 1, len)) }
		for j = 1, #bytes do
			sum = (sum + bytes[j]) % 2147483647
		end
	end
	return sum
end
probe.checksum = checksum

-- Builds about kb kilobytes of outbox-like NDJSON text. The lines contain
-- quotes, backslashes, braces, "=" and ";" to check nothing gets mangled.
function probe.BuildCacheText(kb)
	local target = kb * 1024
	local parts = {}
	local size = 0
	local i = 0
	while size < target do
		i = i + 1
		local line = '{"v":1,"id":"cachetest-' .. i .. '","type":"station_snapshot","payload":' ..
			'{"note":"a=b; c\\\\d \\"quoted\\"","n":' .. i .. '}}'
		parts[#parts + 1] = line
		size = size + #line + 1
	end
	return table.concat(parts, "\n") .. "\n", i
end

local function normalise(text)
	local crs = 0
	text = text:gsub("\r\n", function() crs = crs + 1 return "\n" end)
	return text, crs
end

-- Compares loaded text with what was written. Returns a short verdict.
local function compare(text, expected_len, expected_sum)
	if text == nil then
		return false, "nothing loaded (nil)"
	end
	if type(text) ~= "string" then
		return false, "loaded a " .. type(text) .. ", not a string"
	end
	local norm, crs = normalise(text)
	local len, sum = #norm, checksum(norm)
	local note = (crs > 0) and (" (" .. crs .. " Windows line endings converted)") or ""
	if len == expected_len and sum == expected_sum then
		return true, "OK: " .. len .. " bytes, checksum matches" .. note
	end
	local why = "DIFFERENT: got " .. len .. " bytes, expected " .. expected_len
	if len < expected_len then
		why = why .. " (cut off after " .. len .. " bytes?)"
	end
	return false, why .. ", checksum " .. sum .. " vs " .. expected_sum .. note
end

function probe.CacheWrite(kb)
	kb = math.floor(tonumber(kb) or 64)
	if kb < 1 or kb > 8192 then
		msg("Size must be 1 to 8192 KB.")
		return
	end
	local text, lines = probe.BuildCacheText(kb)
	local expected_len, expected_sum = #text, checksum(text)
	local started = clock()
	local ok, err = save_notes(text, probe.CACHE_NOTES_ID)
	local took = clock() - started
	if not ok then
		msg("Cache write FAILED: " .. tostring(err))
		return
	end
	-- Remember what was written, so a read after a restart can check it.
	pcall(gkini.WriteString, CACHE_INI, "cachetest_len", tostring(expected_len))
	pcall(gkini.WriteString, CACHE_INI, "cachetest_sum", tostring(expected_sum))
	msg(string.format("Wrote %d lines, %d bytes to system%dnotes.txt in %.2f s.",
		lines, expected_len, probe.CACHE_NOTES_ID, took))
	local lok, loaded = load_notes(probe.CACHE_NOTES_ID)
	if not lok then
		msg("Immediate read-back FAILED: " .. tostring(loaded))
		return
	end
	local _, verdict = compare(loaded, expected_len, expected_sum)
	msg("Immediate read-back: " .. verdict)
	msg("Now quit the game fully, start it again and type /vtrade cachetest read")
end

function probe.CacheRead()
	local okl, len = pcall(gkini.ReadString, CACHE_INI, "cachetest_len", "")
	local oks, sum = pcall(gkini.ReadString, CACHE_INI, "cachetest_sum", "")
	local expected_len, expected_sum = tonumber(okl and len or nil), tonumber(oks and sum or nil)
	local started = clock()
	local ok, loaded = load_notes(probe.CACHE_NOTES_ID)
	local took = clock() - started
	if not ok then
		msg("Cache read FAILED: " .. tostring(loaded))
		return
	end
	if not expected_len then
		msg("No earlier cache write is recorded. Loaded " ..
			(type(loaded) == "string" and (#loaded .. " bytes") or show(loaded)) .. ".")
		return
	end
	local _, verdict = compare(loaded, expected_len, expected_sum)
	msg(string.format("Cache read (%.2f s): %s", took, verdict))
end

function probe.CacheClear()
	local ok, err = save_notes("", probe.CACHE_NOTES_ID)
	pcall(gkini.WriteString, CACHE_INI, "cachetest_len", "")
	pcall(gkini.WriteString, CACHE_INI, "cachetest_sum", "")
	msg(ok and "Cache test file emptied." or ("Could not empty the cache file: " .. tostring(err)))
end

-- Station ID scan (round 2) ------------------------------------------------

--[[
  Tries every station ID the formula allows, sectorid * 256 + n with n = 1
  to 4, in every system in SystemNames, and records the ones the game
  names. The result is CSV text for the seed files (decision 0006).
  One system is scanned per timer tick, so the game does not stall.
  Round 2 found that GetStationName returns a name for every ID tried
  (over 30,000), so this scan cannot tell real stations apart. Kept only
  as a record; see docs/api-findings.md, pattern 11.
]]
probe.SCAN_MAX_N = 4

-- Returns a sorted list of numeric system IDs from SystemNames.
function probe.SystemIDs()
	local ids = {}
	try(function()
		for k, v in pairs(SystemNames) do
			if type(k) == "number" and type(v) == "string" then ids[#ids + 1] = k end
		end
	end)
	table.sort(ids)
	return ids
end

-- Scans one system. Returns a list of CSV lines.
function probe.ScanSystem(sysid)
	local rows = {}
	local _, sysname = try(function() return SystemNames[sysid] end)
	for v = 1, 16 do
		for h = 1, 16 do
			local secid = probe.SectorIDFormula(sysid, h, v)
			for n = 1, probe.SCAN_MAX_N do
				local stid = secid * 256 + n
				local ok, name = try(function() return GetStationName(stid) end)
				if ok and type(name) == "string" and name ~= "" then
					local _, faction = try(function() return GetStationFaction(stid) end)
					local _, check = try(function() return GetSectorIDOfStation(stid) end)
					rows[#rows + 1] = table.concat({
						tostring(sysid), '"' .. tostring(sysname) .. '"', tostring(secid),
						probe.GridLabel(h, v), tostring(stid), '"' .. name:gsub('"', '""') .. '"',
						tostring(faction), tostring(check == secid),
					}, ",")
				end
			end
		end
	end
	return rows
end

probe.SCAN_HEADER = "system_id,system_name,sector_id,grid,station_id,station_name,faction,sector_check"

function probe.IDScan(done)
	if probe.scan_running then
		msg("A scan is already running.")
		return
	end
	local systems = probe.SystemIDs()
	if #systems == 0 then
		msg("SystemNames has no numeric system IDs; cannot scan.")
		return
	end
	msg("Scanning " .. #systems .. " systems for stations, one system per tick...")
	local lines = { probe.SCAN_HEADER }
	local i = 0
	local found = 0
	probe.scan_running = true
	local timer = Timer()
	local function step()
		local ok, err = pcall(function()
			i = i + 1
			local sysid = systems[i]
			local rows = probe.ScanSystem(sysid)
			for _, r in ipairs(rows) do lines[#lines + 1] = r end
			found = found + #rows
		end)
		if not ok then
			msg("Scan stopped at system " .. tostring(systems[i]) .. ": " .. tostring(err))
			probe.scan_running = false
			return
		end
		if i < #systems then
			timer:SetTimeout(50, step)
			return
		end
		probe.scan_running = false
		local text = table.concat(lines, "\n") .. "\n"
		local saved, serr = save_notes(text, probe.SCAN_NOTES_ID)
		msg("Scan done: " .. found .. " stations in " .. #systems .. " systems.")
		msg(saved and ("Saved as CSV in settings/<character>/system" .. probe.SCAN_NOTES_ID .. "notes.txt")
			or ("Could not save the results: " .. tostring(serr)))
		if done then pcall(done, lines) end
	end
	timer:SetTimeout(50, step)
end

VT.probe = probe
