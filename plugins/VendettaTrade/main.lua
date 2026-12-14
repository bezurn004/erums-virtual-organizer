--[[
  VendettaTrade - records Vendetta Online market and cargo data.

  Version 0.2.x is the Phase 0 build: probes that check what the game's
  API really returns (/vtrade dump, events, cachetest, idscan) and a TCP
  test (/vtrade ping). See docs/DESIGN.md, Phase 0, and
  docs/api-findings.md for what 0.2.0 found in game.

  Files (loaded below with dofile):
    main.lua   settings, window, /vtrade command, events
    json.lua   minimal JSON encoder
    net.lua    TCP test (/vtrade ping)
    probe.lua  Phase 0 probes

  API notes (checked against the Vendetta Lua wiki and existing plugins):
    declare(name, value)            - creates a global the plugin sandbox allows
    RegisterUserCommand(name, fn)   - fn(unused, args) runs on /name
    RegisterEvent(obj, "EVENT")     - calls obj:OnEvent(event, ...) or obj(event, ...)
    gkini.ReadString/WriteString    - read/write config.ini (account-wide, per install)
    iup.dialog / ShowDialog / HideDialog - IUP based UI
  Items marked GUESS below were not confirmed in the official docs.
]]

declare("VendettaTrade", VendettaTrade or {})

local VT = VendettaTrade
VT.name = "VendettaTrade"
VT.version = "0.2.1"
VT.command = "vtrade"

-- Settings live in config.ini under this section.
local INI_SECTION = "VendettaTrade"

-- Every setting with its default. Values are stored as strings in config.ini.
VT.defaults = {
	open_on_login = "NO",   -- open the window when entering the game
	cargo_alert_pct = "90", -- placeholder for a future mining "cargo nearly full" alert
	backend_host = "127.0.0.1", -- ingest service host; keep it local
	backend_port = "47700",     -- ingest service TCP port
	debug = "NO",               -- YES prints a dump to chat on every dock
}

VT.settings = {}

local function msg(text)
	-- print() goes to the chat/console log in VO.
	print("[VendettaTrade] " .. tostring(text))
end

-- Settings ------------------------------------------------------------------

function VT.LoadSettings()
	for key, default in pairs(VT.defaults) do
		VT.settings[key] = gkini.ReadString(INI_SECTION, key, default)
	end
end

function VT.SaveSettings()
	for key, value in pairs(VT.settings) do
		-- gkini does not escape newlines or "=", so strip them before writing.
		local clean = tostring(value):gsub("[\r\n=]", "")
		gkini.WriteString(INI_SECTION, key, clean)
	end
end

-- Checks a value before it is saved. Returns the cleaned value or nil.
local validators = {
	open_on_login = function(v)
		v = string.upper(tostring(v))
		if v == "YES" or v == "NO" then return v end
	end,
	cargo_alert_pct = function(v)
		local n = tonumber(v)
		if n and n >= 1 and n <= 100 then return tostring(math.floor(n)) end
	end,
	backend_host = function(v)
		v = tostring(v)
		-- A host name or IPv4 address: letters, digits, dots and dashes only.
		if v:match("^[%w%.%-]+$") and #v <= 253 then return v end
	end,
	backend_port = function(v)
		local n = tonumber(v)
		if n and n >= 1 and n <= 65535 and n == math.floor(n) then return tostring(n) end
	end,
	debug = function(v)
		v = string.upper(tostring(v))
		if v == "YES" or v == "NO" then return v end
	end,
}

-- Returns true when the setting was saved.
function VT.Set(key, value)
	if VT.defaults[key] == nil then
		msg("Unknown setting: " .. tostring(key))
		return false
	end
	local clean = tostring(value)
	if validators[key] then
		clean = validators[key](value)
	end
	if clean == nil then
		msg("Invalid value for " .. key .. ": " .. tostring(value))
		return false
	end
	VT.settings[key] = clean
	VT.SaveSettings()
	return true
end

-- Window --------------------------------------------------------------------

function VT.BuildDialog()
	local login_toggle = iup.stationtoggle {
		title = "Open this window when I enter the game",
		value = (VT.settings.open_on_login == "YES") and "ON" or "OFF",
		action = function(self)
			VT.Set("open_on_login", (self.value == "ON") and "YES" or "NO")
		end,
	}

	local cargo_text = iup.text {
		value = VT.settings.cargo_alert_pct,
		size = "40x", -- GUESS: VO plugins usually size by %; tweak in-game
	}

	local save_button = iup.stationbutton {
		title = "Save",
		action = function()
			if VT.Set("cargo_alert_pct", cargo_text.value) then
				msg("Settings saved.")
			else
				msg("Cargo alert must be a number from 1 to 100.")
				cargo_text.value = VT.settings.cargo_alert_pct
			end
		end,
	}

	local close_button = iup.stationbutton {
		title = "Close",
		action = function()
			VT.Close()
		end,
	}

	-- Layout copied from the pattern Neoloader uses: a full-screen, dimmed
	-- dialog with a centered frame.
	local dlg = iup.dialog {
		topmost = "YES",
		fullscreen = "YES",
		bgcolor = "0 0 0 150 *",
		defaultesc = close_button, -- GUESS: standard IUP attribute, not confirmed in VO docs
		iup.vbox {
			iup.fill {},
			iup.hbox {
				iup.fill {},
				iup.stationsubframe {
					expand = "NO",
					iup.vbox {
						margin = "10x10",
						gap = 8,
						iup.label { title = "VendettaTrade " .. VT.version, font = Font.H4 },
						iup.label { title = "Trading and mining tools will appear here." },
						login_toggle,
						iup.hbox {
							alignment = "ACENTER",
							gap = 5,
							iup.label { title = "Cargo alert at" },
							cargo_text,
							iup.label { title = "% full (not active yet)" },
						},
						iup.hbox { iup.fill {}, save_button, close_button, gap = 5 },
					},
				},
				iup.fill {},
			},
			iup.fill {},
		},
	}
	dlg:map()
	return dlg
end

function VT.Open()
	if not VT.dialog then
		VT.dialog = VT.BuildDialog()
	end
	ShowDialog(VT.dialog)
end

function VT.Close()
	if VT.dialog then
		HideDialog(VT.dialog)
	end
end

-- Other files ---------------------------------------------------------------

-- dofile paths are relative to this plugin's folder (confirmed in game,
-- 0.2.0). Each file is loaded in protected mode, so a failure only
-- disables the commands that file provides.
VT.loaded = {}

local function load_file(name)
	local ok, err = pcall(dofile, name)
	VT.loaded[name] = ok and "loaded" or ("FAILED: " .. tostring(err))
	return ok
end

load_file("json.lua")
load_file("net.lua")
load_file("probe.lua")

local function need(module, file)
	if VT[module] then return true end
	msg(file .. " did not load, so this command is not available. See /" .. VT.command .. " status")
	return false
end

-- Slash command -------------------------------------------------------------

local function usage()
	local c = "/" .. VT.command
	msg(c .. "            open the window")
	msg(c .. " status     plugin version, loaded files, back-end address")
	msg(c .. " settings   list saved settings")
	msg(c .. " set <key> <value>   change a setting")
	msg(c .. " dump [all] print station, IDs and market data to chat")
	msg(c .. " ping       send one test line to the back end")
	msg(c .. " events on|all|off|save   show game events in chat (all = with best prices), or save them to a file")
	msg(c .. " cachetest write [kb] | read | clear   test the cache file")
	msg(c .. " idscan     list every station ID in every system (saved as CSV)")
	msg(c .. " help       show this help")
end

local function sorted_keys(t)
	local keys = {}
	for k in pairs(t) do keys[#keys + 1] = k end
	table.sort(keys)
	return keys
end

function VT.Status()
	msg("VendettaTrade " .. VT.version)
	for _, name in ipairs(sorted_keys(VT.loaded)) do
		msg("  " .. name .. ": " .. VT.loaded[name])
	end
	msg("  back end: " .. VT.settings.backend_host .. ":" .. VT.settings.backend_port)
	msg("  debug (dump on dock): " .. VT.settings.debug)
	if VT.probe then
		msg("  event display: " .. (VT.probe.events_on and "on" or "off") ..
			", events recorded: " .. #VT.probe.event_log)
	end
	if VT.last_ping then
		msg("  last ping: " .. VT.last_ping)
	end
end

function VT.Ping()
	if not (need("json", "json.lua") and need("net", "net.lua")) then return end
	if VT.ping_running then
		msg("A ping is already running.")
		return
	end
	local host = VT.settings.backend_host
	local port = tonumber(VT.settings.backend_port)
	local okb, line = pcall(VT.net.BuildHelloLine)
	if not okb then
		msg("Ping could not build its test message: " .. tostring(line))
		return
	end
	VT.ping_running = true
	msg("Ping: connecting to " .. host .. ":" .. port .. " ...")
	VT.net.Ping(host, port, line, 5000, msg, function(r)
		VT.ping_running = false
		local text
		if r.ok and r.reply then
			text = "OK, the line arrived and the listener replied: " .. r.reply
		elseif r.ok then
			text = "OK, the line was sent (" .. r.detail .. ")"
		else
			text = "FAILED at " .. r.stage .. ": " .. r.detail
		end
		VT.last_ping = text
		msg("Ping " .. text)
		msg("Socket closed with: " .. tostring(r.closed_with or "no close method found"))
	end)
end

-- args is a table of space-separated words, or nil when none were given.
function VT.Command(_, args)
	local sub = args and args[1] and string.lower(args[1]) or nil
	local arg2 = args and args[2] and string.lower(args[2]) or nil
	if sub == nil or sub == "open" then
		VT.Open()
	elseif sub == "status" then
		VT.Status()
	elseif sub == "settings" then
		for _, key in ipairs(sorted_keys(VT.defaults)) do
			msg(key .. " = " .. tostring(VT.settings[key]))
		end
	elseif sub == "set" then
		if not (args[2] and args[3]) then
			msg("Usage: /" .. VT.command .. " set <key> <value>")
			return
		end
		if VT.Set(args[2], args[3]) then
			msg(args[2] .. " = " .. VT.settings[args[2]])
		end
	elseif sub == "dump" then
		if need("probe", "probe.lua") then VT.probe.Dump(arg2 == "all") end
	elseif sub == "ping" then
		VT.Ping()
	elseif sub == "events" then
		if not need("probe", "probe.lua") then return end
		if arg2 == "on" or arg2 == "all" then
			VT.probe.events_on = true
			VT.probe.events_all = (arg2 == "all")
			msg("Game events will be shown in chat" ..
				(arg2 == "all" and ", including SYSTEM_BEST_PRICE" or " (SYSTEM_BEST_PRICE is logged but not shown; use 'events all')") ..
				". /" .. VT.command .. " events off to stop.")
		elseif arg2 == "off" then
			VT.probe.events_on = false
			msg("Event display off. Events are still recorded; /" .. VT.command .. " events save writes them to a file.")
		elseif arg2 == "save" then
			VT.probe.SaveEventLog()
		else
			msg("Usage: /" .. VT.command .. " events on|all|off|save")
		end
	elseif sub == "cachetest" then
		if not need("probe", "probe.lua") then return end
		if arg2 == "write" then
			VT.probe.CacheWrite(args[3] or 64)
		elseif arg2 == "read" then
			VT.probe.CacheRead()
		elseif arg2 == "clear" then
			VT.probe.CacheClear()
		else
			msg("Usage: /" .. VT.command .. " cachetest write [kb] | read | clear")
		end
	elseif sub == "idscan" then
		if need("probe", "probe.lua") then VT.probe.IDScan() end
	else
		usage()
	end
end

-- Events --------------------------------------------------------------------

function VT:OnEvent(event, ...)
	-- GUESS: PLAYER_ENTERED_GAME is used by other plugins (TargetTools) for
	-- "logged in"; exact timing is not documented on the wiki.
	if event == "PLAYER_ENTERED_GAME" then
		VT.LoadSettings()
		if VT.settings.open_on_login == "YES" then
			VT.Open()
		end
	elseif event == "ENTERED_STATION" then
		if VT.settings.debug == "YES" and VT.probe then
			-- A one-second wait worked in 0.2.0. Whether the market is ready
			-- the instant the event fires is checked by the event log
			-- (ENTERED_STATION ... merch=N).
			pcall(function()
				VT.dock_timer = VT.dock_timer or Timer()
				VT.dock_timer:SetTimeout(1000, function()
					pcall(VT.probe.Dump, false)
				end)
			end)
		end
	end
end

-- Startup -------------------------------------------------------------------

VT.LoadSettings()
-- The command runs in protected mode so a bug shows one chat line
-- instead of a Lua error in the game.
RegisterUserCommand(VT.command, function(unused, args)
	local ok, err = pcall(VT.Command, unused, args)
	if not ok then
		msg("Command failed: " .. tostring(err))
	end
end)
RegisterEvent(VT, "PLAYER_ENTERED_GAME")
RegisterEvent(VT, "ENTERED_STATION")
if VT.probe then
	VT.probe.RegisterEvents()
end
