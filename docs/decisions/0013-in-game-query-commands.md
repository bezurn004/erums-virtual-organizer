# 0013. Answer in-game query commands from the back end

- **Status:** Accepted
- **Date:** 2026-12-15
- **Proposed by:** Claude, amended by Blair (command flags, automation), reviewed by Claude; split into epics by Blair's choice on 2026-12-15

## Context

Blair wants the plugin to offer the web UI's answers as console commands, so a route or a price can be checked without leaving the game. The plugin already holds one TCP connection to ingest, but the data and the analysis (route ranking, latest prices, stockpile, ledger) live in the back end. The plugin cannot make HTTP requests, and doing the analysis in Lua would duplicate the Python code.

## Decision

Add query commands to the plugin that ask the back end over the existing connection, and print the answer to chat. This is protocol version 2:

- The plugin sends `{"v": 2, "type": "query", "id": ..., "payload": {"name": "routes", "args": {...}}}`. A query is not stored in `raw_events` and not kept in the outbox; if the back end is not connected, the command says so at once.
- Ingest calls the same analysis code the API uses and replies on the same connection with `{"reply": "<id>", "lines": ["...", "..."]}`: chat lines already formatted, short enough for the chat window (at most about 10 lines). The plugin prints them as they are, so formatting changes need no plugin update.
- Ingest keeps accepting version 1 messages.

Commands (usage examples, output and edge cases for each are in [specs/in-game-commands.md](../specs/in-game-commands.md)):

Navigable:
`/vtrade routes`
    Description: best routes from here for the current ship)
    Arguments:
        -l --local (only list the best routes in the local sector)
        -j --jumps [N] (lists the best routes within 'n' systems from this station, must be greater than 1. If not declared then full universe is listed)
        -bl --buy-local (only calculates the goods sold at this station to sell to different stations, ignores any held items at the station)
        -s --safe (avoids nation state or greyspace routes)
            a determination of the faction standing for the player between Itani, Serco, and UIT would need to be known to know which nation states are safe to traverse. Possibly the UIT corporations needs to be calculated, as I am fuzzy on if those corporations have their own faction standing
        -t --type [tg,or,sc] ('tg' = trade goods [default], 'or' = ores, 'sc' = ship components)

    Examples
        `/vtrade routes -j 3 -s -t or
            # Find the best route within 3 systems to sell ores (purchased or mined)
            ```
            Output:
            [1] Station-A J-2 Ishik Ore +12,500 profit (24 cu)
            [2] Station-C K-13 Premium Carbonic Ore +10,750 (24 cu)
            [3] Station-A J-2 Premium Aquean Ore +6,500 (18 cu) # the player only has 18 cu of mined ore in the stations hold
            Enter /vtrade choose [n] to accept the trade route
            ```

`/vtrade here`
    Description: what this station pays for your cargo, and the best place to sell each item instead
    Arguments:
        -j --jumps [N] (lists the best routes within 'n' jumps from this station, must be greater than 1)
        -s --safe (avoids nation state or greyspace routes)
        -t --type [tg,or,sc] ('tg' = trade goods [default], 'or' = ores, 'sc' = ship components)
    
`/vtrade best <item>`
    Description: cheapest seller and best payer
    Arguments:
        -j --jumps [N] (lists the best routes within 'n' jumps from this station, must be greater than 1)
        -s --safe (avoids nation state or greyspace routes)
        -t --type [tg,or,sc] ('tg' = trade goods [default], 'or' = ores, 'sc' = ship components)

Confirmation:
`/vtrade choose'
    Description: Choose a consignment and the potential assisted game actions like auto-nav, auto-buy, and aut-sell
    Arguments:
        [n] (required: choose the number of the previously selected options to accept the consignment)
        -n --nav (choose the previously displayed number to set the trade mission (auto-nav, buy, sell)) *(assisted-trading epic, phases A1 and A2)*
        -aa --auto-all (auto buy and sale items at the source and destination)
        -ap --auto-purchase (auto buy items at source)
        -as --auto-sell (auto sell items at the destination)
    Examples:
        `/vtrade choose 1 -n
            (auto-navs to the destination. If after undocking the items for the consignment are not in the players ship hold a warning message will appear in the chat console)


Informational:
`/vtrade stock`
    Description: stockpile summary
    Arguments:
        -l --limit [n] (limit the output to [n] number of items, lists the highest quantity of items)
        -t --type [goods, ores, ships, weapons, drops, misc] (filter for specific item types. Ship Weapons and batteries / other items able to be kitted to loadouts on a ship are all listed under weapons, unless a better name would be more appropriate)
        -sn --sort-name [asc, desc] (default is asc, which lists the items in alphabetical order)
        -sq --sort-quantity [asc, desc] (default is asc, which lists the items of the greatest number higher on the list)

`/vtrade ledger`
    Description: transactions over time, listing profit or loss. If ther are more categories I am not aware of below, please add them
        Categories: trade (buy and sale transactions)
        Repairs: (ship repairs)
        Ships: Buy and selling of ship and their equipable components
        Donations: Credits sent/received from other players or entities
        Missions: Income received from missions
    Arguments:
        -d --duration (time in days, default is 24 hours (1 day), value is in increments of 24 hours, so 2 is 48 hours, ect.)
        -f --filter [(filter out costs or gains for certain transaction categories)
        -t --time (calculates the gain / loss over the duration)

## Where each part is built

Blair chose on 2026-12-15 to keep the core epic observe-only and give navigation and trading their own epic ([decision 0014](0014-epics-and-phase-documents.md)):

- **Core epic, Phase 3:** the query commands and the flags that need no new game data. In the core epic the commands only display information.
- **Core epic, Phase 4:** the flags that need an in-game probe first: `-s`, `stock -t`, and ledger categories beyond trade.
- **Assisted-trading epic:** `/vtrade choose N` with `-n` (plotting, Phase A1), `-ap`, `-as` and `-aa` (buy and sell, Phase A2), and plans sent from the web UI (Phase A3), under the rules in [decision 0015](0015-assisted-trading.md). In the core epic the query lists are numbered so `choose` can refer to them later.
- **`-j N` counts systems** (Blair, 2026-12-15): routes within N systems of here; without `-j`, the whole known universe.

Blair's original automation notes, kept for the record: let the user choose from the displayed results and set an auto-nav in the PDA for `routes`, `here` and `best`; buy and sell based on their selection as a user-guided mission; the player always flies; the web UI can send a chosen route to the game, with buy and sell orders queued for each stop.

## Review: feasibility and implementation (Claude, 2026-12-15)

Checked against the Vendetta Lua API index (vo-wiki.com/racecar2, `API_Index2` and `NavRoute`) and what Phases 0 to 2 found. "Easy" means the data and code exist already; "Medium" needs new data from the plugin; "Probe first" needs an in-game test like Phase 0 before it can be built.

### Query flags

| Command and flag | Feasibility | What it takes |
|---|---|---|
| `routes -j N` | Easy | `/routes` already takes `max_jumps`. Any N of 1 or more works. |
| `routes -l` (local) | Easy | Read as "within the current system", since most sectors have one station at most. A filter on the system. |
| `routes -bl` (buy here) | Easy | A filter on `buy_at` = the docked station. |
| `routes / here / best -t tg,or,sc` | Easy for ores, medium for components | The market data has `sortgroup` ("ore" for ores, seen in the dump) and `type` ("commodities" or not). The plugin already reads `sortgroup`; ingest needs to store it. Components are priced per item and sell with small margins, so they get their own ranking rules. |
| `-s` (safe) | Medium | Grayspace and Serco are already excluded by default. A standing-aware filter needs the player's standings: `GetPlayerFactionStanding(factionid, charid)` exists, so the plugin can send them at login and when they change. Stations already have a `faction_id` from `GetStationFaction`. UIT corporations (Valent, Orion, Axia and so on) have their own standings in game; which faction IDs they use is a probe item. A route counts as safe when every station and sector on it belongs to a faction where your standing is above the level that makes station guards shoot. |
| `stock -l`, `-sn`, `-sq` | Easy | Sorting and limits on `/stockpile`. One note: `-sq` "greatest first" is descending order, so its default would be `desc`. |
| `stock -t goods,ores,ships,weapons,drops,misc` | Probe first | Needs each item's class. `GetInventoryItemClassType` and `GetInventoryItemClassSubType` exist, but their numbers are undocumented. One probe run maps them, then the plugin sends them with the inventory. |
| `ledger -d`, `-f`, `-t` | Easy | Filters and totals on `/ledger`. |
| `ledger` categories | Trade: done. Others: probe first | Today a credit change with no cargo change is stored as `other`. Telling repairs, ship purchases, missions and donations apart needs the event or chat message that comes with each one. A probe run that logs events during a repair, a ship purchase, a mission payout and a `/givemoney` will show which can be told apart. Ship and component purchases probably can (the inventory changes). Possible extra categories: ammo reloads and station fees. |

### Navigation (`-n N`)

Feasible and low risk. `NavRoute.SetFinalDestination(sectorid)` and `NavRoute.SetFullRoute({sectorids})` set the course in the PDA. The plugin keeps the last list it printed, and `-n 2` plots the route to that row's buy station, then the sell station. The player still flies. Probe first whether `SetFinalDestination` plots across systems by itself; if not, the back end sends the full sector list. The wiki warns that a wrong argument type to `SetFullRoute` breaks the HUD, so the plugin checks it first.

### Buying and selling

Technically feasible: `PurchaseMerchandiseItem(itemid, amount, callback)` and `SellInventoryItem(itemid, amount)` exist, and plugins such as cargopreset already load cargo on command. Three things to settle before building it:

1. **Project rule.** "The plugin observes; it never buys, sells or flies" is in DESIGN.md, CLAUDE.md and the capture spec. Changing it takes a new decision record that replaces it, and the specs change with it.
2. **Game rules.** Plugins that act on a player's command, like cargopreset and AutoRR, are common. Trades that happen while the player is away from the keyboard look like botting, and I could not find a written Guild Software policy. To stay on the safe side, every buy or sell happens only when the player types a command or confirms a prompt while docked; nothing trades on its own. A short question on the VO forum, or to the developers, before release would settle it.
3. **Safety.** Stored prices can be hours old. Before buying, the plugin re-reads the live station price and stops if it differs from the plan by more than a set margin, if credits or cargo space are short, or if `IsTransactionInProgress()` is true. Each command has a spending cap, and it only ever sells items the plan bought.

### Plans from the web UI

Feasible, and the largest piece. The connection only carries acks from the back end today, so this adds a "plan" message from the back end to the plugin. A plan lists stops, each with a station, items, amounts and price limits. The plugin keeps it in its saved settings, plots the next stop, and on docking at a stop shows "Buy 26 Silksteel at 296 (7,696 cr)? /vtrade go" rather than trading by itself.

### Suggested order

1. Phase 3a: web UI views (already planned).
2. Phase 3b: query commands with the easy flags, and `-n` navigation (protocol v2).
3. Probe round: item classes, faction IDs and standings, ledger events, cross-system plotting.
4. Phase 3c: the flags that depend on the probe (`-s`, `stock -t`, ledger categories).
5. A new epic, trade automation, with its own decision record and spec: buy and sell on confirmation, then plans from the web UI.

## Alternatives considered

- **Ranking in Lua inside the plugin:** works without the back end, but duplicates the analysis and needs the price history in the game client. Not chosen.
- **The back end sends structured data and the plugin formats it:** smaller replies, but every wording change needs a plugin update and a reload in game. Not chosen.

## Consequences

- Protocol v2, documented in `docs/protocol.md`, with tests for both versions.
- The ingest service gains a read path next to its write path; the analysis functions stay shared with the API.
- Built in Phase 3, after the web UI's views exist, so both use the same answers.
