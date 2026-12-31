# Wire protocol (plugin ↔ ingest)

This is the contract between the plugin and the `ingest` service. Any change must bump `v`, be recorded here, and the server must keep accepting the previous version for at least one release. Background: [decision 0002](decisions/0002-local-tcp-architecture.md).

v1 was settled in Phase 1 (plugin 0.3.0), the first release where the plugin and the server exchange more than a test line. Phase 2 (plugin 0.4.0, corrected in 0.4.1) added three types to v1 without a version bump: no server had accepted them before, and a 0.3.0 plugin never sends them.

- **Transport:** TCP, newline-delimited JSON (NDJSON). One message per line, UTF-8.
- **Direction:** the plugin sends events and queries; the server sends acknowledgements and answers.
- **Envelope** (every plugin message):

```json
{
  "v": 1,
  "id": "3f9a1c0b7d2e-17",
  "type": "station_snapshot",
  "ts": 1797220060,
  "char": "CharacterName",
  "plugin": "0.4.0",
  "payload": { }
}
```

| Field | Meaning |
|---|---|
| `v` | Protocol version. The server rejects versions it does not know. |
| `id` | Unique message ID: `<session>-<sequence>`. The session part is new every time the plugin loads (from `SHA1()` of the character name and time, or the time and a random number if `SHA1` is missing). Used for deduplication. |
| `type` | One of the types below |
| `ts` | Unix time in seconds, from the client (`os.time()`, confirmed in Phase 0) |
| `char` | Character name (`GetPlayerName()`), so several characters can share one database |
| `plugin` | Plugin version |
| `payload` | Type-specific data |

The server keeps unknown extra fields, so the plugin can add a field without a version bump. Lua cannot tell an empty array from an empty object, so the server accepts `{}` wherever a list is expected.

## Phase 1 types

| `type` | When | Payload |
|---|---|---|
| `hello` | First line on every connection. Not kept in the outbox. | `plugin_version`; `systems`: the game's `SystemNames` as `[{system_id, name}]`, used to check the seed list's system IDs |
| `docked` | `ENTERED_STATION` | `station_id`, `station_name`, `sector_id`, `system_id`, `faction` (number from `GetStationFaction`), `station_type` (from `GetCurrentStationType`), `credits`, `ship`, `cargo_max`, `cargo_used`. Only the first four are required. From 0.10.0 also `dock_kind` (`station` or `capship`), `ship_type` (from `GetStationType`, e.g. `trident`) and `dynamic_economy` (true or false, fixed stations only). In a capital ship `station_id` is the ship's own ID, which follows no formula, and `sector_id` is where you are |
| `station_snapshot` | `ENTERED_STATION` (`reason` `dock`) and `STATION_UPDATE_PRICE` (`reason` `price_update`) | `station_id`, `reason`, `dock_kind` (0.10.0); `merch`: `[{item_type_id, name, buy_price, volume, mass, sortgroup}]`, commodities only; `sellable`: `[{inventory_id, item_type_id, name, sell_price, quantity, location, unit_cost}]`, commodities only, cargo and station storage; `desired`: the shortage list, item names in order |
| `sector_changed` | `SECTOR_CHANGED` | `from_sector_id` (absent for the first sector after login), `to_sector_id`, `system_id`, `monitored_status` (optional) |

`item_type_id` is the merch `itemid`, the same at every station. `inventory_id` is the player's own stack ID, which changes when goods are bought again; the sellable item's `itemtype` links it to the item type ([api-findings.md](api-findings.md#summary-of-patterns), pattern 4).

## Phase 2 types

Added in plugin 0.4.0. Only the fields in **bold** are required; the plugin leaves out what it could not work out, and ingest fills in an item type from the commodity list by name when it is missing.

| `type` | When | Payload |
|---|---|---|
| `inventory_snapshot` | Entering the game (`reason` `login`), `ENTERED_STATION` (`dock`), `/evo sync` (`sync`) | **`reason`**; **`items`**: `[{`**`inventory_id`**`, item_type_id, name, quantity, location, unit_cost}]`, everything you own, in the ship (`location` 0) and at every station (`location` = station ID). `item_type_id` comes from `GetInventoryItemType` (0.4.1). The game gives no item kind, so ships and weapons are included; an optional `type` is still accepted |
| `transaction` | `TRANSACTION_COMPLETED`, when credits changed | **`kind`** (`buy`, `sell` or `other`), **`credits_change`**, `credits_after`, `station_id`, `inventory_id`, `item_type_id`, `item_name`, `quantity`, `unit_price`, `unit_cost` (what was paid per unit, on sales), `sector_id` (0.10.0), `category` (0.18.0: `ships` when ships or equipment changed hands). In a capital ship `station_id` is left out |
| `best_price` | `SYSTEM_BEST_PRICE`, when an item's price or station changed since the last one sent | `scope` (from 0.8.0: `system`, or `universe` for the best price anywhere, sent as a second message when it differs; absent means `system`), **`price`** (the game's number, which is the price for the whole stack: [api-findings](api-findings.md#summary-of-patterns), pattern 13), `quantity` (the stack's size, from 0.4.1), **`station_id`** (converted from `location_id`), `location_id` (the game's `sectorid * 100 + n`), `inventory_id`, `item_type_id`, `item_name`, `system_id` (left out for `universe`). Ingest stores `price / quantity`; without `quantity` the price is not used for routes |

How a `transaction` is worked out ([api-findings.md](api-findings.md#summary-of-patterns), pattern 8): the plugin keeps each stack's last quantity. `INVENTORY_ADD`, `INVENTORY_UPDATE` and `INVENTORY_REMOVE` note how a stack changed; the next `TRANSACTION_COMPLETED` compares credits with the last known amount. More goods and fewer credits is a `buy`; fewer goods and more credits is a `sell`; `quantity` is the change in the stack and `unit_price` the change in credits divided by it. A change in credits with no stack change, or with several, is sent as `other`. Since 0.18.0 a ship traded with its engine and parts is one `buy` or `sell` of the ship, with `quantity` 1 and the whole amount as `unit_price`.

Price changes while docked are sent as `station_snapshot` with `reason` `price_update`, not as a separate type ([decision 0011](decisions/0011-price-updates-as-snapshots.md)). An `undocked` type was sketched but is not sent: nothing needs it yet.

## Protocol v2: queries (Phase 3)

v2 adds one type, `query`, for the `/evot routes`, `between` (0.9.0), `here`, `best` and `/evo stock`, `ledger` commands ([decision 0013](decisions/0013-in-game-query-commands.md), [in-game-commands.md](specs/in-game-commands.md)). Only queries are sent as `"v": 2`; every event above is still sent as v1, so a plugin of this version does not lose data if it talks to an older back end. The server accepts both versions; a `query` with `"v": 1` is nacked.

| `type` | When | Payload |
|---|---|---|
| `query` | A query command is typed. Sent only while connected; never kept in the outbox, never stored | **`name`** (`routes`, `here`, `best`, `stock`, `ledger`; `filters` and `set_filter` since 0.7.0, which read and change the character's [shared filters](specs/shared-filters.md#changing-them)); `args`: the words typed after the command, as a list (`["-j", "3"]`); `context`: `docked`, `station_id` (when docked at a fixed station), `dock_kind` (0.10.0, when docked), `sector_id`, `credits`, `cargo_max`, `cargo_used`, `held` (`[{item_type_id, name, quantity, unit_cost, location}]`: goods in the ship, location 0, and stored at this station), and, from plugins before 0.7.0, the settings `max_price_age_days`, `allow_grayspace`, `allow_serco` (accepted and ignored: the back end uses the character's stored filters, [shared-filters.md](specs/shared-filters.md)) |

The query's `id` starts with `q-`. The server parses the flags itself, so a flag can change without a plugin update, and answers with `{"reply": "<id>", "lines": ["...", "..."]}`: chat lines ready to print, at most 60. Since 0.7.1 the lines may carry the game's colour codes (`\127RRGGBB`, sent in JSON as `\u007f`); a plugin prints them as they are ([in-game commands, Colours](specs/in-game-commands.md#rules-for-every-command)). The plugin shows 10 at a time (`/evo more` for the rest). A bad flag is answered with a usage line, not a nack. If the database fails, the reply is one line saying so, and the connection stays open.

## Protocol v3: crystals and payments (Phase 4)

v3 adds one type, `crystals`, for the payments the game announces: crystals, its second currency ([decision 0018](decisions/0018-crystals-from-chat.md)), and since 0.11.0 credits alone. Only this type is sent as `"v": 3`; the server accepts v1, v2 and v3, and nacks a `crystals` with a lower version.

| `type` | When | Payload |
|---|---|---|
| `crystals` | The game says `9,816c + 2<gem> added to your account.` or `3<gem> deducted from your account.` ([api-findings](api-findings.md#summary-of-patterns), pattern 16). Once per payment. Since 0.11.0 also for credits alone, sent up to 1.5 seconds later with `ts` the time of the payment | **`crystals_change`** (negative when spent, 0 for credits alone), `credits_change` (the credits of the same payment, negative when spent, 0 for none), `station_id` (when docked at a fixed station), `sector_id`, `event` (the game event that carried the line), `text` (the line, with bytes that are not plain text as `\ddd`); from 0.18.0, when known, `reason` (`mission` for credits received while a mission runs, `donation` for credits given with `/givemoney`) and `mission` (its name) |

A sale or purchase also sends its own `transaction`. The two are not linked in the messages; the ledger matches them by credits and time, and counts the credits once. The plugin leaves a payment the game gave no transaction for out of the next transaction's `credits_change`.

## Protocol v4: character, ships and equipment (Phase 5)

v4 adds `character` (0.12.0), `station_info` and `item_details` (0.13.0), and `mission_board` (0.16.0). Only these are sent as `"v": 4`; the server accepts v1 to v4, and nacks these types with a lower version. An older server nacks them, so the plugin drops them and nothing else is lost. `character` is sent again on the next connection, `station_info` on the next docking, `item_details` after the plugin is reloaded, and `mission_board` when the board is opened after the next docking.

| `type` | When | Payload |
|---|---|---|
| `character` | Entering the game, `ENTERED_STATION`, and `PLAYER_UPDATE_FACTIONSTANDINGS` while docked, when something changed since the last one sent; once more after each new connection | `faction_id` (your nation); `licences`: `[{`**`licence`**`, `**`level`**`, xp, xp_level, xp_next}]`, `licence` 1 to 5 = combat, light weapons, heavy weapons, trade, mining, `xp` the total, `xp_level` and `xp_next` the totals the current and next level take; `standings`: `[{`**`faction_id`**`, `**`standing`**`, word}]`, `standing` the game's raw number (0 to 65535), `word` its word for it; `achievements`: `[{`**`type`**`, `**`level`**`, name, title, category, progress, goal}]` |
| `station_info` | `ENTERED_STATION`, or logging in while docked (0.14.0), at a fixed station that sells ships or equipment | **`station_id`**; `gear`: `[{`**`item_type_id`**`, `**`name`**`, `**`kind`**`, `**`buy_price`**`, buy_crystals, locally_produced, needed_levels, prereqs, cannot_buy_reason}]`. `cannot_buy_reason` (0.15.0, optional) is the game's reason why this character may not buy it, licences aside: 12 a mission, 14 standing, 0 none. `kind` is the game's merch type (`ship`, `lightweapon`, `heavyweapon`, `turretweapon`, `battery`); `needed_levels` the five licence levels, 0 for none; `prereqs` the game's own table ([api-findings](api-findings.md#summary-of-patterns), pattern 21), in which Lua's number keys arrive as an object or, when they run from 1, as a list |
| `item_details` | As `station_info`, for everything on sale (goods too) that has a text and was not sent since the plugin loaded; 20 items per message | `items`: `[{`**`item_type_id`**`, `**`name`**`, `**`kind`**`, sortgroup, desc, extendeddesc, longdesc, volume, mass, icon}]`, the game's texts without colour codes; `mass` in tonnes |
| `mission_board` | While docked at a fixed station, when the Mission Board shows a list that was not sent since docking; the same category at most once a minute | **`station_id`** (where the board was read); `category` (what the board was set to show, such as `All`); `missions`: `[{`**`name`**`, description, icon, place}]` in the board's order. `icon` names the game's category (`images/icon_mission_combat.dds`); `place` is the station and sector of another station's mission, on two lines, and is left out otherwise |

`hello` gains `factions`: `[{`**`faction_id`**`, `**`name`**`, full_name, description}]`, the game's own list. It stays v1, as an added optional field.

## Server reply

One line per message, in order: `{"ack": "<id>"}`, or `{"nack": "<id>", "error": "<reason>"}` for an invalid message, or `{"reply": "<id>", "lines": [...]}` for a query. A nacked message is dropped by the plugin, not retried; ingest logs it. If the server cannot store a message (for example the database is down), it sends no reply and closes the connection, so the plugin keeps the message and sends it again later.

## Changes

Changes to the protocol must bump `v` and be documented here, with the server accepting the old version for at least one release.

| Version | Date | Change |
|---|---|---|
| 1 | 2026-12-14 | Phase 1: first full version. Payloads settled from the Phase 0 findings: item type and inventory IDs named apart, `hello` carries `systems`, `station_snapshot` carries `reason`. |
| 1 | 2026-12-14 | Phase 2: `inventory_snapshot`, `transaction` and `best_price` added. No bump: no server accepted them before. `price_update` and `undocked` dropped from the sketch. |
| 1 | 2026-12-15 | Plugin 0.4.1: `best_price` gains the optional `quantity`. No bump: an added optional field, which every v1 server already accepts. |
| 2 | 2026-12-15 | Plugin and back end 0.5.0: `query` and its `reply`. Events stay v1; the server accepts v1 and v2. |
| 1 | 2026-12-23 | Plugin and back end 0.8.0: `best_price` gains the optional `scope`. No bump: an added optional field. |
| 3 | 2026-12-23 | Plugin and back end 0.8.0: `crystals`. Other events stay v1 and queries v2; the server accepts all three. |
| 1, 2 | 2026-12-27 | Plugin and back end 0.10.0: `dock_kind`, `ship_type`, `dynamic_economy` in `docked`, `dock_kind` in `station_snapshot` and the query context, `sector_id` in `transaction`. No bump: added optional fields. |
| 3 | 2026-12-28 | Plugin and back end 0.11.0: `crystals` is also sent for credits alone, with `crystals_change` 0. No bump: the fields are the same, and an older server ignores these lines. |
| 4 | 2026-12-29 | Plugin and back end 0.12.0: `character`, and `factions` in `hello` (which stays v1). The server accepts v1 to v4. |
| 4 | 2026-12-29 | Plugin and back end 0.13.0: `station_info` and `item_details`. No bump: no server accepted them before, and one that does not know them only drops them. |
| 4 | 2026-12-30 | Plugin and back end 0.16.0: `mission_board`. No bump: no server accepted it before, and one that does not know it only drops it. |
| 1, 3 | 2026-12-31 | Plugin and back end 0.18.0: `category` in `transaction`, `reason` and `mission` in `crystals`. No bump: added optional fields. |
