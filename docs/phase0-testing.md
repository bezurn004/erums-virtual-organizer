# Phase 0 in-game tests

These steps check the risky assumptions in [DESIGN.md, Phase 0](DESIGN.md#phase-0-prove-the-risky-assumptions-plugin-only). Write what you find in [api-findings.md](api-findings.md): change "To confirm" to what you saw, and add a row to the test log at the bottom.

Plugin version for these tests: **0.2.0**.

## Before you start

1. Copy the whole `plugins/VendettaTrade` folder into the game's `plugins` folder (see the README). It now holds four files: `main.lua`, `json.lua`, `net.lua` and `probe.lua`.
2. Start the game, or type `/lua ReloadInterface()` if it is already running.
3. Copying chat text: the long outputs are also saved to a file, `settings/<character>/system4771notes.txt` in the game folder, so you can paste from there instead of from chat.

## Test 1: multi-file plugin

1. Type `/vtrade status`.
2. **Expect:** `VendettaTrade 0.2.0`, then `json.lua: loaded`, `net.lua: loaded`, `probe.lua: loaded`.
3. If any file says `FAILED`, copy the line. The other tests need these files, so stop here and report it.

## Test 2: `/vtrade dump` and IDs

1. Dock at a station you know, for example one in Itan.
2. Type `/vtrade dump`.
3. Check these lines:
   - `os.time():` shows a large number (seconds since 1970).
   - `GetCurrentSystemid()`, `GetCurrentSectorid()` and `GetCurrentStationID()` show numbers.
   - `LocationStr(sectorid)` matches the sector you are in (compare with the nav map).
   - `SplitSectorID(sectorid)` shows `systemid`, `h` and `v`.
   - `Computed label:` says `MATCHES LocationStr`, or shows the label it worked out.
   - `Formula ... MATCHES sectorid` or `does not match`. Either answer is useful.
   - Merch: 10 items with `itemid`, `name` and `price`. Compare two or three prices with the station's buy screen. Is the price per unit? Are commodities in the list?
   - `fields of item 1:` lists the field names the game gives. Copy this line.
   - Sellable: if you carry cargo, compare the price with the station's sell screen. Then store something at the station, take nothing in your hold, and dump again: does the stored item appear?
   - Desired items: compare with the station's "reserves running low" list.
4. Do the same at a station in a **second system**, so the ID pattern can be compared.
5. Optional: `/vtrade dump all` prints every merch item.

## Test 3: dump on docking

1. Type `/vtrade set debug YES`.
2. Undock and dock again.
3. **Expect:** about a second after docking, the dump prints by itself. Check the merch list is filled (not 0 items). If it is empty, that tells us market data arrives after `ENTERED_STATION`.
4. Type `/vtrade set debug NO` to turn it off.

## Test 4: game events

1. Type `/vtrade events on`.
2. Do each of these and watch chat for `event ...` lines:
   - dock and undock
   - buy one unit of a commodity, then sell it back
   - jump to another sector
   - open the jettison screen with cargo aboard (for `SYSTEM_BEST_PRICE`)
3. Type `/vtrade events save` to write the last 200 events to `system4771notes.txt`, then `/vtrade events off`.
4. In api-findings.md, note each event's arguments. For the buy and sell, check whether the arguments tell us the item, the quantity and the price.

## Test 5: `/vtrade ping` to a listener on Windows

You need Python 3 on Windows.

1. In a terminal in the repository folder, run `python tools/listen.py`. It prints `Listening on 127.0.0.1:47700`. If Windows Firewall asks, allow access on private networks.
2. In the game, type `/vtrade ping`.
3. **Expect in the game:** `Connected to 127.0.0.1:47700`, then `Ping OK, the line arrived and the listener replied: {"ack": "ping-..."}`, then `Socket closed with: Disconnect` (or another method name).
4. **Expect in the terminal:** a line with `-> {"char":"<your character>", ... "type":"hello" ...}` and a line with `<- {"ack": ...}`.
5. Stop the listener with Ctrl+C (it stops within a second; with the first version of `listen.py`, Ctrl+C did nothing on Windows, so close the terminal window instead) and type `/vtrade ping` again. **Expect:** one line saying `Ping FAILED at connect: ...`, and the game keeps running normally. Copy the error text.
6. Copy the `Socket closed with:` line into api-findings.md. If it says `no close method found`, say so; Phase 1 needs to know.

## Test 6: `/vtrade ping` to a Docker container

Docker Desktop must be running.

1. In the repository folder, run one of these:
   - Command Prompt: `docker run --rm -p 127.0.0.1:47700:47700 -v "%cd%\tools:/tools" python:3.12-slim python /tools/listen.py --host 0.0.0.0`
   - PowerShell: `docker run --rm -p 127.0.0.1:47700:47700 -v "${PWD}\tools:/tools" python:3.12-slim python /tools/listen.py --host 0.0.0.0`
2. In the game, type `/vtrade ping`.
3. **Expect** the same results as Test 5. Stop the container with Ctrl+C.

## Test 7: cache file across a restart

This tests [decision 0008](decisions/0008-outbox-persistence.md): can a dedicated file hold the outbox?

1. Type `/vtrade cachetest write 64`. **Expect:** `Wrote ... bytes ... in 0.xx s` and `Immediate read-back: OK`. Note whether the game paused while writing.
2. Quit the game completely and start it again.
3. Type `/vtrade cachetest read`. **Expect:** `OK: ... bytes, checksum matches`.
4. Repeat steps 1 to 3 with bigger sizes: `512`, then `4096` (4 MB). Stop at the first size that fails or makes the game pause noticeably.
5. Record in api-findings.md: the largest size that worked, the time each write took, and any `DIFFERENT` or `FAILED` lines.
6. When done, type `/vtrade cachetest clear` to empty the test file.

For scale: the outbox cap in the spec is 5,000 messages. A station snapshot is roughly 1 to 3 KB, so a full outbox is a few MB.

## Afterwards

- Tick the Phase 0 items in `docs/DESIGN.md` that passed.
- Remove the `GUESS:` comments in the plugin for anything now confirmed.
- Set [decision 0008](decisions/0008-outbox-persistence.md) to Accepted, or write a new decision if the cache file did not work.
