# Changelog

All notable changes to Erum's Virtual Organizer (EVO, called VendettaTrade before 0.6.0) are listed here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/). The plugin and the back end share one version number. How to update this file: [docs/conventions.md](docs/conventions.md#changelog-and-releases).

While the version starts with `0.`, any minor version may change the protocol or the database; migrations and the previous protocol version keep existing data working.

## [Unreleased]

### Added
- Roadmap split into six epics: Core, Assisted trading, Universe, Missions, Mining and Users ([decision 0019](docs/decisions/0019-six-epics.md)). Core Phase 4 is cut back to its open items; Phase 5 is now entity data and pages, Phase 6 station pages, Phase 7 price recovery, and hardening moves to Phase 10.
- Roadmap: core [Phase 8](docs/epics/core/phase-8.md), ledger accuracy: match the ledger with the credits in game ([#72](https://github.com/bezurn004/erums-virtual-organizer/issues/72)), and record repairs and ammo refills under their own names ([#18](https://github.com/bezurn004/erums-virtual-organizer/issues/18)).
- Spec for a station page showing a station's goods, shortages, ships, missions and story ([station-view.md](docs/specs/station-view.md), [#61](https://github.com/bezurn004/erums-virtual-organizer/issues/61)), and a corrected finding: shortage lists very likely differ by station ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)).
- **Shared filters, back end** ([#16](https://github.com/bezurn004/erums-virtual-organizer/issues/16), [decision 0016](docs/decisions/0016-shared-filters-and-tree-layout.md)): one set of filters per character (range, jumps, price age, item types, spaces, and systems, stations and goods to leave out), stored in a new `preferences` table (migration `0005`) and read and changed with `GET`/`PUT /preferences`. `/routes`, `/prices/latest`, `/items`, `/producer-map`, `/stockpile` and the in-game query answers use them; a request parameter or command flag overrides one filter for one answer, and `filters=none` turns them off. Saving tells open pages on `WS /live`.
- **Shared filters, web UI**: a Filters line under the page tabs shows your filters and opens a panel to change and save them; every page refreshes when they change, here, in another tab or in game. Page boxes that override a filter show its value and have a "Reset to my filters" link. The Routes page's Grayspace and Serco boxes are replaced by the `spaces` filter, and the dock panel's "include this space" box now follows your filters.
- **Shared filters, in game (0.7.0)**: `/evo filters` lists your filters and `/evo set <filter> <value>` changes one (`/evo set spaces safe`, `/evo set max_systems 3`, `/evo set exclude_stations +"Latos M-7"`); the window opened by `/evo` gains a Filters section with a Save filters button. The back end checks and saves the change, and open web pages follow. New query names `filters` and `set_filter`. Phase 4 also lists the station-to-station compare ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)). Closes [#16](https://github.com/bezurn004/erums-virtual-organizer/issues/16).
- Roadmap: round trips (A > B > A, [#43](https://github.com/bezurn004/erums-virtual-organizer/issues/43)) move from core Phase 4 to assisted trading A4; the messages for `-s`, `-t sc`, `stock -t` and `ledger -f` now name Phase 5.
- **Best goods between two stations (0.9.0)** ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)): the Routes page has Buy at and Sell at boxes with a Swap button, and `/evot between <A> to <B>` answers the same in game; with one station it goes from where you are docked. Capitals, apostrophes and dashes in station names do not matter (0.9.1). `/routes` with both `from_station` and `to_station` skips the range, space and left-out-station filters.
- **`/evod probe station`**: shows what the game says about the kind of station you are docked at, to prepare telling capital ships and dynamic-economy stations apart ([#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42)).
- **Capital ships and dynamic-economy stations (0.10.0)** ([#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42)): docking in a capital ship no longer adds a made-up station, and its prices stay out of routes; the dock panel and `/evot here` say you are in a capital ship. Stations with a dynamic economy (Latos) have an orange D in the web UI and in command answers. The ledger keeps the sector of each trade. Migration `0009` removes ships stored as stations before; `0010` marks the Latos stations (0.10.1).
- **Shortage lists per station (0.10.2)** ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)): the "reserves running low" lists are stored with their station, and `/shortages` gives each station's newest list, or one station's with `station=`. Migration `0011` fills in the lists recorded so far from the stored messages.
- **Credits paid in space (0.11.0)** ([#63](https://github.com/bezurn004/erums-virtual-organizer/issues/63)): credits the game pays without a trade, such as missions and kills in space, get a ledger line of kind `payment` with their sector and count in the totals. Payments that belong to a trade are still counted once.
- **Ship repairs in the ledger (0.11.1)** ([#18](https://github.com/bezurn004/erums-virtual-organizer/issues/18)): repairs paid automatically on docking have kind `ship repair`, and a mission paid at the same moment keeps its full amount. Applies to payments recorded since 0.11.0; older repairs with their own transaction are renamed too.
- **Universe-wide best prices (0.8.0)** ([#39](https://github.com/bezurn004/erums-virtual-organizer/issues/39)): for goods in your ship, the plugin now records the best price anywhere in the universe as well as in the current system, so routes and the market board know prices at stations you have not visited. `best_price` gains `scope`; migration `0006`.
- **Crystals in the ledger (0.8.2)** ([#41](https://github.com/bezurn004/erums-virtual-organizer/issues/41), [decision 0018](docs/decisions/0018-crystals-from-chat.md)): crystals received for a sale, a mission or another reward, and crystals spent on ships and equipment, are read from the game's payment messages and shown in the web UI's ledger and `/evo ledger`. New message type `crystals` (protocol v3). The ledger's Station column is now Sector, and also shows where something happened in space.
- **Character and Factions pages (0.12.0)**: when you dock, the plugin records your licences and their experience, your standing with each faction and your achievements, and the web UI shows them, with a page for each faction and its stations. New message type `character` (protocol v4), migration `0012`.
- **Ships and equipment are recorded (0.13.0)**: when you dock, the plugin records every ship and component the station sells, with its price, statistics, story and requirements, and the descriptions of trade goods and ores. `GET /gear` lists them and `GET /gear/{id}` compares what each needs with your character; pages follow. New message types `station_info` and `item_details` (protocol v4), migration `0013`.
- **Pages for ships, equipment, goods and ores (0.14.0)**: the web UI lists every ship by class (Fighter, Assault, General, Hauler), worked out from its licences and statistics, with a fight score and whether your character can use it; equipment; and trade goods and ores with their best known prices. Each item has a page with its statistics, story, needs and where it is sold, opened from its name on the Dock, Stock and Ledger pages too. The Ships page lists the ships still to find. New: `GET /goods`, `GET /ships/to-find`.
- **Ships and equipment on login (0.14.0)**: logging in while docked now records what the station sells, without docking again.
- **Prices per character (0.15.0)** ([#78](https://github.com/bezurn004/erums-virtual-organizer/issues/78)): each price of a ship or component is kept with the character who saw it and their standing with the station's faction, to find out whether standing changes prices. The pages show your own character's price where there is one, mark another character's, and list every price seen on the item's page. Migration `0014` fills the new table from the stored messages.
- **Missions (0.16.0)**: when you open the Mission Board at a station, the plugin records the missions it shows. The new Missions page lists them by type with the station that offers each, and a mission's own page shows what it offers now and offered before. New message type `mission_board` (protocol v4), `GET /missions`, migration `0015`.
- **Ledger categories (0.18.0)**: every ledger entry is trade, ships, repairs, missions, donations or other. The Ledger page has a button with the total of each, a mission that paid is named, and a ship is one entry with its name instead of `other`. `/evo ledger` shows the totals and `-f` leaves categories out. Buys, sales and profit now cover trade goods only, not ships and equipment.
- **Safe routes (0.17.0)**: `-s` for `/evot routes`, `here` and `best`, and "Safe stations only" on the Routes page, leave out Grayspace and the stations of factions where your standing is -600 or lower, which refuse docking. `/routes` gains `safe`.
- **`/evod probe entities`**: writes what the game says about ships, equipment, factions, standings, licences, achievements and missions to a file, and records what purchases, missions and payments change, to prepare core [Phase 5](docs/epics/core/phase-5.md). Names and character IDs are left out.
- Draft spec for ships, equipment, factions and character data ([entity-data.md](docs/specs/entity-data.md)).
- **`tools\update-plugin.cmd`**: copies the plugin into the game's folder on Windows and checks that every file arrived.
- **Version warning**: the web UI says when the game runs another version of the plugin than the back end.
- **`/evod probe`**: checks in game whether the game reports universe-wide best prices ([#39](https://github.com/bezurn004/erums-virtual-organizer/issues/39)), which goods cost or earn crystals, and whether plugins can see a crystal balance, crystal reward messages and a subscription ([#41](https://github.com/bezurn004/erums-virtual-organizer/issues/41)).

### Changed
- The Equipment page filters by kind with buttons, as the Ships page does by class ([#81](https://github.com/bezurn004/erums-virtual-organizer/issues/81)).
- **Readable in-game command output (0.7.1)** ([#40](https://github.com/bezurn004/erums-virtual-organizer/issues/40)): every line EVO prints starts in white instead of taking the colour of the chat line before it, plugin messages start with a light blue `[EVO]` tag, and command answers colour item names, choice numbers, profits (green or red) and prices (by credits per cu, from red under 2,000 to spring green from 7,500).
- **Serco and Grayspace stations now appear in routes by default**: the `spaces` filter allows all four spaces until you switch some off. Routes and the in-game commands count trade goods and ores by default (the `item_types` filter). The plugin's `max_price_age_days`, `allow_grayspace` and `allow_serco` settings are gone (0.7.0 stops sending them; the back end ignores them from older plugins), and `/evo set allow_serco` names the filter to use instead; `/routes` keeps `allow_grayspace` and `allow_serco` for one release.
- **Renamed to Erum's Virtual Organizer (EVO), version 0.6.0** ([#46](https://github.com/bezurn004/erums-virtual-organizer/issues/46), [decision 0017](docs/decisions/0017-rebrand-to-evo.md)). Commands are split by domain: `/evo` (core: window, status, settings, connection, `stock`, `ledger`), `/evot` (trade: `routes`, `here`, `best`), `/evod` (debug: `dump`, `ping`, `events`), with `/evom` and `/evos` reserved for mining and missions. `/vtrade` still works for one release and names each command's new home. The plugin folder is `plugins/EVO`, the settings section `[EVO]` (old settings are copied once), the Python package `evo` with `evo-ingest`, `evo-seed` and `evo-api`, environment variables `EVO_*`, and the database, its user and the Docker volume are `evo`. The web UI copies its saved tree state to the new storage keys. Unsent updates and the wire protocol are unchanged. **Existing installs:** follow [Upgrade from VendettaTrade to EVO](docs/user-guide.md#7-upgrade-from-vendettatrade-to-evo) once to copy your data to the new volume.

### Fixed
- "Hide what I cannot use" on the Ships and Equipment pages also leaves out the stations that would refuse you, in the number of stations and the cheapest price ([#79](https://github.com/bezurn004/erums-virtual-organizer/issues/79)).
- Ships and equipment that need a mission show "no" under "You can use it" until the game lets your character buy them ([#80](https://github.com/bezurn004/erums-virtual-organizer/issues/80)).
- **Routes page (0.10.1)**: the Buy at and Sell at boxes wait for the station list, so a name typed right after opening the page is no longer dropped.

## [0.5.1]

### Changed
- Roadmap: Phase 4 and Phase A1 gain items from a comparison with other community plugins ([#39](https://github.com/bezurn004/erums-virtual-organizer/issues/39) to [#44](https://github.com/bezurn004/erums-virtual-organizer/issues/44)), and decision 0017 plans the rebrand to Erum's Virtual Organizer (EVO) ([#46](https://github.com/bezurn004/erums-virtual-organizer/issues/46)). Comparison in `docs/community-plugins.md`. Decision 0017 accepted; the README describes the new name and commands ahead of the rename.
- Dependabot no longer proposes major versions of TypeScript or TanStack Table, which the web UI cannot take yet.
- Dependabot now raises one pull request a week covering Python, npm, Docker and GitHub Actions updates, instead of one per package.

### Added
- Route planner boxes that work like the in-game flags: "This system only" (`-l`), "Buy at the station I'm docked at" (`-bl`) and item types (`-t`); `/routes` gains `this_system`, `buy_here` and `types`. A test checks that page and command list the same routes ([#17](https://github.com/bezurn004/vendetta-trade-plugin/issues/17)).
- Market page: each station is a collapsible section showing its number of prices and the age of the newest, with Expand all / Collapse all ([#13](https://github.com/bezurn004/erums-virtual-organizer/issues/13)). Stock page: grouped by trade goods, ores and gear with totals, and a name search where words match in any order (`ore prem` finds "Premium Ferric Ore"); `/stockpile` items gain `type` ([#15](https://github.com/bezurn004/erums-virtual-organizer/issues/15)).
- Project conventions for contributors: issue and pull request templates, labels and milestones, Conventional Commits check on PR titles, Dependabot, CodeQL, CONTRIBUTING, SECURITY and this changelog. Guide in `docs/conventions.md`.
- Universe map seed data: `db-batch/seed/system_links.csv` (the 34 system-to-system links) and rough map positions (`map_x`, `map_y`) in `systems.csv`, loaded by `vtrade-seed` (migration `0004`). Route system counts and the in-game `-j` range now work in systems you have not flown to yet.
- Spec for shared filters (per character, used by every page and `/vtrade` command) and a tree layout for long lists: `docs/specs/shared-filters.md`, decision 0016 (proposed) ([#26](https://github.com/bezurn004/erums-virtual-organizer/pull/26)).
- Route planner and dock panel show one row per item (its best route), which opens to the item's other routes; groups start collapsed, with Expand all / Collapse all, and stay open after a reload. `/routes?group=item` returns the routes grouped and ordered by profit, then nearest buy station, then nearest sell station ([#12](https://github.com/bezurn004/erums-virtual-organizer/issues/12)).
- The Producers page is a tree instead of a wide grid: one row per item with how many stations produce, sell, pay a premium for or buy it; open the item, then a class, to see those stations, cheapest seller or best payer first ([#14](https://github.com/bezurn004/erums-virtual-organizer/issues/14)).

## [0.5.0] - 2026-12-17

Core Phase 3: web UI and in-game query commands ([#8](https://github.com/bezurn004/erums-virtual-organizer/pull/8)).

### Added
- Web UI at `http://127.0.0.1:8000/`: live dock panel, route planner, market board, price history, producer map, stockpile and ledger, refreshed over `WS /live`.
- `/state`, `/items` and `WS /live` in the API; `/routes` gains `max_systems` and `near_sector`.
- In-game `/vtrade routes`, `here`, `best`, `stock`, `ledger` and `more`, answered by the back end over protocol v2.

### Fixed
- The dock panel and `/vtrade here` no longer list your ship and equipment as cargo (`/vtrade here -a` shows them) ([#10](https://github.com/bezurn004/erums-virtual-organizer/issues/10)).
- Docked in Grayspace or Serco space, the dock panel's best trades include that space ([#11](https://github.com/bezurn004/erums-virtual-organizer/issues/11)).

## [0.4.1] - 2026-12-15

Core Phase 2: API and core analysis ([#6](https://github.com/bezurn004/erums-virtual-organizer/pull/6)).

### Added
- `api` container on `127.0.0.1:8000` with `/routes`, `/stockpile`, `/ledger`, `/prices/latest`, `/prices/history`, `/stations`, `/producer-map` and `/shortages`.
- Route ranking: cheapest sellers paired with best payers, limited by cargo space and credits, with jump counts; Grayspace and Serco left out unless allowed.
- Plugin sends `inventory_snapshot`, `transaction` and `best_price` messages; `/vtrade sync`.
- `docs/user-guide.md` for running, troubleshooting and commands.
- Roadmap split into epics (core, assisted trading, mining), decisions 0011 to 0015.

### Changed
- Shorter `/vtrade status`.
- Best prices are stored per unit (migration `0003`).

## [0.3.0] - 2026-12-14

Core Phase 1: ingest and database ([#5](https://github.com/bezurn004/erums-virtual-organizer/pull/5)).

### Added
- Docker back end: PostgreSQL 16 and an asyncio `ingest` service on `127.0.0.1:47700`.
- Protocol v1 (newline-delimited JSON) with acknowledgements; append-only `raw_events`.
- Plugin records a station's market on every dock and keeps unsent messages in an outbox file.
- Seed data for systems, stations and commodities, checked against the game's IDs.

## [0.2.1] - 2026-12-14

Core Phase 0: proving the risky assumptions ([#4](https://github.com/bezurn004/erums-virtual-organizer/pull/4)).

### Added
- `/vtrade dump`, `ping`, `events` and `idscan` probes; results recorded in `docs/api-findings.md`.

## [0.1.0] - 2026-12-12

### Added
- Plugin skeleton: `/vtrade` window and saved settings ([#1](https://github.com/bezurn004/erums-virtual-organizer/pull/1)).

[Unreleased]: https://github.com/bezurn004/erums-virtual-organizer/compare/v0.4.1...HEAD
[0.4.1]: https://github.com/bezurn004/erums-virtual-organizer/releases/tag/v0.4.1
[0.3.0]: https://github.com/bezurn004/erums-virtual-organizer/releases/tag/v0.3.0
[0.2.1]: https://github.com/bezurn004/erums-virtual-organizer/releases/tag/v0.2.1
[0.1.0]: https://github.com/bezurn004/erums-virtual-organizer/releases/tag/v0.1.0
