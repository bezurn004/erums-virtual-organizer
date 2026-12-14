# 0007. Trade data capture is the first epic; mining comes later

- **Status:** Accepted
- **Date:** 2026-12-13
- **Decided by:** Blair

## Context

The project's original goal covers both trading and mining. Doing both at once would spread the early work thin.

## Decision

- After basic plugin functionality, the first epic is **trade data capture**: recording market prices, shortages, trades and inventory.
- **Mining** is a separate, secondary epic. It is not in focus now and gets its own spec when work starts.
- The `cargo_alert_pct` setting in the plugin stays as a placeholder for mining.

## Consequences

The roadmap's Phases 0 to 3 are about trading. Mining sits in Phase 4 or later.
