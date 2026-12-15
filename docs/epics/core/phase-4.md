# Core epic, Phase 4: deeper analysis

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Planned

Tick items here as they are finished. Each phase ends with an **exit check**.

- [ ] Jump-aware routes from `sector_links`; risk flags from sector security and space.
- [ ] Price-recovery estimates after large sales.
- [ ] Multi-stop loop planner.
- [ ] Universe map.
- [ ] In-game probe round: item class numbers (`GetInventoryItemClassType`/`SubType`), faction IDs and the player's standings (including UIT corporations), and the events that come with repairs, ship purchases, mission payouts and `/givemoney`. Results go in [api-findings.md](../../api-findings.md).
- [ ] Query flags that depend on the probe: `-s` (routes that are safe for your standings), `stock -t` (item categories), ledger categories beyond trade.

Mining moved to its own [epic](../mining/README.md).

**Exit check:** routes account for jumps and risk, and a multi-stop loop can be planned in the browser.
