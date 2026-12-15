# Phase 2 tests: trades, inventory, best prices and the API

These steps check [DESIGN.md, Phase 2](DESIGN.md#phase-2-api-and-core-analysis) on your PC: plugin 0.4.0 sends your inventory, trades and best prices, and the new `api` container answers questions about them in the browser. Write what you see under each test (tick the box, add notes or screenshots), and anything surprising in [api-findings.md](api-findings.md).

Commands below are for PowerShell, run in the repository folder. If something does not start or a page will not load, see [Check that everything works](user-guide.md#3-check-that-everything-works) and [Troubleshooting](user-guide.md#4-troubleshooting) in the user guide. The API answers in JSON; Firefox and Chrome show it formatted. Every endpoint is also listed, with a **Try it out** button, at http://127.0.0.1:8000/docs.

**Result (2026-12-15):** the first session ran with the ingest container still on 0.3.0, which refused 31 messages (the new types); those were dropped. After `docker compose up -d --build`, everything was acked: `/vtrade status` showed 102 acks, 0 unsent, and `best_price 91, docked 6, inventory_snapshot 9, sector_changed 4, station_snapshot 9, transaction 11` captured. Test 1 passed. Results for Tests 2 to 7 still to be written below.

## Before you start

1. Start **Docker Desktop**.
2. Make sure your copy of the repository has this pull request's code: `git fetch origin`, `git checkout claude/project-thread-ekdtjy`, `git pull`. `docker-compose.yml` should have an `api:` section.
3. Rebuild and start the back end (your Phase 1 data is kept; ingest adds the new tables when it starts):
   ```
   docker compose up -d --build
   ```
4. `docker compose ps` should list `db` (healthy), `ingest` and the new `api` (`127.0.0.1:8000->8000/tcp`). Check that ingest runs the new code: `docker compose logs ingest | Select-String listening` must end with a line showing `"version": "0.4.0"`. If it shows 0.3.0, run `docker compose up -d --build --force-recreate`.
5. Open http://127.0.0.1:8000/health. **Expect:** `"status": "ok"`, `"schema_revision": "0002"`, and `raw_events` about the number of messages from your Phase 1 tests.
6. Optional: `docker compose exec ingest pytest` runs the back-end tests against the separate test database.
7. Copy the whole `plugins/VendettaTrade` folder into the game's `plugins` folder again, then start the game or type `/lua ReloadInterface()`.

## Test 1: shorter `/vtrade status`

1. Type `/vtrade status`.
2. **Expect** six lines like these:
   ```
   VendettaTrade 0.4.0
     Lua files loaded [5]: verbose check file status with '/vtrade status files'
     connection: connected (127.0.0.1:47700)
     acks: 2, last: 4 secs ago, refused: 0, unsent updates: 0 (0 KB)
     capture: on, debug (dump on dock): off, events display: off, event records 3
     captured this session: inventory_snapshot 1
   ```
   `inventory_snapshot 1` is the snapshot sent when you entered the game. If it is missing, Test 2 will show why.
3. Type `/vtrade status files`. **Expect:** the five files, each `loaded`.

Results: [ ]

## Test 2: what the inventory call returns

This checks two guesses about the game's API before the other tests rely on them.

1. Dock at a station with some cargo in your ship.
2. Type `/vtrade dump`. A copy is saved in `settings/<character>/system4771notes.txt`.
3. Find the section `--- Inventory (PlayerInventoryPairs) ---`. **Expect:**
   - a `fields of item 1:` line (please copy it into your notes)
   - one line per item with `info.itemtype=` a large number, and `(MATCHES sellable itemtype)` on your cargo items
   - `GetInventoryItemType=` shows some number: note whether it equals `info.itemtype` or is a small number
   - `inventory items: N`, roughly everything you own (ships, weapons and goods at every station)
4. If the section says `PlayerInventoryPairs(): ERROR`, copy the error: the inventory snapshot cannot work as built, and Tests 3 and part of 6 will fail.

Results: [ ]

## Test 3: inventory snapshot and stockpile

1. Still docked, type `/vtrade sync`. **Expect:** `Inventory queued for the back end: N items.`
2. Open http://127.0.0.1:8000/stockpile. **Expect:**
   - `taken_at` is a moment ago and `reason` is `sync`
   - your cargo with `"location": {"name": "In your ship", ...}`, and goods stored at stations under those stations' names
   - quantities and `unit_cost` (what you paid) that match the game
   - `best_sell_price` and `best_sell_at` filled in for goods a station you have seen pays for
3. Goods with an empty `item_type_id` are fine for ships and weapons; for trade goods, note which ones.

Results: [ ]

## Test 4: trades become ledger entries

1. Note your credits. Buy 3 units of a cheap trade good.
2. Sell 2 of them, then sell the last one.
3. `/vtrade status` should show `transaction 3` in `captured this session`.
4. Open http://127.0.0.1:8000/ledger. **Expect** three entries at the end:
   - `buy`, `quantity` 3, `unit_price` the station's price, `credits_change` = −3 × price
   - `sell`, `quantity` 2, `unit_price` the price the station paid, `unit_cost` what you paid, and `profit` = 2 × (price − cost)
   - `sell`, `quantity` 1, the same prices
   - each with the station's name; `credits_after` matches your credits in game
5. The totals at the top add these up. Selling back at the same station loses about 5% ([api-findings](api-findings.md#summary-of-patterns), pattern 5), so expect a small loss.
6. If any entry says `"kind": "other"`, note what you did just before: it means the plugin saw the credits change but could not tell which goods moved.

Results: [ ]

## Test 5: best prices from other stations

1. Undock with some trade goods in your ship. Wait about a minute: the game reports the best price in the system for each cargo item about once a minute.
2. `/vtrade status` should show `best_price` in `captured this session`. Waiting longer does not add more unless a price or station changes.
3. Open `http://127.0.0.1:8000/prices/latest?item=<name of one of your goods>` (spaces are fine in the address). **Expect:** a row for the station the game named, with `sell_source` `best_price`, and a `sell_price` that matches the game's best-price display.

Results: [ ]

## Test 6: routes match a trade worked out by hand (exit check)

1. Dock at two or three stations in one system, so the database has fresh prices for several stations. Carrying a few different goods helps: a dock only gives a station's sell prices for goods you own, and best prices fill in more.
2. Open http://127.0.0.1:8000/routes. Your ship's cargo size from the last dock is used; add `?cargo_cu=60&credits=50000` to the address to set them yourself.
3. Take the first route and check it by hand:
   - `buy_price`: the price `buy_at` station charges (its buy screen)
   - `sell_price`: what `sell_at` station pays
   - `units`: cargo space ÷ the item's volume, rounded down (and no more than your credits buy)
   - `profit_per_hold` = `units` × (`sell_price` − `buy_price`)
   - `jumps`: the fewest jumps you have recorded between the two sectors, or `null` if you have never flown between them
4. **Expect:** the route is a real, profitable trade, and the numbers match. Try `sort=unit` and `sort=jump` too, and `allow_grayspace=true` if you have been to Grayspace.
5. http://127.0.0.1:8000/producer-map and http://127.0.0.1:8000/stations?confirmed=true should list the stations you docked at.

Results: [ ]

## Test 7: the API survives restarts

1. `docker compose restart api`, then open http://127.0.0.1:8000/health again. **Expect:** `ok`.
2. `docker compose down`, then `docker compose up -d`, and open http://127.0.0.1:8000/routes. **Expect:** the same routes as before.

Results: [ ]

## When you are done

Push your notes to the pull request's branch, or paste them in the project thread with screenshots, and say which tests passed. The plugin item in DESIGN.md is ticked, and Phase 2 marked complete, once Tests 2 to 6 pass.
