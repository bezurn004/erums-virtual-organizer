# 0015. Allow player-confirmed navigation and trading in an assisted-trading epic

- **Status:** Approved
- **Date:** 2026-12-15
- **Proposed by:** Claude, from Blair's amendment to decision 0013, for Blair to accept or change

## Context

Until now the project rule was that the plugin observes and records; it never buys, sells or flies. Blair wants chosen routes to become plotted courses and planned buys and sells, from game commands or the web UI, while the player still flies. The game API supports it: `NavRoute.SetFinalDestination`, `NavRoute.SetFullRoute`, `PurchaseMerchandiseItem` and `SellInventoryItem`. Existing plugins such as cargopreset already load cargo on command. No written Guild Software policy on plugins that trade was found; trading while the player is away from the keyboard would look like botting.

## Decision

Create an assisted-trading epic in which the plugin may plot courses and make trades, under these rules:

1. Every buy or sell is started by the player: a confirmed prompt while docked, or in advance with `/vtrade choose N -ap`, `-as` or `-aa` ([decision 0013](0013-in-game-query-commands.md)), in which case it runs when the player docks at that station. The player always flies and docks themselves, so nothing trades while they are away.
2. Before each trade the plugin re-reads the live price and stops if it moved past the plan's limit, or if credits, cargo space or a transaction in progress block it. Each plan has a spending cap and only sells what it bought.
3. The plugin never flies, jumps or docks. Setting the PDA course is allowed.
4. The core epic stays observe-only; this permission applies only to code in the assisted-trading epic, which can be switched off in the settings.
5. ~Before release, check with the VO community or developers that this is acceptable.~ strike this
    If the developer did not attend for automated purchase / sale of goods they would not have exposed it in the API. 99% certain that other plugins already auto-purchase items for the player based on configuration.

## Alternatives considered

- **Keep observe-only, add plotting only:** safest, but leaves the tedious buy and sell clicks that Blair wants to remove. Not chosen.
- **Fully automatic trades on docking:** fewer prompts, but close to botting and risky with stale prices. Not chosen.

## Consequences

- When accepted, the observe-only rule in DESIGN.md, CLAUDE.md and the capture spec is reworded to name this exception.
- The plugin gains a write path into the game, so it needs its own tests with stand-ins for the trade functions, and its own in-game probe.
- The plugin can be configured at installation with either read-only behaviors or auto-assisted features based on user's preference on plugin use. This would require an installer with seperate code paths.
- See [epics/assisted-trading/](../epics/assisted-trading/README.md) for the phases.
