# Universe epic, Phase U2: safe route navigation

- **Epic:** [Universe](README.md)
- **Status:** Planned (stub, moved here from [core Phase 4](../core/phase-4.md) on 2026-12-26)

Tick items here as they are finished. Each phase ends with an **exit check**.

- [ ] Jump-aware routes from `sector_links`.
- [ ] Risk flags from sector security and space. A route whose path crosses Grayspace is flagged, never left out (from [#51](https://github.com/bezurn004/erums-virtual-organizer/issues/51)).
- [ ] `-s` knows the systems on the way: today it judges only the stations, not the systems you jump through to reach them (Blair, testing 0.17.0, 2026-12-31). Whether an unsafe path is left out or only flagged is still to be decided.

**Exit check:** each route in the web UI and in game shows its jumps and flags the risky parts of its path.
