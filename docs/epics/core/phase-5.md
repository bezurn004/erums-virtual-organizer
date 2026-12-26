# Core epic, Phase 5: Entity pages

- **Epic:** [Core: entity pages](README.md)
- **Status:** Planned

Tick items here as they are finished. Each phase ends with an **exit check**.

The goal of this epic is to be able to create a view of each item in the game and have the data available in the database. Each entity will have their own static page content along with dynamic data when it makes sense. The scope of this probe is limited to items that are available in the station interface and are not universe wide or part of special missions and events.

Example of static data: statistics for ships, weapons, trade goods

## Categories of items
    - Trade goods
    - Ores (standard and premium)
    - Ships
    - Addons (small, large, other)
    - Character attributes (licenses, faction ratings, achievements)
    - Mission lists

## Backend and Data Ingestion
- [ ] Bulk import: From the prototype spreadsheet, or from the VO Wiki a list of objects.
- [ ] Database: Build object schema for each item type
- [ ] In-game probe round: item class numbers (`GetInventoryItemClassType`/`SubType`), faction IDs and the player's standings (including UIT corporations), and the events that come with repairs, ship purchases, mission payouts and `/givemoney`. Results go in [api-findings.md](../../api-findings.md).
- [ ] Query flags that depend on the probe: `-s` (routes that are safe for your standings), `stock -t` (item categories), ledger categories beyond trade.

## Web UI
- [ ] Build template page for each item type
- [ ] Determine what dynamic page would be useful on each static page

## In-game
This epic is currently planned with no in-game integration, as the entities are displayed in the game's interface as they are interacted with.

## Exit Criteria
Backend has been populated, in-game probes are 100% complate for non-training station types