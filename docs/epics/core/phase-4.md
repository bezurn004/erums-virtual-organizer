# Core epic, Phase 4: deeper analysis

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Planned

Tick items here as they are finished. Each phase ends with an **exit check**.

First part, from the Phase 3 tests ([shared-filters.md](../../specs/shared-filters.md), decision 0016, Proposed):

- [ ] Shared filters: `preferences` table, `GET`/`PUT /preferences`, applied by every analysis endpoint and query answer.
- [ ] Filter bar and panel in the web UI; `/vtrade filters`, `/vtrade set <filter>` and a Filters section in the plugin's settings window.
- [x] `TreeTable` component; Routes grouped by item (`/routes?group=item`), Market stations collapsible, Producers as a tree, Stock grouped by type with a name search.
  - [x] `TreeTable` component, and Routes and the dock panel's best trades grouped by item (`/routes?group=item`, [#12](https://github.com/bezurn004/vendetta-trade-plugin/issues/12)).
  - [x] Producers as a tree ([#14](https://github.com/bezurn004/vendetta-trade-plugin/issues/14)).
  - [x] Market stations collapsible ([#13](https://github.com/bezurn004/vendetta-trade-plugin/issues/13)), Stock grouped by type with a name search ([#15](https://github.com/bezurn004/vendetta-trade-plugin/issues/15); in-game `stock -t` waits for the item-class probe).
- [x] Routes page boxes for "this system only", "buy here" and item types, matching `-l`, `-bl` and `-t` ([#17](https://github.com/bezurn004/vendetta-trade-plugin/issues/17)).

Then:

- [ ] Jump-aware routes from `sector_links`; risk flags from sector security and space.
- [ ] Price-recovery estimates after large sales.
- [ ] Multi-stop loop planner.
- [ ] Universe map.
- [ ] In-game probe round: item class numbers (`GetInventoryItemClassType`/`SubType`), faction IDs and the player's standings (including UIT corporations), and the events that come with repairs, ship purchases, mission payouts and `/givemoney`. Results go in [api-findings.md](../../api-findings.md).
- [ ] Query flags that depend on the probe: `-s` (routes that are safe for your standings), `stock -t` (item categories), ledger categories beyond trade.

Mining moved to its own [epic](../mining/README.md).

**Exit check:** routes account for jumps and risk, and a multi-stop loop can be planned in the browser.
