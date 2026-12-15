# Core epic, Phase 3: web UI

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Next

Tick items here as they are finished. Each phase ends with an **exit check**.

Spec: [web-ui.md](../../specs/web-ui.md). Phase 2 is complete, so this phase can start once PR 6 is merged.

- [x] Confirm the front-end choice: React + TypeScript, served by the `api` container ([decision 0012](../../decisions/0012-react-front-end.md)).
- [ ] `web/` scaffold, Docker build stage and CI jobs.
- [ ] Market board, route planner, price history, producer map, stockpile and ledger views.
- [ ] `/state` and `WS /live` in the API, and the live dock panel that uses them.
- [ ] In-game query commands over protocol v2 ([decision 0013](../../decisions/0013-in-game-query-commands.md), accepted): `/vtrade routes`, `here`, `best <item>`, `stock`, `ledger`, with the flags that need no new game data (`-j` counted in systems, `-l`, `-bl`, `-t tg,or`, stock sorting and limits, ledger duration). Results are numbered, ready for `/vtrade choose`.
- [ ] API: a `max_systems` limit on `/routes` (system hops, for `-j`), next to the existing sector `max_jumps`. They display information only; plotting, buying and selling belong to the [assisted-trading epic](../assisted-trading/README.md).

**Exit check:** a play session can be run with the browser open beside the game, and it shows where to go next.
