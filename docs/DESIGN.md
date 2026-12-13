# VendettaTrade — Design Document

**Status:** Draft v0.1 (December 2026)
**Owner:** Blair (`bezurn004`)
**Repo:** https://github.com/bezurn004/vendetta-trade-plugin

This document is the starting point for building VendettaTrade. It records what was learned from an earlier spreadsheet prototype, the architecture that was chosen, and a phased roadmap. It is meant to be read by both humans and Claude Code sessions working in this repo, so it explains *why* as well as *what*.

---

## 1. Purpose

Vendetta Online (VO) rewards trading: stations sell some goods cheaply and pay well for others. Finding the good trades means knowing prices at many stations, which today means flying around and writing prices down by hand.

VendettaTrade will:

1. **Capture** market and cargo data automatically while you play, using a Lua plugin in the game client.
2. **Store** every observation locally in a real database, with full history.
3. **Analyze and display** it in a browser: latest prices, profitable routes, price history, stockpiles and a trade ledger.

### Goals

- No manual price entry. Docking at a station should be enough to record its market.
- Keep every observation over time, so price trends and recovery after big sales can be measured.
- Route suggestions that respect cargo size, available credits, jump count and risk (Grayspace, hostile space).
- Everything runs locally on one Windows PC, using Docker Desktop.
- A codebase that is a good learning and portfolio project: tested, containerized, documented.

### Non-goals (for now)

- No cloud hosting. A proof of concept comes first, then a cloud move can be considered.
- No multi-user or community sharing yet. This is planned for later (see section 11).
- No automated trading. The plugin **observes and records**; it does not buy, sell or fly for the player.
- No in-game route analysis. The plugin stays thin; analysis lives in the back end.

---

## 2. Background: lessons from the spreadsheet prototype

A Google Sheets prototype was built and used for about 800 price observations across 14 Itani stations. It is now **deprecated**. Its data is not trusted for import (see section 9). It taught us the following.

### 2.1 How VO prices behave (observed)

- **Each commodity mostly has two prices.** A station that *produces* an item sells it cheaply. A station that does not produce it pays a much higher price, often 2–3 times as much. Example: Optics sold for 750 at Itani research stations and fetched about 1,460–1,470 at Armand's Dilligence and Armand's Reward (Itan capitols).
- **Station type predicts what a station produces.** In the sample, research stations (Omata Meditation, Ramarak Monitoring, Oan Research, Tellus Research) sold Optics, Gyroscopes, Amplification Modules, Superconductors and Synthetic Gems cheaply. The "producer map" (which station makes what) is therefore a key derived dataset.
- **Common raw ores have nearly flat prices** across stations (Aquean, Carbonic), so they are poor trade goods.
- **Selling drives a station's price down**, and it recovers over time. The rate is unknown; measuring it is a goal.
- **The "reserves running low" list in a station's welcome message was nearly identical at every Itani station sampled** (Doppler Array, Military Research Supplies, Surveillance Equipment and Xang Xi Advanced Robotics appeared at all 14). It may be a nation-wide list rather than per station. To be confirmed with plugin data.
- Example good routes for a 26 cu hold, from single observations:
  - Amplification Module, 155 → 569, about 10,800 profit per hold
  - Silksteel, 296 → 794, about 12,900 per hold
  - Optics, 750 → about 1,465, about 18,500 per hold

### 2.2 What the game shows the player

- **Prices the station charges** (its sell list) are visible when docked.
- **What a station pays for an item** is only shown for items you own: in your cargo or stored at that station. Players carried one unit each of many 1 cu goods to "probe" sale prices.
- The **jettison screen** shows the best sale price *in the current system* for items in your hold.

### 2.3 Why the spreadsheet was abandoned

- Manual entry caused errors:
  - timestamps with no date
  - typos in commodity names
  - cut-and-paste that silently broke hidden helper formulas in 49 rows
- A grid limits views. History charts, maps and multi-stop route planning were impractical.
- Google Sheets import dropped all range-based dropdowns, which was a sign of the platform's limits.

### 2.4 Conventions carried forward

- **Price naming from the player's side:**
  - `buy_price` is what the station **charges** the player (the station's sell price). Shown in the UI as "You buy at".
  - `sell_price` is what the station **pays** the player (the station's buy price). Shown in the UI as "You sell at".
- **Station identity:** stations are referred to by name plus system and sector, e.g. `Pherona Garden · Pherona J-08`. The database uses the game's numeric station and sector IDs where the API provides them.
- **Profit per cu and per full hold** are the primary ranking metrics, since cargo space is the limiting resource.

---

## 3. Architecture overview

```mermaid
flowchart LR
    subgraph PC["Windows PC"]
        VO["Vendetta Online client<br/>VendettaTrade Lua plugin"]
        subgraph DC["Docker Desktop (WSL 2) · docker compose"]
            ING["ingest<br/>Python asyncio TCP listener"]
            DB[("PostgreSQL<br/>raw events + tables + views")]
            API["api<br/>Python FastAPI"]
            WEB["web<br/>browser dashboards"]
        end
        BR["Web browser"]
    end
    VO -- "NDJSON over TCP 127.0.0.1" --> ING
    ING -- "ack per message" --> VO
    ING --> DB
    API --> DB
    WEB --> API
    BR --> WEB
```

**Data flow:**

1. The plugin listens for game events (dock, price update, transaction, inventory change, sector change) and reads the relevant API data.
2. It sends one JSON message per line over a TCP connection to `127.0.0.1:<port>`. This port is published from the `ingest` container.
3. `ingest` validates each message, stores it unchanged in `raw_events`, updates the working tables, and replies with an acknowledgement.
4. Unacknowledged messages stay in the plugin's outbox and are resent. Duplicates are ignored using the message ID.
5. `api` serves REST endpoints and a WebSocket over the database. `web` is the browser UI.

**Why TCP to localhost:** the game's `TCPSocket` class supports plain TCP. HTTPS to an outside service is not known to be possible from the plugin. Talking to a service on the same machine avoids that problem entirely.

---

## 4. Component: Lua plugin (`plugins/VendettaTrade`)

The existing v0.1.0 skeleton has:

- the `/vtrade` command
- a settings window
- settings stored with `gkini` (in `config.ini`)
- `GUESS` markers for API behaviour the docs do not confirm

Keep these conventions.

### 4.1 Constraints

- **Lua 5.1** sandbox. Globals must be created with `declare()`.
- **No built-in JSON library.** Bundle a small, GPL-compatible pure-Lua JSON encoder, or write a minimal one. Only *encoding* of tables of strings, numbers, booleans and arrays is needed.
- **`TCPSocket` is non-blocking.**
  - `Connect` returns immediately; success or failure arrives through the write handler.
  - `Send` may send only part of a string.
  - The plugin must keep its own send buffer and use `SetWriteHandler` and `SetReadHandler` callbacks.
  - The community's `tcpsock.lua` line-protocol wrapper is a useful reference.
- The game must never freeze or throw errors because the back end is down. All socket code must be wrapped in `pcall`, and connection failures must be quiet: one chat line, not a flood.

### 4.2 Data to capture

| Data | Trigger | API (from the Vendetta Lua wiki) | Status |
|---|---|---|---|
| Station identity | `ENTERED_STATION` | `GetCurrentStationID`, `GetStationName`, `GetSectorIDOfStation`, `GetStationFaction`, `GetStationType`, `LocationStr`, `GetCurrentSystemid` | Verify |
| What the station sells and at what price (`buy_price`) | `ENTERED_STATION`, `STATION_UPDATE_PRICE` | `GetNumStationMerch`, `GetStationMerchInfo(i)`, which returns name, price, volume, mass, type and itemid | Verify that commodities are included and prices are per unit |
| What the station pays for owned items (`sell_price`) | `ENTERED_STATION`, `STATION_UPDATE_PRICE` | `StationSellableInventoryPairs`, `GetStationSellableInventoryPriceByID(itemid, qty)` | Verify whether stored items count, or only cargo |
| Shortage list ("reserves running low") | `ENTERED_STATION`, `STATION_UPDATE_DESIREDITEMS` | `GetNumStationDesiredItems`, `GetStationDesiredItem(i)` | Verify |
| Best sale price in the system for cargo (jettison-screen data) | Event fired when that best price changes (args: item, price, station) | `GetBestPriceInfoOfItem(item)` | Verify the event name |
| Trades for the ledger | `TRANSACTION_COMPLETED`, `INVENTORY_ADD/UPDATE/REMOVE` | `GetInventoryItemInfo`, `GetInventoryItemUnitCost`, `GetMoney` | Verify that event payloads let us work out quantity and price |
| Full inventory at all stations (replaces manual reconciliation) | On login, on dock, and on `/vtrade sync` | `PlayerInventoryPairs`, `GetInventoryItemLocation`, `GetInventoryItemQuantity` | Verify |
| Credits | Dock and transactions | `GetMoney` | Likely fine |
| Ship and cargo capacity | Dock, `SHIP_CHANGED` | `GetActiveShipName`, `GetActiveShipMaxCargo`, `GetActiveShipCargoCount` | Likely fine |
| Sector map (which sectors connect, for jump counting) | `SECTOR_CHANGED` | `GetCurrentSectorid`, `SplitSectorID`, `GetSystemID` | Record each consecutive pair of sectors as an edge |
| Sector security | `SECTOR_CHANGED` | `GetSectorMonitoredStatus`, `GetSectorAlignment` | Verify |

Every row marked **Verify** must be confirmed in game during Phase 0 (section 8). Record the findings in `docs/api-findings.md`.

### 4.3 Outbox and offline behaviour

- Every captured event becomes a message with a unique `id` and is added to an in-memory **outbox**.
- When connected, messages are sent in order. A message is removed only when the server acknowledges its `id`.
- If the back end is unreachable:
  - Retry with a growing delay, using the `Timer` class.
  - Keep queueing, up to a size cap (e.g. 5,000 messages). Above the cap, drop the oldest and report the count once.
- **Saving the outbox when the game closes** is an open question. Candidates:
  - `gkini` (simple, but `config.ini` was not designed for bulk data)
  - `SaveSystemNotes(text, id)`, which writes `settings/<character>/system<id>notes.txt`; a reserved ID could be used as a file
  - `SaveMissionNotes`

  Prototype these in Phase 0 and pick one. Until then, unsent events are lost if the game closes while the back end is down, which is acceptable early on.

### 4.4 Commands and settings

New commands (extending the existing `/vtrade`):

| Command | Purpose |
|---|---|
| `/vtrade status` | Connection state, outbox size, last ack, back-end address |
| `/vtrade connect` / `disconnect` | Manual control |
| `/vtrade sync` | Send a full inventory snapshot now |
| `/vtrade dump` | Phase 0 debug: print what would be captured at this station to chat |

New settings (in `config.ini` under `[VendettaTrade]`):

| Key | Default | Meaning |
|---|---|---|
| `backend_host` | `127.0.0.1` | Ingest host. Keep local. |
| `backend_port` | `47700` | Ingest TCP port. Any free port; must match `docker-compose.yml`. |
| `capture_enabled` | `YES` | Turn capture on or off |
| `debug` | `NO` | Extra chat output |

The `cargo_alert_pct` placeholder can stay for a later mining feature.

---

## 5. Wire protocol (plugin ↔ ingest)

- **Transport:** TCP, newline-delimited JSON (NDJSON). One message per line, UTF-8.
- **Direction:** the plugin sends events; the server sends acknowledgements.
- **Envelope** (every plugin message):

```json
{
  "v": 1,
  "id": "a1b2c3d4-0001",
  "type": "station_snapshot",
  "ts": 1765547160,
  "char": "CharacterName",
  "plugin": "0.2.0",
  "payload": { }
}
```

| Field | Meaning |
|---|---|
| `v` | Protocol version. The server rejects versions it does not know. |
| `id` | Unique message ID. Suggested format: `<session id>-<sequence>`, where the session ID is a SHA1 of character name plus login time (`SHA1()` is available in the API). Used for deduplication. |
| `type` | One of the types below |
| `ts` | Unix time in seconds, from the client (`os.time()`, to be verified) |
| `char` | Character name (`GetPlayerName()`), so several characters can share one database |
| `payload` | Type-specific data |

**Message types (v1):**

| `type` | Payload (summary) |
|---|---|
| `hello` | plugin version, game version, platform. Sent on connect. |
| `docked` | `station_id`, `station_name`, `sector_id`, `system_id`, `faction`, `station_type`, `credits`, `ship`, `cargo_max`, `cargo_used` |
| `station_snapshot` | `station_id`; `merch` (array of `{itemid, name, buy_price, volume, mass, type}`); `sellable` (array of `{itemid, name, sell_price, quantity}`); `desired` (array of item names) |
| `price_update` | `station_id` plus a partial `merch` or `sellable` list (for `STATION_UPDATE_PRICE`) |
| `best_price` | `item_name`, `price`, `station_id` (best price in the current system for cargo) |
| `transaction` | `kind` (`buy`, `sell`, `other`), `item_name`, `quantity`, `unit_price`, `station_id`, `credits_after` |
| `inventory_snapshot` | array of `{itemid, name, quantity, location_station_id, container, unit_cost}` |
| `sector_changed` | `from_sector_id`, `to_sector_id`, `system_id`, `monitored_status` |
| `undocked` | `station_id` |

**Server reply:** `{"ack": "<id>"}`, or `{"nack": "<id>", "error": "<reason>"}` for an invalid message. A nacked message is logged and dropped by the plugin, not retried forever.

Changes to the protocol must bump `v` and be documented here, with the server accepting the old version for at least one release.

---

## 6. Component: back end (Python)

### 6.1 Ingest service (`backend/ingest`)

- `asyncio` TCP server listening on `0.0.0.0:47700` inside the container. It is published to the host as `127.0.0.1:47700` only, never exposed to the network.
- Validates each line against **Pydantic** models per message type.
- In one database transaction:
  1. Insert into `raw_events`. A unique constraint on `msg_id` makes duplicates a no-op.
  2. Update the working tables.
  3. Commit.
  4. Send the ack.
- Structured logging (JSON lines). Counters for messages per type and nacks.

### 6.2 Database (PostgreSQL 16, `db/`)

Schema changes are managed with **Alembic** migrations. Proposed core tables:

| Table | Key columns | Notes |
|---|---|---|
| `raw_events` | `msg_id` (unique), `type`, `char`, `ts`, `received_at`, `payload` (JSONB), `protocol_v` | Append-only. Everything can be rebuilt from this. |
| `systems` | `system_id`, `name`, `space` (Itani / UIT / Serco / Grayspace) | Seeded from reference data (section 6.5) |
| `sectors` | `sector_id`, `system_id`, `name`, `monitored_status` | Filled in as they are seen |
| `sector_links` | `from_sector_id`, `to_sector_id`, `first_seen`, `last_seen` | Built from `sector_changed`; the jump graph |
| `stations` | `station_id`, `name`, `sector_id`, `faction`, `station_type` | Seeded, then confirmed by `docked` |
| `commodities` | `item_name` (unique), `itemid`, `class`, `volume_cu`, `mass_kg`, `trade_xp` | Seeded from the wiki, then confirmed by `merch` data |
| `price_observations` | `station_id`, `item`, `observed_at`, `buy_price`, `sell_price`, `source`, `char`, `msg_id` | One row per item per snapshot. The core time series. |
| `desired_items` | `station_id`, `item`, `observed_at` | Shortage lists over time |
| `best_price_observations` | `system_id`, `item`, `station_id`, `price`, `observed_at` | From the jettison-screen data |
| `transactions` | `char`, `ts`, `kind`, `item`, `quantity`, `unit_price`, `station_id`, `credits_after` | The ledger |
| `inventory_snapshots` | `char`, `taken_at`, `item`, `quantity`, `location_station_id`, `unit_cost` | Latest snapshot = current stockpile |
| `characters` | `char`, `first_seen`, `last_seen` | |

**Views** (plain or materialized):

- `latest_prices`: newest buy and sell price per station and item.
- `producer_map`: station × item, classed as "produces (cheap)" or "pays a premium".
- `route_candidates`: buy at A, sell at B, with profit per unit, per cu and per hold (per ship), capital needed, and price age.
- `price_recovery`: sell-price series after each large `transaction` sale, used to estimate recovery rate.

### 6.3 API service (`backend/api`)

**FastAPI**, with automatic OpenAPI docs at `/docs`. Initial endpoints:

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness, and whether the database is reachable |
| `GET /stations`, `GET /stations/{id}` | Station list and detail, including latest market |
| `GET /prices/latest?station=&item=&max_age_days=` | Latest prices |
| `GET /prices/history?station=&item=` | Time series for charts |
| `GET /routes?cargo_cu=&credits=&max_jumps=&max_age_days=&allow_grayspace=&allow_serco=` | Ranked trade routes |
| `GET /producer-map` | Station × commodity classification |
| `GET /stockpile?char=` | Current inventory by location, with value at best known price |
| `GET /ledger?char=&from=&to=` | Transactions and realized profit |
| `GET /shortages?max_age_days=` | Recent shortage lists |
| `WS /live` | Pushes events as they arrive, e.g. "docked at X" and that station's best trades |

**Route ranking (v1):**

- For each item, take the cheapest fresh `buy_price` and the highest fresh `sell_price`.
- Units per hold = `min(floor(cargo / volume), floor(credits / buy_price))`.
- Jumps = shortest path in `sector_links`, using `networkx` or a recursive SQL query.
- Sort by profit per hold, with profit per jump and per minute as alternatives.
- Exclude Grayspace and Serco unless allowed.

Later: multi-stop loops (A → B → C → A) and a penalty for price drops from selling large quantities.

### 6.4 Web UI (`web/`)

**Proposed:** React + TypeScript with Vite, a charting library (ECharts or Recharts) and D3 for a map. *Open decision: confirm before Phase 3.* A simpler option for the first iteration is server-rendered pages (FastAPI + Jinja2 + HTMX), which keeps everything in Python.

Initial views:

1. **Live dock panel:** current station, what it pays for your cargo, best next stops.
2. **Market board:** pick a system to see the latest prices per station, shaded by age.
3. **Route planner:** filters for ship and cargo size, credits, maximum jumps and risk.
4. **Price history:** a chart per item and station, including recovery after sales.
5. **Producer map:** a station × commodity grid.
6. **Stockpile and ledger:** what is stored where, its value, and profit over time.
7. Later: a **universe map** with routes drawn on it.

### 6.5 Reference data

Seed `systems`, `stations` and `commodities` from the vo-wiki (Station Locations page; Trade Goods by Class of Goods page): 111 stations and 170 commodities with volume, mass and trade XP. The spreadsheet prototype already has these as clean tables, and they can be exported to CSV under `db/seed/`. Plugin data then confirms or corrects them, and in-game values win.

Grayspace systems: Bractus, Edras, Helios, Latos, Odia, Pelatus, Sedina, Ukari.

---

## 7. Repository layout (proposed)

```
vendetta-trade-plugin/
├── README.md
├── CLAUDE.md                  # guidance for Claude Code sessions
├── LICENSE                    # GPLv3
├── docs/
│   ├── DESIGN.md              # this document
│   ├── api-findings.md        # Phase 0 results: what each VO API call really returns
│   └── protocol.md            # optional: split out section 5 when it grows
├── plugins/
│   └── VendettaTrade/
│       ├── main.lua           # existing skeleton; entry point
│       ├── json.lua           # minimal JSON encoder
│       ├── net.lua            # TCP client, buffering, outbox, reconnect
│       └── capture.lua        # event handlers → messages
├── backend/
│   ├── pyproject.toml
│   ├── src/vtrade/
│   │   ├── ingest/            # asyncio TCP server
│   │   ├── api/               # FastAPI app
│   │   ├── models/            # Pydantic message models
│   │   ├── db/                # SQLAlchemy models, Alembic migrations
│   │   └── analysis/          # routes, producer map, recovery
│   └── tests/
├── db-ingest/
│   └── seed/                  # stations.csv, commodities.csv, systems.csv
├── web/                       # front end (Phase 3)
├── tools/
│   └── fake_client.py         # replays sample NDJSON into ingest, for testing without the game
├── docker-compose.yml
└── .github/workflows/ci.yml
```

The repo name says "plugin", but this monorepo holds the whole system. Renaming it (e.g. `vendetta-trade`) is optional; GitHub redirects old URLs.

**Plugin file split:** if VO only loads `main.lua`, use `dofile` or `loadfile` with the plugin's own path to load the other files (to verify in game). If that is awkward, keep a single file until it grows.

---

## 8. Roadmap

Each phase ends with a clear **exit check**. Keep the phases small; each should be done in days, not weeks.

### Phase 0: prove the risky assumptions (plugin only)

- [ ] `/vtrade dump` prints to chat on docking: station ID and name, the first 10 merch items with prices, sellable items with prices, and the desired-items list.
- [ ] Log what each event in section 4.2 delivers. Write the results in `docs/api-findings.md`, including surprises.
- [ ] Minimal TCP test: on `/vtrade ping`, connect to `127.0.0.1:47700` and send one line. On Windows, run a listener with `python -c` using `socket`, or `ncat -l 47700`, and confirm it arrives. Also test against a port published from a Docker container.
- [ ] Prototype outbox persistence (section 4.3) and choose a method.
- [ ] Test whether multi-file plugins (`dofile`) work.

**Exit check:** docking prints real market data, and one line reaches a listener on the host.

### Phase 1: ingest and database

- [ ] `docker-compose.yml` with `db` (Postgres 16) and `ingest`. Publish `127.0.0.1:47700`. Keep the database in a named volume.
- [ ] Pydantic models for protocol v1. Alembic migration for the core tables. Load the reference data.
- [ ] Plugin: JSON encoder, TCP client with buffering, acks, outbox and reconnect. Send `hello`, `docked`, `station_snapshot` and `sector_changed`.
- [ ] `tools/fake_client.py` replays recorded NDJSON for tests.
- [ ] pytest for ingest: validation, deduplication, ack and nack. CI runs `ruff` and `pytest` on every pull request.

**Exit check:** docking at a station creates `raw_events` and `price_observations` rows with no typing, and restarting the back end loses nothing.

### Phase 2: API and core analysis

- [ ] FastAPI service in compose: `/health`, `/stations`, `/prices/latest`, `/prices/history`, `/routes` (v1 ranking), `/producer-map`.
- [ ] Plugin: `transaction`, `inventory_snapshot`, `best_price` and `price_update` messages.
- [ ] `/stockpile` and `/ledger` endpoints.
- [ ] Tests for route ranking with fixed data.

**Exit check:** `/routes` returns sensible ranked trades from real captured data, matching what you would work out by hand.

### Phase 3: web UI

- [ ] Confirm the front-end choice (section 6.4).
- [ ] Market board, route planner, price history, stockpile and ledger views.
- [ ] Live dock panel using `WS /live`.

**Exit check:** a play session can be run with the browser open beside the game, and it shows where to go next.

### Phase 4: deeper analysis

- [ ] Jump-aware routes from `sector_links`; risk flags from sector security and space.
- [ ] Price-recovery estimates after large sales.
- [ ] Multi-stop loop planner.
- [ ] Universe map.
- [ ] Mining support, using the `cargo_alert_pct` placeholder.

### Phase 5: hardening, and preparing for others (later)

- [ ] Backups (`pg_dump` script). Configuration through environment variables. A versioned plugin release zip.
- [ ] Install guide for other players.
- [ ] Design for multiple users (section 11) before any cloud work.

---

## 9. Data migration from the spreadsheet

The spreadsheet's **price data is not imported by default**:

- It is stale.
- 49 rows have broken helper formulas.
- 49 rows have timestamps with no date.

Its **reference tables** (stations, commodities, systems) are clean and should be exported to `db/seed/`. If a historical baseline is wanted later, an optional one-off import script can load the price rows that pass validation, tagged with `source = 'spreadsheet'`.

---

## 10. Local development environment

- **Host:** Windows, with the Vendetta Online client installed natively.
- **Containers:** Docker Desktop with the WSL 2 back end, run with `docker compose up`.
- **Networking:** containers publish ports on `127.0.0.1` only. The game client on Windows connects to `127.0.0.1:47700`, which Docker Desktop forwards to the `ingest` container. The browser uses the API and web ports the same way.
- **Python:** 3.12+. Dependencies are managed in `backend/pyproject.toml`; `uv` or `pip` both work. Tooling: `ruff` (lint and format), `pytest`, optionally `mypy`.
- **Plugin development:** copy or symlink `plugins/VendettaTrade` into the game's `plugins` folder (see README), then reload with `/lua ReloadInterface()`.
- **Secrets:** none needed for local use. The database password goes in a git-ignored `.env` file.

---

## 11. Future: community use (not now)

To consider before anything is shared or hosted:

- **Rules:** check that Vendetta's plugin and terms-of-service rules allow collecting and sharing market data. Ask the developers if unclear.
- **Privacy:** character names appear in events. Shared data should be anonymized or opt-in.
- **Trust:** shared price data can be wrong or deliberately faked. Weight data by reporter reputation and agreement between reporters.
- **Multi-user:** accounts, API keys for each plugin install, rate limits.
- **Hosting:** containers to AWS (e.g. ECS and RDS), defined in Terraform. The plugin would then need a way to reach a remote server without HTTPS, for example through a small local relay. This is a known open problem.

---

## 12. Open questions

1. Do `GetStationMerchInfo` results include commodities, and are prices per unit? *(Phase 0)*
2. Does `StationSellableInventoryPairs` include items stored at the station, or only cargo? *(Phase 0)*
3. Is the desired-items list per station or nation-wide? *(Phase 0 to 2, from data)*
4. What is the exact event name and payload for best-price changes, and for `TRANSACTION_COMPLETED`? *(Phase 0)*
5. How should the outbox be saved between game sessions? *(Phase 0)*
6. Do multi-file plugins work with `dofile`? *(Phase 0)*
7. Front end: React + TypeScript, or Python server-rendered pages first? *(before Phase 3)*
8. Rename the repo to reflect the whole system? *(any time)*

---

## 13. References

- Vendetta Lua API index: https://vo-wiki.com/racecar2/index.php/API_Index2
- `TCPSocket` class: https://vo-wiki.com/racecar2/index.php/TCPSocket
- Event types: https://vo-wiki.com/racecar2/index.php/Eventtype
- Plug-in scripting tutorial: https://www.vo-wiki.com/racecar2/index.php/Plug-in_scripting_tutorial
- Station locations (reference data): https://www.vo-wiki.com/wiki/Station_Locations
- Trade goods with volume, mass and XP (reference data): https://www.vo-wiki.com/wiki/Trade_Goods_by_Class_of_Goods
- In-game trading basics: https://www.vendetta-online.com/manual/gam_trading.html
