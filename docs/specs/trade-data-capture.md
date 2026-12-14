# Spec: trade data capture (plugin)

- **Epic:** trade data capture ([decision 0007](../decisions/0007-trading-first.md))
- **Component:** Lua plugin, `plugins/VendettaTrade`
- **Roadmap:** Phase 0 (prove the API), Phase 1 (send core messages), Phase 2 (ledger and inventory messages)
- **Status:** Draft

## Goal

Record market and cargo data automatically while the player plays. Docking at a station should be enough to record its market. The plugin observes and records only; it never buys, sells or flies for the player.

## Starting point

The v0.1.0 skeleton has:

- the `/vtrade` command
- a settings window
- settings stored with `gkini` (in `config.ini`)
- `GUESS` markers for API behaviour the docs do not confirm

Keep these conventions.

## Constraints

- **Lua 5.1** sandbox. Globals must be created with `declare()`.
- **No built-in JSON library.** Bundle a small, GPL-compatible pure-Lua JSON encoder, or write a minimal one. Only *encoding* of tables of strings, numbers, booleans and arrays is needed.
- **`TCPSocket` is non-blocking.**
  - `Connect` returns immediately; success or failure arrives through the write handler.
  - `Send` may send only part of a string.
  - The plugin must keep its own send buffer and use `SetWriteHandler` and `SetReadHandler` callbacks.
  - The community's `tcpsock.lua` line-protocol wrapper is a useful reference.
- The game must never freeze or throw errors because the back end is down. All socket code must be wrapped in `pcall`, and connection failures must be quiet: one chat line, not a flood.

## Data to capture

| Data | Trigger | API (from the Vendetta Lua wiki) | Status |
|---|---|---|---|
| Station identity | `ENTERED_STATION` | `GetCurrentStationID`, `GetStationName`, `GetSectorIDOfStation`, `GetStationFaction`, `GetStationType`, `LocationStr`, `GetCurrentSystemid` | Verify |
| What the station sells and at what price (`buy_price`) | `ENTERED_STATION`, `STATION_UPDATE_PRICE` | `GetNumStationMerch`, `GetStationMerchInfo(i)`, which returns name, price, volume, mass, type and itemid | Verify that commodities are included and prices are per unit |
| What the station pays for owned items (`sell_price`) | `ENTERED_STATION`, `STATION_UPDATE_PRICE` | `StationSellableInventoryPairs`, `GetStationSellableInventoryPriceByID(itemid, qty)` | Verify whether stored items count, or only cargo |
| Shortage list ("reserves running low") | `ENTERED_STATION`, `STATION_UPDATE_DESIREDITEMS` | `GetNumStationDesiredItems`, `GetStationDesiredItem(i)` | Verify |
| Best sale price in the system for cargo (jettison-screen data) | `SYSTEM_BEST_PRICE` (args: itemid, price, station location ID, per the wiki) | `GetBestPriceInfoOfItem(item)` | Verify |
| Trades for the ledger | `TRANSACTION_COMPLETED`, `INVENTORY_ADD/UPDATE/REMOVE` | `GetInventoryItemInfo`, `GetInventoryItemUnitCost`, `GetMoney` | Verify that event payloads let us work out quantity and price |
| Full inventory at all stations (replaces manual reconciliation) | On login, on dock, and on `/vtrade sync` | `PlayerInventoryPairs`, `GetInventoryItemLocation`, `GetInventoryItemQuantity` | Verify |
| Credits | Dock and transactions | `GetMoney` | Likely fine |
| Ship and cargo capacity | Dock, `SHIP_CHANGED` | `GetActiveShipName`, `GetActiveShipMaxCargo`, `GetActiveShipCargoCount` | Likely fine |
| Sector map (which sectors connect, for jump counting) | `SECTOR_CHANGED` | `GetCurrentSectorid`, `SplitSectorID`, `GetSystemID` | Record each consecutive pair of sectors as an edge |
| Sector security | `SECTOR_CHANGED` | `GetSectorMonitoredStatus`, `GetSectorAlignment` | Verify |

Every row marked **Verify** must be confirmed in game during Phase 0. Record the findings in `docs/api-findings.md`.

### What Phase 0 found

Round 1 and round 2 results are in [api-findings.md](../api-findings.md#summary-of-patterns). The points that shape capture:

- **Station IDs** are `sectorid * 256 + n`; every station seen has `n` = 1. The game names every possible station ID, so real stations come from the seed list ([decision 0009](../decisions/0009-seed-station-ids.md)). **Sector IDs** are `(systemid - 1) * 256 + (row - 1) * 16 + column`. Names come from `ShortLocationStr` (`Deneb K-5`) and `SystemNames`.
- **Best-price locations** (`SYSTEM_BEST_PRICE`, `GetBestPriceInfoOfItem`) are `sectorid * 100 + n`. The plugin converts them to station IDs before sending `best_price`.
- **Item IDs:** merch `itemid` is an item type ID, the same at every station. Inventory IDs (sellable items, `INVENTORY_*` events, `SYSTEM_BEST_PRICE`) are per stack and change when goods are bought again. Prices are keyed on the item type. A sellable item's `itemtype` is its merch item type ID (confirmed in round 2), and `unitcost` is what the player paid per unit.
- **Capture only commodities** from merch (`type == "commodities"`). Ships and weapons are in the same list.
- **Sellable items** include goods stored at the station (`location` = station ID) as well as cargo (`location` 0), so one dock gives sell prices for all of them.
- **Trades:** `TRANSACTION_COMPLETED` carries only a counter. A `transaction` message is built from the inventory event just before it plus the change in `GetMoney()`: `INVENTORY_ADD` for a new stack, `INVENTORY_UPDATE` when a stack's quantity changes, `INVENTORY_REMOVE` when the last unit is sold. The plugin keeps each item's last quantity to work out how many changed hands. `TRANSACTION_COMPLETED` also fires when nothing was traded, so only a change in credits counts as a trade. Confirmed in round 2: credits changed by exactly quantity × price.
- **Best prices** arrive as a burst for every cargo item about once a minute. Send a `best_price` message only when a price or location changes. Round 2 confirmed the prices match the other station's own prices; equal prices at two stations can switch the reported location.
- **Desired items** are names only and are the same at every station, Itani and UIT alike. Send them once per change, not per station; match them to commodities by name.
- **Docking:** the market is ready when `ENTERED_STATION` fires; no delay is needed.
- **Connecting:** with no back end running, `Connect` reports nothing; the client needs its own timeout (5 s works). Close sockets with `Disconnect()`.
- `STATION_UPDATE_PRICE` has no arguments; re-read the market when it fires.

### IDs and names

Data is keyed on the game's own IDs and shown with human names ([decision 0006](../decisions/0006-game-ids-as-keys.md)). Phase 0 confirmed:

- `GetCurrentSystemid`, `GetCurrentSectorid`, `GetCurrentStationID` and `GetSectorIDOfStation` return stable numeric IDs
- `SplitSectorID(sector_id)` returns the system ID and grid column and row, so the grid label (e.g. `J-11`) is calculated, and it matches `ShortLocationStr`
- merch item IDs are item type IDs; inventory item IDs are per stack and link to the type through `itemtype`
- seed station IDs are computed as `sectorid * 256 + 1` and confirmed on docking ([decision 0009](../decisions/0009-seed-station-ids.md))

Messages use the format in [docs/protocol.md](../protocol.md).

## Outbox and offline behaviour

- Every captured event becomes a message with a unique `id` and is added to an in-memory **outbox**.
- When connected, messages are sent in order. A message is removed only when the server acknowledges its `id`.
- If the back end is unreachable:
  - Retry with a growing delay, using the `Timer` class.
  - Keep queueing, up to a size cap (e.g. 5,000 messages). Above the cap, drop the oldest and report the count once.
- **Saving the outbox when the game closes** follows [decision 0008](../decisions/0008-outbox-persistence.md): try a dedicated cache file first (likely `SaveSystemNotes` with a reserved ID; `gkini` entries are capped at about 767 characters). If that does not work, rely on the back end being available and gently warn the player, with one chat line, how many updates were not saved.

## Commands and settings

New commands (extending the existing `/vtrade`):

| Command | Purpose |
|---|---|
| `/vtrade status` | Connection state, outbox size, last ack, back-end address |
| `/vtrade connect` / `disconnect` | Manual control |
| `/vtrade sync` | Send a full inventory snapshot now |
| `/vtrade dump [all]` | Phase 0 debug: print what would be captured at this station to chat (built in 0.2.0) |
| `/vtrade ping` | Phase 0: connect to the back end, send one `hello` line, show the reply (built in 0.2.0) |
| `/vtrade events on\|all\|off\|save` | Phase 0: show game events and their arguments in chat (`all` includes `SYSTEM_BEST_PRICE`), or save the last 1,000 to a file (built in 0.2.0, extended in 0.2.1) |
| `/vtrade idscan` | Phase 0 round 2: look up every possible station ID (built in 0.2.1). Not useful: `GetStationName` names every ID, real or not. Can be removed in Phase 1. |
| `/vtrade cachetest write [kb]\|read\|clear` | Phase 0: test a dedicated cache file across a restart (built in 0.2.0) |

In 0.2.0, `/vtrade status` shows the plugin version, which plugin files loaded, the back-end address and the last ping result. Connection state and outbox size come in Phase 1.

New settings (in `config.ini` under `[VendettaTrade]`):

| Key | Default | Meaning |
|---|---|---|
| `backend_host` | `127.0.0.1` | Ingest host. Keep local. |
| `backend_port` | `47700` | Ingest TCP port. Any free port; must match `docker-compose.yml`. |
| `capture_enabled` | `YES` | Turn capture on or off |
| `debug` | `NO` | Extra chat output. In 0.2.0, `YES` prints a dump on every dock. |

The `cargo_alert_pct` placeholder can stay for a later mining feature.

`backend_host`, `backend_port` and `debug` exist from 0.2.0; `capture_enabled` arrives with capture in Phase 1.

---

New settings need validators in `main.lua`, because `/vtrade set` only accepts keys it knows.

## Phase 0 debug: `/vtrade dump`

On docking, or when typed, print to chat:

- station ID and name
- system ID, sector ID, and the result of `SplitSectorID(sector_id)`, checked against the grid label the player can see (e.g. `Itan J-11`)
- the first 10 merch items with prices and item IDs
- sellable items with prices
- the desired-items list
- the best price in the system for up to three cargo items
- the player's name, credits, ship and cargo space

A copy is saved with `SaveSystemNotes` under the reserved ID `4771`, so it can be copied from `settings/<character>/system4771notes.txt`. The cache file test uses reserved ID `4770` and `/vtrade idscan` uses `4772`. All are far above the real system IDs.

How to run the Phase 0 tests in game: [phase0-testing.md](../phase0-testing.md). Results go in [api-findings.md](../api-findings.md).

## Acceptance checks

- **Phase 0:** docking prints real market data and IDs, and one line reaches a listener on the host. Results are written in `docs/api-findings.md`.
- **Phase 1:** docking at a station creates `raw_events` and `price_observations` rows with no typing, and restarting the back end loses nothing.
- At no point does a back-end failure freeze the game or flood chat.

## Open questions

Answered in round 1: merch includes commodities with per-unit prices; sellable items include station storage; `TRANSACTION_COMPLETED` carries only a counter; `SYSTEM_BEST_PRICE` is the best-price event; the cache file holds at least 4 MB; `dofile` works.

Answered in round 2: `itemtype` links inventory items to merch item types and `unitcost` is the price paid; credits change by quantity × price, and a partial sale fires `INVENTORY_UPDATE`; the desired-items list is universe-wide; best prices for other stations are accurate; sockets close with `Disconnect()`; the cache file holds at least 8 MB; `GetStationName` names every ID, so it cannot list stations.

Still open (for Phase 1, no new in-game round needed):

1. Does any trading station have `n` other than 1? The plugin reports each station ID on docking, and ingest flags any that differ from the seed list.
