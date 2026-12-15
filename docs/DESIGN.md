# VendettaTrade — Design Overview

**Status:** v0.2 (December 2026)
**Owner:** Blair (`bezurn004`)
**Repo:** https://github.com/bezurn004/vendetta-trade-plugin

Start here. This page gives the goals, the architecture and the roadmap. Details live in smaller documents, listed below, so each can change without touching the rest. It is meant for both humans and Claude Code sessions working in this repo.

## Documentation map

| Document | What it holds |
|---|---|
| [`docs/user-guide.md`](user-guide.md) | For players: running and troubleshooting the back end, and the `/vtrade` commands |
| `docs/DESIGN.md` (this page) | Goals, architecture, repository layout, roadmap with checklists |
| [`docs/decisions/`](decisions/) | One short record per decision: what, why, alternatives |
| [`docs/specs/`](specs/) | One spec per epic or component, with acceptance checks |
| [`docs/protocol.md`](protocol.md) | Wire protocol between the plugin and the back end |
| [`docs/background.md`](background.md) | What the spreadsheet prototype taught about VO prices |
| [`docs/api-findings.md`](api-findings.md) | What each game API call really returns (written in Phase 0) |
| [`docs/phase0-testing.md`](phase0-testing.md) | Step-by-step in-game tests for Phase 0 |
| [`docs/phase1-testing.md`](phase1-testing.md) | Step-by-step tests for Phase 1: back end and plugin together |
| [`docs/phase2-testing.md`](phase2-testing.md) | Step-by-step tests for Phase 2: trades, inventory, best prices and the API |

When something changes: update the spec it affects, add a decision record if a choice was made, and tick the roadmap checkbox here when an item is finished.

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
- No multi-user or community sharing yet. This is planned for later (see [specs/community-use.md](specs/community-use.md)).
- No automated trading. The plugin **observes and records**; it does not buy, sell or fly for the player.
- No in-game route analysis. The plugin stays thin; analysis lives in the back end.

### Epics

1. **Trade data capture** (current focus): record prices, shortages, trades and inventory, and turn them into route suggestions. See [decision 0007](decisions/0007-trading-first.md).
2. **Mining** (later): a secondary epic, not in focus now. It gets its own spec when work starts.

---

## 2. Architecture overview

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
2. It sends one JSON message per line over a TCP connection to `127.0.0.1:47700`. This port is published from the `ingest` container.
3. `ingest` validates each message, stores it unchanged in `raw_events`, updates the working tables, and replies with an acknowledgement.
4. Unacknowledged messages stay in the plugin's outbox and are resent. Duplicates are ignored using the message ID.
5. `api` serves REST endpoints and a WebSocket over the database. `web` is the browser UI.

Why this design: [decision 0002](decisions/0002-local-tcp-architecture.md). Message format: [protocol.md](protocol.md).

| Component | Spec |
|---|---|
| Lua plugin | [specs/trade-data-capture.md](specs/trade-data-capture.md) |
| Ingest service and database | [specs/ingest-and-database.md](specs/ingest-and-database.md) |
| API and analysis | [specs/api-and-analysis.md](specs/api-and-analysis.md) |
| Web UI | [specs/web-ui.md](specs/web-ui.md) |

### Key conventions

- **Prices** are named from the player's side: `buy_price` is what the station charges, `sell_price` is what it pays ([decision 0003](decisions/0003-price-naming.md)).
- **IDs:** the database keys on the game's own IDs and shows human names such as `Itan J-11` ([decision 0006](decisions/0006-game-ids-as-keys.md)).
- **Ranking:** profit per cu and per full hold are the main metrics, since cargo space is the limiting resource.

---

## 3. Repository layout

```
vendetta-trade-plugin/
├── README.md
├── CLAUDE.md                  # guidance for Claude Code sessions
├── LICENSE                    # GPLv3
├── docs/
│   ├── DESIGN.md              # this overview
│   ├── user-guide.md          # running, troubleshooting, /vtrade commands
│   ├── background.md          # lessons from the spreadsheet prototype
│   ├── protocol.md            # wire protocol
│   ├── api-findings.md        # Phase 0 results: what each VO API call really returns
│   ├── phase0-testing.md      # in-game test steps for Phase 0
│   ├── phase1-testing.md      # test steps for Phase 1
│   ├── phase2-testing.md      # test steps for Phase 2
│   ├── decisions/             # decision records
│   └── specs/                 # one spec per epic or component
├── plugins/
│   └── VendettaTrade/
│       ├── main.lua           # existing skeleton; entry point
│       ├── json.lua           # minimal JSON encoder
│       ├── outbox.lua         # unsent messages, saved to a cache file
│       ├── net.lua            # back-end client: buffering, acks, reconnect; /vtrade ping
│       ├── capture.lua        # event handlers → messages
│       └── probe.lua          # debug probes: dump, events
├── plugins/tests/             # pytest + lupa: runs the plugin in Lua 5.1 with stand-ins for the game API
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── alembic.ini
│   ├── src/vtrade/
│   │   ├── ingest/            # asyncio TCP server
│   │   ├── api/               # FastAPI app (read-only)
│   │   ├── models/            # Pydantic message models
│   │   ├── db/                # SQLAlchemy tables, Alembic migrations
│   │   ├── ids.py             # the game's ID formulas
│   │   ├── seed.py            # loads db-batch/seed/
│   │   └── analysis/          # route ranking, producer map, ledger totals
│   └── tests/
├── db-batch/
│   ├── add_ids.py             # writes the game's IDs into the seed CSVs
│   ├── init/                  # SQL run when the database volume is created
│   └── seed/                  # systems.csv, stations.csv, commodities.csv
├── samples/                   # recorded NDJSON for fake_client.py and tests
├── web/                       # front end (Phase 3)
├── tools/
│   ├── listen.py              # Phase 0 listener for /vtrade ping; replies with acks
│   └── fake_client.py         # replays sample NDJSON into ingest, for testing without the game
├── docker-compose.yml
├── .env.example               # copy to .env to change the database password or port
├── ruff.toml
└── .github/workflows/ci.yml
```

The repo name says "plugin", but this monorepo holds the whole system. Renaming it (e.g. `vendetta-trade`) is optional; GitHub redirects old URLs.

**Plugin file split:** if VO only loads `main.lua`, use `dofile` or `loadfile` with the plugin's own path to load the other files (to verify in game). If that is awkward, keep a single file until it grows.

---

## 4. Roadmap

Each phase ends with a clear **exit check**. Keep the phases small; each should be done in days, not weeks. Tick items here as they are finished.

### Phase 0: prove the risky assumptions (plugin only)

Spec: [trade-data-capture.md](specs/trade-data-capture.md). Blair tests each item in game, following [phase0-testing.md](phase0-testing.md). Plugin 0.2.0 has all the Phase 0 commands; tick an item once its in-game test passes.

- [x] `/vtrade dump` prints to chat on docking: station ID and name, the first 10 merch items with prices, sellable items with prices, and the desired-items list.
- [x] `/vtrade dump` also prints the system ID, sector ID and the result of `SplitSectorID`, checked against the grid label shown in game (e.g. `Itan J-11`), to confirm how IDs map to names ([decision 0006](decisions/0006-game-ids-as-keys.md)).
- [x] Log what each event in the capture spec delivers. Write the results in `docs/api-findings.md`, including surprises.
- [x] Minimal TCP test: on `/vtrade ping`, connect to `127.0.0.1:47700` and send one line. On Windows, run a listener with `python -c` using `socket`, or `ncat -l 47700`, and confirm it arrives. Also test against a port published from a Docker container.
- [x] Outbox cache file test: write the outbox to a dedicated file (likely `SaveSystemNotes` with a reserved ID), restart the game and read it back. Record the size limit found ([decision 0008](decisions/0008-outbox-persistence.md)).
- [x] Test whether multi-file plugins (`dofile`) work.

Round 2 (plugin 0.2.1), from what round 1 found ([api-findings.md](api-findings.md#summary-of-patterns)):

- [x] Link inventory item IDs to station item types (`itemtype`), and confirm what `unitcost` holds.
- [x] Trace a buy and a sale through `INVENTORY_*` events and the change in credits, so the ledger can be built without item data in `TRANSACTION_COMPLETED`.
- [x] Check that `SYSTEM_BEST_PRICE` prices for another station match that station's own prices.
- [x] Run `/vtrade idscan` to get every station ID, for the seed CSVs ([decision 0006](decisions/0006-game-ids-as-keys.md)). Ran, but the game names every possible ID, so the scan cannot find real stations. Station IDs come from the seed list and the formula instead ([decision 0009](decisions/0009-seed-station-ids.md)).
- [x] Record the details round 1 missed: socket close method, refused-connection text, cache write times.
- [x] Check the desired-items list at a non-Itani station.

Phase 0 is complete (2026-12-14): the exit check passed in both rounds.

**Exit check:** docking prints real market data and IDs, and one line reaches a listener on the host.

### Phase 1: ingest and database

Spec: [ingest-and-database.md](specs/ingest-and-database.md). Plugin 0.3.0 and the back end are built and tested on Windows in game ([phase1-testing.md](phase1-testing.md)).

- [x] `docker-compose.yml` with `db` (Postgres 16) and `ingest`. Publish `127.0.0.1:47700`. Keep the database in a named volume. Set services to restart automatically.
- [x] Pydantic models for protocol v1. Alembic migration for the core tables. Load the reference data from `db-batch/seed/`.
- [x] Add the game's IDs to the seed CSVs: `system_id` from `SystemNames`, `sector_id` from the formula, `station_id` = `sector_id * 256 + 1` ([decision 0009](decisions/0009-seed-station-ids.md)). Ingest flags a docked station whose ID or name differs from the seed list. System IDs other than Deneb, Eo and Verasi are checked against the game's `SystemNames`, which the plugin sends on connect.
- [x] Plugin: JSON encoder, TCP client with buffering, acks, outbox and reconnect. Send `hello`, `docked`, `station_snapshot` and `sector_changed`.
- [x] Plugin: outbox persistence as chosen in Phase 0, or a gentle one-line warning when unsent updates are lost. Limits: [decision 0010](decisions/0010-outbox-limits.md).
- [x] `tools/fake_client.py` replays recorded NDJSON for tests.
- [x] pytest for ingest: validation, deduplication, ack and nack. CI runs `ruff` and `pytest` on every pull request.

Phase 1 is complete (2026-12-14): all eight tests in [phase1-testing.md](phase1-testing.md) passed.

**Exit check:** docking at a station creates `raw_events` and `price_observations` rows with no typing, and restarting the back end loses nothing.

### Phase 2: API and core analysis

Specs: [api-and-analysis.md](specs/api-and-analysis.md), [trade-data-capture.md](specs/trade-data-capture.md#phase-2-build-040). Plugin and back end 0.4.1. Round 1 of [phase2-testing.md](phase2-testing.md) passed on 2026-12-15 apart from two API findings, fixed in 0.4.1; the recheck passed the same day.

- [x] FastAPI service in compose: `/health`, `/stations`, `/prices/latest`, `/prices/history`, `/routes` (v1 ranking), `/producer-map`. Also `/shortages`. `WS /live` moved to Phase 3 with the live dock panel.
- [x] Plugin: `transaction`, `inventory_snapshot`, `best_price` and `price_update` messages. Built in 0.4.0, fixed in 0.4.1. Price updates stay full station snapshots ([decision 0011](decisions/0011-price-updates-as-snapshots.md)).
- [x] `/stockpile` and `/ledger` endpoints.
- [x] Tests for route ranking with fixed data.
- [x] Housekeeping: shorter `/vtrade status`, with `/vtrade status files` for the file list.

Phase 2 is complete (2026-12-15): the hand-checked Silksteel route matched, and the 0.4.1 recheck passed.

**Exit check:** `/routes` returns sensible ranked trades from real captured data, matching what you would work out by hand.

### Phase 3: web UI

Spec: [web-ui.md](specs/web-ui.md). Starts when Phase 2 is complete.

- [x] Confirm the front-end choice: React + TypeScript, served by the `api` container ([decision 0012](decisions/0012-react-front-end.md)).
- [ ] `web/` scaffold, Docker build stage and CI jobs.
- [ ] Market board, route planner, price history, producer map, stockpile and ledger views.
- [ ] `/state` and `WS /live` in the API, and the live dock panel that uses them.
- [ ] In-game query commands over protocol v2, if [decision 0013](decisions/0013-in-game-query-commands.md) is accepted: `/vtrade routes`, `here`, `best <item>`, `stock`, `ledger`.

**Exit check:** a play session can be run with the browser open beside the game, and it shows where to go next.

### Phase 4: deeper analysis

- [ ] Jump-aware routes from `sector_links`; risk flags from sector security and space.
- [ ] Price-recovery estimates after large sales.
- [ ] Multi-stop loop planner.
- [ ] Universe map.
- [ ] Mining epic: write its spec, then build on the `cargo_alert_pct` placeholder.

### Phase 5: hardening, and preparing for others (later)

- [ ] Backups (`pg_dump` script). Configuration through environment variables. A versioned plugin release zip.
- [ ] Install guide for other players.
- [ ] Design for multiple users ([community-use.md](specs/community-use.md)) before any cloud work.

---

## 5. Local development environment

- **Host:** Windows, with the Vendetta Online client installed natively.
- **Containers:** Docker Desktop with the WSL 2 back end, run with `docker compose up`.
- **Networking:** containers publish ports on `127.0.0.1` only. The game client on Windows connects to `127.0.0.1:47700`, which Docker Desktop forwards to the `ingest` container. The browser uses the API and web ports the same way.
- **Python:** 3.12+. Dependencies are managed in `backend/pyproject.toml`; `uv` or `pip` both work. Tooling: `ruff` (lint and format), `pytest`, optionally `mypy`.
- **Plugin development:** copy or symlink `plugins/VendettaTrade` into the game's `plugins` folder (see README), then reload with `/lua ReloadInterface()`.
- **Secrets:** none needed for local use. The database password goes in a git-ignored `.env` file.

---

## 6. Open questions

Questions about the game's API are listed in [specs/trade-data-capture.md](specs/trade-data-capture.md#open-questions) and answered in Phase 0. Project-level questions:

1. ~~Front end: React + TypeScript, or Python server-rendered pages first?~~ React + TypeScript ([decision 0012](decisions/0012-react-front-end.md)).
2. Rename the repo to reflect the whole system? *(any time)*

---

## 7. References

- Vendetta Lua API index: https://vo-wiki.com/racecar2/index.php/API_Index2
- `TCPSocket` class: https://vo-wiki.com/racecar2/index.php/TCPSocket
- Event types: https://vo-wiki.com/racecar2/index.php/Eventtype
- Plug-in scripting tutorial: https://www.vo-wiki.com/racecar2/index.php/Plug-in_scripting_tutorial
- Station locations (reference data): https://www.vo-wiki.com/wiki/Station_Locations
- Trade goods with volume, mass and XP (reference data): https://www.vo-wiki.com/wiki/Trade_Goods_by_Class_of_Goods
- In-game trading basics: https://www.vendetta-online.com/manual/gam_trading.html
