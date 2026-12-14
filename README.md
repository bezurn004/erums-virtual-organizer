# VendettaTrade

A [Vendetta Online](https://www.vendetta-online.com/) plugin that records market and cargo data while you play, so you can find good trades. See [docs/DESIGN.md](docs/DESIGN.md) for the plan.

**Status:** v0.3.0, the Phase 1 build. When you dock, the plugin records the station's prices and sends them to a small database on your own PC; it also records your jumps between sectors. There is no screen to view the data yet (that is Phase 2 and 3). Test steps: [docs/phase1-testing.md](docs/phase1-testing.md).

It has two parts: the **plugin** in the game, and the **back end**, which runs in Docker on the same PC and stores what the plugin sends. The plugin only watches and records. It never buys, sells or flies for you.

## Install the back end

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) (on Windows it uses WSL 2) and a copy of this repository.

1. Start Docker Desktop.
2. Optional: copy `.env.example` to `.env` and set your own database password. The defaults work.
3. In the repository folder, run:
   ```
   docker compose up -d --build
   ```
4. `docker compose ps` should show `db` and `ingest` running. The back end starts again by itself when Docker Desktop starts.

It listens on `127.0.0.1:47700`, which only programs on your own PC can reach. Your data is kept in a Docker volume, so `docker compose down` and `up` keep it. Useful commands:

| Command | What it does |
| --- | --- |
| `docker compose logs ingest` | What the back end received, and any warnings about the station list |
| `docker compose exec db psql -U vtrade -d vtrade` | Open the database to run SQL queries |
| `docker compose exec ingest pytest` | Run the back-end tests (they use a separate test database) |
| `docker compose down` | Stop the back end (data is kept) |

## Install the plugin

1. Turn plugins on in the game, if they are off. In config.ini, the `[Vendetta]` section must not have `plugins=0`.
2. Find your plugins folder. Create it if it does not exist.
   - **Windows:** `plugins` inside the game's install folder, usually `C:\Program Files\Vendetta Online\plugins`
   - **Linux:** `~/.vendetta/plugins`
   - **macOS:** right-click the Vendetta app, choose **Show Package Contents**, and create a `plugins` folder there.
3. Copy the `plugins/VendettaTrade` folder from this repository into that plugins folder, so you end up with `.../plugins/VendettaTrade/main.lua` and the other `.lua` files beside it.
4. Start the game, or type `/lua ReloadInterface()` if it is already running.

## Use

| Command | What it does |
| --- | --- |
| `/vtrade` | Open the VendettaTrade window |
| `/vtrade status` | Show the version, loaded files, the back-end connection, unsent updates and what was recorded this session |
| `/vtrade connect` / `disconnect` | Connect to the back end now, or stop. While disconnected, updates wait and are sent later. |
| `/vtrade settings` | List the saved settings in chat |
| `/vtrade set <key> <value>` | Change a setting |
| `/vtrade dump` | Print the station, its IDs and its market to chat (`/vtrade dump all` for every item) |
| `/vtrade ping` | Send one test line to the back end and show the reply |
| `/vtrade events on` / `all` / `off` / `save` | Show game events in chat (`all` adds the frequent best-price events), stop showing them, or save the last 1,000 to a file |
| `/vtrade help` | Show the command list |

`dump` and `events save` also write their text to `settings/<character>/system4771notes.txt` in the game folder, which is easier to copy than chat.

If the back end is not running, the plugin keeps what it recorded and sends it when the back end is back, even after you restart the game. You see one chat line when the back end cannot be reached and one when it is back. The waiting updates are saved in `settings/<character>/system4770notes.txt`; if more than 5,000 pile up, the oldest are dropped and you are told once.

### Settings

Settings are saved in the game's `config.ini` under the `[VendettaTrade]` section, so they stay between sessions and are shared by every character on that computer.

| Key | Default | Meaning |
| --- | --- | --- |
| `open_on_login` | `NO` | `YES` opens the window when you enter the game |
| `cargo_alert_pct` | `90` | Placeholder for a future "cargo nearly full" mining alert (1 to 100) |
| `backend_host` | `127.0.0.1` | Where the back end runs. Keep it on your own PC. |
| `backend_port` | `47700` | The back end's TCP port |
| `capture_enabled` | `YES` | `NO` stops recording and disconnects from the back end |
| `debug` | `NO` | `YES` prints a dump to chat every time you dock, and shows updates the back end refused |

## Development

- The plugin's entry point is `plugins/VendettaTrade/main.lua`. It loads `json.lua`, `outbox.lua`, `net.lua`, `capture.lua` and `probe.lua` with `dofile`.
- After editing, reload it in game with `/lua ReloadInterface()`.
- The back end is Python 3.12 in `backend/`: an asyncio ingest service, PostgreSQL through SQLAlchemy and Alembic, and Pydantic models of the [wire protocol](docs/protocol.md). Install it locally with `pip install -e "backend[dev]"`.
- Tests: `pytest plugins/tests -p no:asyncio` runs the plugin outside the game, in Lua 5.1 (lupa) with stand-ins for the game's API. `pytest` in `backend/` runs the back-end tests; the database tests need an empty PostgreSQL database named by `VTRADE_TEST_DATABASE_URL`, which they wipe. CI runs both, plus `ruff check .` and `ruff format --check .`.
- `python tools/fake_client.py samples/*.ndjson` replays recorded messages into ingest, for testing without the game. Use it against a test back end, not your real data.
- `python tools/listen.py` starts a simple test listener on `127.0.0.1:47700` for `/vtrade ping`.
- API reference: the [Vendetta Lua wiki](https://www.vo-wiki.com/racecar2/index.php/API_Index) and its [plug-in tutorial](https://www.vo-wiki.com/racecar2/index.php/Plug-in_scripting_tutorial).
- Lines marked `GUESS` in the code use behaviour that the official docs do not confirm. Check them in game.

## License

GPLv3. See [LICENSE](LICENSE).
