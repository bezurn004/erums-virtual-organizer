# Universe epic, Phase U0: universe map

- **Epic:** [Universe](README.md)
- **Status:** Partly done. The map page moved here from [core Phase 4](../core/phase-4.md) on 2026-12-26.

Tick items here as they are finished. Each phase ends with an **exit check**.

## Data

- [x] System positions and the 34 links between systems (2026-12-18, [ingest-and-database.md](../../specs/ingest-and-database.md)).
- [x] Stations, with their sector.
- [ ] Wormhole sectors: which sector in each system leads to the next. Today these are only learned by flying through them (`sector_links`), so the map shows the ones not flown yet as unknown.
- [ ] Monitored space: confirm in game that `GetSectorMonitoredStatus` gives the right answer. The plugin already sends it.

## Web UI

- [ ] A **Universe** drop-down in the page menu, with the map as its first page. The menu is a flat row of tabs today, so this is its first drop-down; it must still fit a window 600 pixels wide.
- [ ] Universe map: every system in its place, with its links and the space it belongs to.
- [ ] Zoom into a system to see its sector grid, with the stations marked.
- [ ] Follow a wormhole from a system's grid to the system on the other side.

**Exit check:** starting from the universe map, a player can open any system, find its stations, and follow a known wormhole to the next system, without help. The page is then good enough for a first release candidate.
