# Core epic, Phase 5: entity data and pages

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** In progress since 2026-12-29 ([tests](phase-5-testing.md)). [Phase 4](phase-4.md) is finished. [Phase 6](phase-6.md) (station pages) builds on it.

Tick items here as they are finished. Each phase ends with an **exit check**.

## Goal

Give every kind of thing a player meets in a station (an **entity**) its data in the database and its own page. A page has static facts, such as a ship's statistics, and live data where it helps, such as where the ship is sold and for how much.

**Scope:** what the game shows while docked. Missions and factions are captured here as the station shows them; what they lead to belongs to the Missions and Universe epics ([where each piece lives](../README.md#what-belongs-where)).

## Entities

| Entity | Static facts | Live data | What we know today |
|---|---|---|---|
| Trade goods | volume, mass, description | prices, shortages | Seeded and captured |
| Ores (standard and premium) | as trade goods | prices | Seeded and captured |
| Ships | statistics, licences needed, description | price, crystal price, where sold | The plugin reads them on docking but does not send them |
| Addons (small, large, other) | as ships | as ships | As ships |
| Factions | name, description | your standing | Only a station's faction number |
| Character | none | licences, standings, achievements | Name, credits and ship |
| Missions | name, category, description | which stations offer them | Read from the Mission Board (0.16.0) |

## Steps

Each step needs the one before it. A step can be several pull requests, one per entity.

### 1. Probe the game

Results go in [api-findings.md](../../api-findings.md). The calls named here appear in other plugins' documentation; we have not tested them. The probe is `/evod probe entities`; items are ticked when its results are in ([test steps](phase-5-testing.md)).

- [x] Ships and addons: every field of `GetStationMerchInfo` for one of each type. Phase 0 already saw `desc`, `longdesc`, `extendeddesc`, `neededlevels`, `prereqs` and `price2`. Ship statistics are lines of text in `extendeddesc`, not fields (pattern 20).
- [x] Item classes: `GetInventoryItemClassType` and `GetInventoryItemClassSubType` (pattern 22).
- [x] Factions and standings, including UIT corporations: `GetFactionInfo`, `GetPlayerFactionStanding` (pattern 23).
- [x] Licences and achievements: `GetLicenseLevel`, `GetNumAccomplishments` and the `GetAccomplishment...` calls (pattern 24).
- [x] Missions and the station's story text ([station-view.md](../../specs/station-view.md#probe)). The documented calls give 0 missions (pattern 26), but the Mission Board's window can be read (pattern 30), as can the welcome text and missions you take (patterns 27 and 28).
- [x] The events that come with ship purchases, mission payouts and `/givemoney`. Patterns 25 and 27. Repairs and ammo refills are in [Phase 8](phase-8.md).

### 2. Capture and store

- [ ] A spec for the entity data: tables, messages and API. Draft: [entity-data.md](../../specs/entity-data.md), waiting for Blair's review.
- [ ] Database: a table for each entity type, keyed on the game's own IDs ([decision 0006](../../decisions/0006-game-ids-as-keys.md)). Factions, licences, standings and achievements are done (0.12.0), ships and equipment (0.13.0) and missions (0.16.0) too.
- [x] Plugin and protocol: send ships, addons, missions, standings and licences, once per docking. Standings and licences (0.12.0), ships and addons (0.13.0), missions when you open the board (0.16.0).
- [x] Plugin: send the ships and equipment at login too when you log in docked (Blair's test, 2026-12-30). Built in 0.14.0.
- [ ] Fill the gaps in bulk from the VO wiki or the prototype spreadsheet's reference tables, marking where each row came from. The game's own data wins where both exist. Check the wiki's licence before importing its text.

### 3. Use the new data in what exists

- [x] `-s`: routes that are safe for your standings. Stations you cannot dock at are left out: those of a faction where your standing is -600 or lower (Blair, 2026-12-30), and Grayspace. Built in 0.17.0, in game and on the Routes page.
- [ ] `stock -t` and `-t sc`: filter by item category.
- [x] Ledger categories for ship purchases, missions and donations. Built in 0.18.0, in game (`/evo ledger -f`) and on the Ledger page. Credits received from another player are not recognised yet: their message has not been seen. Repairs and ammo refills are in [Phase 8](phase-8.md).

### 4. Web UI pages

- [ ] One page template per entity type, reached from any item name in the web UI. The character and faction pages are done (0.12.0), ships, equipment, trade goods and ores (0.14.0) and missions (0.16.0) too. Mission names elsewhere, such as in a ship's needs, are still the game's internal names without a link.
- [ ] Decide which live data belongs on each page.

No new in-game commands: the game already shows these things as the player meets them.

**Exit check:** after docking at one station of each nation and one in Grayspace, every ship, addon, trade good, ore and mission they offer is in the database and opens its own page, and the character's licences and standings match the game. Training stations do not count.
