# Spec: web UI

- **Roadmap:** Phase 3
- **Status:** Draft, ready to build once Phase 2 is complete. Front end chosen ([decision 0012](../decisions/0012-react-front-end.md)); in-game commands proposed ([decision 0013](../decisions/0013-in-game-query-commands.md)).

## Goal

Run a play session with the browser open beside the game, and see at a glance where to go next. The same answers are available in game through `/vtrade` commands.

## Technology

- **App:** React + TypeScript single-page app in `web/`, built with Vite.
- **Data:** TanStack Query for API calls, caching and refresh. TypeScript types generated from the API's OpenAPI schema (`openapi-typescript`), checked in CI.
- **Charts:** ECharts. Tables: TanStack Table (sorting, filtering, column choice).
- **Serving:** a Node stage in the Docker build compiles the app; the `api` container serves it at `http://127.0.0.1:8000/`. No Node install is needed on the Windows PC. During development, `npm run dev` in `web/` proxies API calls to port 8000.
- **Tests:** Vitest and Testing Library for components; one Playwright smoke test against the API with the sample data. CI adds lint, type check, test and build jobs for `web/`.
- **Reads, and later plans:** in the core epic the UI only reads from the API and never writes to the database. In the [assisted-trading epic](../epics/assisted-trading/README.md) (Phase A3) it can send a chosen route or loop to the game as a plan: the API stores the plan and the plugin plots and trades it under the rules of [decision 0015](../decisions/0015-assisted-trading.md). The browser never acts in the game directly.

## Design considerations

- **Data age everywhere.** Every price shows how old it is, shaded by age, and docked prices are marked apart from best-price reports. Stale data must never look current.
- **Names, not IDs.** Show station and sector names (e.g. `Itan J-11`) as in game; keep IDs in tooltips and URLs ([decision 0006](../decisions/0006-game-ids-as-keys.md)).
- **Sits beside the game.** Works in a narrow window (about 600 px wide) and in dark mode, readable at a glance.
- **State in the URL.** Filters and selections live in the address, so a view can be bookmarked or reopened after a restart.
- **Live by default.** Views refresh when new data arrives over `WS /live`, without losing the user's place.
- **Honest empty states.** When there is no data yet, say what to do in game to get it (for example "dock at a station to record its prices").
- **Same numbers as the API.** The UI does no analysis of its own; route ranking and totals come from the API so the browser, `/docs` and in-game commands always agree.

## Views

1. **Live dock panel** (home page): current station, what it pays for your cargo, and the best next stops. Updates on docking through `WS /live`.
2. **Route planner:** filters for cargo size, credits, maximum jumps, risky space and sort order; the result table links each route to its price history.
3. **Market board:** pick a system to see the latest prices per station, shaded by age.
4. **Price history:** a chart per item and station, buy and sell prices, docked and best-price points marked differently.
5. **Producer map:** a station × commodity grid using the API's classes (produces, sells, buys, pays a premium).
6. **Stockpile and ledger:** what is stored where and its value; trades, profit per day and per item.
7. Later: a **universe map** with routes drawn on it.

## API additions

- `WS /live`: sends a short event when ingest stores a docking, snapshot, transaction or inventory change, so the UI knows what to refresh. Ingest notifies the API through PostgreSQL `LISTEN`/`NOTIFY`.
- `/state`: the current character, station, ship cargo and credits, for the live dock panel.
- Anything else a view needs is added to [api-and-analysis.md](api-and-analysis.md) in the same pull request.

## In-game commands

Accepted in [decision 0013](../decisions/0013-in-game-query-commands.md), detailed in [in-game-commands.md](in-game-commands.md): the plugin sends a `query` over its existing connection (protocol v2) and ingest replies with chat lines ready to print. First commands: `/vtrade routes`, `/vtrade here`, `/vtrade best <item>`, `/vtrade stock`, `/vtrade ledger`. Some are informational, others have automation for navigation and commodities trading.

## Build order

1. `web/` scaffold, Docker build stage, serving from `api`, CI jobs.
2. Route planner and market board (they use endpoints that exist).
3. Price history, producer map, stockpile and ledger.
4. `/state`, `WS /live` and the live dock panel.
5. Protocol v2 and the in-game commands (if decision 0013 is accepted).

## Acceptance checks

- A play session can be run with the browser open beside the game, and it shows where to go next.
- After docking, the live dock panel updates within a few seconds without a page reload.
- Each in-game command prints the same answer the matching web view shows.
- `docker compose up -d --build` is the only step needed on Windows; no Node install.
