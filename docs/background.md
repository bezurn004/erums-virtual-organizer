# Background: lessons from the spreadsheet prototype

A Google Sheets prototype was built and used for about 800 price observations across 14 Itani stations. It is now **deprecated**. Its data is not trusted for import (see [decision 0004](decisions/0004-spreadsheet-data.md)). It taught us the following.

## How VO prices behave (observed)

- **Each commodity mostly has two prices.** A station that *produces* an item sells it cheaply. A station that does not produce it pays a much higher price, often 2–3 times as much. Example: Optics sold for 750 at Itani research stations and fetched about 1,460–1,470 at Armand's Dilligence and Armand's Reward (Itan capitols).
- **Station type predicts what a station produces.** In the sample, research stations (Omata Meditation, Ramarak Monitoring, Oan Research, Tellus Research) sold Optics, Gyroscopes, Amplification Modules, Superconductors and Synthetic Gems cheaply. The "producer map" (which station makes what) is therefore a key derived dataset.
- **Common raw ores have nearly flat prices** across stations (Aquean, Carbonic), so they are poor trade goods.
- **Selling drives a station's price down**, and it recovers over time. The rate is unknown; measuring it is a goal.
- **The "reserves running low" list in a station's welcome message was nearly identical at every Itani station sampled** (Doppler Array, Military Research Supplies, Surveillance Equipment and Xang Xi Advanced Robotics appeared at all 14). Plugin data later showed clearly different lists elsewhere, so it very likely belongs to the station ([api-findings](api-findings.md#summary-of-patterns), pattern 10).
- Example good routes for a 26 cu hold, from single observations:
  - Amplification Module, 155 → 569, about 10,800 profit per hold
  - Silksteel, 296 → 794, about 12,900 per hold
  - Optics, 750 → about 1,465, about 18,500 per hold

## What the game shows the player

- **Prices the station charges** (its sell list) are visible when docked.
- **What a station pays for an item** is only shown for items you own: in your cargo or stored at that station. Players carried one unit each of many 1 cu goods to "probe" sale prices.
- The **jettison screen** shows the best sale price *in the current system* for items in your hold.

## Why the spreadsheet was abandoned

- Manual entry caused errors:
  - timestamps with no date
  - typos in commodity names
  - cut-and-paste that silently broke hidden helper formulas in 49 rows
- A grid limits views. History charts, maps and multi-stop route planning were impractical.
- Google Sheets import dropped all range-based dropdowns, which was a sign of the platform's limits.

The price-naming convention carried forward from the prototype is recorded in [decision 0003](decisions/0003-price-naming.md). Station identity is covered by [decision 0006](decisions/0006-game-ids-as-keys.md).
