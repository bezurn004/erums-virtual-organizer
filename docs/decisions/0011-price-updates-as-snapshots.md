# 0011. Send price changes as full station snapshots

- **Status:** Accepted
- **Date:** 2026-12-14
- **Proposed by:** Claude, for Blair to accept or change in the Phase 2 pull request

## Context

The Phase 2 roadmap lists a `price_update` message: a station's prices changing while the player is docked. The protocol sketch made it a separate type carrying only the items that changed. Phase 0 found that `STATION_UPDATE_PRICE` has no arguments, so the plugin cannot tell which items changed without reading the whole market again. Phase 1 already sends a full `station_snapshot` with `reason` `price_update` when the event fires, and ingest stores it with `source` = `price_update`.

## Decision

Keep sending price changes as a full `station_snapshot` with `reason` `price_update`. There is no separate `price_update` message type; the Phase 2 roadmap item is met by the snapshot.

## Alternatives considered

- A `price_update` type with only the changed items. The plugin would have to keep the last market and compare it, to save a few kB per update on a local connection. It also leaves the database without a complete picture of the market at that moment.

## Consequences

- No new code or message type; the database keeps one complete snapshot per price change, which makes "price right after a big sale" easy to read for the later price-recovery analysis.
- `price_update` is removed from the protocol sketch.
