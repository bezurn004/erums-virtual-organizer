# Spec: entity data (ships, equipment, factions, character)

- **Epic:** [Core](../epics/core/README.md)
- **Components:** plugin, protocol, back end (database, API), web UI
- **Roadmap:** Core [Phase 5](../epics/core/phase-5.md), steps 2 to 4
- **Status:** Character and factions (0.12.0), the data of ships and equipment (0.13.0) the pages (0.14.0) and missions (0.16.0) are built

## Goal

Store what the game shows about ships, equipment and factions, and what your character may use, so each can have its own page and later features (station pages, safe routes, ledger categories) can use the data. All of it comes from the game while docked, with no typing.

What the game gives is in [api-findings.md](../api-findings.md#summary-of-patterns), patterns 20 to 26.

## Messages (protocol v4)

Three new types, sent as `"v": 4`. Older servers refuse them, so the version goes up; every other message keeps its version.

| `type` | When | Payload |
|---|---|---|
| `item_details` | After docking, for item types not yet sent since the plugin loaded | See [protocol v4](../protocol.md#protocol-v4-character-ships-and-equipment-phase-5) (built in 0.13.0) |
| `station_info` | Once per docking, and on logging in docked (0.14.0); fixed stations only | As above. Missions get a message of their own, see [Missions](#missions) |
| `character` | Entering the game and docking, when something changed since the last one | See [protocol v4](../protocol.md#protocol-v4-character-ships-and-equipment-phase-5) (built in 0.12.0) |

- **Why the texts are separate:** a station sells about 100 ships and components, and their descriptions come to roughly 100 kB. Sending them once per session keeps each docking small.
- `kind` is the game's merch type (`ship`, `lightweapon`, `heavyweapon`, `turretweapon`, `battery`). Trade goods and ores are sent in `item_details` too, for their descriptions.
- `standing` is the game's raw number (0 to 65535). The API and pages show the number the game shows (-1000 to 1000) and its word.
- `hello` gains `factions`: number, names and description, as it already does for systems.

## Tables

| Table | Key | Holds |
|---|---|---|
| `gear` | `item_type_id` | Ships and equipment: name, kind, `sortgroup`, the game's texts, volume, mass, first and last seen |
| `gear_offers` | `station_id`, `item_type_id`, `observed_at` | Price, crystal price, licence levels and other requirements at that station. A new row only when one of them changes; `last_seen_at` moves otherwise. `gone_at` is set when the station no longer sells it |
| `gear_prices` | `station_id`, `item_type_id`, `char`, `observed_at` | What each character was charged, with their standing with the station's faction then and the game's reason for a refusal. A new row when one of them changes (0.15.0, [#78](https://github.com/bezurn004/erums-virtual-organizer/issues/78)) |
| `factions` | `faction_id` | Short name, full name, description |
| `character_licences` | `char`, `licence`, `observed_at` | Level, experience, and the experience the current and the next level take |
| `character_standings` | `char`, `faction_id`, `observed_at` | Raw standing and the game's word for it |
| `character_achievements` | `char`, `type` | Level, name, title, category, progress, goal; the latest only |
| `missions` | `mission_id`; one per `station_id`, `place` and `name` | Type, first and last seen (0.16.0) |
| `mission_offers` | `mission_id`, `description`, `char` | First and last seen, the board it was read from, and `gone_at` once a full board no longer has it |

- **One table for ships and equipment:** they have the same fields in the game, so two tables would repeat every query. `kind` tells them apart, and each kind still gets its own page.
- `commodities` stays as it is and gains a `description`.
- **Requirements belong to the offer, not the item.** The Atlas MkII sold at Pelatus O-15 asks for standing with Ineubis, the owner of that station, so another station probably asks for its own faction. To check with a second station's data.
- **Prices belong to a character.** Whether standing changes them is not known yet; `gear_prices` is there to find out. Pages show the chosen character's newest price at a station, else the newest of anyone, marked "other character".
- **A mission counts as missing** until the game says otherwise (Blair, [#80](https://github.com/bezurn004/erums-virtual-organizer/issues/80)): `cannot_buy_reason` 0 means it is done, 12 that it is not. The newest answer for an item holds at every station that sells it.
- **A station's faction** is the number the game gave when you docked there, else the seed list's name.
- **Licences and standings keep their history:** one row per change is little data, and it lets the ledger and the Missions epic show what a mission did.
- When the newest `station_info` of a station leaves out an item, the station no longer sells it.

### Statistics

The game gives lines of text (`Cargo Capacity: 34 cu`). The API gives each as a label, a number, a unit and the original text, in the game's order. A line it cannot read as a number keeps its text, so a new or odd line is shown rather than lost. The texts are stored as they are and read when asked for (`evo/gear.py`), so the parser can be corrected without touching stored data or the plugin.

### Ship class and type

Each ship has two labels (Blair, 2026-12-29):

- **Type** is the game's own wording, read from the short description: `Vulture Light Fighter` gives family Vulture and type Light Fighter; `(Upgraded)` and `- Anniversary Edition` are kept as the edition.
- **Class** is the broad answer to "what do I use it for" (Blair): Fighter, Assault, General or Hauler. Fighter and Assault were one class, Combat, until 2026-12-30.

The class is worked out from the ship's licences and statistics by the [rules below](#class-rules), in `evo/ships.py`. Nothing is stored, so a changed rule applies to every ship at once. The equations Blair collected come first, as they are where the rules started.

#### Classification Equation Rules
To classify ships in Vendetta Online into Combat, General Purpose, and Hauler, the clearest approach is combining hard constraints (port counts and cargo floors) with normalized physics ratios rather than raw top speeds alone. [1] (https://www.vendetta-online.com/x/msgboard/16/35916), [2] (https://vo-wiki.com/w/index.php?title=EC&mobileaction=toggle_view_desktop)

##### 1. Core Metrics & Equations

In Vendetta Online, a ship's handling and combat viability depend on thrust-to-mass and torque-to-mass ratios, while firepower depends on port geometry. [1] (https://www.vendetta-online.com/x/msgboard/16/35916), [2] (https://vo-wiki.com/w/index.php?title=EC&mobileaction=toggle_view_desktop)
• Linear Acceleration (\(A\)): Raw max speed (\(65\text{–}80\text{ m/s}\)) and turbo speed (\(180\text{–}235\text{ m/s}\)) cluster tightly across light and medium hulls, so acceleration defines true agility:
\(A=\frac{\text{Thrust\ (or\ Turbo\ Thrust)}}{\text{Dry\ Mass}+\text{Cargo\ Mass}+\text{Equipment\ Mass}}\)
(Note: On the Vendetta Online Wiki, this is often tracked inversely as the Mass/Thrust Ratio; lower mass-to-thrust equals higher combat agility).
• Rotational Agility (\(R\)): Determines how quickly a ship tracks targets in dogfights:
\(R=\frac{\text{Spin\ Torque}}{\text{Total\ Mass}}\)
• Effective Weapon Score (\(W\)): Large ports mount heavy missiles, railguns, and mining beams, whereas small ports mount primary dogfighting energy/plasma weapons. A simple weighting separates interceptors from bombers/armed freighters:
\(W=(1.0\times \text{Small\ Ports})+(1.5\times \text{Large\ Ports})+(1.2\times \text{Turrets})\)
• Cargo Efficiency Ratio (\(C_{\text{ratio}}\)): Compares cargo volume (\(\text{cu}\)) against baseline hull mass (\(\text{kg}\)) to spot dedicated transports: [1] (https://vo-wiki.com/wiki/Ships), [2] (https://vo-wiki.com/w/index.php?title=EC&mobileaction=toggle_view_desktop)
\(C_{\text{ratio}}=\frac{\text{Cargo\ Capacity\ (cu)}}{\text{Dry\ Mass\ (kg)}/1000}\)

##### 2. Classification Thresholds & Constraints

Using those equations, you can separate almost every ship variant in the game (excluding capital ships like the Trident and Goliath) into three tiers:

Category	Cargo Capacity (\(\text{cu}\))	Weapon Score (\(W\)) & Ports	Movement & Agility Constraints	Representative Ships
Combat	\(0\text{–}16\text{ cu}\) (Hard cap; trading is impractical)	\(W \ge 2.0\) (Typically \(2\text{–}4\) Small ports, or specialized Large ports with high spin)	High Acceleration & Spin: Turbo \(\ge 200\text{ m/s}\); dry Mass/Thrust \(\le 18\text{ kg/N}\); high Spin Torque/Mass.	Centurion, Vulture, Valkyrie, Prometheus, Hornet, Raptor
General Purpose	\(18\text{–}45\text{ cu}\) (Enough for light trade runs or mining)	\(W \ge 2.5\) (Usually mixes Small + Large ports, e.g., \(2\text{S} + 1\text{L}\) or \(3\text{S} + 2\text{L}\))	Moderate Agility: Turbo \(185\text{–}210\text{ m/s}\); dry Mass/Thrust \(18\text{–}26\text{ kg/N}\); noticeable slowdown when fully loaded.	Revenant, Warthog, Marauder, Ragnarok, Wraith
Hauler	\(\ge 40\text{ cu}\) (Scaling up to \(120\text{–}200+\text{ cu}\) on heavy variants)	\(W \le 4.0\) with low Spin Torque (Ports are defensive or for mining beams)	Low Agility: Turbo \(\le 195\text{ m/s}\); dry Mass/Thrust \(> 25\text{ kg/N}\); low Spin Torque/Mass; \(C_{\text{ratio}} > 3.5\).	Atlas, Centaur, Behemoth, EC-101 Type B

2. Classification Thresholds & ConstraintsExport to Sheets

3. Edge-Case Tie-Breakers

Because several Vendetta Online ships blur roles depending on their sub-variant (e.g., Miner, Assault, Cargo Transport, or XC), apply three tie-breaker rules when building a classifier or script:
1. The "Large Port + Low Spin" Rule (Ragnarok vs. Behemoth): Both carry heavy cargo and large ports, so Spin Torque and Small Port count separate them. If a heavy hull has \(\ge 3\) Small ports (like the Ragnarok), classify it as General Purpose / Heavy Gunship; if it relies almost entirely on Large ports with sluggish turn rates (like the Behemoth or Centaur), classify it as a Hauler.
2. The "40 cu Overlap" Rule (Marauder vs. Atlas): Both sit near the \(40\text{–}50\text{ cu}\) mark. Use Turbo Speed and Spin Torque as the tie-breaker—the Marauder retains fighter-like turbo speeds and agility for smuggling/piracy, keeping it in General Purpose, whereas the Atlas sacrifices speed and turn rate for hull durability and cargo efficiency, putting it in Hauler.
3. Loaded vs. Unloaded Mass: Always evaluate movement equations at 50% to 100% cargo load (assuming standard \(1\text{ cu} \approx 500\text{–}1000\text{ kg}\) depending on ore/trade good). Combat ships barely change handling at full cargo, whereas Haulers suffer steep drops in linear acceleration. [1] (https://vo-wiki.com/wiki/Ships)
If you are building a spreadsheet, database, or Lua plugin for this, I can help you:
Write a classification function in Lua or Python using these exact thresholdsPull the specific dry mass, thrust, and cargo stats for individual ship variants to test the formula


#### Class rules

Built in 0.14.0 from the proposal of 2026-12-30, open to Blair's corrections.

The thresholds above were tried on the 72 ships of the wiki's table, all three conditions of a class together. With normal thrust, 49 of 72 ships fit no class; with turbo thrust, 42. Among them are the basic Vulture, every Hornet and every Centaur. The main reasons: the conditions leave gaps between the classes (cargo 17 cu, or a Vulture at 22 kg/N), and one cargo ratio cannot serve both a 4 t and a 30 t hull.

What separates the ships better is the licences they ask for, which the game's designers chose and EVO already stores. Fighting ships ask for combat and weapon licences, transports for trade or mining. **Combat share** = combat + light + heavy weapon levels, divided by all five levels.

The first rule that fits decides:

| # | Rule | Class |
|---|---|---|
| 1 | EC family | General |
| 2 | Asks for a mining licence, and holds 15 cu or more | Hauler |
| 3 | Combat share 0.9 or more, or holds less than 15 cu; mass up to 5,200 kg | Fighter |
| 4 | The same, but heavier | Assault |
| 5 | Holds 30 cu or more, and spin torque is below 1.33 Nm per tonne | Hauler |
| 6 | Anything else | General |

On the wiki's table this gives:

- **Fighter (22):** every Centurion, Vulture, Valkyrie and Raptor, and the Corvus Greyhound.
- **Assault (16):** every Warthog except the Mineral Extractor, and every Hornet, Ragnarok and Prometheus.
- **General (18):** every EC, Revenant and Marauder except the Mineral Marauder, and the Guardian Wraith.
- **Hauler (16):** every Atlas, Centaur and Behemoth, the Mineral Marauder and the Warthog Mineral Extractor.

Limits of this test:

- The cut-offs were chosen on the same 72 ships, so the match shows that the rules are consistent, not that they are right for new ships.
- Two cut-offs are tight: mass (heaviest Fighter 5,000 kg, lightest Assault 5,300 kg) and spin per tonne (Marauder Rev B 1.35, Atlas X 1.30).
- The wiki's numbers differ a little from the game's (Valkyrie Rune: 2,900 kg there, 3,000 kg in game). EVO will use the game's.

A ship within 5% of the mass or spin cut-off that decided its class is marked "borderline". The ship's page says what decided. `db-batch/seed/ship_class_overrides.csv` (`name,class`) puts a ship in a class by hand and always wins; a change takes effect after `docker compose up -d --build`.

**Fight score:** the equations suit ranking better than sorting into classes. Each ship gets 0 to 100: its average percentile among the ships EVO has recorded, for acceleration, spin per tonne, turbo speed, weapon score and armour. No unit or threshold has to be chosen, but the score moves a little as new ships are found. There is no haul score: adding acceleration to cargo space ranked the Marauder above the Behemoth XC, so the cargo column answers that better.

**To confirm:** Blair's written rule, "any ship marked for transport", would make Marauder (`Advanced Transport`) and Revenant (`Assault/Transport`) Haulers. They stay General here, as in the first table.

### Which ships are still missing

A seed list of ship names, `db-batch/seed/expected_ships.csv` (name, maker), is compared with `gear`. The Ships page lists the ones not seen yet, with the maker as a hint (`GET /ships/to-find`). A ship ticks itself off the first time any character docks where it is sold. The wiki gives names and hints only, never statistics. A ship the game shows that is not on the list is simply added. Names are compared by their words, in any order. [ship-checklist.md](../ship-checklist.md) is the list's source.

### Missions

Built in 0.16.0. The plugin reads the Mission Board's window (pattern 30 in the [findings](../api-findings.md)) and sends each row's name, description, icon and place.

- **When it is read:** the game fills the board when the player opens it. While you are docked at a fixed station the plugin looks every 3 seconds, uses a list once it reads the same twice, and sends it when it changed. The number in the board's own "Missions Available" label is not used: the plugin read 8 there for lists of 3 to 75 missions. The same category goes out at most once a minute, because skirmishes come and go all the time. Right after docking, a list equal to the last station's is ignored: the window may still hold it.
- **A mission is a name at a station.** Its description carries the amounts and targets ("Offering 350/cu"), so each text is one offer of that mission. When a mining contract pays more, the old offer moves to "Earlier offers". Countdowns such as `(59:52)` are left out.
- **A mission belongs to the station that offers it,** not to the station where the board was read. A place is matched to `stations` by its sector and name. A place EVO does not know is kept as text.
- **No place** means the docked station, as long as no other station's mission came before it on the board. After those come races and convoys without a place; they get no station, and neither do Escort and the races on a filtered board. This follows the order seen at Corvus Hold and is a guess for other boards.
- **When an offer is gone:** a board that lists a mission lists all its offers, so an offer missing there has ended. That a whole mission is gone only a board read with All can tell, because the category filter hides missions. Both hold only for the same character and for what that station's board showed before: at Dau L-10 and Dau G-2, ten minutes apart, the boards listed largely different convoys (Blair, 2026-12-30).
- **Convoys and battles** (Escort, the skirmishes, border engagements) also count as finished when no board showed them for 24 hours, because you may never return to the board that did. The limit is a guess: at Dau L-10 convoys were offered for between 4 minutes and over 13 hours.
- **Offers are kept per character,** because boards may differ between characters. Missions of all characters are listed together.
- **Type** is the game's category, from the icon (`icon_mission_combat.dds`): combat, general, manufacturing, mining, research, trade, training or clandestine at Corvus Hold. EVO's own classes on top of it belong to the [Missions epic](../epics/missions/README.md), S0.
- **Not known yet:** how the Clandestine icon relates to the board's categories, and which missions of other stations a board shows.

### Filling gaps from the wiki

Not needed for now: the game itself gives every description and statistic of what a station sells. Ships and components no visited station sells stay unknown until one does; the wiki only supplies the names to look for.

## API

| Endpoint | Returns |
|---|---|
| `GET /gear?kind=&q=&station_id=` | Ships and equipment, with the cheapest known station |
| `GET /gear/{item_type_id}` | Everything about one: statistics, story, where sold, price, requirements, and whether your character meets them |
| `GET /ships/to-find` | Expected ships no visited station sells |
| `GET /goods`, `GET /goods/{item_type_id}` | Trade goods and ores with the best prices known; one with its description and each station's prices |
| `GET /missions`, `GET /missions/{id}` | Missions with the station that offers each; one with every text it was offered with |
| `GET /factions`, `GET /factions/{id}` | Factions with your standing; one with its stations |
| `GET /character?char=` | Licences, standings and achievements |

## Pages

One page each for a ship or component, a trade good or ore, a faction, and your character. Item and faction names link to them; one item is at `#/item?id=`, whatever its kind. A ship's or component's page shows:

1. Name, type, class and short description.
2. Statistics as a table.
3. What it needs, with a mark for what your character already has.
4. Where it is sold: price, crystals, station, distance and age.
5. The story text.

## Build order

One pull request each:

1. **Character and factions:** `character` message, tables, API and page. Smallest, and it settles protocol v4. Built in 0.12.0.
2. **Ships and equipment:** `item_details`, `station_info`, tables and API. Built in 0.13.0. Mission trees an item needs are shown by the game's internal name.
3. **Pages** for ships, equipment, trade goods and ores. Built in 0.14.0.
4. **Missions**, read from the Mission Board's window. Built in 0.16.0.

`-s` (safe routes) is built in 0.17.0 ([in-game commands](in-game-commands.md#flags-shared-by-routes-here-and-best)); so are the ledger categories in 0.18.0 ([in-game commands](in-game-commands.md#evo-ledger)).

## Acceptance checks

- After docking, every ship and component on sale is stored with its price, statistics and requirements, and matches what the game shows.
- Docking again without changes adds no rows.
- Licence levels and standings on the character page equal those on the game's character screen.
- A statistic in an unknown format is shown as text.
- An older plugin keeps working with the new back end.

## Open questions

1. **Which ship goes in which class:** answered below, and built as the [class rules](#class-rules). Still open: Marauder and Revenant, General or Hauler.
    The initial mapping of types to class types looks good. I am thinking of splitting up combat into two different classes. Fighter and Assault. Fighters are quick and nimble combat vessels that typically have a high speed, lower mass, and low cargo. Assault ships are more heavily armored, heavier, generally slower in top speed, lower mass to thrust ration. General ships are ones in the EC class and lower license levels, needing no special faction ratings. Haulers are any ship marked for transport or mining, except for the EC classes, and should have at least 15 cu of space for transporting cargo. Their combat characteristics should be lower than the median for similiar license levels in their respective field.
    
    See the **Classification Equation Rules** on how we could quantify a ship's fighting and cargo carrying capacity so we can create metric's that help us decide which class a specific ship model should be assigned.

2. **Safe routes (`-s`):** below which standing do stations refuse docking or shoot? The game gives the standing, not the rule. Answered below, and built in 0.17.0.
    A character faction rating of -600 or lower is considered kill on sight by the NPC's of that faction and docking at those station types is not permitted. At -599 and above the NPC and docking process is normal
3. **Other characters' data:** each character has its own licences and standings. Pages follow the character chosen in the web UI, as the filters do.
    Yes, user's will have multiple characters, even if they run the repository locally, so the data should tie into the character. During the Users epic we will create mechanisms for a user to switch their active character.
