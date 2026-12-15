# Core epic, Phase 1: ingest and database

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Complete (2026-12-14)
- **Tests:** [phase-1-testing.md](phase-1-testing.md)

Tick items here as they are finished. Each phase ends with an **exit check**.

Spec: [ingest-and-database.md](../../specs/ingest-and-database.md). Plugin 0.3.0 and the back end are built and tested on Windows in game ([phase-1-testing.md](phase-1-testing.md)).

- [x] `docker-compose.yml` with `db` (Postgres 16) and `ingest`. Publish `127.0.0.1:47700`. Keep the database in a named volume. Set services to restart automatically.
- [x] Pydantic models for protocol v1. Alembic migration for the core tables. Load the reference data from `db-batch/seed/`.
- [x] Add the game's IDs to the seed CSVs: `system_id` from `SystemNames`, `sector_id` from the formula, `station_id` = `sector_id * 256 + 1` ([decision 0009](../../decisions/0009-seed-station-ids.md)). Ingest flags a docked station whose ID or name differs from the seed list. System IDs other than Deneb, Eo and Verasi are checked against the game's `SystemNames`, which the plugin sends on connect.
- [x] Plugin: JSON encoder, TCP client with buffering, acks, outbox and reconnect. Send `hello`, `docked`, `station_snapshot` and `sector_changed`.
- [x] Plugin: outbox persistence as chosen in Phase 0, or a gentle one-line warning when unsent updates are lost. Limits: [decision 0010](../../decisions/0010-outbox-limits.md).
- [x] `tools/fake_client.py` replays recorded NDJSON for tests.
- [x] pytest for ingest: validation, deduplication, ack and nack. CI runs `ruff` and `pytest` on every pull request.

Phase 1 is complete (2026-12-14): all eight tests in [phase-1-testing.md](phase-1-testing.md) passed.

**Exit check:** docking at a station creates `raw_events` and `price_observations` rows with no typing, and restarting the back end loses nothing.
