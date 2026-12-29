# Spec: entity data (ships, equipment, factions, character)

- **Epic:** [Core](../epics/core/README.md)
- **Components:** plugin, protocol, back end (database, API), web UI
- **Roadmap:** Core [Phase 5](../epics/core/phase-5.md), steps 2 to 4
- **Status:** Draft, 2026-12-29. Missions wait for the probe

## Goal

Store what the game shows about ships, equipment and factions, and what your character may use, so each can have its own page and later features (station pages, safe routes, ledger categories) can use the data. All of it comes from the game while docked, with no typing.

What the game gives is in [api-findings.md](../api-findings.md#summary-of-patterns), patterns 20 to 26.

## Messages (protocol v4)

Three new types, sent as `"v": 4`. Older servers refuse them, so the version goes up; every other message keeps its version.

| `type` | When | Payload |
|---|---|---|
| `item_details` | After docking, for item types not yet sent since the plugin loaded | `items`: `[{item_type_id, name, kind, sortgroup, desc, extendeddesc, longdesc, volume, mass, icon}]` |
| `station_info` | Once per docking, fixed stations only | `station_id`; `gear`: `[{item_type_id, buy_price, buy_crystals, locally_produced, neededlevels, prereqs}]`. Missions join when they can be read |
| `character` | Entering the game and docking, when something changed since the last one | `faction_id`; `licences`: `[{licence, level, xp, xp_next}]`; `standings`: `[{faction_id, standing}]`; `achievements`: `[{type, level, name, title, category, progress, goal}]` |

- **Why the texts are separate:** a station sells about 100 ships and components, and their descriptions come to roughly 100 kB. Sending them once per session keeps each docking small.
- `kind` is the game's merch type (`ship`, `lightweapon`, `heavyweapon`, `turretweapon`, `battery`). Trade goods and ores are sent in `item_details` too, for their descriptions.
- `standing` is the game's raw number (0 to 65535). The API and pages show the number the game shows (-1000 to 1000) and its word.
- `hello` gains `factions`: number, names and description, as it already does for systems.

## Tables

| Table | Key | Holds |
|---|---|---|
| `gear` | `item_type_id` | Ships and equipment: name, kind, `sortgroup`, short description, story text, statistics, volume, mass, first and last seen |
| `gear_offers` | `station_id`, `item_type_id`, `observed_at` | Price, crystal price, licence levels and other requirements at that station. A new row only when one of them changes; `last_seen_at` moves otherwise |
| `factions` | `faction_id` | Short name, full name, description |
| `character_licences` | `char`, `licence`, `observed_at` | Level, experience, experience for the next level |
| `character_standings` | `char`, `faction_id`, `observed_at` | Raw standing |
| `character_achievements` | `char`, `type` | Level, name, title, category, progress, goal; the latest only |

- **One table for ships and equipment:** they have the same fields in the game, so two tables would repeat every query. `kind` tells them apart, and each kind still gets its own page.
- `commodities` stays as it is and gains a `description`.
- **Requirements belong to the offer, not the item.** The Atlas MkII sold at Pelatus O-15 asks for standing with Ineubis, the owner of that station, so another station probably asks for its own faction. To check with a second station's data.
- **Licences and standings keep their history:** one row per change is little data, and it lets the ledger and the Missions epic show what a mission did.
- When the newest `station_info` of a station leaves out an item, the station no longer sells it.

### Statistics

The game gives lines of text (`Cargo Capacity: 34 cu`). Ingest stores each as a label, a number, a unit and the original text, in the game's order. A line it cannot read as a number keeps its text, so a new or odd line is shown rather than lost. The parser runs in the back end, so it can be corrected and rerun over `raw_events` without a plugin update.

### Ship groups

The game has no groups for ships. A seed list, `db-batch/seed/ship_groups.csv`, maps each ship family (Atlas, Vulture, ...) to a group: Combat, General or Haulers, as in the [station page](station-view.md#the-page). A ship not in the list appears under Other.

### Filling gaps from the wiki

Not needed for now: the game itself gives every description and statistic of what a station sells. Ships and components no visited station sells stay unknown until one does.

## API

| Endpoint | Returns |
|---|---|
| `GET /gear?kind=&q=` | Ships and equipment, with the cheapest known station |
| `GET /gear/{item_type_id}` | Everything about one: statistics, story, where sold, price, requirements, and whether your character meets them |
| `GET /factions`, `GET /factions/{id}` | Factions with your standing; one with its stations |
| `GET /character?char=` | Licences, standings and achievements |

## Pages

One page each for a ship or component, a trade good or ore, a faction, and your character. Item, station and faction names link to them. A ship's or component's page shows:

1. Name, group and short description.
2. Statistics as a table.
3. What it needs, with a mark for what your character already has.
4. Where it is sold: price, crystals, station, distance and age.
5. The story text.

## Build order

One pull request each:

1. **Character and factions:** `character` message, tables, API and page. Smallest, and it settles protocol v4.
2. **Ships and equipment:** `item_details`, `station_info`, tables and API.
3. **Pages** for ships, equipment, trade goods and ores.
4. **Missions**, once the probe finds a way to read them.

`-s` (safe routes) and the ledger categories (Phase 5, step 3) follow, each on its own.

## Acceptance checks

- After docking, every ship and component on sale is stored with its price, statistics and requirements, and matches what the game shows.
- Docking again without changes adds no rows.
- Licence levels and standings on the character page equal those on the game's character screen.
- A statistic in an unknown format is shown as text.
- An older plugin keeps working with the new back end.

## Open questions

1. **Ship groups:** are Combat, General and Haulers the right three? Blair knows the ships best; the first version of the list is for Blair to correct.
2. **Safe routes (`-s`):** below which standing do stations refuse docking or shoot? The game gives the standing, not the rule. To find out before `-s` is built.
3. **Other characters' data:** each character has its own licences and standings. Pages follow the character chosen in the web UI, as the filters do.
