# Epics

The project grows in **epics**: large areas of work with one purpose each. Every epic has its own folder with a README (goal, scope, rules, phase list) and one document per phase (checklist and exit check). Test steps for a phase sit beside it. Components that several epics use (the plugin, ingest, the API, the web UI) keep their specs in [`../specs/`](../specs/). Why it is organised this way: [decision 0014](../decisions/0014-epics-and-phase-documents.md).

| Epic | Purpose | Phases | Status |
|---|---|---|---|
| [Core: market data and analysis](core/README.md) | Record market and cargo data automatically, store its history, and show prices, routes, stockpiles and a ledger in the browser and in game. Observes only. | 0 to 5 | Phases 0–2 complete; Phase 3 (web UI) next |
| [Assisted trading](assisted-trading/README.md) | Turn a chosen route into plotted navigation and player-confirmed buys and sells, from the game or the web UI. | A1 to A3 | Planned; [decision 0015](../decisions/0015-assisted-trading.md) accepted |
| [Mining](mining/README.md) | Help find, mine and sell ore. | M1 onwards | Later |

**Ideas for later epics** (no work planned): mission help (its commands would be `/evos`, [decision 0017](../decisions/0017-rebrand-to-evo.md)), faction standing tracking, capital ship building, and a fuller in-game trade assistant ([#45](https://github.com/bezurn004/erums-virtual-organizer/issues/45); may fit the core epic).

## Working rules

- Trading is the main focus. The core epic comes first; the others build on its data and API.
- Phases are numbered within their epic: core phases are 0, 1, 2 and so on; other epics use a letter prefix (A1, M1) so they are never confused with core phases.
- A new epic gets its README and its first phase document before any code. A new feature that does not fit an existing epic's purpose is raised with Blair, not added quietly.
- Tick checklist items in the phase document as they are finished, and set the phase's status when its exit check passes.
