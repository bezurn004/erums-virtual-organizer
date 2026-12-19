# 0017. Rebrand to Erum's Virtual Organizer (EVO) with commands split by domain

- **Status:** Accepted
- **Date:** 2026-12-19
- **Decided by:** Blair (name, commands and the answers below); Claude wrote up the scope

## Context

"VendettaTrade" and `/vtrade` describe only trading, but the project now has a mining epic, ideas for a missions epic, and a core that is more than trade data. Blair wants a name that is personal, fits the game's lore, and works for a portfolio. The old names appear in about 85 files (around 585 places): the plugin folder and globals, the `[VendettaTrade]` settings section in `config.ini`, the `vtrade` Python package, `VTRADE_*` environment variables, browser storage keys (`vtrade.tree.*`), docs and tests.

## Decision

Rename the project to **Erum's Virtual Organizer**, short name **EVO**, and split the slash commands by domain:

| Command | Domain | Commands |
|---|---|---|
| `/evo` | Core: the window, status, settings, connection, and what you own | `help`, `status`, `stock`, `ledger`, `more`, `sync`, `connect`, `disconnect`, `settings`, `set` |
| `/evot` | Trade | `routes`, `here`, `best`, later `choose` |
| `/evom` | Mining | none yet |
| `/evos` | Missions | none yet |
| `/evod` | Debug: for testing and troubleshooting only | `dump`, `ping`, `events` |

The rename is done in one pull request ([#46](https://github.com/bezurn004/erums-virtual-organizer/issues/46)), as soon as possible, so that later work uses the new names:

1. Everything is renamed, not only what players see: the plugin folder and Lua global become `EVO`; the Python package, console scripts and environment variables `vtrade` / `VTRADE_*` become `evo` / `EVO_*`; the database, its user and the Docker volume are renamed too, with a one-off step that copies the data from the old volume (only Blair's install exists, so moving the data now is cheap). The long name "Erum's Virtual Organizer" is used sparingly, mainly in titles.
2. `/vtrade` stays for one release as an alias that runs the command and prints the new name.
3. The plugin reads the old `[VendettaTrade]` settings once and copies them to the new section, so players keep their settings.
4. The web UI copies `vtrade.*` browser storage to the new keys once.
5. The `SaveSystemNotes` IDs (4770, 4771) and the outbox format do not change, so no unsent data is lost.
6. The wire protocol does not change; the `hello` message's plugin name is informational only.
7. The GitHub repository is renamed (done by Blair, 2026-12-19); GitHub redirects the old address.

## Questions answered (Blair, 2026-12-19)

- Plugin folder and Lua global: `EVO`. The long name is a mouthful, so the acronym is used almost everywhere.
- Back end: rename every `vtrade` to `evo` (package, environment variables, services), and split core commands (`/evo`) from trade commands (`/evot`).
- Database and Docker volume: renamed as well. The sooner the migration is done, the less painful it is; the plugin is only installed on Blair's PC.
- GitHub repository: renamed by Blair to `erums-virtual-organizer`.
- `dump`, `events` and `ping`: moved to `/evod`, for testing and troubleshooting only.

## Alternatives considered

- **Keep VendettaTrade:** no work, but the name is generic and trade-only.
- **One command with sub-groups (`/evo trade routes`):** fewer registered commands, but longer to type in game. Not chosen.
- **Rename only user-facing text:** cheaper, but leaves two names in the code, which confuses readers of a portfolio project.

## Consequences

- A large but mechanical change; every spec that names `/vtrade` is updated in the same pull request (`in-game-commands.md`, `shared-filters.md`, the user guide, README, CLAUDE.md).
- `/evom` and `/evos` are reserved now, so the mining and missions epics have a home for their commands.
- Players need one reinstall of the plugin folder; the alias and settings copy make it painless.
