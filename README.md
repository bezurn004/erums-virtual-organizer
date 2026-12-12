# VendettaTrade

A [Vendetta Online](https://www.vendetta-online.com/) plugin that will help with trading and mining.

**Status:** skeleton (v0.1.0). It adds a `/vtrade` command, a small settings window, and settings that are kept between sessions. The trading and mining features are not built yet.

## Install

1. Turn plugins on in the game, if they are off. In config.ini, the `[Vendetta]` section must not have `plugins=0`.
2. Find your plugins folder. Create it if it does not exist.
   - **Windows:** `plugins` inside the game's install folder, usually `C:\Program Files\Vendetta Online\plugins`
   - **Linux:** `~/.vendetta/plugins`
   - **macOS:** right-click the Vendetta app, choose **Show Package Contents**, and create a `plugins` folder there.
3. Copy the `plugins/VendettaTrade` folder from this repository into that plugins folder, so you end up with `.../plugins/VendettaTrade/main.lua`.
4. Start the game, or type `/lua ReloadInterface()` if it is already running.

## Use

| Command | What it does |
| --- | --- |
| `/vtrade` | Open the VendettaTrade window |
| `/vtrade settings` | List the saved settings in chat |
| `/vtrade set <key> <value>` | Change a setting |
| `/vtrade help` | Show the command list |

### Settings

Settings are saved in the game's `config.ini` under the `[VendettaTrade]` section, so they stay between sessions and are shared by every character on that computer.

| Key | Default | Meaning |
| --- | --- | --- |
| `open_on_login` | `NO` | `YES` opens the window when you enter the game |
| `cargo_alert_pct` | `90` | Placeholder for a future "cargo nearly full" mining alert (1 to 100) |

## Development

- The plugin is a single Lua file: `plugins/VendettaTrade/main.lua`.
- After editing, reload it in game with `/lua ReloadInterface()`.
- API reference: the [Vendetta Lua wiki](https://www.vo-wiki.com/racecar2/index.php/API_Index) and its [plug-in tutorial](https://www.vo-wiki.com/racecar2/index.php/Plug-in_scripting_tutorial).
- Lines marked `GUESS` in the code use behaviour that the official docs do not confirm. Check them in game.

## License

GPLv3. See [LICENSE](LICENSE).
