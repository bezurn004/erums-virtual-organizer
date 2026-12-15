# Core epic, Phase 3: web UI

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** In progress. Round 1 (web UI) and round 2 (in-game query commands) built in 0.5.0, awaiting Blair's tests in [phase-3-testing.md](phase-3-testing.md).

Tick items here as they are finished. Each phase ends with an **exit check**.

Spec: [web-ui.md](../../specs/web-ui.md). Phase 2 is complete and PR 6 is merged.

- [x] Confirm the front-end choice: React + TypeScript, served by the `api` container ([decision 0012](../../decisions/0012-react-front-end.md)).
- [x] `web/` scaffold, Docker build stage and CI jobs (round 1).
- [x] Market board, route planner, price history, producer map, stockpile and ledger views (round 1).
- [x] `/state` and `WS /live` in the API, and the live dock panel that uses them (round 1).
- [x] In-game query commands over protocol v2 (round 2) ([decision 0013](../../decisions/0013-in-game-query-commands.md), accepted): `/vtrade routes`, `here`, `best <item>`, `stock`, `ledger`, with the flags that need no new game data (`-j` counted in systems, `-l`, `-bl`, `-t tg,or`, stock sorting and limits, ledger duration). Results are numbered, ready for `/vtrade choose`.
- [x] API: a `max_systems` limit on `/routes` (system hops, for `-j`), next to the existing sector `max_jumps` (round 1; with `near_sector` it measures from where you are). They display information only; plotting, buying and selling belong to the [assisted-trading epic](../assisted-trading/README.md).

**Exit check:** a play session can be run with the browser open beside the game, and it shows where to go next.
