# Wire protocol (plugin ↔ ingest)

This is the contract between the plugin and the `ingest` service. Any change must bump `v`, be recorded here, and the server must keep accepting the previous version for at least one release. Background: [decision 0002](decisions/0002-local-tcp-architecture.md).

- **Transport:** TCP, newline-delimited JSON (NDJSON). One message per line, UTF-8.
- **Direction:** the plugin sends events; the server sends acknowledgements.
- **Envelope** (every plugin message):

```json
{
  "v": 1,
  "id": "a1b2c3d4-0001",
  "type": "station_snapshot",
  "ts": 1765547160,
  "char": "CharacterName",
  "plugin": "0.2.0",
  "payload": { }
}
```

| Field | Meaning |
|---|---|
| `v` | Protocol version. The server rejects versions it does not know. |
| `id` | Unique message ID. Suggested format: `<session id>-<sequence>`, where the session ID is a SHA1 of character name plus login time (`SHA1()` is available in the API). Used for deduplication. |
| `type` | One of the types below |
| `ts` | Unix time in seconds, from the client (`os.time()`, to be verified) |
| `char` | Character name (`GetPlayerName()`), so several characters can share one database |
| `payload` | Type-specific data |

**Message types (v1):**

| `type` | Payload (summary) |
|---|---|
| `hello` | plugin version, game version, platform. Sent on connect. |
| `docked` | `station_id`, `station_name`, `sector_id`, `system_id`, `faction`, `station_type`, `credits`, `ship`, `cargo_max`, `cargo_used` |
| `station_snapshot` | `station_id`; `merch` (array of `{itemid, name, buy_price, volume, mass, type}`); `sellable` (array of `{itemid, name, sell_price, quantity}`); `desired` (array of item names) |
| `price_update` | `station_id` plus a partial `merch` or `sellable` list (for `STATION_UPDATE_PRICE`) |
| `best_price` | `item_name`, `price`, `station_id` (best price in the current system for cargo) |
| `transaction` | `kind` (`buy`, `sell`, `other`), `item_name`, `quantity`, `unit_price`, `station_id`, `credits_after` |
| `inventory_snapshot` | array of `{itemid, name, quantity, location_station_id, container, unit_cost}` |
| `sector_changed` | `from_sector_id`, `to_sector_id`, `system_id`, `monitored_status` |
| `undocked` | `station_id` |

**Server reply:** `{"ack": "<id>"}`, or `{"nack": "<id>", "error": "<reason>"}` for an invalid message. A nacked message is logged and dropped by the plugin, not retried forever.

Changes to the protocol must bump `v` and be documented here, with the server accepting the old version for at least one release.
