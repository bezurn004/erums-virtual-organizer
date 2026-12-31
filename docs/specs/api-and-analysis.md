# Spec: API and analysis

- **Epic:** trade data capture ([decision 0007](../decisions/0007-trading-first.md))
- **Components:** `backend/src/evo/api`, `backend/src/evo/analysis`
- **Roadmap:** core Phases 2 to 4; round trips and loops in assisted trading A4, jumps and risk in Universe U2, price recovery in core Phase 7
- **Status:** Phase 2 built (back end 0.4.1); tested in game 2026-12-15 ([phase-2-testing.md](../epics/core/phase-2-testing.md)). Phase 3 round 1 (0.5.0) adds `/items`, `/state`, `WS /live`, system hops on `/routes`, typed responses and serving the web UI at `/`.

## Goal

Turn stored observations into answers: where to buy, where to sell, what is stored where, and how much was made.

## Service

**FastAPI** in its own container, `api`, from the same image as `ingest` (`evo-api`, uvicorn). It is published on `127.0.0.1:8000` only (`API_PORT` in `.env` changes the host port). Interactive docs are at `http://127.0.0.1:8000/docs`.

The API only reads. `ingest` owns the schema: it runs the Alembic migrations when it starts, and `api` starts after it. For a few seconds after a first start, before the migrations finish, `/health` may report the database as not ready.

Every price filter uses `max_age_days` (default 7): older prices are left out.

| Endpoint | Purpose |
|---|---|
| `GET /` | The web UI ([web-ui.md](web-ui.md)); `/assets/...` holds its files |
| `GET /health` | Liveness, whether the database is reachable, schema revision, message count, and the version of the plugin that connected last (`plugin_version`) |
| `GET /stations?confirmed=` | Station list with location label (`Deneb K-5`), system name, space, and how many items have prices. `confirmed=true`: only stations docked at |
| `GET /stations/{id}` | One station with the latest price of every item seen there |
| `GET /preferences?char=` | Your shared filters ([shared-filters.md](shared-filters.md)): the stored ones, or the defaults when none are saved (`stored: false`) |
| `PUT /preferences?char=` | Replace your shared filters (JSON body; a missing filter gets its default). Excluded names are checked and stored as the game spells them; an unknown name is refused (422). Only from this PC: a request whose `Origin` is another site is refused (403). Open pages are told on `WS /live` (`{"type": "preferences"}`) |
| `GET /prices/latest?station=&item=&max_age_days=&max_systems=&spaces=&filters=` | Latest buy and sell price per station and item, within your filters. `item` is an item type ID or a commodity name |
| `GET /prices/history?item=&station=&max_age_days=` | Every price seen for an item, oldest first (default 90 days) |
| `GET /items?priced=&max_age_days=&max_systems=&spaces=&filters=` | Commodities with a known item type that pass your item filters, and at how many stations within your filters each has a fresh price. `priced=true`: only those with one |
| `GET /routes?cargo_cu=&credits=&max_jumps=&max_systems=&near_sector=&max_age_days=&spaces=&from_station=&to_station=&this_system=&buy_here=&safe=&types=&sort=&limit=&group=&filters=` | Ranked trade routes (below); `group=item` groups them by item. `this_system`, `buy_here`, `safe` and `types=tg,or,sc` work like the in-game `-l`, `-bl`, `-s` and `-t` flags, using where the character was last seen |
| `GET /producer-map?item=&max_age_days=&max_systems=&spaces=&filters=` | Station × commodity classification (below), within your filters |
| `GET /shortages?station=&max_age_days=&char=` | Each station's newest "reserves running low" list, with the station, when the list was first seen and when it was last seen; last seen first. Leaves out lists last seen longer ago than your price age filter, or `max_age_days`. With `station`: only that one, at any age unless `max_age_days` is given |
| `GET /stockpile?char=&max_age_days=&max_systems=&spaces=&filters=` | Your goods by location from the newest inventory snapshot, with the sell price there and the best known sell price at a station within your filters (everything you own is listed). Each item has a `type`: `trade_goods`, `ores` or `gear` (rule in [shared-filters.md](shared-filters.md#what-can-be-filtered)) |
| `GET /ledger?char=&from=&to=` | Your trades and totals: credits spent and earned, and realized profit on sales whose cost is known. Crystals received, or spent (negative), are in `crystals_change`: on the trade they came with (same credits, within 10 seconds), or on an entry of kind `crystals`, with the credits of that payment when no transaction shows them. `sector` says where it happened, also in space; an entry of kind `payment` is credits alone with no transaction, such as a mission or kill paid in space (0.11.0). When one transaction is several payments added together (a mission paid while the ship was repaired), those are shown instead. Credits spent within 5 seconds of docking that bought nothing have kind `ship repair` (0.11.1); a repair you start yourself stays `other`. Every entry has a `category` (0.18.0): `trade`, `ships` (ships and equipment, never counted in the profit), `repairs`, `missions` (with the `mission`'s name), `donations` or `other`, and `by_category` in the totals adds them up; the totals of buys, sales and profit cover `trade` only; `net_crystals` is the total of the crystals |
| `GET /character?char=` | Licences with their experience, standings and achievements, as the game last gave them (0.12.0) |
| `GET /factions?char=`, `GET /factions/{id}` | Every faction with your standing (-1000 to 1000, and the game's word) and its number of stations; one with its description and stations (0.12.0) |
| `GET /gear?kind=&q=&station_id=`, `GET /gear/{item_type_id}?char=` | Ships and equipment with the cheapest known station; one with its statistics, story, and every station that sells it, with what that asks for and whether your character has it (0.13.0). Ships have a class, the game's type, cargo and a fight score (0.14.0). Prices are those your character saw, else another's (`yours: false`); `usable` gives the same without the stations that would refuse you, and one item lists every price seen by character and standing (0.15.0) |
| `GET /ships/to-find` | Ships EVO knows by name that no station you visited sells (0.14.0) |
| `GET /goods`, `GET /goods/{item_type_id}` | Trade goods and ores with the lowest and highest price known, of any age and outside your filters too; one with its description and each station's newest price (0.14.0) |
| `GET /missions?char=`, `GET /missions/{id}?char=` | Missions seen on a Mission Board, with the station that offers each and the number of texts on offer; one with every text, by character (0.16.0) |
| `GET /state?char=` | Where you are (docked at a station or in a capital ship, `dock_kind`, or the last sector), credits, ship, cargo size and the goods in your ship, from the newest events |
| `WS /live` | A short event each time ingest stores a docking, snapshot, trade, inventory, best price or jump (details in [web-ui.md](web-ui.md#api-additions)) |

`char` defaults to the character seen most recently.

**Shared filters** ([shared-filters.md](shared-filters.md), decision 0016). `/routes`, `/prices/latest`, `/items`, `/producer-map` and `/stockpile` apply the character's stored filters (or the defaults). A parameter given in the request (`max_age_days`, `max_systems`, `max_jumps`, `spaces`, and on `/routes` `types`) overrides that one filter for this answer; `filters=none` turns them all off (every item type and space, no range; prices older than 7 days, or `max_age_days`, are still left out). Object answers carry what was applied in `filters` (`applied`, `from_request`, `off`, `updated_at`); list answers carry the same JSON in the `X-EVO-Filters` header. Naming a `station` or an `item` asks for it whatever the filters. `/stations/{id}` shows a station's whole market and is not filtered. `/shortages` uses the stored price age.

## Latest prices

The `latest_prices` view (migration `0002`) holds, per station and item, the newest `buy_price` and the newest `sell_price`, each with its time. They are found separately, because a dock only gives a sell price for goods you own. Sell prices also come from `best_price` messages (other stations' prices, seen without docking: the best in the system you were in and, since 0.8.0, in the universe), per unit and only from plugin 0.4.1 on (migration `0003`); at the same time a docked price wins. `sell_source` says which (`dock`, `price_update` or `best_price`).

## Route ranking (v1)

`evo/analysis/routes.py`, pure functions tested with fixed data in `tests/test_routes.py`.

- Inputs: the fresh latest buy and sell prices, commodity volumes, stations with their space, and the recorded jumps.
- For each item, pair the 5 cheapest stations selling it with the 5 best-paying stations buying it. Keep pairs where the sell price beats the buy price at a different station.
- Units per hold = `min(floor(cargo_cu / volume), floor(credits / buy_price))`. Without `credits`, there is no credit limit. Without `cargo_cu`, the cargo size from your last `docked` message is used.
- Profit per unit, per cu, per hold; capital needed = units × buy price; the age of each price in hours.
- Jumps = fewest recorded jumps between the two sectors (breadth-first search over `sector_links`, both directions); 0 in the same sector; `null` when no recorded path joins them. `max_jumps` keeps only routes with a known path that short.
- Systems = fewest system changes between the two stations, over the same recorded jumps (a jump between sectors of different systems joins the two systems); 0 in the same system. `max_systems` keeps routes whose stations are at most that many systems apart; with `near_sector` (where you are), both stations must instead be within that many systems of it, which is what the in-game `-j` flag means. The universe map's system links (`system_links`, seeded from `db-batch/seed/system_links.csv`) are added to the recorded jumps, so system counts are known even for space you have not flown. Stations in systems that neither reaches count as too far. Jumps (sector to sector) are still only the ones you have made, so the jump count grows as you fly.
- Sort by profit per hold (`sort=hold`, default), per unit (`unit`), per cu (`cu`) or per jump (`jump`, with unknown jump counts last).
- Stations in a space that is not in the `spaces` filter, and stations in `exclude_stations` or in a system in `exclude_systems`, are left out. Every space is on by default. The old `allow_grayspace` and `allow_serco` parameters still work for one release: `true` adds that space for the answer, `false` drops it.
- A stored `max_systems` counts from where you are (`near_sector`, or else where you were last seen; not applied while that is unknown). A `max_systems` given in the request keeps the meaning above.
- The answer lists what was left out and why (`skipped`: `no_volume`, `space_off`, `excluded`, `too_far`, `unaffordable`).

**Between two stations** (`from_station` and `to_station` both set, [#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)): the best goods to carry from the first to the second. The station filters (spaces, exclusions) and the distance limits (`max_systems`, `max_jumps`, `this_system`) are skipped; item filters and price age still apply. `buy_here` can stand in for `from_station`.

**Grouped by item** (`group=item`, Phase 4, [shared-filters.md](shared-filters.md#pages)): the answer gains `items: [{item_type_id, item_name, best, routes}]`, and `routes` holds each item's best route. Items are ranked by their best route (by `sort`). Within an item, routes go by profit, then by how close the buy station is to you (systems, then jumps, from `near_sector` or else where you were last seen), then by how close the sell station is to the buy station (systems, then jumps); an unknown distance counts as farthest. `limit` then counts items, and each item keeps all its routes (up to 5 × 5 station pairs).

Profit per minute needs travel times, which are not recorded; it comes with jump-aware routes in Universe U2. Later: round trips (A → B → A) and multi-stop loops (A → B → C → A, [assisted trading A4](../epics/assisted-trading/phase-a4.md)) and a penalty for price drops from selling large quantities.

## Producer map

`evo/analysis/markets.py`. From the fresh latest prices, each station and item gets one class:

- **produces (cheap):** the station sells it at or below 90% of the median price stations sell it for, or is the only station seen selling it
- **sells:** it sells the item at an ordinary price
- **pays a premium:** it does not sell the item and pays at least 110% of the median price stations pay for it
- **buys:** it pays an ordinary price

The merch list's `locallyproduced` field may be a better signal; it is not captured yet.

## Acceptance checks

- `/routes` returns sensible ranked trades from real captured data, matching what you would work out by hand. `tests/test_api.py` does this for the sample data; [phase-2-testing.md](../epics/core/phase-2-testing.md) does it in game.
- Route ranking has tests with fixed data (`tests/test_routes.py`).
