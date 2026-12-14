# 0008. Save the outbox to a dedicated file; warn gently if that fails

- **Status:** Accepted (Phase 0 test passed, 2026-12-14)
- **Date:** 2026-12-13
- **Decided by:** Blair

## Context

When the back end is not running, the plugin queues messages in an in-memory outbox. If the game closes before they are sent, they are lost. The plugin can only write files through a few game functions:

- `gkini` writes `config.ini`, but each entry is capped at about 767 characters by the game. The cap cannot be raised by a plugin.
- `SaveSystemNotes(text, id)` writes `settings/<character>/system<id>notes.txt`. A reserved ID could be used as a dedicated cache file. Size limits are unknown.
- `SaveMissionNotes` is similar.

## Decision

1. **Try a dedicated cache file first**, most likely with `SaveSystemNotes` and a reserved ID. Phase 0 tests whether it can hold a useful amount of data and be read back after a restart.
2. **If that works**, decide separately how to manage the file when the back end is unavailable (size cap, what to drop first).
3. **If it does not work**, rely on the back end being available (Docker services set to restart automatically). Unsent messages are lost when the game closes, and the plugin **gently warns the player**: one chat line saying how many updates were not saved, no repeated warnings.

## Alternatives considered

- Splitting the outbox across many `config.ini` keys: works around the cap but bloats a file the game rewrites, and is fragile.
- No persistence and no warning: simplest, but loses data silently.

## Consequences

- Phase 0 includes the cache file test.
- Loss is limited anyway, because the plugin sends a fresh station snapshot on every dock.

## Phase 0 result

`SaveSystemNotes` with reserved ID 4770 held up to 4 MB of outbox-like NDJSON, which matched its checksum after a game restart, with no noticeable pause. Step 1 of the decision applies. How to manage the file (size cap, what to drop first) is decided in Phase 1.
