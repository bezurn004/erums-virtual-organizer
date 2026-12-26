# Assisted trading, Phase A4: Multi-Route Looping

- **Epic:** [Assisted trading](README.md)
- **Status:** Planned

## From community plugins
- [ ] Compare two stations: the best goods to carry from station A to station B (for example a mission destination), like Trade Assistant 2 ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)).

## Web UI
- [ ] Round-trip routes (A > B > A) and a swap button, the first step of the loop planner ([#43](https://github.com/bezurn004/erums-virtual-organizer/issues/43)).
    - The first station is picked [A], usually the location of the player, but adjustable for a planned starting point
    - The second station is picked [B], A goods preview shows the top 10 best trade deals from A > B, built from the database price history
    - The swap button reverses the goods preview showing what is best to haul from [B] to [A]
    - User confirms the loop and auto-navs a route
    - There is a `repeat [n]` times button to repeat the loop for auto-nav the [n] number of times the user wishes to haul
- [ ] Multi-stop loop planner (A > B > C > A), building on round trips.
    - Steps A > B are the same as before. A new `+ adddition stop` button appears next to the route planner
    - After the button is pressed a station picker is shown, sorted stations with goods with highest hault margins either A or B offer, then by the shortest distance away from either station
    - Once the user selects a station then a trade good, the route planner places the trade good to pickup and the destination to take it to (either A or B)
        - Likely trade loops [A > B > C > A], [A > B > C > B > A]
    - Confirmation and number of times to repeat the loop sets the auto-nav
- [ ] Able to add [n] number of stations to a multi-route loop
- [ ] Save or load a loop to a character's profile

## In game commands
- [ ] Create a two station route loop, picking station A and B, confirm and set auto-nav
- [ ] Create a multi-route loop, picking station A, B, C, confirm and set auto-nav
- [ ] Add or modify a station to a loop
- [ ] Save or load a loop to the character's profile

**Exit check:** a route chosen in the browser appears in game as a plotted course with the trades offered at each stop.