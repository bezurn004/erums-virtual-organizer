# 0017. Rebrand to Erum's Virtual Organizer (EVO) with commands split by domain

- **Status:** Proposed
- **Date:** 2026-12-19
- **Proposed by:** Blair (name and commands); Claude wrote up the scope and open questions

## Context

"VendettaTrade" and `/vtrade` describe only trading, but the project now has a mining epic, ideas for a missions epic, and a core that is more than trade data. Blair wants a name that is personal, fits the game's lore, and works for a portfolio. The old names appear in about 85 files (around 585 places): the plugin folder and globals, the `[VendettaTrade]` settings section in `config.ini`, the `vtrade` Python package, `VTRADE_*` environment variables, browser storage keys (`vtrade.tree.*`), docs and tests.

## Decision

Rename the project to **Erum's Virtual Organizer**, short name **EVO**, and split the slash commands by domain:

| Command | Domain | Examples (today's commands) |
|---|---|---|
| `/evo` | Core: status, settings, connection, filters | `status`, `dump`, `events`, `filters` |
| `/evot` | Trade | `routes`, `here`, `best`, `stock`, `ledger`, `choose` |
| `/evom` | Mining | none yet |
| `/evos` | Missions | none yet |

The rename is done in one pull request ([#46](https://github.com/bezurn004/vendetta-trade-plugin/issues/46)), as soon as possible, so that later work uses the new names:

1. `/vtrade` stays for one release as an alias that runs the command and prints the new name.
2. The plugin reads the old `[VendettaTrade]` settings once and copies them to the new section, so players keep their settings.
3. The web UI copies `vtrade.*` browser storage to the new keys once.
4. The `SaveSystemNotes` IDs (4770, 4771) and the outbox format do not change, so no unsent data is lost.
5. The wire protocol does not change; the `hello` message's plugin name is informational only.

## Open questions for Blair

- Plugin folder and Lua global: `EVO` (suggested) or `ErumsVirtualOrganizer`?
- Python package and environment variables: rename to `evo` / `EVO_*` (suggested, clean for a portfolio), or keep `vtrade` inside the back end?
- Database name and Docker volume: keep (suggested; renaming a volume means moving data) or rename?
- GitHub repository name (Blair renames it in Settings; GitHub redirects old links), e.g. `evo-vendetta-online`.
- Where do today's `dump`, `events` and `ping` go: `/evo` (suggested) or a `/evo debug` group?

## Alternatives considered

- **Keep VendettaTrade:** no work, but the name is generic and trade-only.
- **One command with sub-groups (`/evo trade routes`):** fewer registered commands, but longer to type in game. Not chosen.
- **Rename only user-facing text:** cheaper, but leaves two names in the code, which confuses readers of a portfolio project.

## Consequences

- A large but mechanical change; every spec that names `/vtrade` is updated in the same pull request (`in-game-commands.md`, `shared-filters.md`, the user guide, README, CLAUDE.md).
- `/evom` and `/evos` are reserved now, so the mining and missions epics have a home for their commands.
- Players need one reinstall of the plugin folder; the alias and settings copy make it painless.
