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
