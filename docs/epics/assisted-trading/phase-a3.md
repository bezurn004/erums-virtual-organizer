# Assisted trading, Phase A3: trade plans from the web UI and chat commands

- **Epic:** [Assisted trading](README.md)
- **Status:** Planned. Builds on [A1](phase-a1.md) and [A2](phase-a2.md). Choosing stops on a map needs the map from the [Universe epic](../universe/README.md); until then the stops are picked from a list.

This phase makes, saves and sends one plan. Repeating loops, and suggested goods and stations for each stop, are [A4](phase-a4.md).

## Back end and plugin

- [ ] Database and API: saved plans, each with a name and an ordered list of stops.
- [ ] Protocol: a `plan` message from the back end to the plugin (stops, items, amounts, price limits), sent when the plugin connects or a plan is chosen.
- [ ] Plugin: keeps the plan in its saved settings, plots the next stop, and offers each stop's trades for confirmation on docking. `/evot plan` shows it; `/evot plan clear` drops it.

## Web UI

- [ ] Add stops to a route from a station list, and later by clicking a sector on the universe map and pressing `+ to route`.
- [ ] The stops appear in a list, where they can be moved up or down or deleted.
- [ ] A "send to game" button on a route or loop, which also plots the course ([#44](https://github.com/bezurn004/erums-virtual-organizer/issues/44)).

## In-game commands

The exact words are settled in [in-game-commands.md](../../specs/in-game-commands.md) before building.

- [ ] Create a planned route between any number of stations.
- [ ] Save, load, change and delete a planned route.

**Exit check:** a route built in the browser appears in game as a plotted course, with the trades offered at each stop. The in-game commands can create, save, load, change and delete a route.
