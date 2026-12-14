# 0003. Name prices from the player's side

- **Status:** Accepted
- **Date:** 2026-12-13 (carried forward from the spreadsheet prototype)
- **Decided by:** Blair

## Context

"Buy" and "sell" are ambiguous: a station's sell price is the player's buy price. The spreadsheet prototype hit this confusion.

## Decision

- `buy_price` is what the station **charges** the player. Shown in the UI as "You buy at".
- `sell_price` is what the station **pays** the player. Shown in the UI as "You sell at".

Use these names everywhere: plugin messages, database columns, API fields and the UI.

## Consequences

Game API functions use the station's point of view in some names. Translate at the point of capture in the plugin, and nowhere else.
