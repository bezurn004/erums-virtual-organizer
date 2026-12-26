# Core epic, Phase 4: deeper analysis

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Planned

Tick items here as they are finished. Each phase ends with an **exit check**.

First part, from the Phase 3 tests ([shared-filters.md](../../specs/shared-filters.md), decision 0016):

- [x] Shared filters: `preferences` table, `GET`/`PUT /preferences`, applied by every analysis endpoint and query answer ([#16](https://github.com/bezurn004/erums-virtual-organizer/issues/16)).
- [x] Filter bar and panel in the web UI; `/evo filters`, `/evo set <filter>` and a Filters section in the plugin's settings window.
  - [x] Filter bar and panel in the web UI.
  - [x] `/evo filters`, `/evo set <filter>` and a Filters section in the plugin's settings window (0.7.0; tests in [phase-4-testing.md](phase-4-testing.md)).
- [x] `TreeTable` component; Routes grouped by item (`/routes?group=item`), Market stations collapsible, Producers as a tree, Stock grouped by type with a name search.
  - [x] `TreeTable` component, and Routes and the dock panel's best trades grouped by item (`/routes?group=item`, [#12](https://github.com/bezurn004/erums-virtual-organizer/issues/12)).
  - [x] Producers as a tree ([#14](https://github.com/bezurn004/erums-virtual-organizer/issues/14)).
  - [x] Market stations collapsible ([#13](https://github.com/bezurn004/erums-virtual-organizer/issues/13)), Stock grouped by type with a name search ([#15](https://github.com/bezurn004/erums-virtual-organizer/issues/15); in-game `stock -t` waits for the item-class probe).
- [x] Routes page boxes for "this system only", "buy here" and item types, matching `-l`, `-bl` and `-t`.

From the community plugin comparison ([community-plugins.md](../../community-plugins.md), 2026-12-18):

- [x] System-wide and universe-wide best prices for carried cargo ([#39](https://github.com/bezurn004/erums-virtual-organizer/issues/39); 0.8.0, tests in [phase-4-testing.md](phase-4-testing.md#universe-prices-and-crystals-080)).
- [x] In-game command output starts in white, with colour highlights and prices coloured by credits per cu ([#40](https://github.com/bezurn004/erums-virtual-organizer/issues/40); 0.7.1, tests in [phase-4-testing.md](phase-4-testing.md#colours-in-command-output-071)).
- [x] Crystals earned from sales and rewards, in the ledger ([#41](https://github.com/bezurn004/erums-virtual-organizer/issues/41); 0.8.0, [decision 0018](../../decisions/0018-crystals-from-chat.md)). The planned filter for trades costing crystals was dropped: no trade good does.
- [ ] Tell fixed stations from capital ships and dynamic-economy stations; keep capital-ship prices out of routes ([#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42)).
- [ ] Round-trip routes (A > B > A) and a swap button, the first step of the loop planner ([#43](https://github.com/bezurn004/erums-virtual-organizer/issues/43)).
- [ ] Compare two stations: the best goods to carry from station A to station B (for example a mission destination), like Trade Assistant 2 ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)).
- [x] Rebrand to Erum's Virtual Organizer (EVO) with `/evo`, `/evot`, `/evom`, `/evos` and `/evod` ([#46](https://github.com/bezurn004/erums-virtual-organizer/issues/46), [decision 0017](../../decisions/0017-rebrand-to-evo.md)). Done in 0.6.0; upgrade steps in the [user guide](../../user-guide.md#7-upgrade-from-vendettatrade-to-evo).

From Blair, 2026-12-22 ([station-view.md](../../specs/station-view.md)):

- [ ] Store shortage lists per station ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)).
- [ ] Station page: goods, shortages, ships and components, missions, and the story text ([#61](https://github.com/bezurn004/erums-virtual-organizer/issues/61)).

Then:

- [ ] Jump-aware routes from `sector_links`; risk flags from sector security and space (a route whose path crosses Grayspace is flagged, never left out; from [#51](https://github.com/bezurn004/erums-virtual-organizer/issues/51)).
- [ ] Price-recovery estimates after large sales.
- [ ] Multi-stop loop planner (A > B > C > A), building on round trips.
- [ ] Universe map.
- [ ] In-game probe round: item class numbers (`GetInventoryItemClassType`/`SubType`), faction IDs and the player's standings (including UIT corporations), and the events that come with repairs, ship purchases, mission payouts and `/givemoney`. Results go in [api-findings.md](../../api-findings.md).
- [ ] Query flags that depend on the probe: `-s` (routes that are safe for your standings), `stock -t` (item categories), ledger categories beyond trade.

Mining moved to its own [epic](../mining/README.md).

**Exit check:** routes account for jumps and risk, and a multi-stop loop can be planned in the browser.
