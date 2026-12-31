# Spec: station page

- **Epic:** [Core](../epics/core/README.md)
- **Components:** plugin, back end (database, API), web UI
- **Roadmap:** Core Phase 6. The shortage fix is in [Phase 4](../epics/core/phase-4.md); the probe and the capture of ships, components and missions are in [Phase 5](../epics/core/phase-5.md)
- **Status:** Reviewed and amended by Blair 2026-12-26
- **Issues:** [#61](https://github.com/bezurn004/erums-virtual-organizer/issues/61) (this page), [#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60) (shortage lists need their station)

## Goal

Open one station and see at a glance what the game shows on docking: what it sells, what it is short of, its ships and components, its missions and its story. It works for any station you have docked at, without flying back.

Later, routes can use the same data to find stations that supply what another station is short of.

## The page

A **Station** page (`#/station?id=...`). It opens on the station you are docked at, or were docked at last, with a picker for the others. Station names on the Dock, Market, Routes and Producers pages link to it. Laid out for the 600 px window beside the game:

Notation: `[Category]` is a group that opens and closes, and `<Name>` links to that item's own page ([Phase 5](../epics/core/phase-5.md)).

```text
Station  [ Deneb Meditation v ]        Deneb K-5 · Itani · docked 2 h ago
"Story text from the welcome screen..."                            [more]

v Running low (10)                                           seen 2 h ago
    Good                 Pays you   Cheapest known source
    <Doppler Array>             ?   not seen for sale yet
    <Exhaust Manifold>        412   Esta Outpost, 188 · 2 systems · 5 h ago

v Sells: trade goods and ores (24)
    Good              Charges you   cu   Best known buyer
    <Optics>                  750    1   Armand's Reward, 1,465 · 1 system · 14 h ago
    <Phase Array>           1,000    3   Ellias Stand, 3,215 · 4 systems · 3 d ago

[x] Hide what my licences don't allow   [x] Hide what my standing doesn't allow
v Ships (12)
    > [Combat] (4)
    > [General] (5)
    > [Haulers] (3)
v Weapons, batteries and other components (41)
    > [Energy weapons] (16)
    > [Ammo weapons] (10)
    > [Batteries] (5)
    > [Mining] (8)
    > [Misc] (2)

v Missions (30)                                              seen 2 h ago
    > [Combat] (6)
    > [Crafting] (4)
    > [Mining] (12)
    > [Story] (2)
    > [Trade] (4)
    > [Tutorial] (2)
```

(The names and numbers are examples.)

- **The two boxes** above Ships apply to ships and components. Ticked, they hide what the character cannot buy; clear them to see everything. Until the character's licences and standings are known, everything is shown.
- **Groups** come from the game where it has them (weapons and batteries have a `sortgroup`). Ship groups and mission categories depend on the Phase 5 probe; if the game has no ship groups, a small seed list maps each ship to one.
- **Running low** comes first and keeps the game's order. "Cheapest known source" is the station that sells the good for the least. "Pays you" is often `?`: the game only gives that price for goods you own.
- **Sells** lists trade goods and ores, with the station that pays most for each.
- **Ships** and **components** show the price, the crystal price when there is one, and the licence levels needed.
- **Missions** show the name, and open to the description.
- Sections open and close, and the page remembers which are open, as on the Market page. Each shows how old its data is.
- Sources and buyers follow the [shared filters](shared-filters.md). The station's own goods and shortage lists are always shown whole.

## What we have and what is missing

| Section | Today | Work needed |
|---|---|---|
| Trade goods and ores | Stored; `/stations/{id}` returns them | Page only |
| Running low | Captured, but stored without its station ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)). `raw_events` has the station for every list, so no history is lost | Migration, ingest and API |
| Ships and components | The plugin reads them on docking but sends only commodities | Plugin, protocol, database |
| Missions | Not captured. `GetNumAvailableMissions()` and `GetAvailableMissionInfo(i)` exist; other plugin documentation gives a name, category, description and whether it is active. Not tested by us | Probe, then plugin, protocol, database |
| Story text | Not captured. No call is documented for it. `GetStationChatLog()` may hold it | Probe first; may turn out not to be possible |

## Data

- **`desired_items`** has `station_id` and `last_seen_at` (done in 0.10.2, migration `0011`, which refilled the table from `raw_events`). A list is stored when it differs from the last one for the same station.
- **New message `station_info`**, sent once per docking: `station_id`, `gear` (ships and components), `missions`, `welcome`. It is separate from `station_snapshot`, which is sent again on every price change and would repeat about 50 items each time. Whether it needs a protocol version bump is settled in the pull request that adds it.
- **New tables** for gear prices, missions and the story text, each keyed by station. Missions are also kept per character, because the list may depend on licences and standing (to check in the probe).
- **API:** `GET /stations/{id}/overview` returns the whole page in one answer. `/shortages` returns the newest list per station and takes a `station` parameter (done in 0.10.2).

## Probe

Part of the Phase 5 probe round: `/evod probe missions` ([test steps](../epics/core/phase-5-testing.md)). Run while docked, it writes to a notes file:

1. The mission count, and every field of the first three missions.
2. The first message in the station log after docking, to compare with the welcome screen. Only that one: the log may also hold other players' chat, which must not be saved or committed.
3. Whether the missions are ready at `ENTERED_STATION` or arrive later.

It should be run at two stations of different factions.

## Build order

1. **Phase 4:** shortages per station ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)): database, ingest and API. Done in 0.10.2.
2. **Phase 5:** probe, then capture of ships, components, missions, licences and standings, and the item pages that names link to.
3. **Phase 6:** this page, with every section, and the story text if the probe finds it.

## Using it for routes

"Cheapest known source" already pairs a station that is short of a good with one that sells it. Best goods between two stations ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)), and the round trips ([#43](https://github.com/bezurn004/erums-virtual-organizer/issues/43)) and multi-stop loops of [assisted trading A4](../epics/assisted-trading/phase-a4.md) can build on it by marking goods the destination is short of, and by offering a return cargo from what the destination sells and the start is short of.

A place on the shortage list is a hint, not a price. Ranking stays by profit until recorded sales show that listed goods pay more.

## Acceptance checks

- Two stations with different shortage lists each show their own, matching the game's welcome screen.
- After docking, the page shows that station within a few seconds, without a reload.
- A station docked at last week still shows its lists, with their age.
- A good on the shortage list that another recorded station sells names that station and its price.
- No text from other players is stored.

## Open questions

1. ~~Missions: only the latest list, or a history?~~ Each text a mission was offered with is kept with its first and last time, so both are possible (0.16.0, [entity-data.md](entity-data.md#missions)).
2. ~~Page or tab?~~ Its own Station page (Blair, 2026-12-26: station pages are a phase of their own).
