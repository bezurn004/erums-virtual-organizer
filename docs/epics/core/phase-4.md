# Core epic, Phase 4: deeper analysis

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Planned

Tick items here as they are finished. Each phase ends with an **exit check**.

First part, from the Phase 3 tests ([shared-filters.md](../../specs/shared-filters.md), decision 0016, Proposed):

- [ ] Shared filters: `preferences` table, `GET`/`PUT /preferences`, applied by every analysis endpoint and query answer.
- [ ] Filter bar and panel in the web UI; `/vtrade filters`, `/vtrade set <filter>` and a Filters section in the plugin's settings window.
- [ ] `TreeTable` component; Routes grouped by item (`/routes?group=item`), Market stations collapsible, Producers as a tree, Stock grouped by type with a name search.
- [ ] Routes page boxes for "this system only", "buy here" and item types, matching `-l`, `-bl` and `-t`.

Then:

- [ ] Jump-aware routes from `sector_links`; risk flags from sector security and space.
- [ ] Price-recovery estimates after large sales.
- [ ] Multi-stop loop planner.
- [ ] Universe map.
- [ ] In-game probe round: item class numbers (`GetInventoryItemClassType`/`SubType`), faction IDs and the player's standings (including UIT corporations), and the events that come with repairs, ship purchases, mission payouts and `/givemoney`. Results go in [api-findings.md](../../api-findings.md).
- [ ] Query flags that depend on the probe: `-s` (routes that are safe for your standings), `stock -t` (item categories), ledger categories beyond trade.

Mining moved to its own [epic](../mining/README.md).

**Exit check:** routes account for jumps and risk, and a multi-stop loop can be planned in the browser.
