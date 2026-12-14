--[[
  VendettaTrade - networking (Phase 0: /vtrade ping only).

  TCPSocket facts from the Vendetta Lua wiki (page "TCPSocket"):
    sock = TCPSocket()
    ok, err = sock:Connect(host, port)  non-blocking; the write handler is
                                        called when the connect completes,
                                        whether it worked or not
    sock:SetWriteHandler(fn)            called when the connect completes or
                                        there is room to send; nil disables
    sock:SetReadHandler(fn)             called when data can be read
    n = sock:Send(str)                  may send only part of str
    data, errcode = sock:Recv()         all available data; nil on error
    err = sock:GetSocketError()         error flagged on the socket, mostly
                                        useful after the connect completes
  The wiki lists no method to close a socket. See CloseSocket below.

  Nothing here may raise an error into the game: every callback runs
  inside pcall, and failures end in one chat line.
]]

local VT = VendettaTrade

local net = {}

-- Closes a socket. The wiki documents no close method; Disconnect() was
-- confirmed in game (round 2). The others are kept as fallbacks. If none
-- exists we drop the handlers and let the socket be garbage collected.
-- Returns the name of the method that worked, or nil.
local function CloseSocket(sock)
	if not sock then return nil end
	pcall(sock.SetReadHandler, sock, nil)
	pcall(sock.SetWriteHandler, sock, nil)
	for _, name in ipairs({ "Disconnect", "Close", "close" }) do
		local ok, fn = pcall(function() return sock[name] end)
		-- Any non-nil value is tried; pcall reports whether it was callable.
		if ok and fn ~= nil then
			if pcall(fn, sock) then return name end
		end
	end
	return nil
end
net.CloseSocket = CloseSocket

-- Builds the one-line test message. It is a protocol v1 "hello" message,
-- so the same line is valid for the Phase 1 ingest service.
function net.BuildHelloLine()
	local ok_t, now = pcall(function() return os.time() end)
	if not ok_t then now = 0 end
	local char = "unknown"
	pcall(function() char = GetPlayerName() or char end)
	local msg = {
		v = 1,
		id = "ping-" .. tostring(now) .. "-" .. tostring(math.random(100000, 999999)),
		type = "hello",
		ts = now,
		char = char,
		plugin = VT.version,
		payload = {
			plugin_version = VT.version,
			test = "ping",
		},
	}
	return VT.json.encode(msg) .. "\n", msg.id
end

--[[
  Connects to host:port, sends one line, waits for one reply line, then
  closes. Reports progress through report(text). Calls done(result) once,
  where result is a table:
    { ok = bool, stage = "connect" | "send" | "reply" | "timeout",
      detail = string, reply = string or nil, closed_with = string or nil }
]]
function net.Ping(host, port, line, timeout_ms, report, done)
	report = report or function() end
	local finished = false
	local sock
	local timer
	local outbuf = line
	local inbuf = ""
	local connected = false

	local function finish(result)
		if finished then return end
		finished = true
		if timer then pcall(timer.Kill, timer) end
		result.closed_with = CloseSocket(sock)
		if done then pcall(done, result) end
	end

	local function on_write()
		if finished then return end
		if not connected then
			-- First write callback means the connect attempt finished.
			-- GetSocketError returns nothing flagged when it worked (confirmed
			-- in game, 0.2.0: ping to a listener succeeded).
			local err = sock:GetSocketError()
			if err and err ~= "" then
				finish({ ok = false, stage = "connect", detail = tostring(err) })
				return
			end
			connected = true
			report("Connected to " .. host .. ":" .. tostring(port) .. ".")
		end
		if #outbuf > 0 then
			local n = sock:Send(outbuf)
			if n == nil or n < 0 then
				finish({ ok = false, stage = "send", detail = "Send failed: " .. tostring(sock:GetSocketError()) })
				return
			end
			outbuf = outbuf:sub(n + 1)
		end
		if #outbuf == 0 then
			sock:SetWriteHandler(nil)
			report("Sent " .. #line .. " bytes. Waiting for a reply...")
		end
	end

	local function on_read()
		if finished then return end
		local data, errcode = sock:Recv()
		if data == nil or data == "" then
			-- GUESS: empty or nil data means the other end closed the connection.
			if not connected then
				finish({ ok = false, stage = "connect", detail = "error " .. tostring(errcode) })
			else
				finish({ ok = (#outbuf == 0), stage = "reply", detail = "listener closed the connection without replying (error " .. tostring(errcode) .. ")" })
			end
			return
		end
		inbuf = inbuf .. data
		local nl = inbuf:find("\n", 1, true)
		if nl then
			local reply = inbuf:sub(1, nl - 1):gsub("\r$", "")
			finish({ ok = true, stage = "reply", detail = "reply received", reply = reply })
		end
	end

	local ok, err = pcall(function()
		sock = TCPSocket()
		sock:SetWriteHandler(function()
			local cok, cerr = pcall(on_write)
			if not cok then finish({ ok = false, stage = "send", detail = "internal error: " .. tostring(cerr) }) end
		end)
		sock:SetReadHandler(function()
			local cok, cerr = pcall(on_read)
			if not cok then finish({ ok = false, stage = "reply", detail = "internal error: " .. tostring(cerr) }) end
		end)
		local cok, cerr = sock:Connect(host, port)
		if not cok then
			finish({ ok = false, stage = "connect", detail = tostring(cerr) })
			return
		end
		timer = Timer()
		timer:SetTimeout(timeout_ms, function()
			if connected and #outbuf == 0 then
				finish({ ok = true, stage = "timeout", detail = "line sent, but no reply within " .. (timeout_ms / 1000) .. " s" })
			elseif connected then
				finish({ ok = false, stage = "timeout", detail = "connected, but the line was not fully sent" })
			else
				finish({ ok = false, stage = "timeout", detail = "no connection within " .. (timeout_ms / 1000) .. " s" })
			end
		end)
	end)
	if not ok then
		finish({ ok = false, stage = "connect", detail = "internal error: " .. tostring(err) })
	end
end

VT.net = net
