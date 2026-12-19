# VendettaTrade user guide

How to run VendettaTrade day to day: starting and checking the back end, fixing it when something is wrong, and using the `/vtrade` commands in the game. First-time installation is in the [README](../README.md).

Commands are for **PowerShell**, run in the repository folder (the folder with `docker-compose.yml` in it).

## 1. What runs where

| Part | Where | Address | What it does |
|---|---|---|---|
| Plugin | In the game (`plugins/VendettaTrade`) | | Records markets, trades, inventory and jumps, and sends them to `ingest` |
| `db` | Docker container | not published | PostgreSQL database. Your data lives in the Docker volume `vendetta-trade_vtrade-db` |
| `ingest` | Docker container | `127.0.0.1:47700` | Receives the plugin's messages and stores them. Also sets up the database tables when it starts |
| `api` | Docker container | http://127.0.0.1:8000 | The web UI at http://127.0.0.1:8000/, and the API it uses (list: http://127.0.0.1:8000/docs) |

`127.0.0.1` means "this PC only": nothing is reachable from other computers.

The plugin keeps what it records until `ingest` confirms it was stored. If the back end is down, nothing is lost: it is sent later, even after you restart the game.

## 2. Everyday use

**Start the back end.** Start Docker Desktop. The containers start again by themselves when Docker Desktop starts. If they don't:
```
docker compose up -d
```

**Stop the back end.** Your data is kept:
```
docker compose down
```

**Never run `docker compose down -v`** unless you want to delete all your data: `-v` removes the database volume.

**Update to a new version** (for example a pull request to test):
```
git fetch origin
git checkout <branch name>
git pull
docker compose up -d --build
```
`--build` matters: without it Docker keeps running the old code. Then copy the `plugins/VendettaTrade` folder into the game's `plugins` folder again, and type `/lua ReloadInterface()` in game. `/vtrade status` shows the plugin version, and http://127.0.0.1:8000/health shows the back-end version. The two should match.

## 3. Check that everything works

Run these in order. Each one assumes the one before it passed.

| Check | Command or address | Healthy answer |
|---|---|---|
| Docker is running | `docker version` | A `Server:` section. If it says it cannot connect, start Docker Desktop |
| Containers are up | `docker compose ps` | `db` running (healthy), `ingest` running with `127.0.0.1:47700->47700/tcp`, `api` running with `127.0.0.1:8000->8000/tcp` |
| Ingest is listening, with the right code | `docker compose logs ingest \| Select-String listening` | The newest line has `"msg": "listening"` and a `version` equal to the plugin's (`/vtrade status`, first line) |
| Database tables are current | `docker compose logs ingest \| Select-String "upgrade"` | The newest migration ran, e.g. `Running upgrade 0001 -> 0002`. Nothing printed is also fine: the tables were already current |
| API is up | http://127.0.0.1:8000/health | `"status": "ok"`, `"database": "ok"`, and a `schema_revision` |
| API log | `docker compose logs api --tail 20` | `Uvicorn running on http://0.0.0.0:8000` and one line per page you opened |
| Plugin is connected | `/vtrade status` in game | `connection: connected (127.0.0.1:47700)` and `unsent updates: 0` |
| Data is arriving | Dock somewhere, then `/vtrade status` | `acks` goes up and `captured this session` counts the new messages |

To look straight into the database, this runs one SQL query (change the part in quotes):
```
docker compose exec db psql -U vtrade -d vtrade -c "select type, count(*) from raw_events group by type"
```

## 4. Troubleshooting

| What you see | Likely cause | What to do |
|---|---|---|
| A page on `127.0.0.1:8000` "cannot be reached" | The `api` container is not running | `docker compose ps`. If `api` is not listed, your folder has a version from before the API (check `docker-compose.yml` has an `api:` section, see "Update to a new version"), then `docker compose up -d --build`. If it is listed but exited or restarting, read `docker compose logs api --tail 50` |
| http://127.0.0.1:8000/ shows "The web UI is not built into this image" | The `api` container runs an image built before the web UI, or the build failed | `docker compose up -d --build`. If the build stops at `npm ci` or `npm run build`, copy the last 30 lines of its output into the project thread. The first build downloads Node packages, so it needs the internet |
| The web page's dot says `offline` | The page cannot reach `WS /live`, so it refreshes only every minute | Reload the page. If it stays offline, `docker compose logs api --tail 50` and look for `live listener` warnings |
| The web page says "Could not load this from the API" | The `api` container stopped, or the database is not ready | `docker compose ps`, then `docker compose logs api --tail 50` |
| `/health` says `"status": "degraded"` | The API cannot reach the database, or the tables are not set up yet | Wait half a minute after a first start (ingest sets up the tables). Then check `docker compose ps` shows `db` healthy and `docker compose logs ingest` for errors |
| A page shows `Internal Server Error` | Usually the database tables are older than the API code | `docker compose up -d --build` to rebuild both, then check the ingest log for the `upgrade` line |
| In game: `The back end refused the query` | The ingest container is older than the plugin and does not know queries | `docker compose up -d --build --force-recreate` |
| In game: `No answer from the back end within 10 s` | The back end is busy, or stuck | Try again. If it keeps happening, `docker compose logs ingest --tail 50` |
| In game: `Your ship's cargo size is not known yet` or `Where you are is not known yet` | The plugin could not read your ship or sector | Dock once, then try again |
| In game: `Back end not reachable at 127.0.0.1:47700` | `ingest` is not running, or the port is different | `docker compose ps`; start the back end. The plugin keeps retrying (every 5 s, up to every 2 minutes) and says `Back end connected` when it is back. `/vtrade connect` retries at once |
| `unsent updates` keeps growing | Not connected, or the back end does not reply | See the line above. Updates are saved in the cache file and sent later. Above 5,000 the oldest are dropped, and you are told once |
| `refused` is above 0 in `/vtrade status` | The back end rejected a message as invalid (usually a plugin and back end of different versions) | `/vtrade status` shows the last refused update and why. Update both parts to the same version. `docker compose logs ingest \| Select-String nack` lists them all |
| `last refused: ... does not match any of the expected tags` | The ingest container runs older code than the plugin, so it refuses the newer message types. Refused updates are dropped, not resent | `docker compose up -d --build --force-recreate`, then `docker compose logs ingest \| Select-String listening`: the newest line must show the same `version` as `/vtrade status` |
| `docker compose up` says the port is already allocated | Another program uses 47700 or 8000 (for example `tools/listen.py` left running) | Close it, or pick another port: set `INGEST_PORT` or `API_PORT` in `.env` (copy `.env.example`). If you change `INGEST_PORT`, also `/vtrade set backend_port <port>` in game |
| Warnings in the ingest log about systems or stations | The game's IDs or names differ from the seed list | Not an error: ingest corrects its own copy. Copy the warning into the project thread so the seed CSVs can be fixed |
| `/stockpile` shows no items | No inventory snapshot yet | Dock, or type `/vtrade sync`. If sync says the game gave no inventory list, report it: the game's inventory call did not work |
| `/routes` says `cargo_cu is needed` | No dock with a known cargo size is recorded yet | Dock once, or add `?cargo_cu=60` to the address |
| `/routes` lists nothing | Not enough fresh prices: a route needs one station selling an item and another paying more for it, within `max_age_days` (7 by default) | Dock at more stations, carry some goods (a dock only shows what a station pays for goods you own), or add `&max_age_days=30` |
| The plugin's files did not load | A copy problem in the plugins folder | `/vtrade status files` lists each file. All of `main.lua`, `json.lua`, `outbox.lua`, `net.lua`, `capture.lua` and `probe.lua` must be in `plugins/VendettaTrade` |
| Docker Desktop will not start | WSL 2 problem | Restart Windows, then Docker Desktop. In PowerShell, `wsl --status` should show version 2 |

When asking for help, these give the most information:
```
docker compose ps
docker compose logs ingest --tail 50
docker compose logs api --tail 50
```
plus a screenshot of `/vtrade status`.

### Back up your data

```
docker compose exec db pg_dump -U vtrade -d vtrade -f /tmp/vtrade.sql
docker compose cp db:/tmp/vtrade.sql .\vtrade-backup.sql
```
A proper backup script is planned for Phase 5.

## 5. In-game commands

| Command | What it does |
|---|---|
| `/vtrade` | Open the VendettaTrade window |
| `/vtrade status` | A short summary (below) |
| `/vtrade status files` | Each Lua file and whether it loaded |
| `/vtrade connect` | Connect to the back end now, without waiting for the next retry |
| `/vtrade disconnect` | Stop sending. Recording goes on; updates wait until `/vtrade connect` |
| `/vtrade routes` | The best trades from where you are for your ship: buy here, sell there, and goods you own (in your hold or stored here) to sell elsewhere. Flags: `-j N` (only stations within N systems), `-l` (this system), `-bl` (only goods bought at this station), `-t tg,or` (trade goods, ores) |
| `/vtrade here` | Docked: what this station pays for each item in your hold, and the best place to sell it instead. Your ship and equipment are left out; `-a` shows them. Flags: `-j N`, `-l`, `-t`, `-a` |
| `/vtrade best <item>` | The cheapest sellers and best payers for one item, and the best trade. The start of a name is enough (`best silk`). Flags: `-j N`, `-l` |
| `/vtrade stock` | What you own and where, with its value. Flags: `-l N` (the N largest), `-sn [asc|desc]` (by name), `-sq [asc|desc]` (by quantity, the default) |
| `/vtrade ledger` | Credits in and out over the last day. Flags: `-d N` (N days), `-t` (the total only) |
| `/vtrade more` | The rest of the last answer: answers show 10 lines at a time |
| `/vtrade sync` | Send your full inventory now. It is also sent when you enter the game and when you dock |
| `/vtrade settings` | List the saved settings |
| `/vtrade set <key> <value>` | Change a setting (table below) |
| `/vtrade dump` | Print the station, its IDs, its market and your inventory to chat. `/vtrade dump all` prints every item |
| `/vtrade ping` | Send one test line to the back end and show the reply |
| `/vtrade events on` / `all` / `off` | Show game events in chat. `all` adds the best-price events, which come about once a minute per cargo item |
| `/vtrade events save` | Save the last 1,000 events to a file |
| `/vtrade help` | The command list |

The query commands (`routes`, `here`, `best`, `stock`, `ledger`) ask the back end, so they need it connected; otherwise they say `back end not connected; try /vtrade connect` at once. Their answers match the web UI. Prices older than an hour show their age, as `(5 h old)`; "sys" counts systems between stations, using the jumps you have recorded (`? sys` when no recorded jumps join them). Flags can be written short or long (`-j 3` or `--jumps 3`), in any order. `-s` (safe routes), `-t sc`, stock `-t` and ledger `-f` need game data the plugin learns to read in Phase 4, and say so.

`dump` and `events save` write their text to `settings/<character>/system4771notes.txt` in the game folder, which is easier to copy than chat. Unsent updates are kept in `system4770notes.txt` in the same folder; don't edit it.

### Reading `/vtrade status`

```
VendettaTrade 0.5.0
  Lua files loaded [5]: verbose check file status with '/vtrade status files'
  connection: connected (127.0.0.1:47700)
  acks: 12, last: 3 secs ago, refused: 0, unsent updates: 0 (0 KB)
  capture: on, debug (dump on dock): off, events display: off, event records 40
  captured this session: docked 1, inventory_snapshot 2, station_snapshot 1
```

| Line | Meaning |
|---|---|
| `Lua files loaded [5]` | All five extra files loaded. `FAILED [n]` means some did not: see `/vtrade status files` |
| `connection:` | `connected`, `connecting`, `waiting to retry` (back end not reachable; the last error follows) or `off` (capture off, or after `/vtrade disconnect`) |
| `acks` | Messages the back end confirmed it stored, and how long ago the last one was |
| `refused` | Messages the back end rejected. A `last refused:` line follows with the reason |
| `unsent updates` | Messages waiting to be sent or confirmed, and their size |
| `capture`, `debug`, `events display`, `event records` | The `capture_enabled` and `debug` settings, whether events are shown in chat, and how many events are kept for `events save` |
| `captured this session` | Messages recorded since the game started, by type |

Extra lines appear only when needed: the last refused update, updates dropped because too many were waiting, a cache file error, and the last ping result.

### Settings

Saved in the game's `config.ini` under `[VendettaTrade]`, shared by every character on the PC.

| Key | Default | Meaning |
|---|---|---|
| `capture_enabled` | `YES` | `NO` stops recording and disconnects |
| `backend_host` | `127.0.0.1` | Where the back end runs. Keep it on your own PC |
| `backend_port` | `47700` | Must match `INGEST_PORT` in `.env` |
| `debug` | `NO` | `YES` prints a dump on every dock and shows refused updates in chat |
| `open_on_login` | `NO` | `YES` opens the window when you enter the game |
| `cargo_alert_pct` | `90` | Placeholder for a future mining alert |
| `max_price_age_days` | `7` | Query commands ignore prices older than this many days |
| `allow_grayspace` | `NO` | `YES` lets query commands include Grayspace stations |
| `allow_serco` | `NO` | `YES` lets query commands include Serco stations |

Changing `capture_enabled`, `backend_host` or `backend_port` reconnects at once.

## 6. Using the web UI and the API

Open **http://127.0.0.1:8000/** for the web UI; its pages are listed in the [README](../README.md#see-your-data). Put the browser beside the game: it is laid out for a window about 600 pixels wide. The dot at the top right says `live` when the page receives updates as you play: it then refreshes by itself a few seconds after you dock, trade or jump. Filters are kept in the address, so bookmark a page to come back to it with the same filters. On the route planner and the dock panel, each trade good has one row showing its best route; click the row (or press Enter on it) to see the other routes for that good, and use **Expand all** or **Collapse all** above the table. To check an in-game `/vtrade routes` answer in the browser, tick the same boxes on the route planner ("This system only" for `-l`, "Buy at the station I'm docked at" for `-bl`, Trade goods and Ores for `-t`) and enter your free cargo space and credits, which the command takes from the game. The Market page opens one station at a time the same way, and the Stock page groups what you own into trade goods, ores and gear, with a search box (words in any order: `ore prem` finds "Premium Ferric Ore"). The Producers page works the same way: open an item to see how its stations are classed (produces, sells, pays a premium, buys), then open a class to list those stations with their price. What you opened stays open while you browse and after a reload.

Open http://127.0.0.1:8000/docs: every question the API answers is listed there with a **Try it out** button. The everyday ones are in the [README](../README.md#see-your-data). Remember that `buy_price` is what a station charges you and `sell_price` is what it pays you.
