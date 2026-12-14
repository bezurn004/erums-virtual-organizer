# 0005. Seed CSVs live in `db-batch/seed/`

- **Status:** Accepted
- **Date:** 2026-12-13
- **Decided by:** Blair

## Context

The draft design named the seed folder three ways (`db/seed/`, `db-ingest/seed/`, and the files were merged in `db-batch/seed/`).

## Decision

Reference data for batch loading lives in `db-batch/seed/`: `systems.csv`, `stations.csv`, `commodities.csv`. Other batch-load material (for example an optional spreadsheet import script) goes under `db-batch/` too.

## Consequences

Docs and code refer only to `db-batch/`.
