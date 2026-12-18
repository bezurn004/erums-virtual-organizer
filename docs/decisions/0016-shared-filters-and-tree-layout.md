# 0016. Keep shared filters in the back end; show long lists as trees

- **Status:** Approved
- **Date:** 2026-12-17
- **Decided by:** Blair (waiting)

## Context

The [Phase 3 tests](../epics/core/phase-3-testing.md) showed two problems. First, each page and each `/vtrade` command has its own range, item type and space settings, and the plugin keeps a few more (`max_price_age_days`, `allow_grayspace`, `allow_serco`) that the web UI cannot see. Blair wants one set of filters (range, item types, valid space, excluded systems) used everywhere and settable from both the browser and the game. Second, flat tables do not scale to 60+ stations and 170 goods: the Routes page repeats one item twenty times and the producer map has a column per station.

## Decision

The back end keeps one set of filters per character (Blair's choice) in a new `preferences` table. The web UI changes them through `GET`/`PUT /preferences`; the plugin through two new query names (`filters`, `set_filter`) over protocol v2. Every analysis endpoint and query answer applies them by default; a page box or command flag overrides one filter for one answer. This is the first data the API writes, and it is limited to the player's own preferences: game data stays append-only and written only by ingest.

Long lists use one shared `TreeTable` component: group rows that start collapsed and expand to their children, with expand-all and collapse-all, remembering what was open in local storage. Routes group by item, the market by station, producers by item then class, stock by type of goods.

Details: [shared-filters.md](../specs/shared-filters.md).

## Alternatives considered

- **Filters in the plugin, sent with every query** (today's approach, extended). The browser could not read or change them, which is the problem being solved.
- **Filters in the browser only** (local storage). The game could not see them, and they would differ between browsers.
- **A config file next to `docker-compose.yml`.** No way to change it from the game or the page without a write path anyway, and editing files is not "set once, in the app".
- **Keep flat tables with more filters and paging.** Fewer rows, but the same item still repeats, and the producer grid still does not fit 600 px.

## Consequences

- The API is no longer read-only; `PUT /preferences` must accept only valid filter values and only from the local PC (the API already listens on `127.0.0.1` only).
- One Alembic migration, two query names, a settings-window section in the plugin and a filter bar in the web UI. Protocol stays at v2: new query names are data, not an envelope change.
- `allow_grayspace` and `allow_serco` give way to `spaces`, which allows all four spaces by default (Blair, 2026-12-17), so Grayspace and Serco routes appear unless switched off. Old plugins still get answers; the back end ignores the settings they send.
- The tree component becomes the standard for new pages, and the universe map can reuse the same filters.
