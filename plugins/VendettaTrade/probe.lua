--[[
  VendettaTrade - Phase 0 probes.

  These commands find out what the game's API really returns, so the
  results can be written into docs/api-findings.md:

    /vtrade dump              station, IDs, market, sellable and desired items
    /vtrade events on|off     print game events and their arguments to chat
    /vtrade events save       save the recent event log to a file
    /vtrade cachetest ...     test a dedicated cache file (decision 0008)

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
-- GUESS: SaveSystemNotes accepts any number, not only real system IDs.
probe.CACHE_NOTES_ID = 4770 -- outbox cache file test
probe.LOG_NOTES_ID = 4771   -- copy of the last dump / event log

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

-- Grid label from SplitSectorID's h and v.
-- GUESS: h is the column (1 = A ... 16 = P) and v is the row (1 ... 16).
function probe.GridLabel(h, v)
	if type(h) ~= "number" or type(v) ~= "number" then return nil end
	if h < 1 or h > 26 then return nil end
	return string.char(64 + h) .. "-" .. tostring(v)
end

-- Candidate formula for the sector ID, to test the "sector ID = system ID
-- plus grid position" idea. GUESS: 16x16 grid, numbered row by row.
function probe.SectorIDFormula(systemid, h, v)
	if type(systemid) ~= "number" or type(h) ~= "number" or type(v) ~= "number" then
		return nil
	end
	return (systemid - 1) * 256 + (v - 1) * 16 + h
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
			if loc_ok and type(loc) == "string" then
				verdict = (loc == computed) and "MATCHES LocationStr" or "DIFFERS from LocationStr"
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
		-- GUESS: merch indexes run from 1 to n.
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
				add(string.format("  [%d] itemid=%s name=%s price=%s vol=%s mass=%s type=%s group=%s",
					i, show(info.itemid), show(info.name), show(info.price), show(info.volume),
					show(info.mass), show(info.type), show(info.sortgroup)))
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
				add(string.format("  itemid=%s name=%s qty=%s location=%s price(1)=%s,%s info.price=%s",
					show(itemid), show(iname or (type(info) == "table" and info.name)), show(qty), show(where),
					show(value), show(unit), show(type(info) == "table" and info.price or nil)))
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
		-- GUESS: indexes run from 1 to n.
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
			add("  GetBestPriceInfoOfItem(" .. tostring(itemid) .. "): " ..
				(ok and (show(price) .. ", station " .. show(station)) or ("ERROR " .. price)))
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
}

probe.events_on = false
probe.event_log = {}
local EVENT_LOG_MAX = 200

probe.listener = probe.listener or {}

function probe.listener:OnEvent(event, ...)
	local ok, err = pcall(function(...)
		local n = select("#", ...)
		local parts = {}
		for i = 1, n do
			parts[#parts + 1] = show(select(i, ...), 200)
		end
		local line = event .. "(" .. table.concat(parts, ", ") .. ")"
		local okt, stamp = pcall(function() return os.time() end)
		if not okt then stamp = 0 end
		table.insert(probe.event_log, stamp .. " " .. line)
		if #probe.event_log > EVENT_LOG_MAX then
			table.remove(probe.event_log, 1)
		end
		if probe.events_on then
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
		msg("Saved " .. #probe.event_log .. " events to settings/<character>/system" .. probe.LOG_NOTES_ID .. "notes.txt")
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

VT.probe = probe
