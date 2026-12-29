# Game API findings

What the Vendetta Online Lua API really does, as far as this project needs it. Phase 0 fills this in; later phases add to it.

Each finding has a **source**:

- **wiki**: stated on the [Vendetta Lua wiki](https://www.vo-wiki.com/racecar2/index.php/API_Index2). Usually right, sometimes out of date.
- **plugin**: seen in another working plugin's code.
- **in game**: seen by Blair in the game. Round 1 used plugin 0.2.0 on 2026-12-14, docked at Esta Outpost (Eo L-4) and Deneb Meditation (Deneb K-5). Raw output is in [phase-0-testing.md](epics/core/phase-0-testing.md).

Code that relies on anything not confirmed **in game** carries a `GUESS:` comment. When a finding is confirmed, update its row here and remove the matching `GUESS:` comment.

## Summary of patterns

These are the results that change the design. Details are in the tables below.

1. **Sector IDs are a formula.** `sectorid = (systemid - 1) * 256 + (row - 1) * 16 + column`, where column 1 is A. `SplitSectorID` gives the system, column and row back. This held in Eo (1084 = L-4) and Deneb (843 = K-5), and in the sectors from `SECTOR_CHANGED` (813 = Deneb M-3, 797 = Deneb M-2). The grid label needs no table: only system ID to name is stored, and the game's `SystemNames` table already has that.
2. **Station IDs are a formula too.** `stationid = sectorid * 256 + n`: Esta Outpost 277505 = 1084 × 256 + 1; Deneb Meditation 215809 = 843 × 256 + 1. `n` is the station's number within its sector. Round 2 added Ellias Stand 208641 = 815 × 256 + 1 and UIT Verasi Crossroads 945921 = 3695 × 256 + 1. Every station seen so far has `n` = 1, and the seed list has at most one station per sector, so seed station IDs can be computed as `sectorid * 256 + 1` and confirmed when the player docks. `GetStationName` cannot be used to find real stations: it returns a name for every possible ID (pattern 11).
3. **Best-price events use a third kind of ID.** The station in `SYSTEM_BEST_PRICE` and `GetBestPriceInfoOfItem` is `sectorid * 100 + n`: 84301 = Deneb K-5 station 1 (Deneb Meditation) and 81501 = Deneb O-3 station 1 (Ellias Stand in `db-batch/seed/stations.csv`). Convert it to a station ID before storing it. Round 2 also decoded 369501 (Verasi O-7) correctly.
4. **Two kinds of item ID.** Station merch uses large **item type** IDs (NanoFeed is 1119407124 at both Eo and Deneb). Your own items use small **inventory** IDs (NanoFeed is 159) that belong to one stack of goods: buying the same goods again created item 184 after 183 was sold. Prices must be stored against the item type, so the plugin needs a link from inventory ID to type. **Round 2 confirmed the link:** the sellable item's `itemtype` equals the merch `itemid` (Carbonic Ore 3228163295, Mineral Scanner 859300209). Merch `itemtype` equals merch `itemid`.
5. **Selling back costs about 5%.** At the same station, the sell price is about 94–95% of the buy price (Optics 750 → 711, Synthetic Gems 1000 → 948, Revenant MkII 1499 → 1422). Prices for goods a station does not sell can be far higher (Precious Metals sells for 65 in Eo but 322 in Deneb).
6. **`GetStationSellableInventoryPriceByID(id, qty)` seems to return `sell value, what you paid`**, not `value, unit price` as the wiki says. The second number stays the same at every station (Precious Metals 63 in Eo and Deneb) and matches the price paid where known (Revenant MkII 1499). **Round 2 confirmed it:** the second number, `info.unitcost` and `GetInventoryItemUnitCost(id)` are all the price paid per unit (Mineral Scanner 136 at every station). This gives profit per trade directly.
7. **Sellable items include station storage.** After storing cargo, the items were still listed, with `location` = the station ID. Items in the ship show `location` 0.
8. **Trades are not described by their event.** `TRANSACTION_COMPLETED` carries only a counter (2, 3, 4, 5). **Round 2 traced a full trade at Ellias Stand:** buying 3 Consumer Electronics fired `INVENTORY_ADD(188)` with quantity 3, and credits fell by 1398 = 3 × 466. Selling 2 fired `INVENTORY_UPDATE(188)` with quantity 1, and credits rose by 884 = 2 × 442. Selling the last one fired `INVENTORY_REMOVE(188)` and credits rose by 442. So: a buy is `ADD` (or `UPDATE` with a higher quantity), a partial sale is `UPDATE` with a lower quantity, and a full sale is `REMOVE`. The plugin must remember each item's last quantity to know how many changed hands. `TRANSACTION_COMPLETED` also fires with no change in credits (on docking, after price updates), so a trade is only recorded when credits actually change.
9. **`SYSTEM_BEST_PRICE` is a steady feed.** It fires for every cargo item about once a minute, and also on undocking and on sector changes. Each burst gives the best price in the current system and where it is: other stations' prices without docking there. **Round 2 confirmed the prices are real:** Ellias Stand's own prices matched the reported best prices (Optics 1470, Synthetic Gems 1897, Superconductors 256, Vismetal 597 and others). The switch from 84301 to 81501 was a tie: both stations pay the same.
10. **The desired-items list looks nation-wide.** Esta Outpost (Eo) and Deneb Meditation (Deneb), both Itani, listed the same items in the same order, apart from one item that changed over 20 minutes. `STATION_UPDATE_DESIREDITEMS` fired about once a minute while docked. **Round 2 seemed to show a universe-wide list:** UIT Verasi Crossroads (Verasi O-7, UIT) listed the same items as the Itani stations. **Corrected 2026-12-22: the list very likely belongs to the station.** Play data shows three quite different lists that came back item for item six days later (2026-12-16 and 2026-12-22). Many stations share most of the list, which is why the first ones tested looked alike. Stored per station since 0.10.2 ([#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60)); **confirmed in game by Blair, 2026-12-27:** stations in two systems each showed their own list, matching the welcome screen.
11. **`GetStationName` answers for any ID.** `/vtrade idscan` found over 30,000 "stations" (30 systems × 256 sectors × 4 = 30,720 IDs tried), so the scan cannot tell real stations from empty slots. Real station IDs come from the seed list plus the formula in pattern 2, confirmed on docking.
12. **Phase 2: the inventory list gives IDs only.** `PlayerInventoryPairs()` yields `itemid, <number>`, not `itemid, iteminfo` as the wiki says (`second value: number`, 66 items in Verasi, 2026-12-15). Every field must be read with the `GetInventoryItem*` calls. **`GetInventoryItemType(itemid)` is the item type ID**: Mineral Scanner 859300209 (the same as pattern 4), Government-Issued Plasma Cannon 2150363876 (the same as that station's merch `itemid`), Plasma Cannon HX 3729538090 (the same as its sellable `itemtype`). Plugin 0.4.1 uses it for every item, including goods stored at other stations.
13. **Phase 2: best prices are for the whole stack (confirmed).** With 26 Silksteel in the hold, `SYSTEM_BEST_PRICE` reported 19557 at Aputik Outpost (Verasi L-15), about 752 each, while Kannik Hold paid 765 for one. Items carried one at a time matched the station's own price (pattern 9). Plugin 0.4.1 sends the stack's quantity and ingest stores the price per unit; Confirmed in the 0.4.1 recheck: 10 XiRite Alloy reported 1070, stored as 107 per unit, the same as Kannik Hold's docked price.
14. **Phase 4: the game knows the universe's best price.** `GetBestPriceInfoOfItem(itemid)` returns four values: this system's best price and location, then the whole universe's. Consumer Electronics in Jallik gave `1657, 312401, 2168, 290301`; in Divinia the system price was 2168 too, and Divinia M-14 paid exactly that on docking (3 of 3 items matched). Equal prices at two stations can switch the location, as in pattern 9. It returns `nil, nil` for items no station is reported to buy. The universe price covers the whole stack, like the system price (pattern 13): confirmed with a larger stack in 0.8.0.
15. **Phase 4: crystals only show in chat.** On a free account, ships, weapons and batteries cost crystals (`price2`); no trade good does, at any of 4 stations. Some sales pay crystals without any notice: `price2` is 0 and the sell screen shows credits only. 5 Military Research Supplies sold at Verasi E-14 paid 84,997 credits and 10 crystals; 20 more at the same station paid 337,182 and 1. Smaller goods between Verasi E-14 and C-4 paid none, and a procurement mission paid 1. Blair's guess is a hidden reward for routes nobody has used in a while. The game prints `*** 84,997c + 10<gem> added to your account.` for each payment; the gem is a picture, not the word "crystal". `GetMoney()` returns credits only; `GetCrystal()` returns the crystals.
16. **Phase 4: how payments are worded (0.8.0, Blair, 2026-12-23).** The gem is byte 128 followed by a colour reset (`\128\127o`). A mission that paid both gave, in the same second: `9816 credits added to your account.` and `2<gem> added to your account.` (`CHAT_MSG_SECTORD_MISSION`), then `9,816c + 2<gem> added to your account.` (`CHAT_MSG_SERVER`, shown in chat after `***`). Purchases give only the first two, with `deducted from your account.`; buying a ship and three parts gave four such pairs. Mining pays 1 crystal now and then while you mine, not on delivery (Blair, 2026-12-24), and the mining mission itself only credits. Destroyed bots pay 1 to 3, and a combat mission adds a bonus (`350c + 1<gem>`) every few kills, in the same second as the kill's own crystal. An accomplishment (Basic Miner I) paid 10. A mission's closing message repeats its payment inside a longer text (`Great work, ... * 70000 credits added to your account ...`) and must not be counted. The game reports no `TRANSACTION_COMPLETED` for payments in space or while docking. The mission never announces its crystals. Credits alone are told by both events when added (`28570 credits added...`, then `28,570c added...`), but only by `CHAT_MSG_SECTORD_MISSION` when deducted, and two equal deductions can come in one second (2,680 twice, Blair, 2026-12-27). A mission paid on docking while the ship is repaired gives one transaction with the difference (+50,000 and -948 as +49,052, Blair, 2026-12-28), but a payment line for each. Border skirmish kills are paid without any such line ([#71](https://github.com/bezurn004/erums-virtual-organizer/issues/71)).
17. **Phase 4: `GetStationType()` tells a capital ship from a station (0.9.0, Blair, 2026-12-27).** It returned `nil` at all 62 fixed stations tried in Itani, UIT and Grayspace systems, and `"trident"` docked in the Trident `*IDV Sharesis` in Deneb A-9. With or without the station ID the answer is the same. In the ship, `GetCurrentStationID()` gave 31064906, which does **not** follow the ID formula of pattern 2: read as one, it lands in a system that does not exist, and `GetStationName(id)` says "Unknown System C-1". `GetStationName()` without an ID gives the ship's name. It sold nothing (0 merch). So capital ships must be recognised before their ID is used ([#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42), done in 0.10.0). Only one ship was seen; whether the ID is the same on a later visit is unknown.
18. **Phase 4: `IsDynamicEconomyStation()` works.** `true` at the 3 stations in Latos (C-2, N-2, N-15) and `false` at the other 59. The Latos stations also sell far more: 262 to 270 merch entries, against 51 to 142 elsewhere.
19. **Phase 4: `GetStationName()` without an ID adds the owner and kind**, for example "Orun Mining (Axia Mining)" or "Ellias Stand (Itani Barracks)". With `GetStationFaction()` this names the faction numbers: 1 Itani, 3 UIT, 4 TPG, 5 BioCom, 6 Valent, 7 Orion, 8 Axia, 10 Tunguska, 13 Xang Xi.
20. **Phase 5: item statistics are text (0.11.1 with `/evod probe entities`, Blair, 2026-12-29).** Ships and equipment have no fields for armour, cargo, thrust, damage and so on. They are lines of `extendeddesc`, such as `Armor: 8000/8000`, `Cargo Capacity: 34 cu`, `Weapons: 1 Small, 1 Large`, `Turbo Energy: 50/sec`; an empty line separates them from the story text. For equipment `longdesc` has a line or two more (`Auto Aim: 11.5 degrees`, `Small Class Power Cell`); for ships it is the story text only. `mass` is in tonnes (4.2 = 4,200 kg) and `volume` in cu. A sixth merch type exists besides those of phase 0: `turretweapon`. Weapons and batteries have a `sortgroup` (Laser, Rocket, MiningGun, Mine, Cannon, Charge, Radar, Scanner, Battery); ships have none, apart from one (`"29.5"`), so ship groups need a list of our own.
21. **Phase 5: what an item needs is in `prereqs`.** `skills` gives the licence levels by licence number, `factionstanding` a minimum standing by faction number (`{"12":[45874]}`), `localstanding` one with the station's own faction, and `accomplishments` a mission tree (`{"mentor":3}`, `masterprospector`). `neededlevels` holds the five licence levels, with `"-"` for none. `cannotbuyreason` is present when something other than a licence is missing: 12 = a mission tree, 14 = faction standing; `usable` is then `false`. Licences are not part of `usable`: `CanUseMerchandise(info)` tells those (first value).
22. **Phase 5: item classes.** `GetInventoryItemClassType(id)`, `GetInventoryItemClassSubType(id)`: 0, 10 = trade goods, ores, premium ores and drops alike; 1, 0 = ship; 2, 0 = light weapon (also scanners and radar extenders); 2, 1 = heavy weapon; 2, 3 = engine; 2, 4 = battery; 4, 0 = storage container. So the classes separate gear from goods, but drops (scrap metal, hive parts) and ores cannot be told from trade goods by class.
23. **Phase 5: factions and standings.** `FactionName` and `FactionNameFull` map numbers to names: 1 Itani, 2 Serco, 3 UIT, 4 TPG, 5 BioCom, 6 Valent, 7 Orion, 8 Axia, 9 Corvus, 10 Tunguska, 11 Aeolus, 12 Ineubis, 13 Xang Xi, 99 Developers, 100 Hive. `GetPlayerFactionStanding(id)` is 0 to 65535; the game shows `floor(value * 2000 / 65535 - 1000)`, which `FactionToSignedFaction(value)` returns (62188 = 897, 45874 = 399). `factionfriendlyness(value)` gives the word (Admire, Neutral, Dislike, Hate). `GetFactionInfo(id)` is the description.
24. **Phase 5: licences and achievements.** `GetLicenseLevel(1..5)` = combat, light weapons, heavy weapons, trade, mining (matches the character screen); `GetSkillLevel(n)` returns the experience and what the next level needs. `GetNumAccomplishments(GetCharacterID())` counts achievements; `GetAccomplishmentType(i, charid)` gives a type and level, with which `GetAccomplishmentName`, `Title`, `Category` and `Description` work. `GetAccomplishmentLevels(i)` gives progress and the next goal.
25. **Phase 5: events of purchases and transfers.** Buying a ship: `INVENTORY_ADD` for the engine (class 2, 3, inside the ship) and the ship (class 1, `unitcost` = the price paid), `SHIP_CHANGED`, the `CHAT_MSG_SECTORD_MISSION` payment line, then `TRANSACTION_COMPLETED` with the change in credits. Selling it: `INVENTORY_REMOVE` for both, the payment lines, then `TRANSACTION_COMPLETED`. `/givemoney`: `CHAT_MSG_SECTORD` says `25000 credits successfully transferred.`, followed by the usual deduction line; there is no `TRANSACTION_COMPLETED`, and credits have changed by the next `PLAYER_UPDATE_STATS`. The receiver's name is only in `CHAT_MSG_CONFIRMATION`.
26. **Phase 5: the documented mission calls give nothing.** With 115 missions on the Mission Board at Edras G-11, `GetNumAvailableMissions()` returned 0 and `GetAvailableMissionInfo(0..2)` `nil`, before and after opening the board and 4 s after `RequestMissionList()`. `MISSIONLIST_UPDATED` fires about every 20 s, docked or not, nearly always with `nil` (sometimes 1 or 3). `GetNumCompletedMissions()` (49) works.
27. **Phase 5: missions you take can be read (Blair, 2026-12-29).** `MISSION_ADDED(itemid)` fires on accepting, `MISSION_NOTIFICATION(itemid)` when the mission writes to its log, `MISSION_REMOVED(itemid)` when it leaves the list (14 s after the payout in the test). While it runs, `GetActiveMissionInfo(1)` gives the name, item ID, log entries and goals. The payout came on docking, all in one second: goods taken, `PLAYER_UPDATE_FACTIONSTANDINGS` (Tunguska +2457 raw, "increased noticeably" in the mission log), `ENTERED_STATION`, the two payment lines (`35000 credits added...`), and credits changed by `PLAYER_UPDATE_STATS` before the `TRANSACTION_COMPLETED` that follow. `INVENTORY_REMOVE` and `INVENTORY_ADD` with `unitcost` 0 show goods the mission took and gave.
28. **Phase 5: the welcome text is readable.** The global `StationCommerceWelcomeTab` holds the Welcome tab as window parts: `iup.GetNextChild(part)` and `iup.GetNextChild(part, child)` walk through them, and a `multiline` part's `value` is its text: the station's introduction with the owner's name, and the shortage list. `GetStationChatLog()` holds arrival messages, not the story. `PDAMissionBoardTab` can be read the same way but has no missions in it.
29. **Phase 5: licence progress.** The character screen shows progress within the level: `GetSkillLevel(n)` minus the requirement of the current level (combat level 3: 11,113 - 8,500 = 2,613 of 16,250 - 8,500 = 7,750). Mining gives 4 or 5 mining experience per unit of ore.
30. **Phase 5: the Mission Board can be read from its window (Blair, 2026-12-29, Fenos Outpost).** The station's board is inside the global `StationTabPDA`. Its list has one part per mission with an icon, a name, a short description and, when the mission belongs to another station, that station's name and sector (`Odia Mining`, `Odia C-2`). A mission without a place is offered at the station you are docked at. The board shows many missions of other stations; accepting one of those plots a course to its station instead. The Category box (All, Local, General, Training, Combat, Trade, Mining, Manufacturing, Reconnaissance, Research) filters the list, so the plugin sees only the category shown. The list's own `value` and row count say nothing about the missions; count its parts. No reward or mission ID is in the list. The icon's file name gives the category (`icon_mission_combat.dds`), so it is known with All selected too. Confirmed at Corvus Hold: 99 missions read, 99 on the board.
31. **Phase 5: a ship's `desc` names its type.** `Vulture Light Fighter`, `Atlas Medium Transport (Upgraded)`, `Vulture Light Fighter - Anniversary Edition`: family, type, then an edition.

## Plugin loading

| Finding | Source | Status |
|---|---|---|
| `dofile("json.lua")` in `main.lua` loads a file from the plugin's own folder | in game | Confirmed: `/vtrade status` listed all three files as `loaded` |

## IDs and locations

| Call | What it returns | Source | Status |
|---|---|---|---|
| `GetCurrentSystemid()` | system ID: Eo = 5, Deneb = 4 | in game | Confirmed |
| `GetCurrentSectorid()` | sector ID: Eo L-4 = 1084, Deneb K-5 = 843 | in game | Confirmed |
| `SplitSectorID(sectorid)` | `systemid, h, v`; `h` is the column (12 = L), `v` the row, both from 1 | in game | Confirmed (Eo L-4: 5, 12, 4; Deneb K-5: 4, 11, 5) |
| `GetSystemID(sectorid)` | the system ID (Eo L-4 gave 5, which is right) | in game | Confirmed |
| `LocationStr(sectorid)` | long name: `"Eo System, Sector L-4"` | in game | Confirmed (format differs from the wiki's example) |
| `ShortLocationStr(sectorid)` | `"Eo L-4"`, `"Deneb K-5"`: the format the UI should show | in game | Confirmed. Our own label (system name + column letter + row) matches it exactly. |
| `AbbrLocationStr(sectorid)` | `"Eo L4"`, `"Den K5"` | in game | Confirmed |
| `SystemNames` | `SystemNames[5]` = `"Eo"`; the wiki says it also maps names back to IDs | in game | Confirmed for ID → name |
| `GetCurrentStationID()` | station ID: Esta Outpost 277505, Deneb Meditation 215809 | in game | Confirmed |
| `GetSectorIDOfStation(stationid)` | the station's sector ID | in game | Confirmed |
| `GetStationName(stationid)` | `"Esta Outpost"`, `"Deneb Meditation"` | in game | Confirmed for the current station. Returns a name for any ID, real or not (pattern 11), so it cannot find stations. |
| `GetStationFaction(stationid)` | 1 for Itani stations, 3 for UIT Verasi Crossroads | in game | Confirmed for Itani and UIT |
| `GetCurrentStationType()` | 0 at both stations, although the seed list calls Deneb Meditation a Research station | in game | Not useful for station type so far |
| `GetStationLocation(stationid)` | the same station ID back | in game | Not useful |
| Sector ID formula | `(systemid - 1) * 256 + (v - 1) * 16 + h` | in game | Confirmed in 3 systems (Eo, Deneb, Verasi) |
| Station ID formula | `sectorid * 256 + n` | in game | Confirmed at 4 stations, all with `n` = 1 |
| Best-price location formula | `sectorid * 100 + n` | in game | Confirmed for 3 stations (84301, 81501, 369501) |

## Market

| Call | What it returns | Source | Status |
|---|---|---|---|
| `GetNumStationMerch()` | items for sale: 69 at Esta Outpost, 72 at Deneb Meditation, including ships and weapons | in game | Confirmed |
| `GetStationMerchInfo(i)` | table with `name, price, price2, itemid, itemtype, type, sortgroup, volume, mass, locallyproduced, desc, longdesc, extendeddesc, icon, meshfile, meshname, neededlevels, prereqs, usable, iapRequired...` | in game | Confirmed. `name` is there. `icon` is in the field list. `neededlevels` and `sortgroup` are missing for some items. Indexes 1 to n return all n items; 0 and n+1 return `nil`. |
| Merch `price` | per-unit price the station charges (`buy_price`) | in game | Confirmed |
| Merch `type` | `"commodities"`, `"ship"`, `"lightweapon"`, `"heavyweapon"`, `"battery"` | in game | Confirmed. Trading needs only `type == "commodities"`. |
| Merch `sortgroup` | `"ore"` for ores, `nil` for other commodities, a weapon group for weapons | in game | Confirmed |
| Merch `itemid` | item **type** ID, the same at every station (NanoFeed 1119407124, Ultra Charge Power Cell 3301744742) | in game | Confirmed |
| `GetStationMerchPriceByID(itemid)` | price of an item the station sells | wiki | Not tested yet |
| `StationSellableInventoryPairs()` | iterator: `inventory id, info` for your items in the ship **and** stored at this station | in game | Confirmed. 30 items both times. |
| Sellable `info` fields | `name, price, price2, itemid, itemtype, unitcost, type, locallyproduced, is_ammorepair, desc, longdesc, icon, neededlevels, prereqs, iapRequired...` | in game | Confirmed |
| Sellable `info.price` | per-unit price the station pays (`sell_price`); Synthetic Hydrocarbons, quantity 2, showed 25, the same as for one unit | in game | Confirmed |
| `GetStationSellableInventoryPriceByID(itemid, qty)` | `sell value for qty, price paid per unit` | in game | Confirmed (pattern 6) |
| Sellable `info.itemtype` | the merch item type ID | in game | Confirmed: the link from inventory ID to item type (pattern 4) |
| Sellable `info.unitcost`, `GetInventoryItemUnitCost(id)` | price paid per unit | in game | Confirmed, both equal |
| `GetInventoryItemLocation(itemid)` | 0 when in the ship; the station ID when stored | in game | Confirmed |
| `GetNumStationDesiredItems()`, `GetStationDesiredItem(i)` | 10 items; names only, no item ID | in game | Confirmed. Similar at many stations, but each station has its own list (pattern 10). Match by name to the commodity list. |
| `GetBestPriceInfoOfItem(itemid)` | `price, location` of the best place in this system to sell an item carried in the ship | in game | Confirmed. Returns `nil` for items stored at a station rather than carried, and for items no station buys. |
| `GetBestPriceInfoOfItem(itemid)`, values 3 and 4 | the best `price, location` in the whole universe | in game | Confirmed 2026-12-22 (pattern 14). For the whole stack, like the system price: matched on docking with more than one unit (0.8.0). |
| Merch `price2` | price in crystals | in game | Confirmed. Ships, weapons and batteries only; 0 for every trade good at 4 stations (pattern 15). |
| Sellable `price2` | | in game | 0 for every item, also for goods whose sale paid crystals (pattern 15). Not useful. |
| `GetCrystal()` | the player's crystals (84 in the test) | in game | Confirmed 2026-12-23 (0.8.0). `_G` cannot be read in the game. |
| Reading chat | `CHAT_MSG_...` events, one per kind of message; the text is in `.msg` of the first argument | in game | Confirmed (0.8.0). `CHAT_MSG_SECTORD_MISSION` tells credits and crystals on separate lines, `CHAT_MSG_SERVER` tells additions once more on one line (pattern 16). There is no call for past chat. |
| Whether the player subscribes | | wiki: no such call listed | Unknown; same search as the crystal balance. Not needed so far. |
| Merch item IDs vs inventory item IDs | different kinds of ID (pattern 4) | in game | Confirmed different; linked by sellable `itemtype` |

## Events

From the `/vtrade events save` output in Deneb, 2026-12-14.

| Event | Arguments | Source | Status |
|---|---|---|---|
| `ENTERING_STATION` | none | in game | Fires just before `ENTERED_STATION` |
| `ENTERED_STATION` | none | in game | Confirmed. The market is ready when it fires (118 merch items at Ellias Stand), so no delay is needed. |
| `LEAVING_STATION` | none | in game | Confirmed |
| `STATION_UPDATE_PRICE` | none | in game | Fired once, right after a purchase. Re-read the market when it fires. |
| `STATION_UPDATE_DESIREDITEMS` | none | in game | Fires about once a minute while docked |
| `SYSTEM_BEST_PRICE` | `inventory itemid, price, location` (`sectorid * 100 + n`) | in game | Confirmed. Pattern 9. |
| `TRANSACTION_COMPLETED` | a counter only | in game | Confirmed. Also fires with no change in credits (on docking, after price updates). Pattern 8. |
| `TRANSACTION_FAILED` | | | Not seen |
| `INVENTORY_ADD` | inventory itemid of the new item (183, 184, 188) | in game | Confirmed. Fires just before `TRANSACTION_COMPLETED` when buying a new stack. |
| `INVENTORY_REMOVE` | inventory itemid (183, 188) | in game | Confirmed. Fires just before `TRANSACTION_COMPLETED` when the last of a stack is sold. |
| `INVENTORY_UPDATE` | inventory itemid (188 after a partial sale; 108, the ship) | in game | Confirmed. Fires on a partial sale (quantity drops) and for ship changes while flying or docking. |
| `INVENTORY_RECEIVED` | | | Not seen |
| `SECTOR_CHANGED` | the new sector ID (813, 797) | in game | Confirmed. The plugin must remember the previous sector itself to record the jump. |
| `SHIP_CHANGED` | | | Not seen |
| `PLAYER_ENTERED_GAME` | | plugin (TargetTools) | Works (skeleton, 2026-12-12) |

## Networking (`TCPSocket`)

From the wiki's [TCPSocket](https://www.vo-wiki.com/racecar2/index.php/TCPSocket) page:

- `TCPSocket()` makes a socket. `Connect(host, port)` is non-blocking and returns `1, nil` or `nil, "error"`. The write handler runs when the connect finishes, whether it worked or not; `GetSocketError()` then tells which.
- `Send(str)` may send only part of the string and returns the number of bytes sent.
- `Recv()` returns all available data, or `nil, errno` on an error.
- The wiki lists **no method to close a socket**. In game, `Disconnect()` works.

| Finding | Source | Status |
|---|---|---|
| One line reaches a listener on `127.0.0.1:47700` and the reply comes back | in game | Confirmed: the listener logged the `hello` line and sent an ack |
| The same works when the port is published from a Docker container | in game | Confirmed: the container saw the connection from 172.17.0.1 |
| The plugin closes the connection after the reply | in game | Confirmed by the listener's `closed` line |
| Close method | in game | Confirmed: `Disconnect()` |
| No listener running | in game | No error is reported: the connect never finishes, and the plugin's own 5 s timeout ends the attempt. The real client must use its own timeout too. |

## Files and storage

| Finding | Source | Status |
|---|---|---|
| `gkini` entries are capped at about 767 characters | earlier research | Known |
| `SaveSystemNotes(text, id)` writes `settings/<character>/system<id>notes.txt`; `LoadSystemNotes(id)` reads it | in game | Confirmed |
| `SaveSystemNotes` accepts an ID that is not a real system (`4770`, `4771`) | in game | Confirmed |
| Largest text that survives a game restart | in game | At least 8 MB: 8,388,664 bytes passed the checksum after a restart |
| Time to write and read a large file | in game | 4 MB and 8 MB both reported 0.00 s and no visible pause. `os.clock()` may be too coarse to measure it, but it is fast enough. |

## Other

| Finding | Source | Status |
|---|---|---|
| `os.time()` is available | in game | Confirmed: Unix seconds (1797220379) |
| `Timer()` with `SetTimeout(ms, fn)` | in game | Confirmed: the dump on docking (1 s delay) and the ping timeout work |
| `print()` text takes the colour of `\127RRGGBB` (hex) until the next code; without one, a line can take the colour of the chat line before it | in game (0.7.1); also used by Neoloader, TargetTools and Trade Assistant 2 | Confirmed: white lines and coloured highlights stay readable in busy chat ([phase-4-testing.md](epics/core/phase-4-testing.md#colours-in-command-output-071)) |

## Test log

| Date | Plugin version | What was tested | Result |
|---|---|---|---|
| 2026-12-14 | 0.2.0 | Phase 0 round 1: tests 1–7 in Eo and Deneb | All passed. Findings above. |
| 2026-12-14 | 0.2.1 | Phase 0 round 2: tests 8–13 in Deneb and Verasi | 8, 9, 10, 12, 13 passed. 11 (`idscan`) showed `GetStationName` answers for any ID (pattern 11). |
| 2026-12-14 | 0.3.0 | Phase 1: tests 1–8 in [phase-1-testing.md](epics/core/phase-1-testing.md), Verasi, with the Docker back end on Windows | All passed. No seed ID warnings. The back end closing a connection shows up as `Recv()` returning `nil` with error 0. |
| 2026-12-15 | 0.4.0 | Phase 2: tests 1–7 in [phase-2-testing.md](epics/core/phase-2-testing.md), Verasi | Trades, stockpile, routes and restarts passed. Found patterns 12 and 13; fixed in 0.4.1. |
| 2026-12-15 | 0.4.1 | Phase 2 recheck A and B, Verasi | Item types read for stored goods; best price for a stack of 10 confirmed as the stack total and stored per unit. Phase 2 complete. |
| 2026-12-22 | 0.7.1 (`/evod probe`) | Phase 4 probe: [phase-4-testing.md](epics/core/phase-4-testing.md#probe-best-prices-and-crystal-prices-before-building-39-and-41), Jallik, Divinia, Edras and Verasi, free account | Universe best price confirmed (pattern 14). Crystals show only in chat (pattern 15). The account check failed on `_G`; fixed in 0.8.0. |
| 2026-12-23 | 0.8.0 | [Universe prices and crystals](epics/core/phase-4-testing.md#universe-prices-and-crystals-080), Verasi and Jallik | Universe price confirmed for stacks of 2; `GetCrystal()` found. Credits were taken for crystals and payments counted twice; fixed in 0.8.1 with the wording in pattern 16. |
| 2026-12-24 | 0.8.0 (the back end was 0.8.1) | [Recheck](epics/core/phase-4-testing.md#recheck-crystals-in-the-ledger-081), Jallik | The game still ran plugin 0.8.0, which explains every wrong row. The recorded lines, replayed through 0.8.2, give one row per payment and match `GetCrystal()` (84, then 78 after the purchases). Kill, mining, accomplishment and combat bonus wording added to pattern 16. |
| 2026-12-24 | 0.8.2 | [Recheck](epics/core/phase-4-testing.md#recheck-crystals-in-the-ledger-082), Jallik and Verasi | `GetCrystal()` was 123, as predicted from the recorded payments, and 124 after a payment with 1 crystal. During the free-access period ("Veteran's Day", around Christmas) `price2` is 0 for every item and nothing pays crystals. Purchases still to check: [#64](https://github.com/bezurn004/erums-virtual-organizer/issues/64). |
| 2026-12-29 | 0.11.1 (`/evod probe entities`) | [Phase 5 probe](epics/core/phase-5-testing.md), Eo J-11, Pelatus O-15 and Edras G-11 | Items, factions, licences and achievements read (patterns 20 to 24); events of a ship purchase and `/givemoney` (pattern 25). No missions (pattern 26). |
| 2026-12-29 | 0.11.1 (`/evod probe missions`) | [Recheck 2](epics/core/phase-5-testing.md#recheck-2-the-mission-board-itself), Edras G-11 to Odia H-6 | A mission from start to payout (pattern 27), the welcome text (28) and licence progress (29). The Mission Board's own list still not found. |
