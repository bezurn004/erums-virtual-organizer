# Spec: ingest service and database

- **Epic:** trade data capture ([decision 0007](../decisions/0007-trading-first.md))
- **Components:** `backend/src/vtrade/ingest`, PostgreSQL 16, Alembic migrations
- **Roadmap:** Phase 1
- **Status:** Draft

## Goal

Receive every plugin message, store it unchanged, and keep the working tables up to date, without ever losing or double-counting a message.

## Ingest service

- `asyncio` TCP server listening on `0.0.0.0:47700` inside the container. It is published to the host as `127.0.0.1:47700` only, never exposed to the network.
- Validates each line against **Pydantic** models per message type.
- In one database transaction:
  1. Insert into `raw_events`. A unique constraint on `msg_id` makes duplicates a no-op.
  2. Update the working tables.
  3. Commit.
  4. Send the ack.
- Structured logging (JSON lines). Counters for messages per type and nacks.

## Database

Schema changes are managed with **Alembic** migrations. Proposed core tables:

| Table | Key columns | Notes |
|---|---|---|
| `raw_events` | `msg_id` (unique), `type`, `char`, `ts`, `received_at`, `payload` (JSONB), `protocol_v` | Append-only. Everything can be rebuilt from this. |
| `systems` | `system_id`, `name`, `space` (Itani / UIT / Serco / Grayspace) | Seeded from reference data (see Reference data below) |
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

All tables key on the game's own IDs ([decision 0006](../decisions/0006-game-ids-as-keys.md)). Names and grid labels (e.g. `Itan J-11`) are shown alongside but are not keys.

## Reference data

Seed `systems`, `stations` and `commodities` from the CSVs in `db-batch/seed/` ([decision 0005](../decisions/0005-seed-folder.md)). They came from the vo-wiki (Station Locations; Trade Goods by Class of Goods) through the spreadsheet prototype: 30 systems, 111 stations and 170 commodities with volume, mass and trade XP. Plugin data then confirms or corrects them, and in-game values win.

Grayspace systems: Bractus, Edras, Helios, Latos, Odia, Pelatus, Sedina, Ukari.

### How the CSVs map to the tables

The CSVs have human-readable names only. They will gain the game's ID columns once the plugin has seen them (Blair approved changing the CSVs).

| CSV | Current columns | Table needs | Gap |
|---|---|---|---|
| `systems.csv` | `name, space` | `system_id, name, space` | add `system_id` |
| `stations.csv` | `name, system, sector, station_type, faction, space` | `station_id, name, sector_id, faction, station_type` | add `station_id`; `system` + `sector` (e.g. `Itan`, `J-11`) become one `sector_id`; `space` comes from the system, so it can be dropped (all 111 rows already agree with `systems.csv`) |
| `commodities.csv` | `name, class, volume_cu, mass_kg, trade_xp` | `item_name, itemid, class, volume_cu, mass_kg, trade_xp` | rename `name` to `item_name`; add `itemid` |

Until the IDs are known, the loader matches plugin data to seed rows by name, system and grid label.

## Spreadsheet price data

Not imported by default ([decision 0004](../decisions/0004-spreadsheet-data.md)). An optional one-off script under `db-batch/` may load rows that pass validation, tagged `source = 'spreadsheet'`.

## Acceptance checks

- Docking at a station creates `raw_events` and `price_observations` rows with no typing.
- Sending the same message twice stores it once and acks both times.
- An invalid message gets a `nack` and is logged.
- Restarting the back end loses nothing.
- Tests (pytest) cover validation, deduplication, ack and nack. CI runs `ruff` and `pytest` on every pull request.
