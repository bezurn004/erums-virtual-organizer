# 0010. Outbox limits and when the cache file is written

- **Status:** Accepted
- **Date:** 2026-12-14
- **Proposed by:** Claude, for Blair to accept or change in the Phase 1 pull request

## Context

[Decision 0008](0008-outbox-persistence.md) chose a dedicated cache file for unsent messages and left its management for Phase 1. Phase 0 showed the file (`SaveSystemNotes` with ID 4770) holds at least 8 MB and writes with no visible pause. A station snapshot is a few kB, so a day of docking with the back end down is well under 1 MB.

## Decision

- The outbox holds at most **5,000 messages** and **4 MB** of text. Above either limit the **oldest** messages are dropped, and the player sees one chat line with the count; `/vtrade status` shows the running total.
- The file is written **3 seconds after the outbox changes**, not on every change, and also on `PLAYER_LOGGED_OUT` and `UNLOAD_INTERFACE` as a backstop. Nothing is written when nothing changed.
- The file starts with a header line, `VendettaTrade outbox 1`. A file without it is ignored, so old Phase 0 cache test data is never sent.
- The file is read once per character when the player enters the game (or the plugin reloads in game). Its messages go in front of anything captured since.

## Alternatives considered

- Writing on every change: simplest, but rewrites the whole file for every ack while a backlog is sent.
- Writing only on logout: loses everything if the game crashes.
- Dropping the newest instead of the oldest: the newest snapshot of a station is the most useful one.

## Consequences

- At most about 3 seconds of captured data is lost if the game crashes while the back end is down.
- 4 MB stays at half the size tested in Phase 0.
- `/vtrade cachetest` was removed in 0.3.0, because it used the same file.
