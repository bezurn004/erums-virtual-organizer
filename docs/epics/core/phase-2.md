# Core epic, Phase 2: API and core analysis

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Complete (2026-12-15)
- **Tests:** [phase-2-testing.md](phase-2-testing.md)

Tick items here as they are finished. Each phase ends with an **exit check**.

Specs: [api-and-analysis.md](../../specs/api-and-analysis.md), [trade-data-capture.md](../../specs/trade-data-capture.md#phase-2-build-040). Plugin and back end 0.4.1. Round 1 of [phase-2-testing.md](phase-2-testing.md) passed on 2026-12-15 apart from two API findings, fixed in 0.4.1; the recheck passed the same day.

- [x] FastAPI service in compose: `/health`, `/stations`, `/prices/latest`, `/prices/history`, `/routes` (v1 ranking), `/producer-map`. Also `/shortages`. `WS /live` moved to Phase 3 with the live dock panel.
- [x] Plugin: `transaction`, `inventory_snapshot`, `best_price` and `price_update` messages. Built in 0.4.0, fixed in 0.4.1. Price updates stay full station snapshots ([decision 0011](../../decisions/0011-price-updates-as-snapshots.md)).
- [x] `/stockpile` and `/ledger` endpoints.
- [x] Tests for route ranking with fixed data.
- [x] Housekeeping: shorter `/vtrade status`, with `/vtrade status files` for the file list.

Phase 2 is complete (2026-12-15): the hand-checked Silksteel route matched, and the 0.4.1 recheck passed.

**Exit check:** `/routes` returns sensible ranked trades from real captured data, matching what you would work out by hand.
