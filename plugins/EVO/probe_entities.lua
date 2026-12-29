--[[
  EVO - debug probes for core Phase 5: ships, equipment, factions, licences,
  achievements and missions (docs/epics/core/phase-5.md, step 1).

    /evod probe entities    all four checks below
    /evod probe items       every field of ships and equipment, item classes
    /evod probe factions    faction names and your standings
    /evod probe licences    licence levels and achievements
    /evod probe missions    the mission list and the station's story text

  The answers go to settings/<character>/system4773notes.txt, with a short
  summary in chat. The first run also starts a trace, until the player logs
  out or reloads: events about purchases, missions and payments are added to
  the same file, each with what changed (credits, crystals, standings,
  licences).

  The file may be published, so names are kept out of it: the player's own
  name becomes <me>, character IDs become <my id> or <other id>, and chat and
  event texts are reduced to words the game uses about payments.

  The function names and arguments come from the Vendetta Lua wiki. None was
  tried in game before this probe, so every call here is a GUESS. Only calls
  that read are used, and one that asks the server for the mission list:
  nothing here opens a window, accepts a mission, buys or pays.
]]

local EVO = EVO
local probe = EVO.probe
local try, show, call_all = probe.try, probe.show, probe.call_all

local entities = {}

entities.NOTES_ID = 4773 -- settings/<character>/system4773notes.txt
local FILE_MAX = 1000000 -- characters kept; the oldest go first
local TRACE_MAX = 3000   -- events traced per session

local function msg(text)
	EVO.Msg(text)
end

-- Privacy -------------------------------------------------------------------

-- Replaces every copy of word in text, whatever its capitals.
local function hide(text, word, by)
	local out, from = {}, 1
	local lower = text:lower()
	word = word:lower()
	while true do
		local a, b = lower:find(word, from, true)
		if not a then break end
		out[#out + 1] = text:sub(from, a - 1) .. by
		from = b + 1
	end
	return table.concat(out) .. text:sub(from)
end

-- Text without the player's own name, in full or one part of it.
function entities.Redact(text)
	local _, me = try(function() return GetPlayerName() end)
	if type(me) ~= "string" or me == "" then return text end
	text = hide(text, me, "<me>")
	for part in me:gmatch("%S+") do
		if #part >= 3 then text = hide(text, part, "<me>") end
	end
	return text
end

local function my_id()
	local ok, id = try(function() return GetCharacterID() end)
	if ok and type(id) == "number" then return id end
	return nil
end

-- Words the game may use about payments, missions and progress. Any other
-- word could be somebody's name.
local KNOWN_WORDS = {}
for word in ([[a an all and are at by for from has have in into is it not of on
	or the to was were will with you your added account amount back bank been
	bonus c completed complete credit credits crystal crystals deducted donated
	donation enough error failed gave give given gives giving guild insufficient
	invalid level licence license mission money no paid pay payment player
	purchase purchased received receive repair repaired reward sector sent ship
	station successful successfully this transaction transfer transferred
	usage]]):gmatch("%a+") do
	KNOWN_WORDS[word] = true
end

-- "Someone gave you 50 credits." -> "<word> gave you 50 credits."
-- Numbers stay unless they are glued to a word that is hidden, as in "Bob77".
function entities.Mask(text)
	text = EVO.Plain(text):gsub("\127o", "") -- the colour reset after a gem
	if EVO.capture then text = EVO.capture.Printable(text) end
	return (text:gsub("[%w_'%-]+", function(word)
		if not word:find("[%a_]") or KNOWN_WORDS[word:lower()] or word:find("^%d+c$") then return word end
		return "<word>"
	end))
end

-- File ----------------------------------------------------------------------

local waiting = {} -- lines not yet in the file

-- Adds the waiting lines to the file. Returns true, or false and the error.
function entities.Flush()
	if #waiting == 0 then return true end
	local text = table.concat(waiting, "\n")
	local _, before = try(function() return LoadSystemNotes(entities.NOTES_ID) end)
	if type(before) == "string" and before ~= "" then text = before .. "\n" .. text end
	if #text > FILE_MAX then text = text:sub(-FILE_MAX) end
	local ok, err = try(function() return SaveSystemNotes(text, entities.NOTES_ID) end)
	if ok then waiting = {} end
	return ok, err
end

-- Events come in bursts, so the file is written once a second at most.
local timer
local function flush_soon()
	local ok = pcall(function()
		timer = timer or Timer()
		if not timer:IsActive() then timer:SetTimeout(1000, function() pcall(entities.Flush) end) end
	end)
	if not ok then entities.Flush() end
end

-- Helpers -------------------------------------------------------------------

-- Adds "label: every value", or the error.
local function line(add, label, f, limit)
	local ok, values, n = call_all(f)
	if not ok then
		add("  " .. label .. ": ERROR " .. tostring(values[1]))
		return nil
	end
	local parts = {}
	for i = 1, n do parts[i] = show(values[i], limit) end
	add("  " .. label .. ": " .. n .. " value" .. (n == 1 and "" or "s") ..
		(n > 0 and (": " .. table.concat(parts, ", ")) or ""))
	return unpack(values, 1, n)
end

local function sorted_keys(t)
	local keys = {}
	for k in pairs(t) do keys[#keys + 1] = k end
	table.sort(keys, function(a, b)
		if type(a) == type(b) and (type(a) == "number" or type(a) == "string") then return a < b end
		return tostring(a) < tostring(b)
	end)
	return keys
end

local function count_fields(t)
	local n = 0
	for _ in pairs(t) do n = n + 1 end
	return n
end

-- Counts things by a key, with a few of their names as examples.
local function tally()
	local groups = {}
	return {
		put = function(key, name, max)
			local g = groups[key]
			if not g then
				g = { n = 0, names = {} }
				groups[key] = g
			end
			g.n = g.n + 1
			if #g.names < (max or 4) then g.names[#g.names + 1] = show(name) end
		end,
		write = function(add, indent)
			for _, key in ipairs(sorted_keys(groups)) do
				local g = groups[key]
				add(indent .. tostring(key) .. ": " .. g.n .. ", e.g. " .. table.concat(g.names, ", "))
			end
		end,
	}
end

-- Which fields a list of tables has, and in how many of them.
local function field_counts(list)
	local counts = {}
	for _, t in ipairs(list) do
		for k in pairs(t) do counts[k] = (counts[k] or 0) + 1 end
	end
	local parts = {}
	for _, k in ipairs(sorted_keys(counts)) do parts[#parts + 1] = tostring(k) .. " " .. counts[k] end
	return table.concat(parts, ", ")
end

local function every_field(add, t)
	for _, k in ipairs(sorted_keys(t)) do
		add("      " .. tostring(k) .. " (" .. type(t[k]) .. ") = " .. show(t[k], 3000))
	end
end

-- Checks --------------------------------------------------------------------

-- Ships and equipment: every field of an example of each type, the groups the
-- game uses, and the class numbers of what the player owns.
local function check_items(add)
	add("--- Items this station sells: fields, groups and statistics ---")
	local merch_type = {}
	local by_type, total = {}, 0
	local ok, n = try(function() return GetNumStationMerch() end)
	if ok and type(n) == "number" then
		for i = 1, n do
			local _, info = try(function() return GetStationMerchInfo(i) end)
			if type(info) == "table" then
				total = total + 1
				local kind = tostring(info.type)
				by_type[kind] = by_type[kind] or {}
				table.insert(by_type[kind], info)
				if info.itemid ~= nil then merch_type[info.itemid] = kind end
			end
		end
	end
	add("  items: " .. total .. (total == 0 and " (are you docked?)" or ""))
	for _, kind in ipairs(sorted_keys(by_type)) do
		local list = by_type[kind]
		add("  TYPE " .. kind .. ": " .. #list .. " items")
		add("    fields, and how many items have each: " .. field_counts(list))
		local groups = tally()
		local best = list[1]
		for _, info in ipairs(list) do
			groups.put("sortgroup " .. show(info.sortgroup), info.name, 6)
			if count_fields(info) > count_fields(best) then best = info end
		end
		groups.write(add, "    ")
		-- A ship's short description names its type: "Vulture Light Fighter".
		if kind == "ship" then
			for _, info in ipairs(list) do add("    SHIP " .. show(info.name) .. ": " .. show(info.desc)) end
		end
		-- The first item, and the one with the most fields: a plain ship and
		-- one with licence needs can differ.
		for i, info in ipairs(best == list[1] and { best } or { list[1], best }) do
			add("    EXAMPLE " .. i .. " of " .. kind .. ": " .. show(info.name))
			every_field(add, info)
			line(add, "    GetItemFullDesc(info)", function() return GetItemFullDesc(info) end, 3000)
			line(add, "    CanUseMerchandise(info)", function() return CanUseMerchandise(info) end, 1000)
		end
	end

	add("--- Item classes of what you own ---")
	local classes, owned = tally(), 0
	local i_ok, err = try(function()
		for id in PlayerInventoryPairs() do
			owned = owned + 1
			local _, class = try(function() return GetInventoryItemClassType(id) end)
			local _, sub = try(function() return GetInventoryItemClassSubType(id) end)
			local _, name = try(function() return GetInventoryItemName(id) end)
			local _, item_type = try(function() return GetInventoryItemType(id) end)
			local kind = item_type ~= nil and merch_type[item_type]
			classes.put("class " .. show(class) .. ", subclass " .. show(sub) ..
				", sold here as " .. (kind or "(not sold here)"), name, 8)
		end
	end)
	if not i_ok then add("  PlayerInventoryPairs(): ERROR " .. err) end
	classes.write(add, "  ")
	return total .. " items for sale, " .. owned .. " owned"
end

-- The faction numbers: those in the game's own name table, or 1 to 13.
local function faction_ids()
	local ids = {}
	try(function()
		for id in pairs(FactionName) do
			if type(id) == "number" and id >= 1 and id <= 100 then ids[#ids + 1] = id end
		end
	end)
	if #ids == 0 then
		for id = 1, 13 do ids[id] = id end
		return ids, "FactionName could not be read, so 1 to 13"
	end
	table.sort(ids)
	return ids, "from FactionName"
end

local function check_factions(add)
	add("--- Factions and your standing ---")
	local ids, source = faction_ids()
	add("  faction numbers: " .. #ids .. " (" .. source .. ")")
	line(add, "GetPlayerFaction()", function() return GetPlayerFaction() end)
	line(add, "GetStationFaction()", function() return GetStationFaction() end)
	line(add, "FactionStanding", function() return FactionStanding end, 1000)
	line(add, "GetStationFactionAppraisalModifier()", function() return GetStationFactionAppraisalModifier() end)
	local read = 0
	for _, id in ipairs(ids) do
		local _, name = try(function() return FactionName[id] end)
		local _, full = try(function() return FactionNameFull[id] end)
		local ok, standing = try(function() return GetPlayerFactionStanding(id) end)
		if ok and type(standing) == "number" then read = read + 1 end
		local _, signed = try(function() return FactionToSignedFaction(standing) end)
		local _, word = try(function() return factionfriendlyness(standing) end)
		add("  " .. id .. ": " .. show(name) .. ", full " .. show(full) .. ", standing " .. show(standing) ..
			" = " .. show(signed) .. " = " .. show(word))
	end
	for i, id in ipairs(ids) do
		if i <= 5 then line(add, "GetFactionInfo(" .. id .. ")", function() return GetFactionInfo(id) end, 600) end
	end
	try(function()
		local articles = {}
		for _, id in ipairs(sorted_keys(FactionArticle)) do
			articles[#articles + 1] = tostring(id) .. "=" .. show(FactionArticle[id])
		end
		add("  FactionArticle: " .. table.concat(articles, ", "))
	end)
	return read .. " of " .. #ids .. " standings read"
end

local function check_licences(add)
	add("--- Licences ---")
	line(add, "Skills", function() return Skills end, 1000)
	local levels = {}
	for id = 1, 5 do
		local level = line(add, "GetLicenseLevel(" .. id .. ")", function() return GetLicenseLevel(id) end)
		line(add, "GetSkillLevel(" .. id .. ")", function() return GetSkillLevel(id) end)
		levels[id] = tostring(level)
	end
	for level = 1, 3 do
		line(add, "GetLicenseRequirement(" .. level .. ")", function() return GetLicenseRequirement(level) end)
	end

	add("--- Achievements ---")
	local id = my_id()
	add("  GetCharacterID() gives " .. (id and "a number (not shown)" or "no number"))
	local count
	if id then
		count = line(add, "GetNumAccomplishments(<my id>)", function() return GetNumAccomplishments(id) end)
	end
	if type(count) ~= "number" then count = 0 end
	local categories = tally()
	for i = 1, math.min(count, 500) do
		local ok, kind, level = try(function() return GetAccomplishmentType(i, id) end)
		if i <= 5 then
			add("  achievement " .. i .. ":")
			line(add, "  GetAccomplishmentType(i, <my id>)", function() return GetAccomplishmentType(i, id) end)
			line(add, "  GetAccomplishmentLevels(i)", function() return GetAccomplishmentLevels(i) end)
			line(add, "  GetAccomplishmentName(type, level)", function() return GetAccomplishmentName(kind, level) end)
			line(add, "  GetAccomplishmentTitle(type, level)", function() return GetAccomplishmentTitle(kind, level) end)
			line(add, "  GetAccomplishmentCategory(type, level)", function() return GetAccomplishmentCategory(kind, level) end)
			line(add, "  GetAccomplishmentDescription(type, level)",
				function() return GetAccomplishmentDescription(kind, level) end, 600)
		end
		if ok then
			local _, category = try(function() return GetAccomplishmentCategory(kind, level) end)
			local _, name = try(function() return GetAccomplishmentName(kind, level) end)
			categories.put("category " .. show(category), name)
		end
	end
	categories.write(add, "  ")
	return "licences " .. table.concat(levels, "/") .. ", " .. count .. " achievements"
end

-- The game's own windows. The Mission Board showed 115 missions while
-- GetNumAvailableMissions() gave 0 (2026-12-29), so its texts are read too, and
-- those of the Welcome tab for the station's story. GUESS: the wiki lists these
-- names, not what they hold. Texts are read, never changed.
entities.WINDOWS = {
	{ "PDAMissionBoardTab", function() return PDAMissionBoardTab end },
	{ "StationCommerceWelcomeTab", function() return StationCommerceWelcomeTab end },
}
-- PDAMissionBoardTab turned out to be an empty copy (2026-12-29), probably the
-- one shown in space. GUESS: the station's own board is inside one of these.
entities.STATION_WINDOWS = {
	{ "StationTabPDA", function() return StationTabPDA end },
	{ "StationDialog", function() return StationDialog end },
	{ "PDADialog", function() return PDADialog end },
}
local BOARD_LABEL = "Missions Available"
local NODES_MAX = 2000
local SEARCH_MAX = 20000
local TEXTS_MAX = 60

-- Calls f(child, n) for each part directly inside node, until f returns true.
local function each_child(node, f)
	local ok, child = try(function() return iup.GetNextChild(node) end)
	local n = 0
	while ok and child ~= nil and n < NODES_MAX do
		n = n + 1
		if f(child, n) then return end
		local before = child
		ok, child = try(function() return iup.GetNextChild(node, before) end)
		if child == before then return end
	end
end

-- Finds the board by its "Missions Available: 115" label and returns the part
-- four levels above it, which holds the list too. Nothing else in these
-- windows is written down: they also hold chat and lists of players.
local function find_board(root)
	local seen, board = 0, nil
	local function visit(node, above)
		seen = seen + 1
		local ok, title = try(function() return node.title end)
		if ok and type(title) == "string" and title:find(BOARD_LABEL, 1, true) then
			board = above[math.max(1, #above - 3)] or node
			return true
		end
		if seen >= SEARCH_MAX or #above > 40 then return false end
		above[#above + 1] = node
		each_child(node, function(child) return visit(child, above) end)
		above[#above] = nil
		return board ~= nil
	end
	visit(root, {})
	return board, seen
end

local function window_texts(add, name, get)
	local ok, root = try(get)
	add("  " .. name .. ": " .. (ok and type(root) or ("ERROR " .. tostring(root))))
	if not ok or root == nil then return end
	local kinds, nodes, texts = {}, 0, 0
	local function text_of(node, key)
		local got, value = try(function() return node[key] end)
		if not got or (type(value) ~= "string" and type(value) ~= "number") or value == "" then return nil end
		return tostring(value)
	end
	local function visit(node, path)
		if nodes >= NODES_MAX or #path > 60 then return end
		nodes = nodes + 1
		local _, kind = try(function() return iup.GetType(node) end)
		kind = tostring(kind)
		kinds[kind] = (kinds[kind] or 0) + 1
		local parts = {}
		-- title: labels and buttons; value: text boxes; 1 to 3: list rows.
		for _, key in ipairs({ "title", "value", "count", "numitems", 1, 2, 3 }) do
			local value = text_of(node, key)
			if value then parts[#parts + 1] = tostring(key) .. "=" .. show(value, 1500) end
		end
		if kind == "list" then
			local rows = 0
			while rows < 1000 and text_of(node, rows + 1) do rows = rows + 1 end
			parts[#parts + 1] = "rows=" .. rows
		end
		if #parts > 0 then
			texts = texts + 1
			if texts <= TEXTS_MAX then add("    " .. path .. " " .. kind .. ": " .. table.concat(parts, ", ")) end
		end
		each_child(node, function(child, n)
			visit(child, path .. "." .. n)
			return nodes >= NODES_MAX
		end)
	end
	visit(root, "0")
	local found = {}
	for _, kind in ipairs(sorted_keys(kinds)) do found[#found + 1] = kind .. " " .. kinds[kind] end
	add("    " .. nodes .. " parts (" .. table.concat(found, ", ") .. "), " .. texts .. " with text")
end

-- The missions on the board: one row per child of its list, with the name, a
-- short description and, for missions of other stations, the place. The list
-- shows only the category chosen above it, so that is written too.
local function board_missions(add, board)
	local category, rows = nil, {}
	local function collect(node, row, depth)
		for _, key in ipairs({ "title", "image" }) do
			local ok, value = try(function() return node[key] end)
			if ok and type(value) == "string" and value ~= "" then
				row[#row + 1] = (key == "image" and "image " or "") .. show((value:gsub("^%s+", "")), 300)
			end
		end
		if depth < 10 then
			each_child(node, function(child)
				collect(child, row, depth + 1)
				return false
			end)
		end
	end
	local function visit(node, depth)
		local _, kind = try(function() return iup.GetType(node) end)
		if kind == "list" then
			-- The category box has texts of its own; the mission list has rows.
			local _, chosen = try(function() return node.value end)
			local ok, text = try(function() return node[tonumber(chosen)] end)
			if ok and category == nil and type(text) == "string" then category = text end
			each_child(node, function(child)
				local row = {}
				collect(child, row, 0)
				if #row > 0 then rows[#rows + 1] = table.concat(row, " | ") end
				return false
			end)
		elseif depth < 20 then
			each_child(node, function(child)
				visit(child, depth + 1)
				return false
			end)
		end
	end
	visit(board, 0)
	add("  category shown: " .. show(category) .. ", missions: " .. #rows)
	for i, row in ipairs(rows) do add("    [" .. i .. "] " .. row) end
	return #rows
end

local function station_board(add)
	for _, window in ipairs(entities.STATION_WINDOWS) do
		local ok, root = try(window[2])
		if not ok or root == nil then
			add("  " .. window[1] .. ": " .. (ok and "nil" or ("ERROR " .. tostring(root))))
		else
			local board, seen = find_board(root)
			add("  " .. window[1] .. ": searched " .. seen .. " parts, board " .. (board and "found" or "not found"))
			if board then
				return board_missions(add, board)
			end
		end
	end
	return nil
end

-- The first entries of the station's log, masked: it may hold players' chat.
local function station_log(add)
	local ok, log = try(function() return GetStationChatLog() end)
	if not ok or type(log) ~= "table" then
		add("  GetStationChatLog(): " .. show(log))
		return
	end
	add("  GetStationChatLog(): " .. #log .. " entries")
	for i = 1, math.min(#log, 3) do
		local text = log[i]
		if type(text) == "table" then text = text.msg or text[1] end
		if type(text) == "string" then
			add("    [" .. i .. "] " .. #text .. " characters: " .. entities.Mask(text):sub(1, 300))
		end
	end
end

-- Asks for the missions with an argument. GUESS: the calls may want a station
-- or a kind of list; MISSIONLIST_UPDATED sometimes carries 1 or 3.
local function missions_with_argument(add)
	local tries = {}
	for _, call in ipairs({
		function() return GetCurrentStationID() end,
		function() return GetCurrentSectorid() end,
	}) do
		local ok, id = try(call)
		if ok and type(id) == "number" then tries[#tries + 1] = id end
	end
	for id = 0, 20 do tries[#tries + 1] = id end
	local found, first = 0, nil
	for _, arg in ipairs(tries) do
		local ok, n = try(function() return GetNumAvailableMissions(arg) end)
		first = first or ((ok and "" or "ERROR ") .. show(n))
		if ok and type(n) == "number" and n > 0 then
			found = math.max(found, n)
			add("  GetNumAvailableMissions(" .. arg .. ") = " .. n)
			line(add, "GetAvailableMissionInfo(1, " .. arg .. ")", function() return GetAvailableMissionInfo(1, arg) end, 1000)
			line(add, "GetAvailableMissionInfo(" .. arg .. ", 1)", function() return GetAvailableMissionInfo(arg, 1) end, 1000)
		end
	end
	add("  with an argument (station, sector, 0 to 20): the most missions is " .. found .. "; the first answer " .. tostring(first))
end

local function check_missions(add)
	add("--- Missions offered here ---")
	local n = line(add, "GetNumAvailableMissions()", function() return GetNumAvailableMissions() end)
	line(add, "GetNumActiveMissions()", function() return GetNumActiveMissions() end)
	line(add, "GetNumCompletedMissions()", function() return GetNumCompletedMissions() end)
	line(add, "GetNumFinishedMissions()", function() return GetNumFinishedMissions() end)
	local list = {}
	for i = 1, math.min(type(n) == "number" and n or 0, 300) do
		local got, values, count = call_all(function() return GetAvailableMissionInfo(i) end)
		if got and type(values[1]) == "table" then
			list[#list + 1] = values[1]
		elseif got and count > 0 and values[1] ~= nil then
			list[#list + 1] = values -- separate values instead of a table
		end
	end
	-- Shown even with no missions, in case the count is what is wrong.
	for i = 0, 2 do
		line(add, "GetAvailableMissionInfo(" .. i .. ")", function() return GetAvailableMissionInfo(i) end, 600)
	end
	add("  fields, and how many missions have each: " .. field_counts(list))
	for i = 1, math.min(#list, 3) do
		add("    EXAMPLE mission " .. i)
		every_field(add, list[i])
	end
	for i, info in ipairs(list) do
		add("  [" .. i .. "] name=" .. show(info.name or info[1]) .. " category=" .. show(info.category) ..
			" itemtype=" .. show(info.itemtype) .. " active=" .. show(info.active))
	end
	-- The mission being flown: its log can name other players, so only counts.
	local ok, name, log, id, goals = try(function() return GetActiveMissionInfo(1) end)
	add("  GetActiveMissionInfo(1): " .. (ok and ("name=" .. show(name) .. " itemid=" .. show(id) ..
		" log entries=" .. (type(log) == "table" and #log or show(log)) ..
		" goals=" .. (type(goals) == "table" and #goals or show(goals))) or ("ERROR " .. tostring(name))))
	if #list == 0 then missions_with_argument(add) end
	add("--- Texts in the game's own windows ---")
	for _, window in ipairs(entities.WINDOWS) do window_texts(add, window[1], window[2]) end
	add("--- The station's Mission Board ---")
	local board = station_board(add)
	add("--- Station log ---")
	station_log(add)
	return (board and (board .. " missions read from the Mission Board") or "Mission Board not found") ..
		" (the game's own count, which does not work, says " .. show(n) .. ")", #list + (board or 0)
end

entities.CHECKS = {
	{ "items", check_items },
	{ "factions", check_factions },
	{ "licences", check_licences },
	{ "missions", check_missions },
}

function entities.Knows(name)
	if name == "entities" then return true end
	for _, check in ipairs(entities.CHECKS) do
		if name == check[1] then return true end
	end
	return false
end

local function add_waiting(s)
	waiting[#waiting + 1] = entities.Redact(s)
end

-- The first test (2026-12-29) found no missions at two stations. GUESS: the
-- game fetches the list only when asked, for example by its Missions tab, so
-- ask for it and look again when the server has had time to answer.
local mission_timer
local function ask_for_missions()
	local ok, err = try(function() return RequestMissionList() end)
	add_waiting("  RequestMissionList(): " .. (ok and "called" or ("ERROR " .. tostring(err))))
	if not ok then return end
	pcall(function()
		mission_timer = mission_timer or Timer()
		mission_timer:SetTimeout(4000, function()
			add_waiting("=== Missions again, 4 s after RequestMissionList() ===")
			local c_ok, summary = pcall(check_missions, add_waiting)
			msg("missions, asked again: " .. tostring(summary))
			if not c_ok then add_waiting("  check stopped: " .. tostring(summary)) end
			entities.Flush()
		end)
	end)
	msg("No missions yet: asking the game for the list and looking again in 4 seconds.")
end

function entities.Check(only)
	local add = add_waiting
	local _, now = try(function() return os.time() end)
	local _, sector = try(function() return GetCurrentSectorid() end)
	-- A capital ship's name was chosen by a player (api-findings 17).
	local s_ok, ship = try(function() return GetStationType() end)
	local _, station = try(function() return GetStationName() end)
	if s_ok and type(ship) == "string" then station = "a capital ship" end
	add("=== EVO entity probe, plugin " .. EVO.version .. ", time " .. tostring(now) .. ", " ..
		probe.SectorName(sector) .. ", station " .. show(station) .. " ===")
	for _, check in ipairs(entities.CHECKS) do
		if only == "entities" or only == check[1] then
			local ok, summary, found = pcall(check[2], add)
			if not ok then
				add("  check stopped: " .. tostring(summary))
				summary = "stopped by an error, which is in the file"
			end
			msg(check[1] .. ": " .. tostring(summary))
			if check[1] == "missions" and found == 0 then ask_for_missions() end
		end
	end
	local saved, err = entities.Flush()
	if saved then
		msg("Added to settings/<character>/system" .. entities.NOTES_ID .. "notes.txt")
	else
		msg("Could not save: " .. tostring(err))
	end
	if not entities.tracing then
		entities.tracing = true
		entities.traced = 0
		entities.Changes()
		msg("Also recording purchases, missions and payments in that file until you log out or reload.")
	end
end

-- Trace ---------------------------------------------------------------------

entities.tracing = false
entities.traced = 0

-- Always recorded.
entities.EVENTS = {
	"ENTERED_STATION", "LEAVING_STATION", "SHIP_CHANGED", "TRANSACTION_COMPLETED", "TRANSACTION_FAILED",
	"INVENTORY_ADD", "INVENTORY_REMOVE", "INVENTORY_RECEIVED",
	"MISSIONLIST_UPDATED", "MISSION_ADDED", "MISSION_UPDATED", "MISSION_REMOVED", "MISSION_NOTIFICATION",
	"PLAYER_RECEIVED_NEW_ACCOMPLISHMENTS",
}
-- Frequent, or about other players too: recorded only when something of the
-- player's own changed. The last three may show skirmish payments, which the
-- game does not announce in chat (#71).
entities.QUIET_EVENTS = {
	"INVENTORY_UPDATE", "PLAYER_UPDATE_SKILLS", "PLAYER_UPDATE_FACTIONSTANDINGS",
	"PLAYER_UPDATE_ACCOMPLISHMENTS", "PLAYER_UPDATE_STATS", "PLAYER_STATS_UPDATED",
	"HUD_SKIRMISH_UPDATE", "MSG_NOTIFICATION", "SECTOR_CHANGED",
}
-- The game's own messages, never channels players talk in. Only lines about
-- credits, crystals or the account are kept, masked.
entities.CHAT_EVENTS = {
	"CHAT_MSG_SECTORD_MISSION", "CHAT_MSG_SERVER", "CHAT_MSG_SECTORD", "CHAT_MSG_SECTORD_SECTOR",
	"CHAT_MSG_SERVER_SECTOR", "CHAT_MSG_CONFIRMATION", "CHAT_MSG_SYSTEM", "CHAT_MSG_ERROR",
}

local quiet, chat = {}, {}
for _, name in ipairs(entities.QUIET_EVENTS) do quiet[name] = true end
for _, name in ipairs(entities.CHAT_EVENTS) do chat[name] = true end

local last = {}

-- What changed since the last call, such as "credits -1499, xp[4] +12".
function entities.Changes()
	local parts = {}
	local function check(label, f)
		local ok, value = try(f)
		if not ok or type(value) ~= "number" then return end
		local before = last[label]
		last[label] = value
		if before and before ~= value then
			parts[#parts + 1] = label .. " " .. (value > before and "+" or "") .. tostring(value - before)
		end
	end
	check("credits", function() return GetMoney() end)
	check("crystals", function() return GetCrystal() end)
	for id = 1, 5 do
		check("licence[" .. id .. "]", function() return GetLicenseLevel(id) end)
		check("xp[" .. id .. "]", function() return (GetSkillLevel(id)) end)
	end
	for _, id in ipairs((faction_ids())) do
		check("standing[" .. id .. "]", function() return GetPlayerFactionStanding(id) end)
	end
	check("missions offered", function() return GetNumAvailableMissions() end)
	check("missions active", function() return GetNumActiveMissions() end)
	check("missions completed", function() return GetNumCompletedMissions() end)
	return table.concat(parts, ", ")
end

-- An event's argument without names or character IDs.
local function argument(event, v)
	if type(v) == "string" then
		return '"' .. entities.Mask(v):sub(1, 300) .. '"'
	elseif type(v) == "number" then
		if v == my_id() then return "<my id>" end
		if event:find("^PLAYER_") and v > 1000 then return "<other id>" end
		return tostring(v)
	elseif type(v) == "table" then
		return "table with " .. field_counts({ v })
	end
	return tostring(v)
end

local function item_facts(id)
	local parts = {}
	for _, call in ipairs({
		{ "name", function() return GetInventoryItemName(id) end },
		{ "qty", function() return GetInventoryItemQuantity(id) end },
		{ "class", function() return GetInventoryItemClassType(id) end },
		{ "subclass", function() return GetInventoryItemClassSubType(id) end },
		{ "container", function() return GetInventoryItemContainerID(id) end },
		{ "unitcost", function() return GetInventoryItemUnitCost(id) end },
	}) do
		local ok, value = try(call[2])
		if ok then parts[#parts + 1] = call[1] .. "=" .. show(value) end
	end
	return table.concat(parts, " ")
end

entities.listener = entities.listener or {}

function entities.listener:OnEvent(event, ...)
	if event == "PLAYER_LOGGED_OUT" or event == "UNLOAD_INTERFACE" then
		entities.tracing = false
		entities.Flush()
		return
	end
	if not entities.tracing or entities.traced >= TRACE_MAX then return end
	pcall(function(...)
		local text
		if chat[event] then
			local said = EVO.capture.ChatText(...)
			local lower = said and EVO.Plain(said):lower()
			if not lower or lower:find("[evo]", 1, true) or not (lower:find("credit", 1, true)
				or lower:find("crystal", 1, true) or lower:find("your account", 1, true)) then
				return
			end
			text = entities.Mask(said):sub(1, 300)
		else
			local parts = {}
			for i = 1, select("#", ...) do parts[i] = argument(event, (select(i, ...))) end
			text = "(" .. table.concat(parts, ", ") .. ")"
			if event:find("^INVENTORY_") then text = text .. " " .. item_facts((...)) end
		end
		local changes = entities.Changes()
		if quiet[event] and changes == "" then return end
		if event == "ENTERED_STATION" or event == "MISSIONLIST_UPDATED" then
			local _, n = try(function() return GetNumAvailableMissions() end)
			text = text .. " missions offered now: " .. show(n)
		end
		entities.traced = entities.traced + 1
		local _, now = try(function() return os.time() end)
		waiting[#waiting + 1] = entities.Redact("TRACE " .. tostring(now) .. " " .. event .. " " .. text ..
			(changes ~= "" and (" | " .. changes) or ""))
		flush_soon()
	end, ...)
end

function entities.RegisterEvents()
	for _, list in ipairs({ entities.EVENTS, entities.QUIET_EVENTS, entities.CHAT_EVENTS,
		{ "PLAYER_LOGGED_OUT", "UNLOAD_INTERFACE" } }) do
		for _, name in ipairs(list) do pcall(RegisterEvent, entities.listener, name) end
	end
end

EVO.probe_entities = entities
