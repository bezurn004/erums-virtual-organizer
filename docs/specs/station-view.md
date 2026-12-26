# Spec: station page

- **Epic:** [Core](../epics/core/README.md)
- **Components:** plugin, back end (database, API), web UI
- **Roadmap:** Core Phase 4 (see [phase-4.md](../epics/core/phase-4.md))
- **Status:** Proposed, waiting for Blair's review
- **Issues:** [#61](https://github.com/bezurn004/erums-virtual-organizer/issues/61) (this page), [#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60) (shortage lists need their station)

## Goal

Open one station and see at a glance what the game shows on docking: what it sells, what it is short of, its ships and components, its missions and its story. It works for any station you have docked at, without flying back.

Later, routes can use the same data to find stations that supply what another station is short of.

## The page

A **Station** page (`#/station?id=...`). It opens on the station you are docked at, or were docked at last, with a picker for the others. Station names on the Dock, Market, Routes and Producers pages link to it. Laid out for the 600 px window beside the game:

Notation:
    [Category] : A collection of items by category that is contained in a collapsible list
    <Link> : An item that links to an item page

```text
Station  [ Deneb Meditation v ]        Deneb K-5 · Itani · docked 2 h ago
"Story text from the welcome screen..."                            [more]

v Running low (10)                                      seen 2 h ago
    Good                      Pays you   Cheapest known source
    <Doppler Array>                    ?   not seen for sale yet
    <Exhaust Manifold>               412   Esta Outpost, 188 · 2 systems

v Sells: trade goods and ores (24)

    Good                   Charges you   cu  Best known buyer
    <Optics>                         750   1   Armand's Reward, 1,465 · 1 system · 14 h ago
    <Phase Array>                    1000  3   Deneb Meditation, 3,215 · 4 system · 3 d ago

[x] Filter by license | [x] Filter by faction standing
v Ships (12)
    > [Combat] (4)
    > [General] (5)
    > [Haulers] (3)
v Weapons, batteries and other components (36)
    > [Energy Weapons] (16)
    > [Ammo Weapons] (10)
    > [Batteries] (5)
    > [Mining] (8)
    > [Misc] (2)
---

v Missions (30)                                          seen 2 h ago
    > [Combat] (6)
    > [Crafting] (4)
    > [Mining] (12)
    > [Story] (2)
    > [Trade] (4)
    > [Tutorial] (2)
```

(The numbers are examples.)
The `| | Show All` is a check box that can be pressed to show ships and their components that the character does not qualify for with their current license level

- **Running low** comes first and keeps the game's order. "Cheapest known source" is the station that sells the good for the least. "Pays you" is often `?`: the game only gives that price for goods you own.
- **Sells** lists trade goods and ores, with the station that pays most for each.
- **Ships** and **components** show the price, the crystal price when there is one, and the licence levels needed.
- **Missions** show the name, and open to the description.
- Sections open and close, and the page remembers which are open, as on the Market page. Each shows how old its data is.
- Sources and buyers follow the [shared filters](shared-filters.md). The station's own lists are always shown whole.

## What we have and what is missing

| Section | Today | Work needed |
|---|---|---|
| Trade goods and ores | Stored; `/stations/{id}` returns them | Page only |
| Running low | Captured, but stored without its station ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)). `raw_events` has the station for every list, so no history is lost | Migration, ingest and API |
| Ships and components | The plugin reads them on docking but sends only commodities | Plugin, protocol, database |
| Missions | Not captured. `GetNumAvailableMissions()` and `GetAvailableMissionInfo(i)` exist; other plugin documentation gives a name, category, description and whether it is active. Not tested by us | Probe, then plugin, protocol, database |
| Story text | Not captured. No call is documented for it. `GetStationChatLog()` may hold it | Probe first; may turn out not to be possible |

## Data

- **`desired_items`** gains `station_id`. The migration refills the table from `raw_events`. A list is stored when it differs from the last one for the same station.
- **New message `station_info`**, sent once per docking: `station_id`, `gear` (ships and components), `missions`, `welcome`. It is separate from `station_snapshot`, which is sent again on every price change and would repeat about 50 items each time. Whether it needs a protocol version bump is settled in the pull request that adds it.
- **New tables** for gear prices, missions and the story text, each keyed by station. Missions are also kept per character, because the list may depend on licences and standing (to check in the probe).
- **API:** `GET /stations/{id}/overview` returns the whole page in one answer. `/shortages` returns the newest list per station and takes a `station` parameter.

## Probe

`/evod probe station`, run while docked, writes to a notes file:

1. The mission count, and every field of the first three missions.
2. The first message in the station log after docking, to compare with the welcome screen. Only that one: the log may also hold other players' chat, which must not be saved or committed.
3. Whether the missions are ready at `ENTERED_STATION` or arrive later.

It should be run at two stations of different factions.

## Build order

One pull request each:

1. **Shortages per station** ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)): database, ingest and API.
2. **Station page** with Running low and Sells, from data we already store.
3. **Probe** for missions and story text. Blair runs it in game.
4. **Ships and components**.
5. **Missions and story text**, as far as the probe allows.

## Using it for routes

"Cheapest known source" already pairs a station that is short of a good with one that sells it. The two-station compare ([#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53)), round trips ([#43](https://github.com/bezurn004/erums-virtual-organizer/issues/43)) and the loop planner can build on it by marking goods the destination is short of, and by offering a return cargo from what the destination sells and the start is short of.

A place on the shortage list is a hint, not a price. Ranking stays by profit until recorded sales show that listed goods pay more.

## Acceptance checks

- Two stations with different shortage lists each show their own, matching the game's welcome screen.
- After docking, the page shows that station within a few seconds, without a reload.
- A station docked at last week still shows its lists, with their age.
- A good on the shortage list that another recorded station sells names that station and its price.
- No text from other players is stored.

## Open questions

1. **Missions:** keep only the latest list per station and character (proposed), or a history of what was offered when?
2. **Page or tab:** a new Station page (proposed), or this layout inside each station on the Market page?
