# Changelog

All notable changes to VendettaTrade are listed here, newest first. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/). The plugin and the back end share one version number. How to update this file: [docs/conventions.md](docs/conventions.md#changelog-and-releases).

While the version starts with `0.`, any minor version may change the protocol or the database; migrations and the previous protocol version keep existing data working.

## [Unreleased]

### Added
- Project conventions for contributors: issue and pull request templates, labels and milestones, Conventional Commits check on PR titles, Dependabot, CodeQL, CONTRIBUTING, SECURITY and this changelog. Guide in `docs/conventions.md`.
- Universe map seed data: `db-batch/seed/system_links.csv` (the 34 system-to-system links) and rough map positions (`map_x`, `map_y`) in `systems.csv`, loaded by `vtrade-seed` (migration `0004`). Route system counts and the in-game `-j` range now work in systems you have not flown to yet.

## [0.4.1] - 2026-12-15

Core Phase 2: API and core analysis ([#6](https://github.com/bezurn004/vendetta-trade-plugin/pull/6)).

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

Core Phase 1: ingest and database ([#5](https://github.com/bezurn004/vendetta-trade-plugin/pull/5)).

### Added
- Docker back end: PostgreSQL 16 and an asyncio `ingest` service on `127.0.0.1:47700`.
- Protocol v1 (newline-delimited JSON) with acknowledgements; append-only `raw_events`.
- Plugin records a station's market on every dock and keeps unsent messages in an outbox file.
- Seed data for systems, stations and commodities, checked against the game's IDs.

## [0.2.1] - 2026-12-14

Core Phase 0: proving the risky assumptions ([#4](https://github.com/bezurn004/vendetta-trade-plugin/pull/4)).

### Added
- `/vtrade dump`, `ping`, `events` and `idscan` probes; results recorded in `docs/api-findings.md`.

## [0.1.0] - 2026-12-12

### Added
- Plugin skeleton: `/vtrade` window and saved settings ([#1](https://github.com/bezurn004/vendetta-trade-plugin/pull/1)).

[Unreleased]: https://github.com/bezurn004/vendetta-trade-plugin/compare/v0.4.1...HEAD
[0.4.1]: https://github.com/bezurn004/vendetta-trade-plugin/releases/tag/v0.4.1
[0.3.0]: https://github.com/bezurn004/vendetta-trade-plugin/releases/tag/v0.3.0
[0.2.1]: https://github.com/bezurn004/vendetta-trade-plugin/releases/tag/v0.2.1
[0.1.0]: https://github.com/bezurn004/vendetta-trade-plugin/releases/tag/v0.1.0
