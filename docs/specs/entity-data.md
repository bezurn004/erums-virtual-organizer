# Spec: entity data (ships, equipment, factions, character)

- **Epic:** [Core](../epics/core/README.md)
- **Components:** plugin, protocol, back end (database, API), web UI
- **Roadmap:** Core [Phase 5](../epics/core/phase-5.md), steps 2 to 4
- **Status:** Draft, 2026-12-29. Character and factions (0.12.0) and the data of ships and equipment (0.13.0) are built; the pages and missions wait for Blair's review

## Goal

Store what the game shows about ships, equipment and factions, and what your character may use, so each can have its own page and later features (station pages, safe routes, ledger categories) can use the data. All of it comes from the game while docked, with no typing.

What the game gives is in [api-findings.md](../api-findings.md#summary-of-patterns), patterns 20 to 26.

## Messages (protocol v4)

Three new types, sent as `"v": 4`. Older servers refuse them, so the version goes up; every other message keeps its version.

| `type` | When | Payload |
|---|---|---|
| `item_details` | After docking, for item types not yet sent since the plugin loaded | See [protocol v4](../protocol.md#protocol-v4-character-ships-and-equipment-phase-5) (built in 0.13.0) |
| `station_info` | Once per docking, fixed stations only | As above. Missions get a message of their own, see [Missions](#missions) |
| `character` | Entering the game and docking, when something changed since the last one | See [protocol v4](../protocol.md#protocol-v4-character-ships-and-equipment-phase-5) (built in 0.12.0) |

- **Why the texts are separate:** a station sells about 100 ships and components, and their descriptions come to roughly 100 kB. Sending them once per session keeps each docking small.
- `kind` is the game's merch type (`ship`, `lightweapon`, `heavyweapon`, `turretweapon`, `battery`). Trade goods and ores are sent in `item_details` too, for their descriptions.
- `standing` is the game's raw number (0 to 65535). The API and pages show the number the game shows (-1000 to 1000) and its word.
- `hello` gains `factions`: number, names and description, as it already does for systems.

## Tables

| Table | Key | Holds |
|---|---|---|
| `gear` | `item_type_id` | Ships and equipment: name, kind, `sortgroup`, the game's texts, volume, mass, first and last seen |
| `gear_offers` | `station_id`, `item_type_id`, `observed_at` | Price, crystal price, licence levels and other requirements at that station. A new row only when one of them changes; `last_seen_at` moves otherwise. `gone_at` is set when the station no longer sells it |
| `factions` | `faction_id` | Short name, full name, description |
| `character_licences` | `char`, `licence`, `observed_at` | Level, experience, and the experience the current and the next level take |
| `character_standings` | `char`, `faction_id`, `observed_at` | Raw standing and the game's word for it |
| `character_achievements` | `char`, `type` | Level, name, title, category, progress, goal; the latest only |

- **One table for ships and equipment:** they have the same fields in the game, so two tables would repeat every query. `kind` tells them apart, and each kind still gets its own page.
- `commodities` stays as it is and gains a `description`.
- **Requirements belong to the offer, not the item.** The Atlas MkII sold at Pelatus O-15 asks for standing with Ineubis, the owner of that station, so another station probably asks for its own faction. To check with a second station's data.
- **A station's faction** is the number the game gave when you docked there, else the seed list's name.
- **Licences and standings keep their history:** one row per change is little data, and it lets the ledger and the Missions epic show what a mission did.
- When the newest `station_info` of a station leaves out an item, the station no longer sells it.

### Statistics

The game gives lines of text (`Cargo Capacity: 34 cu`). The API gives each as a label, a number, a unit and the original text, in the game's order. A line it cannot read as a number keeps its text, so a new or odd line is shown rather than lost. The texts are stored as they are and read when asked for (`evo/gear.py`), so the parser can be corrected without touching stored data or the plugin.

### Ship class and type

Each ship has two labels (Blair, 2026-12-29):

- **Type** is the game's own wording, read from the short description: `Vulture Light Fighter` gives family Vulture and type Light Fighter; `(Upgraded)` and `- Anniversary Edition` are kept as the edition.
- **Class** is Blair's broad answer to "what do I use it for": Combat, General or Haulers, as in the [station page](station-view.md#the-page).

A seed list, `db-batch/seed/ship_types.csv`, maps each type to a class, so a new ship of a known type needs no edit. A second, short list, `ship_class_overrides.csv`, holds single families whose use differs from their type. A type not in the list appears under Other, with its type still shown. Pages group by class and can filter by type.

First version, from the 38 ships sold at Corvus Hold, for Blair to correct:

| Type in the game | Families | Class |
|---|---|---|
| Light Fighter | Centurion, Vulture | Combat |
| Interceptor | Corvus Greyhound | Combat |
| Small Attack Ship | Warthog | Combat |
| Heavy Attack Ship | Hornet | Combat |
| Heavy Support Ship | Ragnarok | Combat |
| Fighter/Transport | EC-89, EC-98, EC-101, EC-107 | General |
| Assault/Transport | Revenant | General |
| Advanced Transport | Marauder | General |
| Medium Transport | Atlas | Haulers |
| Heavy Transport | Centaur | Haulers |
| Transport | Behemoth, EC-104 | Haulers; EC-104 is General by exception |

The variant (`Cargo Transport Variant`, `Mining Variant`) is shown but does not change the class.

### Which ships are still missing

A seed list of ship names, `db-batch/seed/expected_ships.csv` (name, family, where to look), is compared with `gear`. The Ships page shows "38 of N found" and lists the rest with the hint. A ship ticks itself off the first time any character docks where it is sold. The wiki gives names and hints only, never statistics. A ship the game shows that is not on the list is simply added. Until then, [ship-checklist.md](../ship-checklist.md) is kept by hand.

### Missions

The plugin reads the Mission Board's window (pattern 30 in the [findings](../api-findings.md)) and sends name, description, icon and the place shown.

- **A mission belongs to the station that offers it,** not to the station where the board was read. No place means the docked station. A place is matched to `stations` by its name and sector.
- **The category filter hides missions,** so the message says which category was shown. Only a board read with All can tell that a mission is gone; any other category only adds missions.
- **Not known yet:** whether the board fills before the player opens it (at Fenos Outpost it was missing in one run and there 39 s later, probably for that reason), how to recognise a mission that changes its amount or price in the text, and how the Clandestine icon relates to the board's categories.
- **Category:** each mission's icon names it (`icon_mission_combat.dds`): combat, general, manufacturing, mining, research, trade, training or clandestine at Corvus Hold.

### Filling gaps from the wiki

Not needed for now: the game itself gives every description and statistic of what a station sells. Ships and components no visited station sells stay unknown until one does; the wiki only supplies the names to look for.

## API

| Endpoint | Returns |
|---|---|
| `GET /gear?kind=&q=&station_id=` | Ships and equipment, with the cheapest known station |
| `GET /gear/{item_type_id}` | Everything about one: statistics, story, where sold, price, requirements, and whether your character meets them |
| `GET /factions`, `GET /factions/{id}` | Factions with your standing; one with its stations |
| `GET /character?char=` | Licences, standings and achievements |

## Pages

One page each for a ship or component, a trade good or ore, a faction, and your character. Item, station and faction names link to them. A ship's or component's page shows:

1. Name, type, class and short description.
2. Statistics as a table.
3. What it needs, with a mark for what your character already has.
4. Where it is sold: price, crystals, station, distance and age.
5. The story text.

## Build order

One pull request each:

1. **Character and factions:** `character` message, tables, API and page. Smallest, and it settles protocol v4. Built in 0.12.0.
2. **Ships and equipment:** `item_details`, `station_info`, tables and API. Built in 0.13.0. Mission trees an item needs are shown by the game's internal name, and count as "cannot tell".
3. **Pages** for ships, equipment, trade goods and ores.
4. **Missions**, read from the Mission Board's window.

`-s` (safe routes) and the ledger categories (Phase 5, step 3) follow, each on its own.

## Acceptance checks

- After docking, every ship and component on sale is stored with its price, statistics and requirements, and matches what the game shows.
- Docking again without changes adds no rows.
- Licence levels and standings on the character page equal those on the game's character screen.
- A statistic in an unknown format is shown as text.
- An older plugin keeps working with the new back end.

## Open questions

1. **Which type goes in which class:** the first version of the list is for Blair to correct, see [Ship class and type](#ship-class-and-type).
2. **Safe routes (`-s`):** below which standing do stations refuse docking or shoot? The game gives the standing, not the rule. To find out before `-s` is built.
3. **Other characters' data:** each character has its own licences and standings. Pages follow the character chosen in the web UI, as the filters do.
