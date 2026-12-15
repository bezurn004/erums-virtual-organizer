# Phase 3 tests, round 1: the web UI

These steps check round 1 of [core epic, Phase 3](phase-3.md) on your PC: the `api` container now serves a web page at http://127.0.0.1:8000/ that shows where you are, the best trades, prices and their history, what you own and what you made, and refreshes by itself as you play. The in-game `/vtrade` query commands come in round 2.

Write what you see under each test (tick the box, add notes or screenshots). Commands are for PowerShell, run in the repository folder. If something does not start, see [Check that everything works](../../user-guide.md#3-check-that-everything-works) and [Troubleshooting](../../user-guide.md#4-troubleshooting) in the user guide.

The plugin has no new features in this round; only its version number changed (0.5.0), so it matches the back end.

## Before you start

1. Start **Docker Desktop**.
2. Get this pull request's code: `git fetch origin`, `git checkout claude/project-thread-f92yxu`, `git pull`.
3. Rebuild and start the back end. Your data is kept. The first build also downloads the web UI's packages and compiles it, so it takes a few minutes longer than before; later builds reuse that work.
   ```
   docker compose up -d --build
   ```
4. Open http://127.0.0.1:8000/health. **Expect:** `"status": "ok"` and `"version": "0.5.0"`. If the version is older, run `docker compose up -d --build --force-recreate`.
5. Copy the whole `plugins/VendettaTrade` folder into the game's `plugins` folder again, then start the game or type `/lua ReloadInterface()`. `/vtrade status` should start with `VendettaTrade 0.5.0`.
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

## Optional: tests on your PC

`docker compose exec ingest pytest` runs the back-end tests, including the new ones for `/state` and `WS /live`.
