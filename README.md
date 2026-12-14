# VendettaTrade

A [Vendetta Online](https://www.vendetta-online.com/) plugin that will record market and cargo data while you play, so you can find good trades. See [docs/DESIGN.md](docs/DESIGN.md) for the plan.

**Status:** v0.2.1, the Phase 0 test build. It adds commands that check what the game's API returns and whether the plugin can talk to a program on your PC. Phase 0 testing is finished (results in [docs/api-findings.md](docs/api-findings.md)). It does not record anything yet. Test steps: [docs/phase0-testing.md](docs/phase0-testing.md).

## Install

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
| `/vtrade status` | Show the version, which plugin files loaded, and the back-end address |
| `/vtrade settings` | List the saved settings in chat |
| `/vtrade set <key> <value>` | Change a setting |
| `/vtrade dump` | Print the station, its IDs and its market to chat (`/vtrade dump all` for every item) |
| `/vtrade ping` | Send one test line to the back end and show the reply |
| `/vtrade events on` / `all` / `off` / `save` | Show game events in chat (`all` adds the frequent best-price events), stop showing them, or save the last 1,000 to a file |
| `/vtrade cachetest write [kb]` / `read` / `clear` | Test whether a large file survives a game restart |
| `/vtrade idscan` | Phase 0 probe, kept for reference. It lists every possible station ID, but the game names all of them, so the list does not show which stations are real. |
| `/vtrade help` | Show the command list |

`dump` and `events save` also write their text to `settings/<character>/system4771notes.txt` in the game folder, which is easier to copy than chat.

### Settings

Settings are saved in the game's `config.ini` under the `[VendettaTrade]` section, so they stay between sessions and are shared by every character on that computer.

| Key | Default | Meaning |
| --- | --- | --- |
| `open_on_login` | `NO` | `YES` opens the window when you enter the game |
| `cargo_alert_pct` | `90` | Placeholder for a future "cargo nearly full" mining alert (1 to 100) |
| `backend_host` | `127.0.0.1` | Where the back end runs. Keep it on your own PC. |
| `backend_port` | `47700` | The back end's TCP port |
| `debug` | `NO` | `YES` prints a dump to chat every time you dock |

## Development

- The plugin's entry point is `plugins/VendettaTrade/main.lua`. It loads `json.lua`, `net.lua` and `probe.lua` with `dofile`.
- After editing, reload it in game with `/lua ReloadInterface()`.
- Tests run the plugin outside the game, in Lua 5.1 with stand-ins for the game's API: `pip install lupa pytest`, then `pytest plugins/tests`.
- `python tools/listen.py` starts a test listener on `127.0.0.1:47700` for `/vtrade ping`.
- API reference: the [Vendetta Lua wiki](https://www.vo-wiki.com/racecar2/index.php/API_Index) and its [plug-in tutorial](https://www.vo-wiki.com/racecar2/index.php/Plug-in_scripting_tutorial).
- Lines marked `GUESS` in the code use behaviour that the official docs do not confirm. Check them in game.

## License

GPLv3. See [LICENSE](LICENSE).
