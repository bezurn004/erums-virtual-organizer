# Game API findings

What the Vendetta Online Lua API really does, as far as this project needs it. Phase 0 fills this in; later phases add to it.

Each finding has a **source**:

- **wiki**: stated on the [Vendetta Lua wiki](https://www.vo-wiki.com/racecar2/index.php/API_Index2). Usually right, sometimes out of date.
- **plugin**: seen in another working plugin's code.
- **in game**: seen by Blair in the game. Round 1 used plugin 0.2.0 on 2026-12-14, docked at Esta Outpost (Eo L-4) and Deneb Meditation (Deneb K-5). Raw output is in [phase0-testing.md](phase0-testing.md).

Code that relies on anything not confirmed **in game** carries a `GUESS:` comment. When a finding is confirmed, update its row here and remove the matching `GUESS:` comment.

## Summary of patterns

These are the results that change the design. Details are in the tables below.

1. **Sector IDs are a formula.** `sectorid = (systemid - 1) * 256 + (row - 1) * 16 + column`, where column 1 is A. `SplitSectorID` gives the system, column and row back. This held in Eo (1084 = L-4) and Deneb (843 = K-5), and in the sectors from `SECTOR_CHANGED` (813 = Deneb M-3, 797 = Deneb M-2). The grid label needs no table: only system ID to name is stored, and the game's `SystemNames` table already has that.
2. **Station IDs are a formula too.** `stationid = sectorid * 256 + n`: Esta Outpost 277505 = 1084 × 256 + 1; Deneb Meditation 215809 = 843 × 256 + 1. `n` is the station's number within its sector.
3. **Best-price events use a third kind of ID.** The station in `SYSTEM_BEST_PRICE` and `GetBestPriceInfoOfItem` is `sectorid * 100 + n`: 84301 = Deneb K-5 station 1 (Deneb Meditation) and 81501 = Deneb O-3 station 1 (Ellias Stand in `db-batch/seed/stations.csv`). Convert it to a station ID before storing it.
4. **Two kinds of item ID.** Station merch uses large **item type** IDs (NanoFeed is 1119407124 at both Eo and Deneb). Your own items use small **inventory** IDs (NanoFeed is 159) that belong to one stack of goods: buying the same goods again created item 184 after 183 was sold. Prices must be stored against the item type, so the plugin needs a link from inventory ID to type. Both tables have an `itemtype` field, which is the likely link; round 2 checks it.
5. **Selling back costs about 5%.** At the same station, the sell price is about 94–95% of the buy price (Optics 750 → 711, Synthetic Gems 1000 → 948, Revenant MkII 1499 → 1422). Prices for goods a station does not sell can be far higher (Precious Metals sells for 65 in Eo but 322 in Deneb).
6. **`GetStationSellableInventoryPriceByID(id, qty)` seems to return `sell value, what you paid`**, not `value, unit price` as the wiki says. The second number stays the same at every station (Precious Metals 63 in Eo and Deneb) and matches the price paid where known (Revenant MkII 1499). If so, this gives profit per trade directly. `info.unitcost` is probably the same number; round 2 checks both.
7. **Sellable items include station storage.** After storing cargo, the items were still listed, with `location` = the station ID. Items in the ship show `location` 0.
8. **Trades are not described by their event.** `TRANSACTION_COMPLETED` carries only a counter (2, 3, 4, 5). The item comes from `INVENTORY_ADD` / `INVENTORY_REMOVE` just before it; the price must come from the change in credits. Round 2 logs both to prove this works.
9. **`SYSTEM_BEST_PRICE` is a steady feed.** It fires for every cargo item about once a minute, and also on undocking and on sector changes. Each burst gives the best price in the current system and where it is: other stations' prices without docking there. One oddity to check: after leaving Deneb K-5, items whose best price had been at 84301 were reported at 81501 with the same price. Round 2 docks at Ellias Stand to see whether those prices are real.
10. **The desired-items list looks nation-wide.** Esta Outpost (Eo) and Deneb Meditation (Deneb), both Itani, listed the same items in the same order, apart from one item that changed over 20 minutes. `STATION_UPDATE_DESIREDITEMS` fired about once a minute while docked. Round 2 checks a non-Itani station.

## Plugin loading

| Finding | Source | Status |
|---|---|---|
| `dofile("json.lua")` in `main.lua` loads a file from the plugin's own folder | in game | Confirmed: `/vtrade status` listed all three files as `loaded` |

## IDs and locations

| Call | What it returns | Source | Status |
|---|---|---|---|
| `GetCurrentSystemid()` | system ID: Eo = 5, Deneb = 4 | in game | Confirmed |
| `GetCurrentSectorid()` | sector ID: Eo L-4 = 1084, Deneb K-5 = 843 | in game | Confirmed |
| `SplitSectorID(sectorid)` | `systemid, h, v`; `h` is the column (12 = L), `v` the row, both from 1 | in game | Confirmed (Eo L-4: 5, 12, 4; Deneb K-5: 4, 11, 5) |
| `GetSystemID(sectorid)` | the system ID (Eo L-4 gave 5, which is right) | in game | Confirmed |
| `LocationStr(sectorid)` | long name: `"Eo System, Sector L-4"` | in game | Confirmed (format differs from the wiki's example) |
| `ShortLocationStr(sectorid)` | `"Eo L-4"`, `"Deneb K-5"`: the format the UI should show | in game | Confirmed. Our own label (system name + column letter + row) matches it exactly. |
| `AbbrLocationStr(sectorid)` | `"Eo L4"`, `"Den K5"` | in game | Confirmed |
| `SystemNames` | `SystemNames[5]` = `"Eo"`; the wiki says it also maps names back to IDs | in game | Confirmed for ID → name |
| `GetCurrentStationID()` | station ID: Esta Outpost 277505, Deneb Meditation 215809 | in game | Confirmed |
| `GetSectorIDOfStation(stationid)` | the station's sector ID | in game | Confirmed |
| `GetStationName(stationid)` | `"Esta Outpost"`, `"Deneb Meditation"` | in game | Confirmed for the current station. Round 2 (`/vtrade idscan`) tests other stations. |
| `GetStationFaction(stationid)` | 1 for both Itani stations | in game | Confirmed for Itani; other nations to see |
| `GetCurrentStationType()` | 0 at both stations, although the seed list calls Deneb Meditation a Research station | in game | Not useful for station type so far |
| `GetStationLocation(stationid)` | the same station ID back | in game | Not useful |
| Sector ID formula | `(systemid - 1) * 256 + (v - 1) * 16 + h` | in game | Confirmed in 2 systems |
| Station ID formula | `sectorid * 256 + n` | in game | Seen at 2 stations; the round 2 scan checks all |
| Best-price location formula | `sectorid * 100 + n` | in game | Seen for 2 stations (84301, 81501) |

## Market

| Call | What it returns | Source | Status |
|---|---|---|---|
| `GetNumStationMerch()` | items for sale: 69 at Esta Outpost, 72 at Deneb Meditation, including ships and weapons | in game | Confirmed |
| `GetStationMerchInfo(i)` | table with `name, price, price2, itemid, itemtype, type, sortgroup, volume, mass, locallyproduced, desc, longdesc, extendeddesc, icon, meshfile, meshname, neededlevels, prereqs, usable, iapRequired...` | in game | Confirmed. `name` is there. `icon` is in the field list. `neededlevels` and `sortgroup` are missing for some items. Indexes 1 to n returned all n items; round 2 also checks 0 and n+1. |
| Merch `price` | per-unit price the station charges (`buy_price`) | in game | Confirmed |
| Merch `type` | `"commodities"`, `"ship"`, `"lightweapon"`, `"heavyweapon"`, `"battery"` | in game | Confirmed. Trading needs only `type == "commodities"`. |
| Merch `sortgroup` | `"ore"` for ores, `nil` for other commodities, a weapon group for weapons | in game | Confirmed |
| Merch `itemid` | item **type** ID, the same at every station (NanoFeed 1119407124, Ultra Charge Power Cell 3301744742) | in game | Confirmed |
| `GetStationMerchPriceByID(itemid)` | price of an item the station sells | wiki | Not tested yet |
| `StationSellableInventoryPairs()` | iterator: `inventory id, info` for your items in the ship **and** stored at this station | in game | Confirmed. 30 items both times. |
| Sellable `info` fields | `name, price, price2, itemid, itemtype, unitcost, type, locallyproduced, is_ammorepair, desc, longdesc, icon, neededlevels, prereqs, iapRequired...` | in game | Confirmed |
| Sellable `info.price` | per-unit price the station pays (`sell_price`); Synthetic Hydrocarbons, quantity 2, showed 25, the same as for one unit | in game | Confirmed |
| `GetStationSellableInventoryPriceByID(itemid, qty)` | `sell value for qty, second number` | in game | First value confirmed. Second value: pattern 6 above; round 2 checks. |
| `GetInventoryItemLocation(itemid)` | 0 when in the ship; the station ID when stored | in game | Confirmed |
| `GetNumStationDesiredItems()`, `GetStationDesiredItem(i)` | 10 items; names only, no item ID | in game | Confirmed. Match by name to the commodity list. |
| `GetBestPriceInfoOfItem(itemid)` | `price, location` of the best place in this system to sell an item carried in the ship | in game | Confirmed. Returns `nil` for items stored at a station rather than carried, and for items no station buys. |
| Merch item IDs vs inventory item IDs | different kinds of ID (pattern 4) | in game | Confirmed different. The link between them is round 2. |

## Events

From the `/vtrade events save` output in Deneb, 2026-12-14.

| Event | Arguments | Source | Status |
|---|---|---|---|
| `ENTERED_STATION` | | wiki | Not in the saved log: best-price lines had filled the 200-event log. Round 2 logs it again, with the merch count at that moment. |
| `LEAVING_STATION` | none | in game | Confirmed |
| `STATION_UPDATE_PRICE` | none | in game | Fired once, right after a purchase. Re-read the market when it fires. |
| `STATION_UPDATE_DESIREDITEMS` | none | in game | Fires about once a minute while docked |
| `SYSTEM_BEST_PRICE` | `inventory itemid, price, location` (`sectorid * 100 + n`) | in game | Confirmed. Pattern 9. |
| `TRANSACTION_COMPLETED` | a counter only (2, 3, 4, 5) | in game | Confirmed. Pattern 8. |
| `TRANSACTION_FAILED` | | | Not seen |
| `INVENTORY_ADD` | inventory itemid of the new item (183, 184) | in game | Confirmed. Fired just before `TRANSACTION_COMPLETED` when buying. |
| `INVENTORY_REMOVE` | inventory itemid (183) | in game | Confirmed. Fired just before `TRANSACTION_COMPLETED` when selling. |
| `INVENTORY_UPDATE` | inventory itemid (108, the ship) | in game | Fired three times while flying; probably ship state such as damage or fuel |
| `INVENTORY_RECEIVED` | | | Not seen |
| `SECTOR_CHANGED` | the new sector ID (813, 797) | in game | Confirmed. The plugin must remember the previous sector itself to record the jump. |
| `SHIP_CHANGED` | | | Not seen |
| `PLAYER_ENTERED_GAME` | | plugin (TargetTools) | Works (skeleton, 2026-12-12) |

## Networking (`TCPSocket`)

From the wiki's [TCPSocket](https://www.vo-wiki.com/racecar2/index.php/TCPSocket) page:

- `TCPSocket()` makes a socket. `Connect(host, port)` is non-blocking and returns `1, nil` or `nil, "error"`. The write handler runs when the connect finishes, whether it worked or not; `GetSocketError()` then tells which.
- `Send(str)` may send only part of the string and returns the number of bytes sent.
- `Recv()` returns all available data, or `nil, errno` on an error.
- The wiki lists **no method to close a socket**. `/vtrade ping` tries `Disconnect()`, then `Close()`, and reports which one worked.

| Finding | Source | Status |
|---|---|---|
| One line reaches a listener on `127.0.0.1:47700` and the reply comes back | in game | Confirmed: the listener logged the `hello` line and sent an ack |
| The same works when the port is published from a Docker container | in game | Confirmed: the container saw the connection from 172.17.0.1 |
| The plugin closes the connection after the reply | in game | Confirmed by the listener's `closed` line |
| Which close method worked | | Not recorded: round 2 asks for the `Socket closed with:` line |
| What a refused connection looks like (error text) | | Not recorded: round 2 asks for it |

## Files and storage

| Finding | Source | Status |
|---|---|---|
| `gkini` entries are capped at about 767 characters | earlier research | Known |
| `SaveSystemNotes(text, id)` writes `settings/<character>/system<id>notes.txt`; `LoadSystemNotes(id)` reads it | in game | Confirmed |
| `SaveSystemNotes` accepts an ID that is not a real system (`4770`, `4771`) | in game | Confirmed |
| Largest text that survives a game restart | in game | At least 4 MB (4096 KB): every size tested passed the checksum after a restart |
| Time to write and read a large file | in game | No noticeable pause at any size (undocked, few ships around). Exact times not recorded. |

## Other

| Finding | Source | Status |
|---|---|---|
| `os.time()` is available | in game | Confirmed: Unix seconds (1797220379) |
| `Timer()` with `SetTimeout(ms, fn)` | in game | Confirmed: the dump on docking (1 s delay) and the ping timeout work |

## Test log

| Date | Plugin version | What was tested | Result |
|---|---|---|---|
| 2026-12-14 | 0.2.0 | Phase 0 round 1: tests 1–7 in Eo and Deneb | All passed. Findings above. |
