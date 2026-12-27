# Assisted trading, Phase A4: round trips and multi-stop loops

- **Epic:** [Assisted trading](README.md)
- **Status:** Planned. Builds on [A3](phase-a3.md) (saved plans, sending a plan to the game) and on the best goods between two stations ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)) from [core Phase 4](../core/phase-4.md). Round trips ([#43](https://github.com/bezurn004/erums-virtual-organizer/issues/43)) moved here from core Phase 4 on 2026-12-26.

Core works out which trades are best. This phase turns them into a loop the player can plan, repeat and fly. **Auto-nav** here means plotting the next stop in the PDA after each docking; the player always flies.

## Web UI

### Two stations (A > B > A)

The Routes page already has station boxes, the goods from A to B and a swap button ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53), 0.9.0). Reuse them here.

- [ ] API: rank round trips ([#43](https://github.com/bezurn004/erums-virtual-organizer/issues/43)). For each pair of stations, the best goods from A to B together with the best goods back, by total profit. This needs only recorded prices, so it can be built before A3.
- [ ] Pick station A. It starts as the player's location and can be changed, to plan from somewhere else.
- [ ] Pick station B. A preview shows the 10 best goods to carry from A to B, from the recorded prices.
- [ ] A swap button turns the preview around: the best goods from B to A.
- [ ] Confirm the loop, which starts auto-nav.
- [ ] A "repeat" box sets how many times to fly the loop.

### More stations (A > B > C > A)

- [ ] A `+ add a stop` button opens a station picker. Stations with the highest margin on goods to or from A or B come first, then the nearest to either.
- [ ] After a station and a good are picked, the planner adds the pickup and the delivery (to A or B) in the right order. Likely loops: A > B > C > A, and A > B > C > B > A.
- [ ] Any number of stations can be added.
- [ ] Confirming and repeating work as for two stations.

### Saved loops

- [ ] Save a loop to the character, and load it again.

## In-game commands

The exact words are settled in [in-game-commands.md](../../specs/in-game-commands.md) before building.

- [ ] Create a loop from two or more stations, confirm it, and start auto-nav.
- [ ] Add, change or remove a station in a loop.
- [ ] Save a loop to the character, and load it again.

**Exit check:** a loop of three stations, planned in the browser and set to repeat twice, is flown with the next stop plotted after each docking and the trades offered at each stop.
