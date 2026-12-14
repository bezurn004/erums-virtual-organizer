--[[
  VendettaTrade - minimal JSON encoder (Lua 5.1).

  Only encoding is needed: the plugin sends JSON, it never parses it
  (the ingest service's replies are short and matched by plain text).

  Supports nil, booleans, numbers, strings, arrays and string-keyed
  tables. Object keys are sorted so output is stable and testable.
  An empty table encodes as {}.
]]

local VT = VendettaTrade

local json = {}

local escapes = {
	['"'] = '\\"',
	["\\"] = "\\\\",
	["\b"] = "\\b",
	["\f"] = "\\f",
	["\n"] = "\\n",
	["\r"] = "\\r",
	["\t"] = "\\t",
}

local function escape_string(s)
	s = s:gsub('[%c"\\]', function(c)
		return escapes[c] or string.format("\\u%04x", string.byte(c))
	end)
	return '"' .. s .. '"'
end

local function encode_number(n)
	-- NaN and infinity are not valid JSON.
	if n ~= n or n == math.huge or n == -math.huge then
		return "null"
	end
	if n == math.floor(n) and n >= -2^53 and n <= 2^53 then
		-- Not "%d": Lua 5.1 casts it to a C long, which is 32 bits on
		-- Windows, and item type IDs go above 2^31 (3228163295).
		return string.format("%.0f", n)
	end
	return string.format("%.14g", n)
end

-- Returns the array length when t is a plain array (keys 1..n), else nil.
local function array_length(t)
	local n = 0
	for k in pairs(t) do
		if type(k) ~= "number" or k < 1 or k ~= math.floor(k) then
			return nil
		end
		if k > n then n = k end
	end
	if n == 0 then return nil end
	for i = 1, n do
		if t[i] == nil then return nil end
	end
	return n
end

local encode

local function encode_table(t, seen)
	if seen[t] then
		error("json: cannot encode a table that contains itself")
	end
	seen[t] = true
	local parts = {}
	local n = array_length(t)
	local out
	if n then
		for i = 1, n do
			parts[i] = encode(t[i], seen)
		end
		out = "[" .. table.concat(parts, ",") .. "]"
	else
		local keys = {}
		for k in pairs(t) do
			keys[#keys + 1] = tostring(k)
		end
		table.sort(keys)
		for i, k in ipairs(keys) do
			local v = t[k]
			if v == nil then v = t[tonumber(k)] end
			parts[i] = escape_string(k) .. ":" .. encode(v, seen)
		end
		out = "{" .. table.concat(parts, ",") .. "}"
	end
	seen[t] = nil
	return out
end

encode = function(v, seen)
	local tv = type(v)
	if v == nil then
		return "null"
	elseif tv == "boolean" then
		return v and "true" or "false"
	elseif tv == "number" then
		return encode_number(v)
	elseif tv == "string" then
		return escape_string(v)
	elseif tv == "table" then
		return encode_table(v, seen or {})
	end
	-- Functions, userdata and threads have no JSON form.
	return "null"
end

function json.encode(v)
	return encode(v, {})
end

VT.json = json
