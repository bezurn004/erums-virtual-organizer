# 0009. Compute seed station IDs from the formula; confirm them on docking

- **Status:** Proposed
- **Date:** 2026-12-14
- **Decided by:** Blair (to confirm)

## Context

[Decision 0006](0006-game-ids-as-keys.md) keys stations on the game's station ID, and the seed list in `db-batch/seed/stations.csv` has names only. Phase 0 round 2 tried to list every real station with `/vtrade idscan`, but `GetStationName` returns a name for every possible ID (over 30,000), so the game cannot tell us which stations exist.

What Phase 0 did confirm: `stationid = sectorid * 256 + n` and `sectorid = (systemid - 1) * 256 + (row - 1) * 16 + column`. All four stations seen (in Eo, Deneb and Verasi) have `n` = 1, and the seed list has at most one station per sector.

## Decision

- When loading the seed list, compute `sector_id` from the system and grid label, and `station_id = sector_id * 256 + 1`.
- Every dock sends the real station ID and name. Ingest compares them with the seed row; if the ID or name differs, it records the game's value and logs a warning, so the seed list corrects itself as stations are visited.

## Alternatives considered

- A full scan with `GetStationName`: does not work, it names every ID.
- Visiting every station to record its ID: slow, and unnecessary when the formula already matches.
- Keying stations on name until visited: goes against decision 0006.

## Consequences

- The seed list gets ID columns in Phase 1 without another in-game test round.
- A station with `n` other than 1 is caught the first time the player docks there.
- `/vtrade idscan` has no further use and can be removed in Phase 1.
