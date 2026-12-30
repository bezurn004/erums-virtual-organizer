--[[
  EVO - missions: reads the station's Mission Board and sends what it shows
  (mission_board, protocol v4, 0.16.0).

  The game's mission calls answer 0 missions, but the board's window can be
  read (api-findings patterns 26 and 30). It is filled when the player opens
  the Missions tab, and holds only the category chosen there. So while the
  player is docked, the window is read every few seconds, and a list that
  changed is sent. Nothing here opens a window, picks a category or accepts a
  mission.

  Window parts are never kept between two reads: the game may have thrown them
  away in the meantime.
]]

local EVO = EVO
local capture = EVO.capture

local missions = {
	READ_MS = 3000,
	-- Skirmishes come and go all the time: the same category is sent again
	-- after this many seconds at most.
	RESEND_SECONDS = 60,
	LABEL = "Missions Available",
	PARTS_MAX = 5000, -- the window had about 1,100
	timer = nil,
	last = nil,     -- { station, key }: the newest list read
	waiting = nil,  -- a list seen once; it is used when the next read agrees
	stale = nil,    -- what the window still held on docking elsewhere
	sent = {},      -- category -> { key, at } at this station
}

local function try(fn)
	local ok, v = pcall(fn)
	if ok then return v end
	return nil
end

-- Calls fn(child) for each part directly inside node, until fn returns true.
local function each_child(node, fn)
	local child = try(function() return iup.GetNextChild(node) end)
	local n = 0
	while child ~= nil and n < missions.PARTS_MAX do
		n = n + 1
		if fn(child) then return end
		local before = child
		child = try(function() return iup.GetNextChild(node, before) end)
		if child == before then return end
	end
end

local function attribute(node, name)
	local v = try(function() return node[name] end)
	if type(v) == "string" and v ~= "" then return v end
	return nil
end

-- The part that holds the board, found by its "Missions Available: 99" label,
-- and that number. The list is inside the part four levels above the label.
local function find_board(root)
	local seen, board, total = 0, nil, nil
	local above = {}
	local function visit(node)
		seen = seen + 1
		if seen > missions.PARTS_MAX or #above > 40 then return false end
		local title = attribute(node, "title")
		if title and title:find(missions.LABEL, 1, true) then
			board = above[math.max(1, #above - 3)] or node
			total = tonumber(title:match(missions.LABEL .. "%D*(%d+)"))
			return true
		end
		above[#above + 1] = node
		each_child(node, visit)
		above[#above] = nil
		return board ~= nil
	end
	visit(root)
	return board, total
end

-- One row: an icon, the name, the description and, for a mission of another
-- station, that station and its sector ("Odia Mining\nOdia C-2").
local function read_row(node)
	local icon, texts, place = nil, {}, nil
	local function collect(part, depth)
		icon = icon or attribute(part, "image")
		local title = capture.Clean(attribute(part, "title"))
		title = title and title:gsub("^%s+", ""):gsub("%s+$", "")
		if title and title:find("\n[^\n]*%u%-%d+$") then
			place = title
		elseif title and title ~= "" then
			texts[#texts + 1] = title
		end
		if depth < 10 then
			each_child(part, function(child) collect(child, depth + 1) end)
		end
	end
	collect(node, 0)
	if not texts[1] then return nil end
	return { name = texts[1], description = texts[2], icon = icon, place = place }
end

-- What the board shows: { category, total, missions }, or nil without a board.
function missions.Read()
	local root = StationTabPDA
	if root == nil then return nil end
	local board, total = find_board(root)
	if not board then return nil end
	local found = { total = total, missions = {} }
	local function visit(node, depth)
		if try(function() return iup.GetType(node) end) == "list" then
			-- The category box has texts of its own; the mission list has rows.
			local chosen = tonumber(try(function() return node.value end))
			local category = chosen and attribute(node, chosen)
			found.category = found.category or category
			each_child(node, function(child)
				found.missions[#found.missions + 1] = read_row(child)
			end)
		elseif depth < 20 then
			each_child(node, function(child) visit(child, depth + 1) end)
		end
	end
	visit(board, 0)
	return found
end

-- The list as one text, to see whether it changed. Countdowns such as
-- "(59:52)" are left out: they change every second.
local function key_of(found)
	local parts = { tostring(found.category) }
	for _, m in ipairs(found.missions) do
		local description = (m.description or ""):gsub("%s*%([%d:]+:%d%d%)", "")
		parts[#parts + 1] = m.name .. "|" .. description .. "|" .. (m.place or "")
	end
	return table.concat(parts, "\n")
end

-- Reads the board once and sends it when it changed. Returns the line sent.
function missions.Check(station)
	local found = missions.Read()
	if not found or #found.missions == 0 then return nil end
	local key = key_of(found)
	-- After docking, the window still holds the list of the station before
	-- until the game fills it again. Its missions without a place would be
	-- given to the wrong station.
	if key == missions.stale then return nil end
	-- The list may be half filled: the next read has to say the same.
	if key ~= missions.waiting then
		missions.waiting = key
		return nil
	end
	missions.stale = nil
	missions.last = { station = station, key = key }
	local category = tostring(found.category)
	local before = missions.sent[category]
	local now = try(os.time) or 0
	if before and (before.key == key or now - before.at < missions.RESEND_SECONDS) then return nil end
	local line = capture.Emit("mission_board", {
		station_id = station,
		category = found.category,
		total = found.total,
		missions = found.missions,
	}, 4)
	if line then missions.sent[category] = { key = key, at = now } end
	return line
end

-- Called on docking, and by main.lua on entering the game: reads until the player leaves.
-- A capital ship moves, so what its board offers belongs to no station.
function missions.Watch()
	local station = capture.FixedStation()
	missions.timer = nil
	missions.waiting = nil
	missions.sent = {}
	if not station then return end
	local last = missions.last
	missions.stale = last and last.station ~= station and last.key or nil
	local mine = Timer()
	missions.timer = mine
	local function again()
		mine:SetTimeout(missions.READ_MS, function()
			-- Another docking has its own timer.
			if missions.timer ~= mine or capture.FixedStation() ~= station then return end
			pcall(missions.Check, station)
			again()
		end)
	end
	again()
end

missions.listener = {}

function missions.listener:OnEvent()
	pcall(missions.Watch)
end

function missions.RegisterEvents()
	RegisterEvent(missions.listener, "ENTERED_STATION")
end

EVO.missions = missions
