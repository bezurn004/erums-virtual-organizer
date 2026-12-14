# Phase 1 tests: back end and plugin together

These steps check [DESIGN.md, Phase 1](DESIGN.md#phase-1-ingest-and-database) on your PC: the back end runs in Docker, and plugin 0.3.0 sends it what it captures. Write what you see under each test (tick the box, add notes or screenshots), and anything surprising in [api-findings.md](api-findings.md).

Commands below are for PowerShell, run in the repository folder.

**Result (2026-12-14, plugin 0.3.0, Windows, docked in Verasi):** all eight tests passed and the exit check is met. Screenshots were shared in the project thread; notes are under each test.

## Before you start

1. Start **Docker Desktop** and wait until it says it is running.
2. Start the back end:
   ```
   docker compose up -d --build
   ```
   The first build takes a few minutes.
3. Check it: `docker compose ps` should list `db` (healthy) and `ingest` (running, `127.0.0.1:47700->47700/tcp`). `docker compose logs ingest` should end with a line containing `"msg": "listening"`.
4. Optional: run the back-end tests in the container. They use a separate test database, so your data is safe:
   ```
   docker compose exec ingest pytest
   ```
5. Copy the whole `plugins/VendettaTrade` folder into the game's `plugins` folder again. It now holds six files: `main.lua`, `json.lua`, `outbox.lua`, `net.lua`, `capture.lua` and `probe.lua`.
6. Start the game, or type `/lua ReloadInterface()` if it is running.

To look at the database, this command runs one query (change the SQL in quotes):

```
docker compose exec db psql -U vtrade -d vtrade -c "select count(*) from raw_events"
```

Don't use `tools/fake_client.py` against this database: its sample data would mix with your real data.

## Test 1: the plugin connects

1. Type `/vtrade status`.
2. **Expect:** `VendettaTrade 0.3.0`; all six files `loaded`; `connection: connected (127.0.0.1:47700)`; `acks: 1` (the hello message); `unsent updates: 0`.
3. In PowerShell: `docker compose logs ingest` shows `connected` and a `hello` message `stored`. There should be no `warning` lines about systems. If there are, copy them: they mean a seed system ID was wrong, and ingest has corrected it.

Results: [x] Passed. All six files loaded and connected; `docker compose logs ingest | Select-String warning` found no warnings, so the seed system IDs matched the game.

## Test 2: docking records the market

1. Dock at any station.
2. `/vtrade status` shows `captured this session: docked 1, station_snapshot 1` and `unsent updates: 0`.
3. Check the prices arrived:
   ```
   docker compose exec db psql -U vtrade -d vtrade -c "select s.name, c.item_name, p.buy_price, p.sell_price from price_observations p join stations s using (station_id) join commodities c using (item_type_id) order by p.id desc limit 15"
   ```
4. **Expect:** the station's name, and prices that match its buy screen. `sell_price` is filled in for goods you carry or have stored there.
5. Check the station matched the seed list:
   ```
   docker compose exec db psql -U vtrade -d vtrade -c "select station_id, name, seed_name, station_type, confirmed_at from stations where confirmed_at is not null"
   ```
   **Expect:** the station with a `station_type` from the seed list and no `seed_name`. If `docker compose logs ingest` has a warning about this station, copy it.

Results: [x] Passed. Docks at Verasi stations were recorded and acked; no station warnings in the ingest log, so the seed station IDs and names matched.

## Test 3: jumps record the sector map

1. Undock and jump to two or three other sectors.
2. `/vtrade status` counts `sector_changed`.
3. ```
   docker compose exec db psql -U vtrade -d vtrade -c "select * from sector_links" -c "select * from sectors order by last_seen desc limit 5"
   ```
4. **Expect:** one link per jump, from the sector you left to the one you entered. Note whether `monitored_status` has values: it uses `GetSectorMonitoredStatus`, which has not been tried in game yet.

Results: [x] Passed. `sector_changed` counted for each jump (e.g. 3 after three jumps).

## Test 4: prices after a trade

1. Dock and buy or sell one unit of something.
2. **Expect:** `/vtrade status` counts one more `station_snapshot`. The newest rows in `price_observations` have `source` = `price_update`:
   ```
   docker compose exec db psql -U vtrade -d vtrade -c "select source, count(*) from price_observations group by source"
   ```

Results: [x] Passed. Selling 1 Silicate Ore added a `station_snapshot` (price update).

## Test 5: back end down while playing

1. `docker compose stop ingest`
2. In game, jump to another sector or dock somewhere.
3. **Expect:** one chat line, `Back end not reachable at 127.0.0.1:47700 ...`. Do more jumps: no more chat lines. `/vtrade status` shows `waiting to retry` and the number of unsent updates.
4. `docker compose start ingest`
5. **Expect:** within about 2 minutes, `Back end connected ... sending N waiting updates`, then `unsent updates: 0`. Or type `/vtrade connect` to retry at once.

Results: [x] Passed. 4 updates (8 KB) waited with one chat line; after `docker compose start ingest` they were sent and acks rose from 15 to 20.

## Test 6: unsent updates survive a game restart

1. `docker compose stop ingest`
2. In game, dock somewhere, wait 5 seconds, then quit the game completely.
3. Optional: the file `settings/<character>/system4770notes.txt` in the game folder starts with `VendettaTrade outbox 1` and holds the waiting messages.
4. `docker compose start ingest`, then start the game and log in.
5. **Expect:** `N unsent updates from last time will be sent to the back end.`, then `unsent updates: 0` in `/vtrade status`, and the dock in the database (Test 2's query).

Results: [x] Passed. After restarting the game, chat showed the unsent updates from last time and they were sent.

## Test 7: restarting the back end loses nothing

1. Count the messages: `docker compose exec db psql -U vtrade -d vtrade -c "select count(*) from raw_events"`
2. `docker compose down`, then `docker compose up -d`. This removes the containers but keeps the database volume.
3. Dock once more, then count again.
4. **Expect:** the old count plus the new messages. Nothing lost.

Results: [x] Passed. The connection dropped and came back after the restart; nothing was lost.

## Test 8: capture off

1. `/vtrade set capture_enabled no`, then dock somewhere.
2. **Expect:** `/vtrade status` shows `capture: off` and `connection: off`; nothing new in the database.
3. `/vtrade set capture_enabled yes` turns it back on and reconnects. The reconnect stores one `hello` message, so `raw_events` goes up by 1 even though nothing was docked.

Results: [x] Passed. Status showed `capture: off` and `connection: off`, and docking added nothing (`raw_events` stayed at 29). Turning capture back on added one row: the `hello` message every new connection sends, not a dock.

## Exit check

Docking at a station creates `raw_events` and `price_observations` rows with no typing (Test 2), and restarting the back end loses nothing (Tests 5 and 7). When both pass, tick the plugin items in [DESIGN.md](DESIGN.md#phase-1-ingest-and-database).
