# 0004. Do not import spreadsheet price data; keep its reference tables

- **Status:** Accepted
- **Date:** 2026-12-13 (recorded from DESIGN.md draft v0.1)
- **Decided by:** Blair

## Context

A Google Sheets prototype collected about 800 price observations across 14 Itani stations. Manual entry caused errors: 49 rows have broken helper formulas and 49 rows have timestamps with no date. The prices are also stale. Its reference tables (systems, stations, commodities), taken from the vo-wiki, are clean.

## Decision

- Do not import the spreadsheet's price data by default.
- Export the reference tables as CSV seed files (see [0005](0005-seed-folder.md)).
- If a historical baseline is wanted later, an optional one-off script may load price rows that pass validation, tagged `source = 'spreadsheet'`.

## Consequences

The database starts with reference data only. Prices come from the plugin. What the prototype taught about price behaviour is kept in `docs/background.md`.
