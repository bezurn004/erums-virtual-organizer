# Phase 3 tests: the web UI and in-game query commands

These steps check round 1 of [core epic, Phase 3](phase-3.md) on your PC: the `api` container now serves a web page at http://127.0.0.1:8000/ that shows where you are, the best trades, prices and their history, what you own and what you made, and refreshes by itself as you play. Round 2, at the end, checks the in-game `/vtrade` query commands. Both rounds are in the same version (0.5.0), so they can be tested in one session.

Write what you see under each test (tick the box, add notes or screenshots). Commands are for PowerShell, run in the repository folder. If something does not start, see [Check that everything works](../../user-guide.md#3-check-that-everything-works) and [Troubleshooting](../../user-guide.md#4-troubleshooting) in the user guide.

The plugin's new commands are tested in round 2; round 1 only needs it recording as before.

## Before you start

1. Start **Docker Desktop**.
2. Get this pull request's code: `git fetch origin`, `git checkout claude/project-thread-f92yxu`, `git pull`.
3. Rebuild and start the back end. Your data is kept. The first build also downloads the web UI's packages and compiles it, so it takes a few minutes longer than before; later builds reuse that work.
   ```
   docker compose up -d --build
   ```
4. Open http://127.0.0.1:8000/health. **Expect:** `"status": "ok"` and `"version": "0.5.0"`. If the version is older, run `docker compose up -d --build --force-recreate`.
5. Copy the whole `plugins/VendettaTrade` folder (it has a new file, `query.lua`) into the game's `plugins` folder again, then start the game or type `/lua ReloadInterface()`. `/vtrade status` should start with `VendettaTrade 0.5.0`.
6. Put the browser beside the game, in a window about 600 pixels wide (a third of a 1920-pixel screen).

## Test 1: the page loads

1. Open **http://127.0.0.1:8000/**.
2. **Expect:** a dark page with `VendettaTrade` and the pages Dock, Routes, Market, History, Producers, Stock and Ledger along the top. The dot at the top right turns green and says `live` within a few seconds. The bottom line says `back end 0.5.0`.
3. Open http://127.0.0.1:8000/docs. **Expect:** the API's list, as before, now also with `/items` and `/state`.

Results:

## Test 2: the dock panel follows you (the main test)

1. With the Dock page open beside the game, undock, fly to another station and dock there. Don't touch the browser.
2. **Expect**, within a few seconds of docking and without reloading the page:
   - The heading says `Docked at <station> <sector>`, for the station you just docked at.
   - Pilot, credits and ship are right, with the cargo as `used/max cu`; "Docked" shows `now` or a few minutes.
   - "What this station pays for your cargo" lists the goods in your ship. "Pays here" is this station's price with its age (`now`, green), or `not bought`. "Best price" and "Best at" show the best known price anywhere, with `(+N)` when it beats this station.
   - "Best trades from here" lists up to five trades that buy at this station, or says none are known.
3. Jump to another sector without docking. **Expect:** the heading changes to `In space, <system> <sector>` within a few seconds.

Note: there is no undock message from the game, so after undocking (without a jump) the panel still shows the station until you jump.

Results:

## Test 3: trades show up by themselves

1. Dock and buy or sell something, with the Dock or Ledger page open.
2. **Expect:** within a few seconds the credits on the Dock page change, and the Ledger page (Last day) lists the trade, with credits, and the profit for a sale of goods whose price you paid is known.
3. Compare the totals on the Ledger page with what you remember of the session.

Results:

## Test 4: route planner

1. Open **Routes**. **Expect:** the same trades as http://127.0.0.1:8000/routes gave in Phase 2, best first, with "Per hold" in the second column. Each price shows its age; `≈` with a dashed border marks a best-price report.
2. Type your cargo space and credits into the boxes. **Expect:** the list updates, and the address bar now ends with something like `#/routes?cargo_cu=60&credits=50000`.
3. Set **Max systems** to 0. **Expect:** only trades between stations in the same system. Then 1. (System hops use the jumps you have recorded, so a system you never flew to counts as too far.)
4. Bookmark the page, close the tab, and open the bookmark. **Expect:** the same filters.
5. Check the top route by hand against the game, as in Phase 2 Test 6.

Results:

## Test 5: market board

1. Open **Market**. **Expect:** the system you are in, with each of its stations: when you last docked there, and the latest prices of every item seen there as "Charges you" (what you pay) and "Pays you" (what you get).
2. Pick another system you have traded in. **Expect:** its stations. Stations you never docked at show "No recent prices" or only best-price reports.
3. Check the age shading: prices from today are green to yellow, older ones orange to red.

Results:

## Test 6: price history

1. Click an item name on the Market or Routes page. **Expect:** the History page with that item chosen and a chart: one line per station and side, dashed for what a station charges, solid for what it pays, and triangles for best-price reports.
2. Choose a station in the second box. **Expect:** only that station's lines.

Results:

## Test 7: producer map, stockpile

1. Open **Producers**. **Expect:** a grid of items (rows) and stations (columns) with coloured cells: green P for stations that sell cheaply, gold $+ for stations that pay a premium. Type part of an item name in "Item contains" to filter.
2. Open **Stock**. **Expect:** what you own in your ship and at stations, matching the game's inventory, with what you paid, the best price and where, and the totals at the top.

Results:

## Test 8: restarts

1. With the page open, run `docker compose restart api`. **Expect:** the dot turns red (`offline`), then green (`live`) again within about 30 seconds, without reloading the page.
2. Dock somewhere after that. **Expect:** the Dock page updates as in Test 2.

Results:

## Test 9: readable beside the game

1. Play for a while with the page beside the game. Is it readable at a glance at that width? Is anything cut off or too small? Would you want any page to show something first?

Results:

## Round 1, optional: tests on your PC

`docker compose exec ingest pytest` runs the back-end tests, including the new ones for `/state` and `WS /live`.

## Round 2: in-game query commands

These check the `/vtrade routes`, `here`, `best`, `stock`, `ledger` and `more` commands. They ask the back end and print its answer in chat; the numbers should match the web page. Details of every flag: [in-game-commands.md](../../specs/in-game-commands.md) and [the user guide](../../user-guide.md#5-in-game-commands).

Before you start: the same steps as round 1 (`git pull`, `docker compose up -d --build`, copy the plugin folder, `/lua ReloadInterface()`). `/vtrade status files` should list six files, including `query.lua`, all `loaded`. `/vtrade help` lists the new commands.

Since the game's chat cannot be copied, screenshots are the easiest way to record results.

### Test 10: routes

1. Dock at a station you have traded at, with some cargo, and type `/vtrade routes`.
2. **Expect:** a header such as `Routes in the whole known universe (trade goods), free 48 of 60 cu, 152,252 cr:`, then numbered lines, best profit first. A buy line reads `[1] Silksteel: buy Verasi Central 296 -> Kannik Hold 765, +12,194 (26 cu, 0 sys)`; goods you carry read `own 10 in your hold -> ...`. Prices older than an hour show `(N h old)`.
3. Compare the top line with the Routes page in the browser (set the same cargo and credits there). **Expect:** the same trade and profit.
4. Try `/vtrade routes -j 1`, `/vtrade routes -l`, `/vtrade routes -bl` and `/vtrade routes -t or`. **Expect:** fewer or different routes as described in the user guide; `-bl` only goods bought at this station. In a system with one station, `-l` says to try `-j 1`.
5. Try `/vtrade routes -x`. **Expect:** the usage line. `/vtrade routes -s` says it comes in Phase 4.

Results:

### Test 11: here

1. Docked, with cargo: `/vtrade here`. **Expect:** `<station> pays for your cargo (N cu):`, then one numbered line per item: `here 131 = 1,310 | best here`, or `here: not bought | <other station> 340 (+680, 0 sys)`.
2. Check one line against the game's own sell window.
3. Undock and type `/vtrade here`. **Expect:** `Dock first: /vtrade here shows what this station pays.`

Note: the plugin decides "docked" with the game function `PlayerInStation()`, which was not tested in game before. If step 3 still answers as docked, report it.

Results:

### Test 12: best

1. `/vtrade best` followed by the start of an item you have seen, e.g. `/vtrade best silk`. **Expect:** `Cheapest:` with up to two stations that sell it, `Best pay:` with up to two that buy it, and `Best trade:` with the profit per unit.
2. `/vtrade best e` (many matches). **Expect:** `Did you mean: [1] ... [2] ...`.
3. A misspelt name. **Expect:** `No item called "...". Check the spelling, ...`.

Results:

### Test 13: stock, ledger and more

1. `/vtrade stock`. **Expect:** `Your stock (N items):` then one line per stack, `x<quantity> in your ship` or `at <station> (<sector>)`, `worth` the best known price times the quantity (`?` when none is known). With more than 10 lines, the 10th says `... N more: /vtrade more`; `/vtrade more` shows the next ones.
2. `/vtrade stock -l 3 -sn`. **Expect:** three items, by name.
3. Make a trade, then `/vtrade ledger`. **Expect:** `Last day: +N cr`, a `Trade:` line with the number of sales and buys, and the same totals as the Ledger page set to "Last day". `/vtrade ledger -d 7 -t` gives only the total for a week.

Results:

### Test 14: back end stopped

1. `docker compose stop ingest`, wait until the plugin says the back end is not reachable, then type `/vtrade routes`. **Expect** at once: `back end not connected; try /vtrade connect`.
2. `docker compose start ingest`, wait for `Back end connected`, and `/vtrade routes` works again.

Results:
