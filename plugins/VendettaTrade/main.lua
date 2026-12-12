--[[
  VendettaTrade - trading and mining helper for Vendetta Online.

  Skeleton version: registers the /vtrade command, opens a small settings
  window, and saves settings between sessions.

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
VT.version = "0.1.0"
VT.command = "vtrade"

-- Settings live in config.ini under this section.
local INI_SECTION = "VendettaTrade"

-- Every setting with its default. Values are stored as strings in config.ini.
VT.defaults = {
	open_on_login = "NO",   -- open the window when entering the game
	cargo_alert_pct = "90", -- placeholder for a future mining "cargo nearly full" alert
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

-- Slash command -------------------------------------------------------------

local function usage()
	msg("/" .. VT.command .. "            open the window")
	msg("/" .. VT.command .. " settings   list saved settings")
	msg("/" .. VT.command .. " set <key> <value>   change a setting")
	msg("/" .. VT.command .. " help       show this help")
end

-- args is a table of space-separated words, or nil when none were given.
function VT.Command(_, args)
	local sub = args and args[1] and string.lower(args[1]) or nil
	if sub == nil or sub == "open" then
		VT.Open()
	elseif sub == "settings" then
		for key in pairs(VT.defaults) do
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
	end
end

-- Startup -------------------------------------------------------------------

VT.LoadSettings()
RegisterUserCommand(VT.command, VT.Command)
RegisterEvent(VT, "PLAYER_ENTERED_GAME")
