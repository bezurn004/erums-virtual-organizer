# Phase 4 tests: shared filters in game

These steps check the last part of the shared filters ([#16](https://github.com/bezurn004/erums-virtual-organizer/issues/16), [core epic, Phase 4](phase-4.md)) on your PC: the in-game `/evo filters` and `/evo set <filter>` commands and the Filters section in the plugin's window, all in version 0.7.0. The web UI's Filters line was tested with its own pull request; here it only checks that game and browser see the same filters.

Write what you see under each test (tick the box, add notes or screenshots). Commands are for PowerShell, run in the repository folder. If something does not start, see [Troubleshooting](../../user-guide.md#4-troubleshooting) in the user guide.

## Before you start

1. Start **Docker Desktop**.
2. Get this pull request's code: `git fetch origin`, then check out the pull request's branch and `git pull`.
3. Rebuild and start the back end. Your data is kept.
   ```
   docker compose up -d --build
   ```
4. Open http://127.0.0.1:8000/health. **Expect:** `"version": "0.7.0"`.
5. Copy the whole `plugins/EVO` folder into the game's `plugins` folder again, then start the game or type `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.7.0` and says `connection: connected`.
6. Note your current filters from the web UI's Filters line, so you can put them back at the end.
   Price Age: 30
   Goods that count: trade goods, ores
   Spaces you trade in: Itani, UIT

## Test 1: list the filters

1. Type `/evo filters`.
2. **Expect:** `Filters for <your character> (saved)` (or `(the defaults)` if you never saved any), then one line per filter (`spaces = ...`, `max_systems = ...`, and so on) matching the web UI's Filters panel, and a last line saying how to change one.

Results: [x] - screenshot saved

## Test 2: change filters with /evo set

1. Type `/evo set spaces safe`. **Expect:** `Saved: spaces = Itani, Serco, UIT.` and the full list.
2. With the web UI open on any page, type `/evo set max_systems 3`. **Expect:** the Filters line in the browser changes to `Within 3 systems` within a few seconds, without a reload.
3. Type `/evo set exclude_stations +"Denia Watch"` with a real station name (quotes are needed when the name has spaces). **Expect:** `Saved:` with the station in `exclude_stations`, and `/evot routes` no longer lists it.
4. Type `/evo set exclude_stations -"Denia Watch"`. **Expect:** it is gone from the list again.
5. Type `/evo set max_systems lots`. **Expect:** `Not saved: max_systems takes a whole number, or any.` and nothing changes.
6. Type `/evo set exclude_stations +Nowhere`. **Expect:** `Not saved:` naming the unknown station.
7. Type `/evo set allow_serco yes`. **Expect:** a line saying it is now a shared filter, pointing to `/evo set spaces +Serco`.

Results: [x]
   - 1: screenshot saved, web ui matches game settings
   - 2: screenshot saved, web ui matches game settings
   - 3: screenshot saved, web ui matches game settings
   - 4: screenshot saved, web ui matches game settings
   - 5: screenshot saved, error message thrown, no change to Web UI
   - 6: screenshot saved, error message thrown, no change to Web UI
   - 7: screenshot saved, info message thrown, verified unchecked Serco space did not change

## Test 3: the Filters section in the window

1. Type `/evo` to open the window. **Expect:** below the old settings, a **Filters** heading with a box per filter, filled with the same values as `/evo filters`, and a line saying they are shared with the web UI. No filter lines are printed in chat.
2. Change **Max systems away** to `any` and **Spaces** to `Itani, Serco`, then press **Save filters**. **Expect:** `Saved: spaces = Itani, Serco, max_systems = any.` in chat, and the web UI's Filters line follows.
3. Press **Save filters** again without changing anything. **Expect:** `No filter changed.`
4. Change a filter in the web UI's panel and save it there, then close and reopen the window with `/evo`. **Expect:** the boxes show the new value.
5. Type `/evo disconnect`, close the window and open it again. **Expect:** the note says the back end is not connected and the boxes can't be changed. Type `/evo connect` afterwards.

How the window looks (box widths, label widths, whether the read-only boxes look greyed out) is a guess until seen in game: a screenshot helps.
   I would say that the filters on each line be left aligned, and the input boxes / controls are right aligned.
   Is it possible in the LUA UI to use checkboxes for the space names? Instead of strings, which are prone to typos, use label and check boxes: `Itani [x] | Serco [ ] | UIT [ ] | Greyspace [ ]

Results: [x]
- 1: screenshot saved, The Ui loads, however the label text appears squashed
- 2: screenshot saved, Web UI reflects changes
- 3: screenshot saved, expected results
- 4: screenshot saved, in-game filter matches after web UI filters changed
- 5: screenshot saved, results as expected

## Test 4: put your filters back

Set your filters back to what you noted before the tests, from the game or the web UI.

Results: [x]

## Recheck: the window after your feedback

Changed after Test 3: the labels are wider so each fits on one line, labels sit on the left and controls on the right, and **Spaces** and **Item types** are check boxes (Itani, Serco, UIT, Grayspace; Trade goods, Ores, Gear) instead of text. Copy the `plugins/EVO` folder again and `/lua ReloadInterface()`.

1. Type `/evo`. **Expect:** each label on one line on the left, the boxes and check boxes lined up on the right; the check boxes match `/evo filters`.
2. Untick one space, tick another, untick Ores, then press **Save filters**. **Expect:** `Saved: spaces = ..., item_types = trade_goods.` and the web UI follows.
3. Untick every space and press **Save filters**. **Expect:** `Not saved:` (at least one space is needed) and nothing changes.
4. `/evo disconnect`, reopen the window. **Expect:** the check boxes can't be changed (greyed out, if the game shows it). `/evo connect` afterwards, and put your filters back.

Results: [x]
   - 1: screenshot saved, the labels are still spanning multiple lines for a number of them. There appears to be plenty of white space on my monitor for these to display. Further refinement needed
   - 2: screenshot saved, web UI reflects change
   - 3: screenshot saved, also tested unticking all item boxes, appropriate error message appears similar to no spaces checked.
   - 4: no screenshot saved, the boxes are greyed out as expected. Reconnecting restores them

## Recheck 2: labels on one line

Changed after the recheck: the labels no longer have a fixed width (that is what made them wrap), and saving with no space ticked says `Not saved: spaces needs at least one space ticked.` Copy `plugins/EVO` again, rebuild the back end (`docker compose up -d --build`) and `/lua ReloadInterface()`.

1. Type `/evo`. **Expect:** every label on one line, controls still on the right.
2. Untick every space and press **Save filters**. **Expect:** the new message, and nothing changes.

Results: [x]
   - 1: screenshot saved, this works perfectly
   - 2: no screenshot saved: text reads "Not saved: spaces needs at least one space ticked."

## Colours in command output (0.7.1)

Changed for [#40](https://github.com/bezurn004/erums-virtual-organizer/issues/40): every line EVO prints starts in white, plugin messages start with a light blue `[EVO]` tag, and command answers colour item names (pale gold), choice numbers `[1]` (light blue), profits (green, or red for a loss) and prices by credits per cu (red under 2,000, orange from 2,000, yellow from 3,500, green from 5,000, spring green from 7,500). Most trade goods cost under 2,000 per cu, so most prices will be red; say if that reads badly.

Rebuild the back end (`docker compose up -d --build`), copy `plugins/EVO` again and `/lua ReloadInterface()`. **Expect:** http://127.0.0.1:8000/health shows `"version": "0.7.1"` and `/evo status` starts with `EVO 0.7.1`.

1. Say something in channel 100 (or wait for a dark blue line in chat), then type `/evo status`. **Expect:** every line is white after a light blue `[EVO]`, not dark blue.
2. Docked, type `/evot routes`. **Expect:** the header in white; in each route the `[n]` light blue, the item name pale gold, both prices coloured, and the profit green.
3. `/evot here` and `/evot best <an item you carry>`. **Expect:** the same colours; a "more" amount in `here` is green.
4. `/evo stock` and `/evo ledger`. **Expect:** item names pale gold, `worth` coloured like a price, the ledger totals green for a gain and red for a loss.
5. `/evo filters`, then open `/evo`. **Expect:** the filter lines white, and the window's Filters section still filled in.
6. Anything hard to read, or a colour you would change? Note it here; the colours are one list in the back end and one line in the plugin.

Results: [x]
   1: this works, no screenshot needed
   2: screenshot saved, no issues
   3: screenshot saved, no issues
   4: stock: works no issue, ledger: works no issue
   5: works no issues
   6: Nothing is too hard. Perhaps in a future release we can make the thresholds adjustable and the color output for each type adjustable. For now this gives the numbers pop where as before they blended into the output
   - Follow-up: adjustable thresholds and colours filed as [#58](https://github.com/bezurn004/erums-virtual-organizer/issues/58) (backlog).

## Probe: best prices and crystal prices (before building #39 and #41)

[#39](https://github.com/bezurn004/erums-virtual-organizer/issues/39) and [#41](https://github.com/bezurn004/erums-virtual-organizer/issues/41) depend on three things only the game can answer: whether it gives a universe-wide best price, which goods cost or earn crystals, and whether a plugin can read your crystal balance and tell a subscriber from a free player. The new `/evod probe` command asks all three. Nothing else has changed: the version is still 0.7.1 and the back end does not need a rebuild.

Copy `plugins/EVO` from this branch into the game's `plugins` folder and `/lua ReloadInterface()`. Don't reload again until step 4 is done: step 4 compares with prices the plugin remembers from step 2.

[x] 1. Load the ship with at least three kinds of trade goods, two or more units of each. Goods your home system does not make are best.
[x] 2. Undock and type `/evod probe`. **Expect:** for each item `2 values` or `4 values`. If it is 4, there is a `system:` line and a `universe:` line, each with a price per unit and a station.
[x] 3. Fly to a different system and type `/evod probe best`. **Expect:** the `system:` lines change. If there are `universe:` lines, they should stay the same.
[x] 4. Dock at a station that a `universe:` line named (or a `system:` line if there are no others), before selling anything, and type `/evod probe`. **Expect:** a `CHECK:` line for that item ending in `MATCHES` or `DIFFERS`.
[x] 5. At two or three other stations, ideally in different nations and one in Grayspace, type `/evod probe crystals`. **Expect:** a count per kind of goods. Only ships and addons should cost crystals.
[/] 6. Dock with a trade good you know earns crystals when sold (or run `/evod probe crystals` with different goods until one shows up). **Expect:** a `SELLS FOR CRYSTALS` line for it. Then type `/evod probe account`, sell it, and type `/evod probe account` again. Note below how many units you sold and how many crystals the game says you had before and after. If nothing you own earns crystals, skip this step and say so.
   I was able to sell some militray research supplies between stations. The Crystal results were not consistent. I tried a A > B > A > B trade for Basice Research Supplies and Airlock Maintenance Systems. No new crystals were gained for small or medium batches of transactions.
7. Earn some crystals another way, whichever is handy: destroy a few Hive bots, finish a mission, or both. After the first `/evod probe`, the plugin listens for the game's own messages that mention crystals and adds them to the file (nothing is printed; what players say is never read). It stops when you log out or reload, so type `/evod probe account` once after each login. Type `/evod probe account` again when you are done. **Expect:** `about crystals:` with a number above 0. If it says 0 although you saw a reward in chat, take a screenshot of the reward line.
8. Copy `settings/<character>/system4772notes.txt` from the game folder below. Every run is added to it, and it leaves out your character and account name.

Results: [ ]
   - Is this character's account subscribed (Premium or Lite) or free?
      This is a free to play character
   - Does the station's buy screen show a crystal price on anything? On what?
      - For commodities, all throughout any station, all are only for credits. The Ships, Small Adddons, Large Addons, and Other ship components have crystal costs for most of the items. Low-tier items are only credits, and crystal costs increase the higher ranking the component is.
   - Step 6: item, units sold, crystals before and after:
      - Military Research Supplies x5 sold for gain of 10 crystals | before: 68 | after: 78
      - Later moved 20x Military Research Supplies to the same station. | before: 78 | after: 79
   - Step 7: how you earned crystals, and the reward line as chat showed it:
      - Largest gain, x5 Military Research Supplies free trade in Versai E-14: Gained 10 crystals
      - Minor gain with x20 Military Research Supplies free trade in Versai E-14: Gained 1 crystal
      - Tried to replicated A > B trade between Versai E-14 and C-4. Smaller in-demend items between each station did not generate any crystals, in either small batch or large batch transactions.
      - Gained 1 crystal in a procurement mission
   - Contents of `system4772notes.txt`: attached in the project thread; the findings are in [api-findings.md](../../api-findings.md#summary-of-patterns), patterns 14 and 15.

## Universe prices and crystals (0.8.0)

Built from the probe results above. The database changes, so the back end needs a rebuild this time: `docker compose up -d --build`, then copy `plugins/EVO` and `/lua ReloadInterface()`. **Expect:** http://127.0.0.1:8000/health shows `"version": "0.8.0"`, `"schema_revision": "0006"`, and `/evo status` starts with `EVO 0.8.0`.

[x] 1. Type `/evod probe account`. **Expect:** no `ERROR` about `_G`; a line `list of global names:` and the names it found.
[x] 2. Carry **two or more units** of a trade good and type `/evod probe best`. Dock at the station in its `universe:` line and type it again. **Expect:** a `CHECK:` line ending in `MATCHES`. This is the one thing the first round could not show, because every stack was a single unit.
[x] 3. In the web UI open **History** for that item. **Expect:** the station from the `universe:` line, with that price per unit, even before you docked there.
[x] 4. Finish a procurement mission, or sell something that pays crystals. **Expect:** a **Crystals** column and total on the Ledger page, and a last line `Crystals: +N` in `/evo ledger`. For a sale the crystals are on the sale's own row; for a mission on a row of kind `crystals`.
[x] 5. If you were going to buy a ship or addon that costs crystals anyway, do it now (don't spend crystals just for this). The probe file then shows how the game words a cost.
   - I purchased a full combat ship, with a battery, small and large equipment
6. Copy `system4772notes.txt` again.

Results: [x]
   - Step 1, names found: `GetCrystal()` returned with the balance of my current crystals: 84
   - Step 2, `MATCHES` or `DIFFERS`: Matches was confirmed
   - Step 3: Confirmed the web UI shows the highest price. I forgot to rebuild with docker compose, so reran test with quantitative analysis equipment
   - Step 4, crystals in game and in the ledger: The ledger does show the Crystals, but amount of credits paid by the mission is also spliiling over into the crystal column. The chat line needs to be better parsed, as there is both a credit and crystal payment for trade missions.
   - Contents of `system4772notes.txt`: attached in the project thread; the findings are in [api-findings.md](../../api-findings.md#summary-of-patterns), pattern 16.

## Recheck: crystals in the ledger (0.8.1)

Fixed after step 4: only a number right before the gem counts as crystals, a payment told by two game messages counts once, and crystals you spend are recorded as a loss. The wrong rows from 0.8.0 are removed when the back end is rebuilt.

Copy `plugins/EVO` and `/lua ReloadInterface()` **first**, then `docker compose up -d --build`. **Expect:** `/evo status` starts with `EVO 0.8.1`, and http://127.0.0.1:8000/health shows `"schema_revision": "0007"`.

1. Open the Ledger page. **Expect:** the rows with 9,816 and 9,447 crystals are gone, and the mission at 07:06 is one row with +9,816 credits and +2 crystals.
2. Sell a trade good that pays only credits. **Expect:** no crystals on its row, and no extra `crystals` row.
3. Finish a mission that pays credits and crystals. **Expect:** one row with both.
4. Deliver part of a mining mission's ore that pays crystals. **Expect:** a `crystals` row for each `*** 1<gem> added to your account.` line in chat.
5. Destroy a bot that pays crystals as part of a combat mission
6. If you buy something that costs crystals anyway: **Expect:** a red minus in the Crystals column of the purchase.

Results: [x]
   - 1: confirmed, screenshot taken
   - 2: This did not work as intended. My first trade was for consumer electronics, which was a highly lucrative job within the Jallick system. This trade ended up paying out crystals and the ledger line does show one instance of earning the 6 crystals along with 36k in revenue. However, the line below that shows that I also earned 36k crystals, which is not the desired outcome

         The second trade was for 3 industrial supplies within the same system and this did not earn any crystals. Yet on the ledger it also shows a line item for gained crystals matching the 42k on the Industrial supplies
   - 3: The mission completed at Dec 24, 04:01 AM shows a gain of 20k credits and 2 crystals. However, the line below that shows a gain of 20k crystals, similar to the bug in test 2.
   - 4: While working on the mining mission for 200cu of Ferric ore, the crystal rewards I noticed were while I was mining, not when I docked. This leads me to believe that the act of mining randomly provides a crystal reward randomly given (and up to a undetermined cap). On the ledger the crystal shows up, but the "station" field is empty. I think we might want to change the heading from "station" to "sector". If the transaction takes place in open space then it lists the system and sector `Jallik D-4`. If the transaction is while docked, then it can list the station name plus the system+sector `Oro Mining Jallik D-4`
   - 5: I ran a combat mission and captured the log from chat and the ledger. At every 4 drones killed the mission payed out a 350 credit bonus. In the ledger, these credits are being treated a crystals.
   - 6: I bought an extra stingray missile launcher. In the ledger it doesn't record the crystal cost.

**What happened:** the game was still running plugin 0.8.0 during this recheck (the probe's first line says so), so these are the old plugin's results. The ledger's 348,567 crystals are exactly what 0.8.0 records from this session. The findings are in [api-findings.md](../../api-findings.md#summary-of-patterns), pattern 16.

## Recheck: crystals in the ledger (0.8.2)

This replaces the 0.8.1 recheck. Kills, mining, missions and combat bonuses don't need repeating: every payment line from the notes file of 23 and 24 December now runs as an automated test.

1. Pull the branch, then `docker compose up -d --build`. **Before** copying the plugin, dock or type `/evo sync` in game and open http://127.0.0.1:8000/. **Expect:** a warning that the game runs an older plugin. On the Ledger page the five-digit crystal rows are gone, and with "Last 7 days" the Crystals total is about **+49**.
2. Double-click `tools\update-plugin.cmd` in the repository folder and allow it to make changes. **Expect:** `Done: the game now has EVO 0.8.2.` Type `/lua ReloadInterface()` in game, then `/evo status`. **Expect:** the first line is `EVO 0.8.2`, and the warning in the web UI is gone after a reload of the page. **If it still says an older version, stop here** and tell Claude what the script printed.
3. Type `/evod probe account` and note the number after `GetCrystal()`. The probe now also logs every payment to `system4772notes.txt`.
4. Sell a trade good. **Expect:** one row, with crystals only if the chat line showed a gem.
5. Earn a crystal in space (mine, or destroy a bot). **Expect:** a `crystals` row with the sector, such as `Jallik D-4`, in the new **Sector** column.
6. Only if you were going to anyway, buy something that costs crystals. **Expect:** a red minus in the Crystals column of that purchase.
7. Type `/evod probe account` again. **Expect:** `GetCrystal()` changed by exactly what the ledger's Crystals column added since step 3.

Results: passed as far as possible (Blair, 2026-12-24). The rest waits for crystals to return: [#64](https://github.com/bezurn004/erums-virtual-organizer/issues/64).
   - 1: The warning showed (plugin 0.8.0, back end 0.8.2), the wrong rows were gone, and the Crystals total was +49.
   - 2: The probe's first line says plugin 0.8.2.
   - 3 and 7, `GetCrystal()` before and after: 123, then 124 after a payment of 58,282 credits and 1 crystal. 123 is also what the replayed lines predict (78 + 47 earned - 2 spent).
   - 4: Not reported for the ledger. The notes file has a payment for credits only (67,919).
   - 5 and 6: Not possible. The game's free-access period had started, and nothing costs or pays crystals during it.

## Two stations, and a probe for capital ships (0.9.0)

For [#53](https://github.com/bezurn004/erums-virtual-organizer/issues/53) (best goods between two stations), plus a probe that prepares [#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42) (tell capital ships and dynamic-economy stations from fixed ones). No database change.

Get this pull request's branch, rebuild with `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.9.0`, and the web UI shows no version warning.

1. In the web UI open **Routes**. In **Buy at**, type part of the name of a station you have docked at and pick it from the suggestions; do the same in **Sell at**. **Expect:** only trades from the first to the second, one row per good, best first.
2. Press **Swap**. **Expect:** the two stations change places and the list shows the way back (it can be empty, with a line that says why).
3. In game, `/evot between <first> to <second>` with the same two stations. **Expect:** the same goods in the same order. The profits match when the page's Cargo and Credits boxes hold your free cargo space and credits.
4. Docked, `/evot between <another station>` with one station only. **Expect:** the goods to take there from where you are.
5. With quotes: `/evot between "<first>" "<second>"`. **Expect:** the same answer as in step 3.
6. Type `/evod probe station` docked at an ordinary station, then at a station in Latos, then, if you can, docked in a capital ship. **Expect:** about ten lines each time, added to `settings/<character>/system4772notes.txt`. Copy the new part of that file below. An `ERROR` line is a useful answer too.

Results: [x]
   - 1: The system works as expected, if no goods are profitable, then it states to pick a differnt station or swap
   - 2: Swap works as expected
   - 3: This works only with the proper casing, I would like this to be case insensitive. It does work with system name and sector row / column irrespective of case
   - 4: This works as expected
   - 5: This works as expected
   - 6, from `system4772notes.txt`:
      - 63 dockings: most of Itani and UIT space, all of Latos, and the Trident capital ship `*IDV Sharesis` during nation war. No `ERROR` lines.
      - `GetStationType()` is `"trident"` in the ship and `nil` at every fixed station; `IsDynamicEconomyStation()` is `true` only in Latos. That is enough to build [#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42). Details: [api-findings.md](../../api-findings.md#summary-of-patterns), patterns 17 to 19.

### Recheck: station names in any case (0.9.1)

Step 3 worked only with proper capitals. That did not show up in our tests, so 0.9.1 compares names more loosely (capitals, apostrophes, dashes and extra spaces no longer matter), and a test now tries every station in several spellings.

Pull, `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.9.1`.

1. Repeat the `/evot between` from step 3 that failed, all in small letters. **Expect:** the same answer as with capitals. If it still fails, note the exact line you typed and the answer.

Results: [x]
   - 1: This works now, previously this command was throwing an error. Perhaps I had a typo. `/evot between danieck mining to eo's path`

## Capital ships and dynamic-economy stations (0.10.0)

For [#42](https://github.com/bezurn004/erums-virtual-organizer/issues/42). The database changes (migration `0009`), by itself, when `ingest` starts.

Get this pull request's branch, rebuild with `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.10.0`, and the web UI shows no version warning.

1. On the **Market** page look through the system list, and type `unknown` in **Buy at** on the **Routes** page. **Expect:** no "Unknown System" or "System 475" anywhere.
2. On the **Market** page choose Latos. **Expect:** Epsilon Hold, Latos Mining and Remley Orbital have an orange **D**. Pointing at it explains what it means.
3. Dock at any ordinary station. **Expect:** the dock panel works as before.
4. If you get the chance to dock in a capital ship, open the dock panel. **Expect:** it names the ship with "capital ship" after it and the sector you are in, and has no "Pays here" column. Then type `/evot here`. **Expect:** it says you are in a capital ship and lists the best places for your cargo. This one can wait for the next nation war; it does not hold up the merge.

Results: [x]
   - 1: This works as expected
   - 2: I did not see the "D" market or any help symbol on the market page for the Latos system. I verified backend is running on 0.10.0
   - 3: This works as expected
   - 4: Web UI: Dock panel as expected: `/evot here` command shows expected output

**Why the D was missing (step 2):** the update looked for the Latos stations by the IDs in our seed list, which has the wrong number for that system (29; the game says 23). 0.10.1 finds them by the system's name. The plugin had not marked them either, because nobody had docked there since 0.10.0.

### Recheck: the D on Latos stations (0.10.1)

`git pull`, `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.10.1`.

1. On the **Market** page choose Latos. No flying needed. **Expect:** Epsilon Hold, Latos Mining and Remley Orbital have an orange **D** after their sector. Pointing at it explains what it means.
2. In game, `/evot best Premium Carbonic Ore` (or any good Latos sells cheaply). **Expect:** an orange `D` after a Latos station's name when one is in the answer.

Results: [x]
   - 1: The `D` character is next to all three Latos stations on the Market page
   - 2: The `D` character appears near the Latos stations for this test

## Shortage lists per station (0.10.2)

For [#60](https://github.com/bezurn004/erums-virtual-organizer/issues/60). The database changes (migration `0011`), by itself, when `ingest` starts. It fills in the lists of every station you docked at before.

Get this pull request's branch, rebuild with `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.10.2`, and the web UI shows no version warning.

1. Before docking anywhere, open <http://127.0.0.1:8000/shortages?max_age_days=30>. **Expect:** one entry for each station you docked at in that time, with its name and its goods, and not the same goods everywhere.
2. Dock at a station and reload the page. **Expect:** that station comes first, and its goods match the "reserves running low" list on the welcome screen, in the same order.
3. Do the same at a station in another system, best one whose list looked different in step 1. **Expect:** it now comes first with its own list, and the station from step 2 still has the list it had.

Results: [x]
   - 1: worked as expected
   - 2: worked as expected
   - 3: worked as expected

## Credits paid in space (0.11.0)

For [#63](https://github.com/bezurn004/erums-virtual-organizer/issues/63). The database does not change. Payments from before this version were not recorded and cannot be added.

Get this pull request's branch, rebuild with `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.11.0`, and the web UI shows no version warning.

1. Earn credits in space: destroy a bot that pays, or finish a mission away from a station. **Expect:** within a few seconds the Ledger page has one new line of kind `payment` with the credits from the chat line and the sector you are in. If the payment included crystals, the kind is `crystals` and the line has both amounts.
2. Dock, sell something, and buy something. **Expect:** one `sell` and one `buy` line, and no `payment` line for either.
3. Finish a mission that pays at a station, if you can. **Expect:** its credits appear on one line only, of kind `other`, `payment` or `crystals`.
4. On the Ledger page choose **Everything** and note Net credits and your credits in game. Play for a while and compare. **Expect:** both changed by the same amount.

Results: [x]
   - 1: This works as expected
   - 2: This works as expected, see test 3 screenshot
   - 3: This partially worked. However, since I have auto-repair ship dock enabled, the 50,000 credit payment for the trade mission did not register correctly. Since the payment and the repair happen immediately when I dock, the ledger shows I only earned 49,052, which is minue the 948 I paid for in ship repairs. We should try to untangle the transactions that occur automatically on docking, potentially reading other sources of data or parsing the chat log. We need to catagorize the repair costs (-948) as `ship repair`, as right now it is classified as `payment`, when the mission payment (+49,052) is classified as other.

      I took another mission in the station and this one was a small tutorial that paid 10,000. It is classified in the ledger properly
   - 4: The ledger and my credit balance are not in sync. I think the most likely cause for this is the payments I received yesterday when taking part in a border skirmish. These battles you get paid anytime an enemy you have damanged is destroyed. The payment amount is adjusted by the amount of damage you did tot he target. These payment amounts do not show up in the chat, but instead in a small green splash of text that lasts for less than 10 seconds.

   The likely way to track these payments, unless the green splash of text can be captured by API, is to compare the credit balance after a mission update (in the mission log part of the UI). The green text reward is always accompanied by a new entry in the mission log. However, the mission log does not show the awarded credits or license experience, so a delta of the values before mission log before and after the update would need to be done. This work likely needs to be tied into the mission epic, as it bridges into that epic's domain.

### Recheck: a mission paid while the ship is repaired (0.11.1)

`git pull`, `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.11.1`.

1. On the Ledger page look at Dec 28, 06:02. No flying needed. **Expect:** `payment` +50,000 and `ship repair` -948, and no `other` +49,052. The -989 at 06:53 is `ship repair` too, and Net credits is 948 higher than it would have been.
2. Dock with a damaged ship and auto-repair on. **Expect:** one `ship repair` line with the amount the game took.

Results: [x]
   - 1: This works as expected
   - 2: This works as expected
