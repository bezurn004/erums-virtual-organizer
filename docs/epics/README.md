# Epics

The project grows in **epics**: large areas of work with one purpose each. Every epic has its own folder with a README (goal, scope, rules, phase list) and one document per phase (checklist and exit check). Test steps for a phase sit beside it. Components that several epics use (the plugin, ingest, the API, the web UI) keep their specs in [`../specs/`](../specs/). Why it is organised this way: [decision 0014](../decisions/0014-epics-and-phase-documents.md).

| Epic | Purpose | Phases | Kind | Status |
|---|---|---|---|---|
| [Core: market data and analysis](core/README.md) | Record what the game shows in stations, keep its history, and show prices, routes, stockpiles, a ledger, and pages for items and stations. | 0 to 7, 10 | Observes only | Phase 4 in progress |
| [Assisted trading and routes](assisted-trading/README.md) | Turn a chosen route into plotted navigation and player-confirmed buys and sells, from the game or the web UI. | A1 to A4 | Assisted | Planned |
| [Universe](universe/README.md) | Chart the universe: sector maps, enemy bots, factions and stories. | U0 to U6 | Observes only | Planned; part of U0 is done |
| [Missions](missions/README.md) | Mission requirements, rewards, trees, events and cooldowns. | S0 to S4 | Assisted | Planned |
| [Mining](mining/README.md) | Where to find ores, and how good each sector is. | M1 onwards | Assisted | Planned |
| [Users](users/README.md) | Profiles, characters, permissions and filters, for shared use. | C0 to C4 | Configuration | Planned |

The table is not an order of work: epics can run side by side. Trading stays the main focus ([decision 0007](../decisions/0007-trading-first.md)).

**Observes only** means the plugin never acts in the game. **Assisted** means it may act when the player asks. Today only assisted trading has rules for that ([decision 0015](../decisions/0015-assisted-trading.md)); Missions and Mining observe until each has its own decision record ([decision 0019](../decisions/0019-six-epics.md)).

**Ideas with no epic yet:** capital ship building, and a fuller in-game trade assistant ([#45](https://github.com/bezurn004/erums-virtual-organizer/issues/45); may fit the core epic).

## What belongs where

Some subjects touch several epics. The rule: the core epic captures what a docked player can see; the other epics build on that data.

| Subject | Core | Other epics |
|---|---|---|
| Routes | Best trades, and the best goods between two stations (Phase 4) | Assisted trading: plotting (A1), plans the player builds (A3), round trips and multi-stop loops (A4). Universe: jumps and risk along the way (U2) |
| Missions | The list a station offers (Phase 5) | Missions: requirements, rewards, trees, events, cooldowns |
| Factions | Names, and your standings (Phase 5) | Universe: territory and stories (U3) |
| Map | Which systems and sectors connect (stored since Phase 4) | Universe: the map itself (U0). Assisted trading A3 uses it to pick stops |
| Ores | Prices and stock | Mining: where to find them |
| Characters | Licences, standings and achievements (Phase 5); filters per character (done) | Users: profiles, permissions, several people sharing one back end |
| Hosting | Backups, releases and an install guide (Phase 10) | Users: accounts and access |

## Order of the next work

1. **Core Phase 4:** finish the open items: fixed stations and capital ships ([#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42)), shortage lists per station ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)) and credits paid in space ([#63](https://github.com/bezurn004/erums-virtual-organizer/issues/63)).
2. **Core Phase 5:** probe and capture ships, addons, missions, character details and factions.
3. **Core Phase 6:** station pages.

Core Phase 7 (price recovery), core Phase 8 (ledger accuracy) and assisted trading A1 need none of these and can run beside them. The map page ([Universe U0](universe/phase-u0.md)) should come before the map part of A3.

## Working rules

- Trading is the main focus. The other epics build on the core epic's data and API.
- Phases are numbered within their epic: core phases are 0, 1, 2 and so on; other epics use a letter prefix (A assisted trading, U universe, S missions, M mining, C users) so they are never confused with core phases.
- A new epic gets its README and its first phase document before any code. A new feature that does not fit an existing epic's purpose is raised with Blair, not added quietly.
- Tick checklist items in the phase document as they are finished, and set the phase's status when its exit check passes.
