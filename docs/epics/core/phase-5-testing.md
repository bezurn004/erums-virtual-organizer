# Phase 5 tests

Write what you see under each test (tick the box, add notes or screenshots).

## Probe: what the game knows about ships, factions, licences and missions

Step 1 of [Phase 5](phase-5.md). `/evod probe entities` asks the game and writes the answers to a file; nothing is sent to the back end. It only reads: it never buys, pays or accepts a mission.

**Before you start:** get this pull request's branch, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. Docker does not need a rebuild, and the version number stays the same. **Expect:** `/evo status files` lists `probe_entities.lua: loaded`.

1. Dock at a station that sells ships and equipment and offers missions. Type `/evod probe entities`. **Expect:** one summary line each for `items`, `factions`, `licences` and `missions`, the file name, and a line saying that purchases, missions and payments are recorded from now on.
2. Compare the `licences` line with your character screen, in the order combat, light weapons, heavy weapons, trade, mining. Note any difference here.
3. Fly to a station of **another faction** and dock. Wait about ten seconds, then type `/evod probe entities` again. This shows whether missions differ by station and when their list arrives.
4. Do these in any order, without reloading or logging out. Skip what doesn't suit you.
   - Buy a cheap ship, then sell it.
   - Accept a short mission and finish it.
   - Send a few credits to someone with `/givemoney`, or let someone send you some.
   - Take part in a border skirmish until you are paid at least once ([#71](https://github.com/bezurn004/erums-virtual-organizer/issues/71)).
5. Take a screenshot of the faction standings on your character screen, with your name cropped out. The probe reads the same standings as raw numbers, so this shows how they translate.
6. Upload `settings/<character>/system4773notes.txt` and the screenshot to the project chat. **Do not commit the file:** the probe leaves out your name, character IDs and other players' names, but this repository is public and the file should be read through first.

Results: [x]
   - 1: All but missions populated with captured data, missions recorded 0.
   - 2: The licenses are in the correct order
   - 3: Still the same results for missions, 0.
   - 4: 
      - Ship bought
      - Deferring mission work until mission probe is showing active missions
      - Bought some black market goods using the /sendmoney command
      - Deferring mission work untl mission probe is showing active missions

### Recheck: missions

The probe now asks the game for the mission list when it finds none, and looks again after 4 seconds. Get the newest version of this branch, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`.

1. Dock at a station that offers missions. **Before** opening its Missions tab, type `/evod probe missions` and wait 5 seconds. **Expect:** a `missions:` line, and if that says 0, a second line starting with `missions, asked again:`.
2. Open the Missions tab so the list shows, then type `/evod probe missions` again. Note both counts here, and how many missions the tab shows.
3. If either count is above 0, accept a short mission, finish it, and upload `system4773notes.txt` again.

Results: [/] (2026-12-29, Edras G-11)
   - 1: 0 missions, also when asked again
   - 2: 0 missions, also when asked again; the board says 115 missions
   - 3: not possible yet

### Recheck 2: the Mission Board itself

The probe now also tries the mission calls with a station or list number, and reads the texts of the game's own Mission Board and Welcome tab. Get the newest version of this branch, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`.

1. Dock at a station with missions, open the Mission Board so the list shows, then type `/evod probe missions` and wait 5 seconds.
2. Without logging out, accept a short mission and finish it.
3. Upload `system4773notes.txt` to the project chat, as before.

Results: [x]
   - 1: still showing 0 available missions, I tried a couple of times, even after selecting a mission to read the contents before accepting it. I think I also ran the command while I was in progress with a mission.
   - 2: I ran a station distress mission which required me gathering some Aquean Ore for their water shortage. Then when I docked with the ore there was a follow up delivery mission which I went through greyspace to complete, dodging some pirates along the way.

### Recheck 3: the station's copy of the Mission Board

The board read in recheck 2 was an empty copy, probably the one for flying. The probe now looks for the station's own board by its "Missions Available" label. Get the newest version of this branch, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`.

1. Dock and open the Mission Board so the list shows. Type `/evod probe missions`. **Expect:** the `missions:` line ends in `board window found`.
2. Upload `system4773notes.txt` to the project chat, whatever the line says.

Results: [x]
   - 1: the count still said 0 missions, but the board was found and its missions are in the file (113 rows with the category All). Pattern 30.

### Recheck 4 (optional): the full mission list and ship types

The chat line now counts the missions read from the board, and the file lists all of them. It also lists the short description of every ship the station sells.

1. At a station that sells many ships, open the Mission Board with the category All. Type `/evod probe entities`. **Expect:** the `missions:` line starts with about the number the board shows.
2. Upload `system4773notes.txt` to the project chat.

Results: [x]
   - 1: This now shows 99 missions with the command `/evod probe entities` which matches the number of missions on the in-game board

## Your character and the factions (0.12.0)

**Before you start:** get this pull request's branch, `docker compose up -d --build` (it changes the database), double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.12.0`.

1. Dock anywhere and open http://127.0.0.1:8000/#/character. **Expect:** the five licences, with the same levels and experience as the Licences part of your character screen in game.
2. Compare Faction standing with the game's screen. **Expect:** the same numbers and words for every faction.
3. Compare Achievements with your accomplishments in game. **Expect:** the same list.
4. Open the Factions page and choose a faction. **Expect:** its story, your standing and its stations. Say if a station is under the wrong faction.
5. Do something that raises a licence or a standing (a mission, some mining, a few kills), then dock. **Expect:** the Character page follows by itself.

Results: [x]
   - 1: the web ui and in game values match
   - 2: the web ui and in game values match
   - 3: the web ui and in game values match, some of the acheivements are one time events, so have no "to next level value" instead a conspicuous em dash.
   - 4: the web ui displays the details on the faction as expected. I would suggest adding a column for System and have the System / Sector information listed there, so it can be sorted. No need to make a column for Sector, as it can carry in-line with system as it currently does. Also the text field for the story feels like it is cropped too tight with too many line breaks. Would suggest to let it flow the width of the page and allow the user to collapse it.
   - 5: this works as expected when completing a combat mission

## Ships and equipment: the data (0.13.0)

The pages come in the next pull request, so this checks the raw answers of the back end.

**Before you start:** get this pull request's branch, `docker compose up -d --build` (it changes the database), double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.13.0`.

1. Dock at a station that sells ships and equipment. **Expect:** no pause you can notice when docking. Say so if there is one: the plugin now sends more.
2. Open http://127.0.0.1:8000/gear?kind=ship. **Expect:** every ship the station sells, with its price.
3. Open http://127.0.0.1:8000/docs, choose `GET /gear/{item_type_id}`, then "Try it out", and enter the `item_type_id` of a ship from step 2. **Expect:** the same statistics, licences and price as in game, and under `needs` what your character has.
4. Do the same with a weapon or battery from http://127.0.0.1:8000/gear. **Expect:** the same.
5. Dock at a station of another faction. **Expect:** ships sold at both stations now have `"stations": 2` in step 2's list.

Results: [x]
   - 1: There was no noticably spike in performance while selling a single ship and two components in sequence. I did notice on the ledger that the component sales did show their item type, but the ship sale reported as an "other" category.
   - 2: This loaded as expected, though I needed to undock and redock for it to trigger, as I was logged in while docked. Only the docked event populated the JSON data, whereas before it was blank
   - 3: This worked as expected
   - 4: This worked as expected
   - 5: This worked as expected

## Pages for ships, equipment and goods (0.14.0)

**Before you start:** get this pull request's branch, `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.14.0`.

1. Log out while docked at a station that sells ships, log in again, and wait half a minute without undocking. Then open http://127.0.0.1:8000/#/ships. **Expect:** the station's ships with the age `now` or a few minutes under Cheapest.
2. On the Ships page, click through Fighter, Assault, General and Hauler. **Expect:** each ship where you would look for it. Write down any that is in the wrong class; hold the mouse over a class to see why it was chosen.
3. Tick "hide what I cannot use". **Expect:** only ships you can buy somewhere, and those with a `?` that EVO cannot judge.
4. Open a ship. **Expect:** the same statistics, price, needs and story as in game, with what you lack in red.
5. Do the same on the Equipment page with a weapon and a battery.
6. Open the Goods page and choose a trade good, then an ore. **Expect:** the game's description, and the last price at each station you visited.
7. Click an item's name on the Dock, Stock and Ledger pages. **Expect:** its page opens.

Results: [x]
   - 1: This works as expected
   - 2: This works as expected
   - 3: This works as expected, a bug issue #79 opened
   - 4: This works as expected
   - 5: This works as expected, a bug issue #80 opened, feature issues #81 opened
   - 6: This works as expected, the items I checked really didn't have a story or description. Not all items do.
   - 7: This works as expected

## Prices and availability for your own character (0.15.0)

**Before you start:** get this pull request's branch, `docker compose up -d --build` (it changes the database), double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.15.0`.

1. Dock at Edras Command and open the Ships page. Tick "hide what I cannot use". **Expect:** the Warthog MkIII with 1 station, Jallik Watch, instead of 2 (issue 79).
2. Open the Equipment page and look for the Advanced Mineral Scanner. **Expect:** "no" under "You can use it", and the mission in red on its page (issue 80).
3. **Expect:** boxes for Small port, Large port, Battery and so on, in place of the dropdown (issue 81).
4. If one of your characters has finished a mission that a ship or component needs, dock with them where it is sold. **Expect:** "yes" for that item, if its licences and standing are met too.
5. Open a ship and choose "Every price seen, by character and standing". **Expect:** your visits since 0.13.0, with your standing at the time.
6. Dock with a second character, whose standing differs, at a station the first one visited. **Expect:** the same list has a line for each of them. Write down whether the prices differ.

Results: [x]
   - 1: This works as expected
   - 2: This works as expected
   - 3: This works as expected
   - 4: None applicable that I know of
   - 5: This works as expected
   - 6: The price for the Warthog was the same between my Itani character and UIT character. (1462 credits)

## Missions (0.16.0)

**Before you start:** get this pull request's branch, `docker compose up -d --build` (it changes the database), double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.16.0`.

1. Dock at a station with missions, open the Mission Board, choose All and wait about ten seconds. Then open http://127.0.0.1:8000/#/missions. **Expect:** the board's missions, and no stutter in the game while you are docked. Say so if there is one: the plugin looks at the board every 3 seconds.
2. Compare a few with the game. **Expect:** missions the board shows without a place at the station you are docked at, and the others at the station the board names. Write down any that say "no station", other than races and convoys.
3. Choose another category on the board, such as Mining, and wait ten seconds. **Expect:** no mission disappears from the page.
4. Open a mission on the page. **Expect:** the same text as in game, and "Read at" with the station you are docked at.
5. Fly to another station and dock, but leave the Mission Board closed for ten seconds. Then open it with All. **Expect:** no missions of the first station listed at the second, before or after.
6. Some time later, open the board with All at the first station again. **Expect:** finished skirmishes are gone from the page, and come back when you tick "show missions no longer offered".

Results: [x]
   - 1: The web gui displays the missions as expected. No noticeable stutter.
   - 2: This works as expected, only the escort missions, which appeared as a nested list of missions to various sectors, showed no origin station.
   - 3: This works as expected
   - 4: This works as expected
   - 5: Not quite sure what the full context of this test is. I flew from Dau L-10 then flew to Dau G-2. I see missions on the Web-UI for both Dau L-10, D-2, D-11, K-10. Some missions are local to those specific missions so not sure what this is trying to accomplish.
   - 6: This was confirmed, and a bug was fixed, with the escort missions that fly in the Dau system. Tracking of escorts is an issue. Expirable missions have a maximum TTL of 24 hours before pruned.

## Safe routes (0.17.0)

**Before you start:** get this pull request's branch, `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.17.0`. Use a character with a standing of -600 or lower somewhere, if you have one; the Character page shows them.

1. Dock and type `/evot routes`, then `/evot routes -s`. **Expect:** with `-s`, no station in Grayspace and none of a faction where the Character page shows -600 or lower. If any were left out, the last line counts them as `unsafe`.
2. Open the Routes page and tick "Safe stations only". **Expect:** the same stations left out, and "not safe for you" in the line above the table.
3. Type `/evot best <item> -s` for an item that a station you cannot dock at buys or sells. **Expect:** that station is not named.
4. As you play, note any station that refuses you above -600, or lets you dock at -600 or lower, with the standing. **Expect:** neither.

Results: [x]
   - 1: This works as expected. For my UIT character on safe, it even included an Itani trade route, which requires a 1 system hop through greyspace. This would be fixed when we work through the universe epic and make the system aware of which systems link to others. Not a bug to fix in this PR.
   - 2: This works as expected
   - 3: This works as expected, it selected the trade route with the lowest number of system jumps
   - 4: This is known to be true in the game's community, so won't hold up the merge of the epic. If this behavior is seen we will open an issue to work through it.

## Ledger categories (0.18.0)

**Before you start:** get this pull request's branch, `docker compose up -d --build`, double-click `tools\update-plugin.cmd`, then `/lua ReloadInterface()`. **Expect:** `/evo status` starts with `EVO 0.18.0`. Only what happens from now on gets the new categories; older missions and ships stay under Other.

1. Buy a ship, then sell it. **Expect:** two entries with the ship's name on the Ledger page, `buy` and `sell`, both under Ships, with the amounts the game charged and paid.
2. Buy one piece of equipment. **Expect:** it is under Ships, and "Spent on goods" does not change.
3. Finish a mission that pays credits. **Expect:** kind `mission`, under Missions, with the mission's name in the Item column.
4. Sell trade goods while a mission is running. **Expect:** an ordinary `sell` under Trade.
5. Give another player a small amount with `/givemoney`. **Expect:** kind `donation`, under Donations.
6. Type `/evo ledger`, then `/evo ledger -f missions,ships`. **Expect:** the same totals as the buttons on the page (choose Last day), then the list and the total without those two.
7. If someone can send you credits: write down the exact text the game shows, without their name. **Expect:** the entry is under Other for now; the text lets EVO recognise it later.

Results: [ ]
   - 1:
   - 2:
   - 3:
   - 4:
   - 5:
   - 6:
   - 7:
