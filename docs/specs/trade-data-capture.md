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

### IDs and names

Data is keyed on the game's own IDs and shown with human names ([decision 0006](../decisions/0006-game-ids-as-keys.md)). Phase 0 must confirm:

- that `GetCurrentSystemid`, `GetCurrentSectorid`, `GetCurrentStationID` and `GetSectorIDOfStation` return stable numeric IDs
- that `SplitSectorID(sector_id)` returns the system ID and grid x and y, so the grid label (e.g. `J-11`) can be calculated
- whether item IDs from station merch are the same kind of ID as inventory item IDs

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
| `/vtrade events on\|off\|save` | Phase 0: show game events and their arguments in chat, or save the last 200 to a file (built in 0.2.0) |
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

A copy is saved with `SaveSystemNotes` under the reserved ID `4771`, so it can be copied from `settings/<character>/system4771notes.txt`. The cache file test uses reserved ID `4770`. Both IDs are far above the real system IDs.

How to run the Phase 0 tests in game: [phase0-testing.md](../phase0-testing.md). Results go in [api-findings.md](../api-findings.md).

## Acceptance checks

- **Phase 0:** docking prints real market data and IDs, and one line reaches a listener on the host. Results are written in `docs/api-findings.md`.
- **Phase 1:** docking at a station creates `raw_events` and `price_observations` rows with no typing, and restarting the back end loses nothing.
- At no point does a back-end failure freeze the game or flood chat.

## Open questions

1. Do `GetStationMerchInfo` results include commodities, and are prices per unit?
2. Does `StationSellableInventoryPairs` include items stored at the station, or only cargo?
3. Is the desired-items list per station or nation-wide? (Answered from data in Phases 0 to 2.)
4. What is the payload of `TRANSACTION_COMPLETED`? (The wiki names the best-price event `SYSTEM_BEST_PRICE`, with item, price and station; to confirm.)
5. Can a dedicated cache file hold the outbox between game sessions?
6. Do multi-file plugins work with `dofile` or `loadfile`? If not, keep a single file until it grows. (0.2.0 uses `dofile("json.lua")` and so on, as TargetTools does; to confirm.)
7. How is a `TCPSocket` closed? The wiki lists no close method; `/vtrade ping` reports which method worked.
