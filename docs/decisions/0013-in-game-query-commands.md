# 0013. Answer in-game query commands from the back end

- **Status:** Pending Review
- **Date:** 2026-12-15
- **Proposed by:** Claude, amended by Blair, Claude to scrutinize feasibility and implementation adoption

## Context

Blair wants the plugin to offer the web UI's answers as console commands, so a route or a price can be checked without leaving the game. The plugin already holds one TCP connection to ingest, but the data and the analysis (route ranking, latest prices, stockpile, ledger) live in the back end. The plugin cannot make HTTP requests, and doing the analysis in Lua would duplicate the Python code.

## Decision

Add query commands to the plugin that ask the back end over the existing connection, and print the answer to chat. This is protocol version 2:

- The plugin sends `{"v": 2, "type": "query", "id": ..., "payload": {"name": "routes", "args": {...}}}`. A query is not stored in `raw_events` and not kept in the outbox; if the back end is not connected, the command says so at once.
- Ingest calls the same analysis code the API uses and replies on the same connection with `{"reply": "<id>", "lines": ["...", "..."]}`: chat lines already formatted, short enough for the chat window (at most about 10 lines). The plugin prints them as they are, so formatting changes need no plugin update.
- Ingest keeps accepting version 1 messages.

Commands: 

Navigable:
`/vtrade routes`
    Description: best routes from here for the current ship)
    Arguments:
        -l --local (only list the best routes in the local sector)
        -j --jumps [N] (lists the best routes within 'n' jumps from this station, must be greater than 1)
        -bl --buy-local (only calculates the goods sold at this station to sell to different stations, ignores any held items at the station)
        -s --safe (avoids nation state or greyspace routes)
            a determination of the faction standing for the player between Itani, Serco, and UIT would need to be known to know which nation states are safe to traverse. Possibly the UIT corporations needs to be calculated, as I am fuzzy on if those corporations have their own faction standing
        -t --type [tg,or,sc] ('tg' = trade goods [default], 'or' = ores, 'sc' = ship components)
        -n --nav [N] (choose the previously displayed number to set the trade mission (auto-nav, buy, sell))

`/vtrade here`
    Description: what this station pays for your cargo, and the best place to sell each item instead
    Arguments:
        -j --jumps [N] (lists the best routes within 'n' jumps from this station, must be greater than 1)
        -s --safe (avoids nation state or greyspace routes)
        -t --type [tg,or,sc] ('tg' = trade goods [default], 'or' = ores, 'sc' = ship components)
        -n --nav [N] (choose the previously displayed number to set the trade mission (auto-nav, buy, sell))
    
`/vtrade best <item>`
    Description: cheapest seller and best payer
    Arguments:
        -j --jumps [N] (lists the best routes within 'n' jumps from this station, must be greater than 1)
        -s --safe (avoids nation state or greyspace routes)
        -t --type [tg,or,sc] ('tg' = trade goods [default], 'or' = ores, 'sc' = ship components)
        -n --nav [N] (choose the previously displayed number to set the trade mission (auto-nav, buy, sell))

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

## Automation
~The commands only display information. They never buy, sell or fly.~ -strike this.
We want to allow the user to choose from the displayed results and set an auto-nav in the Your PDA > Navigation for the commands `routes`, `here`, `best`
We also want to auto-purchase / sell the items based on their selection. This creates a user-guided mission that removes tedious UI interaction and allows for more streamlined trading.
The player will always be responsible for flying the starcraft to their destinations

Some of these same features will be available in the web app. The user of the web app can make these queries, choose a trade route based on the foundings, clicks a button and the game will have plotted the routes, buy orders, and sale orders will be queued in text / lua constructs that will execute the commands as the ship traverses the game universe.

## Alternatives considered

- **Ranking in Lua inside the plugin:** works without the back end, but duplicates the analysis and needs the price history in the game client. Not chosen.
- **The back end sends structured data and the plugin formats it:** smaller replies, but every wording change needs a plugin update and a reload in game. Not chosen.

## Consequences

- Protocol v2, documented in `docs/protocol.md`, with tests for both versions.
- The ingest service gains a read path next to its write path; the analysis functions stay shared with the API.
- Built in Phase 3, after the web UI's views exist, so both use the same answers.
