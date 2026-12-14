# Wire protocol (plugin ↔ ingest)

This is the contract between the plugin and the `ingest` service. Any change must bump `v`, be recorded here, and the server must keep accepting the previous version for at least one release. Background: [decision 0002](decisions/0002-local-tcp-architecture.md).

v1 was settled in Phase 1 (plugin 0.3.0), the first release where the plugin and the server exchange more than a test line. The Phase 1 types are fixed below; the Phase 2 types are still a sketch and may change before the plugin sends them, without a version bump, because no server has accepted them yet.

- **Transport:** TCP, newline-delimited JSON (NDJSON). One message per line, UTF-8.
- **Direction:** the plugin sends events; the server sends acknowledgements.
- **Envelope** (every plugin message):

```json
{
  "v": 1,
  "id": "3f9a1c0b7d2e-17",
  "type": "station_snapshot",
  "ts": 1797220060,
  "char": "CharacterName",
  "plugin": "0.3.0",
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
| `docked` | `ENTERED_STATION` | `station_id`, `station_name`, `sector_id`, `system_id`, `faction` (number from `GetStationFaction`), `station_type` (from `GetCurrentStationType`), `credits`, `ship`, `cargo_max`, `cargo_used`. Only the first five are required. |
| `station_snapshot` | `ENTERED_STATION` (`reason` `dock`) and `STATION_UPDATE_PRICE` (`reason` `price_update`) | `station_id`, `reason`; `merch`: `[{item_type_id, name, buy_price, volume, mass, sortgroup}]`, commodities only; `sellable`: `[{inventory_id, item_type_id, name, sell_price, quantity, location, unit_cost}]`, commodities only, cargo and station storage; `desired`: the shortage list, item names in order |
| `sector_changed` | `SECTOR_CHANGED` | `from_sector_id` (absent for the first sector after login), `to_sector_id`, `system_id`, `monitored_status` (optional) |

`item_type_id` is the merch `itemid`, the same at every station. `inventory_id` is the player's own stack ID, which changes when goods are bought again; the sellable item's `itemtype` links it to the item type ([api-findings.md](api-findings.md#summary-of-patterns), pattern 4).

## Phase 2 types (sketch)

| `type` | Payload (summary) |
|---|---|
| `price_update` | `station_id` plus a partial `merch` or `sellable` list. Phase 1 sends a full `station_snapshot` instead, which may be enough. |
| `best_price` | `item_type_id`, `item_name`, `price`, `station_id` (converted from the `sectorid * 100 + n` location) |
| `transaction` | `kind` (`buy`, `sell`, `other`), `item_type_id`, `item_name`, `quantity`, `unit_price`, `station_id`, `credits_after` |
| `inventory_snapshot` | array of `{inventory_id, item_type_id, name, quantity, location_station_id, unit_cost}` |
| `undocked` | `station_id` |

The server answers these with a nack until Phase 2 adds them.

## Server reply

One line per message, in order: `{"ack": "<id>"}`, or `{"nack": "<id>", "error": "<reason>"}` for an invalid message. A nacked message is dropped by the plugin, not retried; ingest logs it. If the server cannot store a message (for example the database is down), it sends no reply and closes the connection, so the plugin keeps the message and sends it again later.

## Changes

Changes to the protocol must bump `v` and be documented here, with the server accepting the old version for at least one release.

| Version | Date | Change |
|---|---|---|
| 1 | 2026-12-14 | Phase 1: first full version. Payloads settled from the Phase 0 findings: item type and inventory IDs named apart, `hello` carries `systems`, `station_snapshot` carries `reason`. |
