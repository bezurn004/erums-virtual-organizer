# 0006. Key on the game's own IDs; show human names

- **Status:** Accepted
- **Date:** 2026-12-13
- **Decided by:** Blair

## Context

Players refer to places by name: system name, then grid column letter and row number, e.g. `Itan J-11`. The game's API uses numeric IDs for systems, sectors, stations and items. The seed CSVs came from the vo-wiki and only have the human-readable names. Any IDs made up outside the game would have no meaning to it.

## Decision

- Database tables use the game's own IDs as keys: `system_id`, `sector_id`, `station_id`, `itemid`.
- Do not invent our own IDs for game objects.
- Translate between IDs and human names in the background. The UI and API responses always show names, e.g. `Pherona Garden · Pherona J-08`.
- The seed CSVs gain ID columns once the IDs are known from the plugin, for example from `/vtrade dump` in Phase 0.

**Expected mapping (to confirm in Phase 0):** the API's `SplitSectorID(sector_id)` returns the system ID and the grid x and y. If so, the grid label can be calculated (column letter A–P from x, row number from y) and needs no stored table. Only system ID ↔ system name (30 rows) is stored.

## Alternatives considered

- Keying on names: names can have typos or change, and the plugin receives IDs anyway.
- Our own surrogate keys plus a game ID column: adds a translation layer with no benefit.

## Consequences

- Phase 0 must confirm how the IDs work (see `docs/specs/trade-data-capture.md`).
- Until the CSVs have IDs, loading them needs a matching step on name, which the plugin then confirms.
- Commodity item IDs from station merch must be checked against inventory item IDs; they may be different kinds of ID.
