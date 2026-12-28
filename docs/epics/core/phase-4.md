# Core epic, Phase 4: web UI enhancements and deeper market data

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Complete 2026-12-28 (EVO 0.11.1; [tests](phase-4-testing.md)). The crystal checks that wait for the end of the game's free-access period are in [#64](https://github.com/bezurn004/erums-virtual-organizer/issues/64).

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
- [x] Tell fixed stations from capital ships and dynamic-economy stations; keep capital-ship prices out of routes ([#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42); 0.10.0, tests in [phase-4-testing.md](phase-4-testing.md#capital-ships-and-dynamic-economy-stations-0100)).
- [x] Compare two stations: the best goods to carry from station A to station B (for example a mission destination), like Trade Assistant 2 ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)). Buy at / Sell at boxes with a Swap button on the Routes page, and `/evot between` (0.9.0; tests in [phase-4-testing.md](phase-4-testing.md#two-stations-and-a-probe-for-capital-ships-090)).
- [x] Rebrand to Erum's Virtual Organizer (EVO) with `/evo`, `/evot`, `/evom`, `/evos` and `/evod` ([#46](https://github.com/bezurn004/erums-virtual-organizer/issues/46), [decision 0017](../../decisions/0017-rebrand-to-evo.md)). Done in 0.6.0; upgrade steps in the [user guide](../../user-guide.md#7-upgrade-from-vendettatrade-to-evo).

Remaining, beside the open items above:

- [x] Store shortage lists per station ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60); 0.10.2, tests in [phase-4-testing.md](phase-4-testing.md#shortage-lists-per-station-0102)). Needed by the station pages in Phase 6.
- [x] Record credits paid in space in the ledger ([#63](https://github.com/bezurn004/erums-virtual-organizer/issues/63); 0.11.0, tests in [phase-4-testing.md](phase-4-testing.md#credits-paid-in-space-0110)).

## Moved out of this phase (2026-12-26)

Phase 4 had become a list of every new idea. These items now live where they fit ([what belongs where](../README.md#what-belongs-where)):

| Item | New home |
|---|---|
| Probe of item classes, standings and payment events, and the flags that need it (`-s`, `stock -t`, ledger categories) | [Phase 5](phase-5.md) |
| Station page ([#61](https://github.com/bezurn004/erums-virtual-organizer/issues/61)) | [Phase 6](phase-6.md) |
| Round trips (A > B > A, [#43](https://github.com/bezurn004/erums-virtual-organizer/issues/43)). The swap button stays: it came with [#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53) | [Assisted trading A4](../assisted-trading/phase-a4.md) |
| Multi-stop loop planner (A > B > C > A) | [Assisted trading A4](../assisted-trading/phase-a4.md) |
| Jump-aware routes and risk flags | [Universe U2](../universe/phase-u2.md) |
| Price-recovery estimates after large sales | [Phase 7](phase-7.md) |
| Universe map | [Universe U0](../universe/phase-u0.md) |
| Mining | [Mining epic](../mining/README.md) |

New ideas go to the epic they fit, or to the backlog as an issue, not onto this list.

**Exit check:** the best goods between two stations can be found in the browser and in game, each station shows its own shortages, credits paid in space reach the ledger, and capital-ship prices stay out of routes.
