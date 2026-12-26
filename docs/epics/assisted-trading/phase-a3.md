# Assisted trading, Phase A3: trade plans from the web UI and chat commands

- **Epic:** [Assisted trading](README.md)
- **Status:** Planned

## Backend

- [ ] Protocol: a `plan` message from the back end to the plugin (stops, items, amounts, price limits), sent when the plugin connects or a plan is chosen.
- [ ] Plugin: keeps the plan in its saved settings, plots the next stop, and offers each stop's trades for confirmation on docking. `/evot plan` shows it; `/evot plan clear` drops it.

## Web UI
- [ ] Use the universe map interface to plan a route by clicking on each sector and clicking the `+ to route` button
- [ ] A list of the route stops appears in a list container. The items in the list can be moved up or down or deleted in their order
- [ ] a "send to game" button on a route or loop, which also plots the course ([#44](https://github.com/bezurn004/erums-virtual-organizer/issues/44)).

## In Game Commands
- [ ] Createa a planned route between [n] number of stations
- [ ] Save a planned route
- [ ] Load a planned route
- [ ] Modify a planned route
- [ ] Delete a planned route

**Exit check:** a route chosen in the browser appears in game as a plotted course. The in game commands work in a more limited way for route manipulation.
