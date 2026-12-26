# 0019. Split the roadmap into six epics that can run side by side

- **Status:** Proposed
- **Date:** 2026-12-26
- **Decided by:** Blair (the split); the rule on assisting is Claude's proposal, for Blair to accept or change

## Context

Core Phase 4 had become the place for every new idea: a universe map, missions, factions, multi-stop routes, station pages. It could not be finished, and work that did not depend on it had to wait. [Decision 0014](0014-epics-and-phase-documents.md) set up three epics and left room for more.

## Decision

1. **Six epics:** Core, Assisted trading, Universe, Missions, Mining and Users. Epics can run side by side. Core captures what a docked player can see; the others build on that data ([what belongs where](../epics/README.md#what-belongs-where)).
2. **Core phases:** Phase 4 keeps only its open market items. Phase 5 is entity data and pages, Phase 6 is station pages, and hardening moves to Phase 10.
3. **Assisting stays limited.** Missions and Mining are meant to assist the player, but [decision 0015](0015-assisted-trading.md) allows actions in the game only for assisted trading. Each of the two observes only until it has its own decision record saying which actions it may take. The plugin never flies the ship in any epic.
4. **Hosting for several users** is the long-term aim, planned in the Users epic. Until then everything runs on one PC.

## Alternatives considered

- **Keep three epics and add core phases:** simpler to follow, but the core epic would again mix purposes.
- **Let every assisted epic act under decision 0015:** quicker to start, but its safety rules (price limits, spending cap) are about trades and do not cover missions or mining.

## Consequences

- Each new epic needs a README, and a first phase document before any code.
- GitHub milestones are renamed to match, and each new epic gets a label.
- Printed messages that say "comes in Phase 4" for `-s`, `stock -t` and `ledger -f` change with the next code change there.
