# Game API findings

What the Vendetta Online Lua API really does, as far as this project needs it. Phase 0 fills this in; later phases add to it.

Each finding has a **source**:

- **wiki**: stated on the [Vendetta Lua wiki](https://www.vo-wiki.com/racecar2/index.php/API_Index2). Usually right, sometimes out of date.
- **plugin**: seen in another working plugin's code.
- **in game**: confirmed by Blair in the game, with the date and plugin version.

Code that relies on anything not confirmed **in game** carries a `GUESS:` comment. When a finding is confirmed, update its row here and remove the matching `GUESS:` comment.

How to run the tests that fill this page: [phase0-testing.md](phase0-testing.md).

## Plugin loading

| Finding | Source | Status |
|---|---|---|
| `dofile("json.lua")` in `main.lua` loads a file from the plugin's own folder | plugin (TargetTools calls `dofile("ui.lua")`) | To confirm: `/vtrade status` lists each file as `loaded` |

## IDs and locations

| Call | What it returns | Source | Status |
|---|---|---|---|
| `GetCurrentSystemid()` | system ID (number) | wiki | To confirm |
| `GetCurrentSectorid()` | sector ID (number) | wiki | To confirm |
| `SplitSectorID(sectorid)` | `systemid, sectorh, sectorv`: the system and the position on its grid | wiki | To confirm: is `h` the column (A–P) and `v` the row, both starting at 1? |
| `GetSystemID(sectorid)` | system ID of a sector; Lua error on nil | wiki | To confirm |
| `LocationStr(sectorid)` | sector name, e.g. `Itan J-11` (expected); error with no argument | wiki | To confirm the exact format |
| `ShortLocationStr(sectorid)`, `AbbrLocationStr(sectorid)` | shorter forms of the name | wiki | To confirm |
| `SystemNames` | table translating system IDs to names and back | wiki | To confirm its shape |
| `GetCurrentStationID()` | station ID | wiki | To confirm |
| `GetSectorIDOfStation(stationid)` | sector ID of a station | wiki | To confirm |
| `GetStationName(stationid)` | station name; Lua error if the ID is invalid | wiki | To confirm |
| Sector ID formula | Idea to test: `sectorid = (systemid - 1) * 256 + (v - 1) * 16 + h`. `/vtrade dump` prints whether it matches | none yet | To confirm |

## Market

| Call | What it returns | Source | Status |
|---|---|---|---|
| `GetNumStationMerch()` | number of addons, ships and cargo the station sells | wiki | To confirm |
| `GetStationMerchInfo(i)` | table: `price, volume, mass, type, sortgroup, itemid, longdesc, icon, ...` | wiki | To confirm: does it have `name`? Do indexes start at 1? Are commodities included? Is `price` per unit? |
| `GetStationMerchPriceByID(itemid)` | price of an item the station sells | wiki | Not tested yet |
| `StationSellableInventoryPairs()` | iterator like `pairs()`: `itemid, iteminfo` for your items at this station | wiki | To confirm: cargo only, or station storage too? |
| `GetStationSellableInventoryPriceByID(itemid, qty)` | `value, unitprice` the station pays | wiki | To confirm |
| `GetNumStationDesiredItems()`, `GetStationDesiredItem(i)` | number of desired items; name (string) of item `i` | wiki | To confirm |
| `GetBestPriceInfoOfItem(itemid)` | `price, station`: best sell price in this system for a cargo item | wiki | To confirm |
| Merch item IDs vs inventory item IDs | Are they the same kind of ID? | none yet | To confirm ([decision 0006](decisions/0006-game-ids-as-keys.md)) |

## Events

Names from the wiki's [Eventtype](https://www.vo-wiki.com/racecar2/index.php/Eventtype) page. `/vtrade events on` prints each one with its arguments.

| Event | Arguments | Source | Status |
|---|---|---|---|
| `ENTERED_STATION` | | wiki | To confirm; also whether market data is ready when it fires |
| `STATION_UPDATE_PRICE` | not documented | wiki (name only) | To confirm |
| `STATION_UPDATE_DESIREDITEMS` | not documented | wiki (name only) | To confirm |
| `SYSTEM_BEST_PRICE` | `item` (itemid), `price`, `station` (location ID of the station with the best price) | wiki | To confirm. This is the best-price event the capture spec asked about. |
| `TRANSACTION_COMPLETED`, `TRANSACTION_FAILED` | not documented | wiki (name only) | To confirm |
| `INVENTORY_ADD`, `INVENTORY_UPDATE`, `INVENTORY_REMOVE`, `INVENTORY_RECEIVED` | not documented | wiki (name only) | To confirm |
| `SECTOR_CHANGED` | not documented | wiki (name only) | To confirm |
| `PLAYER_ENTERED_GAME` | | plugin (TargetTools) | Works (skeleton, 2026-12-12) |

## Networking (`TCPSocket`)

From the wiki's [TCPSocket](https://www.vo-wiki.com/racecar2/index.php/TCPSocket) page:

- `TCPSocket()` makes a socket. `Connect(host, port)` is non-blocking and returns `1, nil` or `nil, "error"`. The write handler runs when the connect finishes, whether it worked or not; `GetSocketError()` then tells which.
- `Send(str)` may send only part of the string and returns the number of bytes sent.
- `Recv()` returns all available data, or `nil, errno` on an error.
- The wiki lists **no method to close a socket**. `/vtrade ping` tries `Disconnect()`, then `Close()`, and reports which one worked.

| Finding | Source | Status |
|---|---|---|
| One line reaches a listener on `127.0.0.1:47700` | | To confirm |
| The same works when the port is published from a Docker container | | To confirm |
| How to close a socket | | To confirm (see `/vtrade ping` output) |
| What a refused connection looks like (error text) | | To confirm |

## Files and storage

| Finding | Source | Status |
|---|---|---|
| `gkini` entries are capped at about 767 characters | earlier research | Known |
| `SaveSystemNotes(text, id)` writes `settings/<character>/system<id>notes.txt`; `LoadSystemNotes(id)` reads it | wiki | To confirm |
| `SaveSystemNotes` accepts an ID that is not a real system (`4770`, `4771`) | none yet | To confirm |
| Largest text that survives a game restart | | To confirm with `/vtrade cachetest` ([decision 0008](decisions/0008-outbox-persistence.md)) |
| Time to write and read a large file (does the game stutter?) | | To confirm |

## Other

| Finding | Source | Status |
|---|---|---|
| `os.time()` is available (needed for message timestamps) | | To confirm (first line of `/vtrade dump`) |
| `Timer()` with `SetTimeout(ms, fn)`, `Kill()`, `IsActive()` | wiki | Used by the ping timeout |

## Test log

Add one row per test session.

| Date | Plugin version | What was tested | Result |
|---|---|---|---|
| | | | |
