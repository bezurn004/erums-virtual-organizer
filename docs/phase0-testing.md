# Phase 0 in-game tests

These steps check the risky assumptions in [DESIGN.md, Phase 0](DESIGN.md#phase-0-prove-the-risky-assumptions-plugin-only). Write what you find in [api-findings.md](api-findings.md): change "To confirm" to what you saw, and add a row to the test log at the bottom.

- **Round 1** (tests 1–7, plugin **0.2.0**): done on 2026-12-14. Blair's raw results are kept under each test. What they show is summarized in [api-findings.md](api-findings.md#summary-of-patterns).
- **Round 2** (tests 8–13, plugin **0.2.1**): follow-up questions from round 1. See [Round 2](#round-2-plugin-021) below.

## Before you start

1. Copy the whole `plugins/VendettaTrade` folder into the game's `plugins` folder (see the README). It now holds four files: `main.lua`, `json.lua`, `net.lua` and `probe.lua`.
2. Start the game, or type `/lua ReloadInterface()` if it is already running.
3. Copying chat text: the long outputs are also saved to a file, `settings/<character>/system4771notes.txt` in the game folder, so you can paste from there instead of from chat.

## Test 1: multi-file plugin

1. Type `/vtrade status`.
2. **Expect:** `VendettaTrade 0.2.0`, then `json.lua: loaded`, `net.lua: loaded`, `probe.lua: loaded`.
3. If any file says `FAILED`, copy the line. The other tests need these files, so stop here and report it.

Results: [x] Passed: Prints the following
VendettaTrade 0.2.0
json.lua: loaded
net.lua: loaded
probe.lua: loaded
back end: 127.0.0.1:47700
debug (dump on dock): NO
event display: off, events recorded: 200

## Test 2: `/vtrade dump` and IDs

1. Dock at a station you know, for example one in Itan.
2. Type `/vtrade dump`.
3. Check these lines:
   - `os.time():` shows a large number (seconds since 1970).
   - `GetCurrentSystemid()`, `GetCurrentSectorid()` and `GetCurrentStationID()` show numbers.
   - `LocationStr(sectorid)` matches the sector you are in (compare with the nav map).
   - `SplitSectorID(sectorid)` shows `systemid`, `h` and `v`.
   - `Computed label:` says `MATCHES LocationStr`, or shows the label it worked out.
   - `Formula ... MATCHES sectorid` or `does not match`. Either answer is useful.
   - Merch: 10 items with `itemid`, `name` and `price`. Compare two or three prices with the station's buy screen. Is the price per unit? Are commodities in the list?
   - `fields of item 1:` lists the field names the game gives. Copy this line.
   - Sellable: if you carry cargo, compare the price with the station's sell screen. Then store something at the station, take nothing in your hold, and dump again: does the stored item appear?
   - Desired items: compare with the station's "reserves running low" list.
4. Do the same at a station in a **second system**, so the ID pattern can be compared.
5. Optional: `/vtrade dump all` prints every merch item.

Results: [x] Passed: Preints the following
  - Normal dump `/vtrade dump`
=== VendettaTrade dump, plugin 0.2.0 ===
os.time(): 1797220379
GetCurrentSystemid(): 5
GetCurrentSectorid(): 1084
SystemNames[systemid]: "Eo"
LocationStr(sectorid): "Eo System, Sector L-4"
ShortLocationStr(sectorid): "Eo L-4"
AbbrLocationStr(sectorid): "Eo L4"
SplitSectorID(sectorid): systemid=5 h=12 v=4
Computed label: Eo L-4  (DIFFERS from LocationStr)
Formula (sys-1)*256+(v-1)*16+h = 1084  (MATCHES sectorid)
GetSystemID(sectorid): 5
GetCurrentStationID(): 277505
GetStationName(stationid): "Esta Outpost"
GetSectorIDOfStation(stationid): 1084
GetStationFaction(stationid): 1
GetCurrentStationType(): 0
GetStationLocation(stationid): 277505
GetPlayerName(): "Esuni Mitaro"
GetMoney(): 215282
GetActiveShipName(): "Revenant MkII"
GetActiveShipCargoCount(): 25
GetActiveShipMaxCargo(): 26
--- Merch (what the station sells; price = buy_price) ---
GetNumStationMerch(): 69
  fields of item 1: desc, extendeddesc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, itemid, itemtype, locallyproduced, longdesc, mass, meshfile, meshname, name, neededlevels, prereqs, price, price2, sortgroup, type, usable, volume
  [1] itemid=3290029016 name="Plasma Cannon MkIII" price=300 vol=1 mass=0.30000001192093 type="lightweapon" group="Laser"
  [2] itemid=891874653 name="Ion Blaster MkII" price=228 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [3] itemid=820585916 name="Precious Metals" price=69 vol=1 mass=0.12999999523163 type="commodities" group=nil
  [4] itemid=3186888034 name="Quantitative Analysis Equipment" price=3800 vol=5 mass=0.31999999284744 type="commodities" group=nil
  [5] itemid=3301744742 name="Ultra Charge Power Cell" price=2208 vol=3 mass=0.11500000208616 type="battery" group="Battery"
  [6] itemid=2341916540 name="Mining Beam MkII" price=792 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [7] itemid=2150363876 name="Government-Issued Plasma Cannon" price=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [8] itemid=1143203211 name="IDF Valkyrie Vigilant" price=48000 vol=150 mass=3 type="ship" group=nil
  [9] itemid=580662589 name="Atlas MkII" price=5499 vol=200 mass=9.5 type="ship" group=nil
  [10] itemid=1119407124 name="NanoFeed" price=23 vol=1 mass=0.059999998658895 type="commodities" group=nil
  ... 59 more (use /vtrade dump all)
--- Sellable (what the station pays you; sell_price) ---
  fields of sellable 1: desc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, is_ammorepair, itemid, itemtype, locallyproduced, longdesc, name, neededlevels, prereqs, price, price2, type, unitcost
  itemid=170 name="Vismetal" qty=1 location=0 price(1)=597,228 info.price=597
  itemid=99 name="Hive Fast Charge Power Cell" qty=1 location=0 price(1)=0,0 info.price=0
  itemid=169 name="NanoPigments" qty=1 location=0 price(1)=586,224 info.price=586
  itemid=168 name="Amplification Module" qty=1 location=0 price(1)=569,155 info.price=569
  itemid=164 name="Precious Metals" qty=1 location=0 price(1)=65,63 info.price=65
  itemid=167 name="Simple Plastics" qty=1 location=0 price(1)=256,97 info.price=256
  itemid=159 name="NanoFeed" qty=1 location=0 price(1)=21,21 info.price=21
  itemid=166 name="Superconductors" qty=1 location=0 price(1)=256,80 info.price=256
  itemid=172 name="Silksteel" qty=1 location=0 price(1)=794,296 info.price=794
  itemid=165 name="Gyroscopes" qty=1 location=0 price(1)=185,75 info.price=185
  sellable items: 30 (first 10 shown)
--- Desired items ---
GetNumStationDesiredItems(): 10
  [1] "Doppler Array"
  [2] "Military Research Supplies"
  [3] "Surveillance Equipment"
  [4] "Xang Xi Advanced Robotics"
  [5] "Basic Robotic Equipment"
  [6] "Agricultural Research Supplies"
  [7] "Basic Research Supplies"
  [8] "Airlock Maintenance Supplies"
  [9] "Fire-suppression system"
  [10] "Exhaust Manifold"
--- Best sell price in system for cargo (first 3 sellable) ---
  GetBestPriceInfoOfItem(170): 597, station 108401
  GetBestPriceInfoOfItem(99): nil, station nil
  GetBestPriceInfoOfItem(169): 586, station 108401

  - `/vtrade dump` After storing held cargo
=== VendettaTrade dump, plugin 0.2.0 ===
os.time(): 1797220919
GetCurrentSystemid(): 5
GetCurrentSectorid(): 1084
SystemNames[systemid]: "Eo"
LocationStr(sectorid): "Eo System, Sector L-4"
ShortLocationStr(sectorid): "Eo L-4"
AbbrLocationStr(sectorid): "Eo L4"
SplitSectorID(sectorid): systemid=5 h=12 v=4
Computed label: Eo L-4  (DIFFERS from LocationStr)
Formula (sys-1)*256+(v-1)*16+h = 1084  (MATCHES sectorid)
GetSystemID(sectorid): 5
GetCurrentStationID(): 277505
GetStationName(stationid): "Esta Outpost"
GetSectorIDOfStation(stationid): 1084
GetStationFaction(stationid): 1
GetCurrentStationType(): 0
GetStationLocation(stationid): 277505
GetPlayerName(): "Esuni Mitaro"
GetMoney(): 215282
GetActiveShipName(): "Revenant MkII"
GetActiveShipCargoCount(): 0
GetActiveShipMaxCargo(): 26
--- Merch (what the station sells; price = buy_price) ---
GetNumStationMerch(): 69
  fields of item 1: desc, extendeddesc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, itemid, itemtype, locallyproduced, longdesc, mass, meshfile, meshname, name, neededlevels, prereqs, price, price2, sortgroup, type, usable, volume
  [1] itemid=3290029016 name="Plasma Cannon MkIII" price=300 vol=1 mass=0.30000001192093 type="lightweapon" group="Laser"
  [2] itemid=891874653 name="Ion Blaster MkII" price=228 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [3] itemid=820585916 name="Precious Metals" price=69 vol=1 mass=0.12999999523163 type="commodities" group=nil
  [4] itemid=3186888034 name="Quantitative Analysis Equipment" price=3800 vol=5 mass=0.31999999284744 type="commodities" group=nil
  [5] itemid=3301744742 name="Ultra Charge Power Cell" price=2208 vol=3 mass=0.11500000208616 type="battery" group="Battery"
  [6] itemid=2341916540 name="Mining Beam MkII" price=792 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [7] itemid=2150363876 name="Government-Issued Plasma Cannon" price=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [8] itemid=1143203211 name="IDF Valkyrie Vigilant" price=48000 vol=150 mass=3 type="ship" group=nil
  [9] itemid=580662589 name="Atlas MkII" price=5499 vol=200 mass=9.5 type="ship" group=nil
  [10] itemid=1119407124 name="NanoFeed" price=23 vol=1 mass=0.059999998658895 type="commodities" group=nil
  ... 59 more (use /vtrade dump all)
--- Sellable (what the station pays you; sell_price) ---
  fields of sellable 1: desc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, is_ammorepair, itemid, itemtype, locallyproduced, longdesc, name, neededlevels, prereqs, price, price2, type, unitcost
  itemid=170 name="Vismetal" qty=1 location=277505 price(1)=597,228 info.price=597
  itemid=99 name="Hive Fast Charge Power Cell" qty=1 location=0 price(1)=0,0 info.price=0
  itemid=169 name="NanoPigments" qty=1 location=277505 price(1)=586,224 info.price=586
  itemid=168 name="Amplification Module" qty=1 location=277505 price(1)=569,155 info.price=569
  itemid=164 name="Precious Metals" qty=1 location=277505 price(1)=65,63 info.price=65
  itemid=167 name="Simple Plastics" qty=1 location=277505 price(1)=256,97 info.price=256
  itemid=159 name="NanoFeed" qty=1 location=277505 price(1)=21,21 info.price=21
  itemid=166 name="Superconductors" qty=1 location=277505 price(1)=256,80 info.price=256
  itemid=172 name="Silksteel" qty=1 location=277505 price(1)=794,296 info.price=794
  itemid=165 name="Gyroscopes" qty=1 location=277505 price(1)=185,75 info.price=185
  sellable items: 30 (first 10 shown)
--- Desired items ---
GetNumStationDesiredItems(): 10
  [1] "Doppler Array"
  [2] "Military Research Supplies"
  [3] "Surveillance Equipment"
  [4] "Xang Xi Advanced Robotics"
  [5] "Basic Robotic Equipment"
  [6] "Agricultural Research Supplies"
  [7] "Basic Research Supplies"
  [8] "Airlock Maintenance Supplies"
  [9] "Fire-suppression system"
  [10] "Exhaust Manifold"
--- Best sell price in system for cargo (first 3 sellable) ---
  GetBestPriceInfoOfItem(170): nil, station nil
  GetBestPriceInfoOfItem(99): nil, station nil
  GetBestPriceInfoOfItem(169): nil, station nil

  - `/vtrade dump all` new sector with cargo in ship
=== VendettaTrade dump, plugin 0.2.0 ===
os.time(): 1797221587
GetCurrentSystemid(): 4
GetCurrentSectorid(): 843
SystemNames[systemid]: "Deneb"
LocationStr(sectorid): "Deneb System, Sector K-5"
ShortLocationStr(sectorid): "Deneb K-5"
AbbrLocationStr(sectorid): "Den K5"
SplitSectorID(sectorid): systemid=4 h=11 v=5
Computed label: Deneb K-5  (DIFFERS from LocationStr)
Formula (sys-1)*256+(v-1)*16+h = 843  (MATCHES sectorid)
GetSystemID(sectorid): 4
GetCurrentStationID(): 215809
GetStationName(stationid): "Deneb Meditation"
GetSectorIDOfStation(stationid): 843
GetStationFaction(stationid): 1
GetCurrentStationType(): 0
GetStationLocation(stationid): 215809
GetPlayerName(): "Esuni Mitaro"
GetMoney(): 215282
GetActiveShipName(): "Revenant MkII"
GetActiveShipCargoCount(): 25
GetActiveShipMaxCargo(): 26
--- Merch (what the station sells; price = buy_price) ---
GetNumStationMerch(): 72
  fields of item 1: desc, extendeddesc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, itemid, itemtype, locallyproduced, longdesc, mass, meshfile, meshname, name, prereqs, price, price2, type, usable, volume
  [1] itemid=1836165617 name="Deneb Rum" price=25 vol=1 mass=0.10000000149012 type="commodities" group=nil
  [2] itemid=457908666 name="Vulture" price=817 vol=150 mass=4.1999998092651 type="ship" group=nil
  [3] itemid=1655475306 name="Starflare Rocket Launcher" price=1367 vol=1 mass=0.60000002384186 type="lightweapon" group="Rocket"
  [4] itemid=3512269203 name="Valkyrie Vengeance" price=42000 vol=150 mass=3.0999999046326 type="ship" group=nil
  [5] itemid=2952643315 name="Plasma Devastator MkII" price=2168 vol=1 mass=1.2000000476837 type="heavyweapon" group="Laser"
  [6] itemid=3301744742 name="Ultra Charge Power Cell" price=2208 vol=3 mass=0.11500000208616 type="battery" group="Battery"
  [7] itemid=2150363876 name="Government-Issued Plasma Cannon" price=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [8] itemid=1143203211 name="IDF Valkyrie Vigilant" price=48000 vol=150 mass=3 type="ship" group=nil
  [9] itemid=1119407124 name="NanoFeed" price=23 vol=1 mass=0.059999998658895 type="commodities" group=nil
  [10] itemid=1510697003 name="Flechette Cannon" price=2850 vol=1 mass=0.5 type="lightweapon" group="Laser"
  [11] itemid=2282438610 name="Purified Water" price=5 vol=1 mass=0.10000000149012 type="commodities" group=nil
  [12] itemid=413148306 name="Inert Chemicals" price=18 vol=1 mass=0.10000000149012 type="commodities" group=nil
  [13] itemid=859300209 name="Mineral Scanner" price=136 vol=1 mass=0.10000000149012 type="lightweapon" group="Scanner"
  [14] itemid=3228163295 name="Carbonic Ore" price=6 vol=1 mass=0.15000000596046 type="commodities" group="ore"
  [15] itemid=2149261779 name="Pentric Mining Beam" price=2776 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [16] itemid=4070921951 name="Gauss Cannon" price=4264 vol=1 mass=1 type="lightweapon" group="Laser"
  [17] itemid=668130546 name="Chemical Spill Kit" price=750 vol=2 mass=0.20999999344349 type="commodities" group=nil
  [18] itemid=1548740570 name="Neutron Blaster MkIII" price=1250 vol=1 mass=0.40000000596046 type="lightweapon" group="Laser"
  [19] itemid=1270036326 name="Positron Blaster" price=2937 vol=1 mass=0.5 type="lightweapon" group="Laser"
  [20] itemid=2836556204 name="High-Density Mining Beam" price=2463 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [21] itemid=3026614685 name="Ragnarok" price=9000 vol=250 mass=16 type="ship" group=nil
  [22] itemid=2610979508 name="Revenant MkII" price=1499 vol=200 mass=10 type="ship" group=nil
  [23] itemid=2917335489 name="Silicate Ore" price=4 vol=1 mass=0.15000000596046 type="commodities" group="ore"
  [24] itemid=4213090619 name="Improved Mining Beam" price=225 vol=1 mass=0.5 type="lightweapon" group="MiningGun"
  [25] itemid=3508925831 name="Hornet MkII" price=5995 vol=150 mass=6 type="ship" group=nil
  [26] itemid=601413773 name="Consumer Electronics" price=466 vol=1 mass=0.079999998211861 type="commodities" group=nil
  [27] itemid=77667222 name="Concussion Mine Launcher" price=1644 vol=1 mass=1.2000000476837 type="heavyweapon" group="Mine"
  [28] itemid=41411643 name="Xithricite Mining Beam" price=1114 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [29] itemid=4213859531 name="Jackhammer Rocket Launcher" price=1330 vol=1 mass=1.2000000476837 type="heavyweapon" group="Rocket"
  [30] itemid=408170900 name="Food" price=11 vol=1 mass=0.019999999552965 type="commodities" group=nil
  [31] itemid=2391005996 name="Gauss Cannon MkII" price=4217 vol=1 mass=1 type="lightweapon" group="Laser"
  [32] itemid=1532578740 name="Centaur" price=3444 vol=250 mass=15 type="ship" group=nil
  [33] itemid=4178085631 name="Gyroscopes" price=75 vol=1 mass=0.03999999910593 type="commodities" group=nil
  [34] itemid=1862394597 name="Iceflare Rocket Launcher" price=869 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket"
  [35] itemid=3975170640 name="Behemoth" price=60000 vol=300 mass=30 type="ship" group=nil
  [36] itemid=340963927 name="Centaur MkIII" price=36000 vol=250 mass=14 type="ship" group=nil
  [37] itemid=3446621494 name="IoPhase Mining Beam" price=3007 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [38] itemid=2019591226 name="Chaos Swarm Missile Launcher" price=7037 vol=1 mass=2.5 type="heavyweapon" group="Rocket"
  [39] itemid=2087568746 name="Amplification Module" price=155 vol=1 mass=0.079999998211861 type="commodities" group=nil
  [40] itemid=212968906 name="Vulture MkIV" price=15950 vol=150 mass=3.9000000953674 type="ship" group=nil
  [41] itemid=2618205854 name="Neutron Blaster MkII" price=2706 vol=1 mass=0.60000002384186 type="lightweapon" group="Laser"
  [42] itemid=3986267413 name="Warthog" price=1462 vol=150 mass=6 type="ship" group=nil
  [43] itemid=2248893269 name="Gatling Cannon MkII" price=3300 vol=1 mass=2 type="heavyweapon" group="Laser"
  [44] itemid=188024242 name="Free Power Cell" price=0 vol=3 mass=0.10000000149012 type="battery" group="Battery"
  [45] itemid=1419899310 name="Light Power Cell" price=104 vol=3 mass=0.050000000745058 type="battery" group="Battery"
  [46] itemid=1412248534 name="EC-89" price=0 vol=125 mass=4.1999998092651 type="ship" group=nil
  [47] itemid=638966112 name="EC-104" price=1095 vol=125 mass=4.5 type="ship" group=nil
  [48] itemid=1020703052 name="Stingray Homing Missile Launcher" price=325 vol=1 mass=0.40000000596046 type="heavyweapon" group="Rocket"
  [49] itemid=1558153203 name="Bearing Grease" price=32 vol=1 mass=0.050000000745058 type="commodities" group=nil
  [50] itemid=3632691949 name="Valkyrie X-1" price=70000 vol=150 mass=3.0999999046326 type="ship" group=nil
  [51] itemid=365528699 name="Concussion Railgun" price=4000 vol=1 mass=2 type="heavyweapon" group="Cannon"
  [52] itemid=1251662104 name="Phase Blaster MkII" price=316 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [53] itemid=1902226171 name="Rail Gun" price=2263 vol=1 mass=0.80000001192093 type="lightweapon" group="Laser"
  [54] itemid=2502000664 name="Optics" price=750 vol=1 mass=0.079999998211861 type="commodities" group=nil
  [55] itemid=2258938650 name="Lightning Mine Launcher" price=3572 vol=1 mass=2.4000000953674 type="heavyweapon" group="Mine"
  [56] itemid=3985120455 name="Sunflare Rocket Launcher" price=3911 vol=1 mass=1 type="lightweapon" group="Rocket"
  [57] itemid=1380986790 name="Textured Vegetable Protein" price=110 vol=3 mass=0.20000000298023 type="commodities" group=nil
  [58] itemid=522575964 name="Heavy Power Cell" price=2191 vol=3 mass=0.125 type="battery" group="Battery"
  [59] itemid=251951976 name="Mining Beam" price=199 vol=1 mass=0.5 type="lightweapon" group="MiningGun"
  [60] itemid=1925324580 name="Superconductors" price=80 vol=1 mass=0.059999998658895 type="commodities" group=nil
  [61] itemid=4262137077 name="Rail Gun MkII" price=2552 vol=1 mass=0.80000001192093 type="lightweapon" group="Laser"
  [62] itemid=2476608260 name="Fast Charge Power Cell" price=3462 vol=3 mass=0.10999999940395 type="battery" group="Battery"
  [63] itemid=935842249 name="Screamer Rocket Launcher" price=1753 vol=1 mass=1.2000000476837 type="heavyweapon" group="Rocket"
  [64] itemid=2156484399 name="Rail Gun Advanced" price=4671 vol=1 mass=1.5 type="lightweapon" group="Laser"
  [65] itemid=31289832 name="Medium Power Cell" price=461 vol=3 mass=0.075000002980232 type="battery" group="Battery"
  [66] itemid=2335176582 name="Ishik Ore" price=32 vol=1 mass=0.15000000596046 type="commodities" group="ore"
  [67] itemid=2559105963 name="Aquean Ore" price=2 vol=1 mass=0.070000000298023 type="commodities" group="ore"
  [68] itemid=2655632578 name="Ragnarok MkII" price=27000 vol=250 mass=16 type="ship" group=nil
  [69] itemid=2901466851 name="Synthetic Hydrocarbons" price=27 vol=1 mass=0.090000003576279 type="commodities" group=nil
  [70] itemid=2903120419 name="Synthetic Gems" price=1000 vol=1 mass=0.025000000372529 type="commodities" group=nil
  [71] itemid=1144427907 name="Ferric Ore" price=16 vol=1 mass=0.20000000298023 type="commodities" group="ore"
  [72] itemid=1636638019 name="Corrosive Chemicals" price=356 vol=1 mass=0.10000000149012 type="commodities" group=nil
--- Sellable (what the station pays you; sell_price) ---
  fields of sellable 1: desc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, is_ammorepair, itemid, itemtype, locallyproduced, longdesc, name, neededlevels, prereqs, price, price2, type, unitcost
  itemid=170 name="Vismetal" qty=1 location=0 price(1)=597,228 info.price=597
  itemid=99 name="Hive Fast Charge Power Cell" qty=1 location=0 price(1)=0,0 info.price=0
  itemid=169 name="NanoPigments" qty=1 location=0 price(1)=586,224 info.price=586
  itemid=168 name="Amplification Module" qty=1 location=0 price(1)=147,155 info.price=147
  itemid=164 name="Precious Metals" qty=1 location=0 price(1)=322,63 info.price=322
  itemid=167 name="Simple Plastics" qty=1 location=0 price(1)=256,97 info.price=256
  itemid=159 name="NanoFeed" qty=1 location=0 price(1)=21,21 info.price=21
  itemid=166 name="Superconductors" qty=1 location=0 price(1)=75,80 info.price=75
  itemid=172 name="Silksteel" qty=1 location=0 price(1)=794,296 info.price=794
  itemid=165 name="Gyroscopes" qty=1 location=0 price(1)=71,75 info.price=71
  itemid=180 name="Ishik Ore" qty=1 location=0 price(1)=30,30 info.price=30
  itemid=108 name="Revenant MkII" qty=1 location=0 price(1)=1422,1499 info.price=1422
  itemid=160 name="Synthetic Hydrocarbons" qty=2 location=0 price(1)=25,25 info.price=25
  itemid=163 name="Steel" qty=1 location=0 price(1)=178,34 info.price=178
  itemid=178 name="Ferric Ore" qty=1 location=0 price(1)=15,12 info.price=15
  itemid=109 name="revenantMkII Engine" qty=1 location=0 price(1)=0,0 info.price=0
  itemid=179 name="VanAzek Ore" qty=1 location=0 price(1)=142,20 info.price=142
  itemid=161 name="Bearing Grease" qty=1 location=0 price(1)=30,32 info.price=30
  itemid=176 name="Silicate Ore" qty=1 location=0 price(1)=3,3 info.price=3
  itemid=110 name="Mining Beam" qty=1 location=0 price(1)=320,271 info.price=320
  itemid=177 name="Carbonic Ore" qty=1 location=0 price(1)=5,6 info.price=5
  itemid=175 name="Aquean Ore" qty=1 location=0 price(1)=1,2 info.price=1
  itemid=173 name="Optics" qty=1 location=0 price(1)=711,750 info.price=711
  itemid=111 name="Mineral Scanner" qty=1 location=0 price(1)=129,136 info.price=129
  itemid=174 name="Synthetic Gems" qty=1 location=0 price(1)=948,1000 info.price=948
  itemid=158 name="Food" qty=1 location=0 price(1)=10,9 info.price=10
  itemid=112 name="Plasma Cannon HX" qty=1 location=0 price(1)=514,434 info.price=514
  itemid=157 name="Purified Water" qty=1 location=0 price(1)=4,5 info.price=4
  itemid=162 name="Volatile Chemicals" qty=1 location=0 price(1)=185,33 info.price=185
  itemid=171 name="Plasteel" qty=1 location=0 price(1)=708,265 info.price=708
  sellable items: 30
--- Desired items ---
GetNumStationDesiredItems(): 10
  [1] "Doppler Array"
  [2] "Military Research Supplies"
  [3] "Surveillance Equipment"
  [4] "Xang Xi Advanced Robotics"
  [5] "Industrial Research Supplies"
  [6] "Basic Robotic Equipment"
  [7] "Agricultural Research Supplies"
  [8] "Basic Research Supplies"
  [9] "Airlock Maintenance Supplies"
  [10] "Fire-suppression system"
--- Best sell price in system for cargo (first 3 sellable) ---
  GetBestPriceInfoOfItem(170): 597, station 84301
  GetBestPriceInfoOfItem(99): nil, station nil
  GetBestPriceInfoOfItem(169): 586, station 84301

  - `/vtrade dump all` with inventory stored in station
=== VendettaTrade dump, plugin 0.2.0 ===
os.time(): 1797221846
GetCurrentSystemid(): 4
GetCurrentSectorid(): 843
SystemNames[systemid]: "Deneb"
LocationStr(sectorid): "Deneb System, Sector K-5"
ShortLocationStr(sectorid): "Deneb K-5"
AbbrLocationStr(sectorid): "Den K5"
SplitSectorID(sectorid): systemid=4 h=11 v=5
Computed label: Deneb K-5  (DIFFERS from LocationStr)
Formula (sys-1)*256+(v-1)*16+h = 843  (MATCHES sectorid)
GetSystemID(sectorid): 4
GetCurrentStationID(): 215809
GetStationName(stationid): "Deneb Meditation"
GetSectorIDOfStation(stationid): 843
GetStationFaction(stationid): 1
GetCurrentStationType(): 0
GetStationLocation(stationid): 215809
GetPlayerName(): "Esuni Mitaro"
GetMoney(): 215282
GetActiveShipName(): "Revenant MkII"
GetActiveShipCargoCount(): 0
GetActiveShipMaxCargo(): 26
--- Merch (what the station sells; price = buy_price) ---
GetNumStationMerch(): 72
  fields of item 1: desc, extendeddesc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, itemid, itemtype, locallyproduced, longdesc, mass, meshfile, meshname, name, prereqs, price, price2, type, usable, volume
  [1] itemid=1836165617 name="Deneb Rum" price=25 vol=1 mass=0.10000000149012 type="commodities" group=nil
  [2] itemid=457908666 name="Vulture" price=817 vol=150 mass=4.1999998092651 type="ship" group=nil
  [3] itemid=1655475306 name="Starflare Rocket Launcher" price=1367 vol=1 mass=0.60000002384186 type="lightweapon" group="Rocket"
  [4] itemid=3512269203 name="Valkyrie Vengeance" price=42000 vol=150 mass=3.0999999046326 type="ship" group=nil
  [5] itemid=2952643315 name="Plasma Devastator MkII" price=2168 vol=1 mass=1.2000000476837 type="heavyweapon" group="Laser"
  [6] itemid=3301744742 name="Ultra Charge Power Cell" price=2208 vol=3 mass=0.11500000208616 type="battery" group="Battery"
  [7] itemid=2150363876 name="Government-Issued Plasma Cannon" price=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [8] itemid=1143203211 name="IDF Valkyrie Vigilant" price=48000 vol=150 mass=3 type="ship" group=nil
  [9] itemid=1119407124 name="NanoFeed" price=23 vol=1 mass=0.059999998658895 type="commodities" group=nil
  [10] itemid=1510697003 name="Flechette Cannon" price=2850 vol=1 mass=0.5 type="lightweapon" group="Laser"
  [11] itemid=2282438610 name="Purified Water" price=5 vol=1 mass=0.10000000149012 type="commodities" group=nil
  [12] itemid=413148306 name="Inert Chemicals" price=18 vol=1 mass=0.10000000149012 type="commodities" group=nil
  [13] itemid=859300209 name="Mineral Scanner" price=136 vol=1 mass=0.10000000149012 type="lightweapon" group="Scanner"
  [14] itemid=3228163295 name="Carbonic Ore" price=6 vol=1 mass=0.15000000596046 type="commodities" group="ore"
  [15] itemid=2149261779 name="Pentric Mining Beam" price=2776 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [16] itemid=4070921951 name="Gauss Cannon" price=4264 vol=1 mass=1 type="lightweapon" group="Laser"
  [17] itemid=668130546 name="Chemical Spill Kit" price=750 vol=2 mass=0.20999999344349 type="commodities" group=nil
  [18] itemid=1548740570 name="Neutron Blaster MkIII" price=1250 vol=1 mass=0.40000000596046 type="lightweapon" group="Laser"
  [19] itemid=1270036326 name="Positron Blaster" price=2937 vol=1 mass=0.5 type="lightweapon" group="Laser"
  [20] itemid=2836556204 name="High-Density Mining Beam" price=2463 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [21] itemid=3026614685 name="Ragnarok" price=9000 vol=250 mass=16 type="ship" group=nil
  [22] itemid=2610979508 name="Revenant MkII" price=1499 vol=200 mass=10 type="ship" group=nil
  [23] itemid=2917335489 name="Silicate Ore" price=4 vol=1 mass=0.15000000596046 type="commodities" group="ore"
  [24] itemid=4213090619 name="Improved Mining Beam" price=225 vol=1 mass=0.5 type="lightweapon" group="MiningGun"
  [25] itemid=3508925831 name="Hornet MkII" price=5995 vol=150 mass=6 type="ship" group=nil
  [26] itemid=601413773 name="Consumer Electronics" price=466 vol=1 mass=0.079999998211861 type="commodities" group=nil
  [27] itemid=77667222 name="Concussion Mine Launcher" price=1644 vol=1 mass=1.2000000476837 type="heavyweapon" group="Mine"
  [28] itemid=41411643 name="Xithricite Mining Beam" price=1114 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [29] itemid=4213859531 name="Jackhammer Rocket Launcher" price=1330 vol=1 mass=1.2000000476837 type="heavyweapon" group="Rocket"
  [30] itemid=408170900 name="Food" price=11 vol=1 mass=0.019999999552965 type="commodities" group=nil
  [31] itemid=2391005996 name="Gauss Cannon MkII" price=4217 vol=1 mass=1 type="lightweapon" group="Laser"
  [32] itemid=1532578740 name="Centaur" price=3444 vol=250 mass=15 type="ship" group=nil
  [33] itemid=4178085631 name="Gyroscopes" price=75 vol=1 mass=0.03999999910593 type="commodities" group=nil
  [34] itemid=1862394597 name="Iceflare Rocket Launcher" price=869 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket"
  [35] itemid=3975170640 name="Behemoth" price=60000 vol=300 mass=30 type="ship" group=nil
  [36] itemid=340963927 name="Centaur MkIII" price=36000 vol=250 mass=14 type="ship" group=nil
  [37] itemid=3446621494 name="IoPhase Mining Beam" price=3007 vol=1 mass=0.5 type="heavyweapon" group="MiningGun"
  [38] itemid=2019591226 name="Chaos Swarm Missile Launcher" price=7037 vol=1 mass=2.5 type="heavyweapon" group="Rocket"
  [39] itemid=2087568746 name="Amplification Module" price=155 vol=1 mass=0.079999998211861 type="commodities" group=nil
  [40] itemid=212968906 name="Vulture MkIV" price=15950 vol=150 mass=3.9000000953674 type="ship" group=nil
  [41] itemid=2618205854 name="Neutron Blaster MkII" price=2706 vol=1 mass=0.60000002384186 type="lightweapon" group="Laser"
  [42] itemid=3986267413 name="Warthog" price=1462 vol=150 mass=6 type="ship" group=nil
  [43] itemid=2248893269 name="Gatling Cannon MkII" price=3300 vol=1 mass=2 type="heavyweapon" group="Laser"
  [44] itemid=188024242 name="Free Power Cell" price=0 vol=3 mass=0.10000000149012 type="battery" group="Battery"
  [45] itemid=1419899310 name="Light Power Cell" price=104 vol=3 mass=0.050000000745058 type="battery" group="Battery"
  [46] itemid=1412248534 name="EC-89" price=0 vol=125 mass=4.1999998092651 type="ship" group=nil
  [47] itemid=638966112 name="EC-104" price=1095 vol=125 mass=4.5 type="ship" group=nil
  [48] itemid=1020703052 name="Stingray Homing Missile Launcher" price=325 vol=1 mass=0.40000000596046 type="heavyweapon" group="Rocket"
  [49] itemid=1558153203 name="Bearing Grease" price=32 vol=1 mass=0.050000000745058 type="commodities" group=nil
  [50] itemid=3632691949 name="Valkyrie X-1" price=70000 vol=150 mass=3.0999999046326 type="ship" group=nil
  [51] itemid=365528699 name="Concussion Railgun" price=4000 vol=1 mass=2 type="heavyweapon" group="Cannon"
  [52] itemid=1251662104 name="Phase Blaster MkII" price=316 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [53] itemid=1902226171 name="Rail Gun" price=2263 vol=1 mass=0.80000001192093 type="lightweapon" group="Laser"
  [54] itemid=2502000664 name="Optics" price=750 vol=1 mass=0.079999998211861 type="commodities" group=nil
  [55] itemid=2258938650 name="Lightning Mine Launcher" price=3572 vol=1 mass=2.4000000953674 type="heavyweapon" group="Mine"
  [56] itemid=3985120455 name="Sunflare Rocket Launcher" price=3911 vol=1 mass=1 type="lightweapon" group="Rocket"
  [57] itemid=1380986790 name="Textured Vegetable Protein" price=110 vol=3 mass=0.20000000298023 type="commodities" group=nil
  [58] itemid=522575964 name="Heavy Power Cell" price=2191 vol=3 mass=0.125 type="battery" group="Battery"
  [59] itemid=251951976 name="Mining Beam" price=199 vol=1 mass=0.5 type="lightweapon" group="MiningGun"
  [60] itemid=1925324580 name="Superconductors" price=80 vol=1 mass=0.059999998658895 type="commodities" group=nil
  [61] itemid=4262137077 name="Rail Gun MkII" price=2552 vol=1 mass=0.80000001192093 type="lightweapon" group="Laser"
  [62] itemid=2476608260 name="Fast Charge Power Cell" price=3462 vol=3 mass=0.10999999940395 type="battery" group="Battery"
  [63] itemid=935842249 name="Screamer Rocket Launcher" price=1753 vol=1 mass=1.2000000476837 type="heavyweapon" group="Rocket"
  [64] itemid=2156484399 name="Rail Gun Advanced" price=4671 vol=1 mass=1.5 type="lightweapon" group="Laser"
  [65] itemid=31289832 name="Medium Power Cell" price=461 vol=3 mass=0.075000002980232 type="battery" group="Battery"
  [66] itemid=2335176582 name="Ishik Ore" price=32 vol=1 mass=0.15000000596046 type="commodities" group="ore"
  [67] itemid=2559105963 name="Aquean Ore" price=2 vol=1 mass=0.070000000298023 type="commodities" group="ore"
  [68] itemid=2655632578 name="Ragnarok MkII" price=27000 vol=250 mass=16 type="ship" group=nil
  [69] itemid=2901466851 name="Synthetic Hydrocarbons" price=27 vol=1 mass=0.090000003576279 type="commodities" group=nil
  [70] itemid=2903120419 name="Synthetic Gems" price=1000 vol=1 mass=0.025000000372529 type="commodities" group=nil
  [71] itemid=1144427907 name="Ferric Ore" price=16 vol=1 mass=0.20000000298023 type="commodities" group="ore"
  [72] itemid=1636638019 name="Corrosive Chemicals" price=356 vol=1 mass=0.10000000149012 type="commodities" group=nil
--- Sellable (what the station pays you; sell_price) ---
  fields of sellable 1: desc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, is_ammorepair, itemid, itemtype, locallyproduced, longdesc, name, neededlevels, prereqs, price, price2, type, unitcost
  itemid=170 name="Vismetal" qty=1 location=215809 price(1)=597,228 info.price=597
  itemid=99 name="Hive Fast Charge Power Cell" qty=1 location=0 price(1)=0,0 info.price=0
  itemid=169 name="NanoPigments" qty=1 location=215809 price(1)=586,224 info.price=586
  itemid=168 name="Amplification Module" qty=1 location=215809 price(1)=147,155 info.price=147
  itemid=164 name="Precious Metals" qty=1 location=215809 price(1)=322,63 info.price=322
  itemid=167 name="Simple Plastics" qty=1 location=215809 price(1)=256,97 info.price=256
  itemid=159 name="NanoFeed" qty=1 location=215809 price(1)=21,21 info.price=21
  itemid=166 name="Superconductors" qty=1 location=215809 price(1)=75,80 info.price=75
  itemid=172 name="Silksteel" qty=1 location=215809 price(1)=794,296 info.price=794
  itemid=165 name="Gyroscopes" qty=1 location=215809 price(1)=71,75 info.price=71
  itemid=180 name="Ishik Ore" qty=1 location=215809 price(1)=30,30 info.price=30
  itemid=108 name="Revenant MkII" qty=1 location=0 price(1)=1422,1499 info.price=1422
  itemid=160 name="Synthetic Hydrocarbons" qty=2 location=215809 price(1)=25,25 info.price=25
  itemid=163 name="Steel" qty=1 location=215809 price(1)=178,34 info.price=178
  itemid=178 name="Ferric Ore" qty=1 location=215809 price(1)=15,12 info.price=15
  itemid=109 name="revenantMkII Engine" qty=1 location=0 price(1)=0,0 info.price=0
  itemid=179 name="VanAzek Ore" qty=1 location=215809 price(1)=142,20 info.price=142
  itemid=161 name="Bearing Grease" qty=1 location=215809 price(1)=30,32 info.price=30
  itemid=176 name="Silicate Ore" qty=1 location=215809 price(1)=3,3 info.price=3
  itemid=110 name="Mining Beam" qty=1 location=0 price(1)=320,271 info.price=320
  itemid=177 name="Carbonic Ore" qty=1 location=215809 price(1)=5,6 info.price=5
  itemid=175 name="Aquean Ore" qty=1 location=215809 price(1)=1,2 info.price=1
  itemid=173 name="Optics" qty=1 location=215809 price(1)=711,750 info.price=711
  itemid=111 name="Mineral Scanner" qty=1 location=0 price(1)=129,136 info.price=129
  itemid=174 name="Synthetic Gems" qty=1 location=215809 price(1)=948,1000 info.price=948
  itemid=158 name="Food" qty=1 location=215809 price(1)=10,9 info.price=10
  itemid=112 name="Plasma Cannon HX" qty=1 location=0 price(1)=514,434 info.price=514
  itemid=157 name="Purified Water" qty=1 location=215809 price(1)=4,5 info.price=4
  itemid=162 name="Volatile Chemicals" qty=1 location=215809 price(1)=185,33 info.price=185
  itemid=171 name="Plasteel" qty=1 location=215809 price(1)=708,265 info.price=708
  sellable items: 30
--- Desired items ---
GetNumStationDesiredItems(): 10
  [1] "Doppler Array"
  [2] "Military Research Supplies"
  [3] "Surveillance Equipment"
  [4] "Xang Xi Advanced Robotics"
  [5] "Industrial Research Supplies"
  [6] "Basic Robotic Equipment"
  [7] "Agricultural Research Supplies"
  [8] "Basic Research Supplies"
  [9] "Airlock Maintenance Supplies"
  [10] "Fire-suppression system"
--- Best sell price in system for cargo (first 3 sellable) ---
  GetBestPriceInfoOfItem(170): nil, station nil
  GetBestPriceInfoOfItem(99): nil, station nil
  GetBestPriceInfoOfItem(169): nil, station nil

## Test 3: dump on docking

1. Type `/vtrade set debug YES`.
2. Undock and dock again.
3. **Expect:** about a second after docking, the dump prints by itself. Check the merch list is filled (not 0 items). If it is empty, that tells us market data arrives after `ENTERED_STATION`.
4. Type `/vtrade set debug NO` to turn it off.

Results: [x] Passed
  - output of dump with docking with debug set to YES

=== VendettaTrade dump, plugin 0.2.0 ===
os.time(): 1797222119
GetCurrentSystemid(): 4
GetCurrentSectorid(): 843
SystemNames[systemid]: "Deneb"
LocationStr(sectorid): "Deneb System, Sector K-5"
ShortLocationStr(sectorid): "Deneb K-5"
AbbrLocationStr(sectorid): "Den K5"
SplitSectorID(sectorid): systemid=4 h=11 v=5
Computed label: Deneb K-5  (DIFFERS from LocationStr)
Formula (sys-1)*256+(v-1)*16+h = 843  (MATCHES sectorid)
GetSystemID(sectorid): 4
GetCurrentStationID(): 215809
GetStationName(stationid): "Deneb Meditation"
GetSectorIDOfStation(stationid): 843
GetStationFaction(stationid): 1
GetCurrentStationType(): 0
GetStationLocation(stationid): 215809
GetPlayerName(): "Esuni Mitaro"
GetMoney(): 215282
GetActiveShipName(): "Revenant MkII"
GetActiveShipCargoCount(): 25
GetActiveShipMaxCargo(): 26
--- Merch (what the station sells; price = buy_price) ---
GetNumStationMerch(): 72
  fields of item 1: desc, extendeddesc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, itemid, itemtype, locallyproduced, longdesc, mass, meshfile, meshname, name, prereqs, price, price2, type, usable, volume
  [1] itemid=1836165617 name="Deneb Rum" price=25 vol=1 mass=0.10000000149012 type="commodities" group=nil
  [2] itemid=457908666 name="Vulture" price=817 vol=150 mass=4.1999998092651 type="ship" group=nil
  [3] itemid=1655475306 name="Starflare Rocket Launcher" price=1367 vol=1 mass=0.60000002384186 type="lightweapon" group="Rocket"
  [4] itemid=3512269203 name="Valkyrie Vengeance" price=42000 vol=150 mass=3.0999999046326 type="ship" group=nil
  [5] itemid=2952643315 name="Plasma Devastator MkII" price=2168 vol=1 mass=1.2000000476837 type="heavyweapon" group="Laser"
  [6] itemid=3301744742 name="Ultra Charge Power Cell" price=2208 vol=3 mass=0.11500000208616 type="battery" group="Battery"
  [7] itemid=2150363876 name="Government-Issued Plasma Cannon" price=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser"
  [8] itemid=1143203211 name="IDF Valkyrie Vigilant" price=48000 vol=150 mass=3 type="ship" group=nil
  [9] itemid=1119407124 name="NanoFeed" price=23 vol=1 mass=0.059999998658895 type="commodities" group=nil
  [10] itemid=1510697003 name="Flechette Cannon" price=2850 vol=1 mass=0.5 type="lightweapon" group="Laser"
  ... 62 more (use /vtrade dump all)
--- Sellable (what the station pays you; sell_price) ---
  fields of sellable 1: desc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, is_ammorepair, itemid, itemtype, locallyproduced, longdesc, name, neededlevels, prereqs, price, price2, type, unitcost
  itemid=170 name="Vismetal" qty=1 location=0 price(1)=597,228 info.price=597
  itemid=99 name="Hive Fast Charge Power Cell" qty=1 location=0 price(1)=0,0 info.price=0
  itemid=169 name="NanoPigments" qty=1 location=0 price(1)=586,224 info.price=586
  itemid=168 name="Amplification Module" qty=1 location=0 price(1)=147,155 info.price=147
  itemid=164 name="Precious Metals" qty=1 location=0 price(1)=322,63 info.price=322
  itemid=167 name="Simple Plastics" qty=1 location=0 price(1)=256,97 info.price=256
  itemid=159 name="NanoFeed" qty=1 location=0 price(1)=21,21 info.price=21
  itemid=166 name="Superconductors" qty=1 location=0 price(1)=75,80 info.price=75
  itemid=172 name="Silksteel" qty=1 location=0 price(1)=794,296 info.price=794
  itemid=165 name="Gyroscopes" qty=1 location=0 price(1)=71,75 info.price=71
  sellable items: 30 (first 10 shown)
--- Desired items ---
GetNumStationDesiredItems(): 10
  [1] "Doppler Array"
  [2] "Military Research Supplies"
  [3] "Surveillance Equipment"
  [4] "Xang Xi Advanced Robotics"
  [5] "Industrial Research Supplies"
  [6] "Basic Robotic Equipment"
  [7] "Agricultural Research Supplies"
  [8] "Basic Research Supplies"
  [9] "Airlock Maintenance Supplies"
  [10] "Fire-suppression system"
--- Best sell price in system for cargo (first 3 sellable) ---
  GetBestPriceInfoOfItem(170): 597, station 84301
  GetBestPriceInfoOfItem(99): nil, station nil
  GetBestPriceInfoOfItem(169): 586, station 84301

## Test 4: game events

1. Type `/vtrade events on`.
2. Do each of these and watch chat for `event ...` lines:
   - dock and undock
   - buy one unit of a commodity, then sell it back
   - jump to another sector
   - open the jettison screen with cargo aboard (for `SYSTEM_BEST_PRICE`)
3. Type `/vtrade events save` to write the last 200 events to `system4771notes.txt`, then `/vtrade events off`.
4. In api-findings.md, note each event's arguments. For the buy and sell, check whether the arguments tell us the item, the quantity and the price.

Results: [x] Passed
  - Note that the SYSTEM_BEST_PRICE refreshed on a somewhat regular basis without any event triggers while docked or flying through space. Output below.
1797222477 SYSTEM_BEST_PRICE(175, 1, 84301)
1797222477 SYSTEM_BEST_PRICE(172, 794, 84301)
1797222477 SYSTEM_BEST_PRICE(159, 22, 81501)
1797222477 SYSTEM_BEST_PRICE(158, 53, 81501)
1797222477 SYSTEM_BEST_PRICE(157, 4, 84301)
1797222477 SYSTEM_BEST_PRICE(162, 185, 84301)
1797222477 SYSTEM_BEST_PRICE(171, 708, 84301)
1797222479 INVENTORY_ADD(183)
1797222479 TRANSACTION_COMPLETED(2)
1797222479 SYSTEM_BEST_PRICE(183, 23, 84301)
1797222530 TRANSACTION_COMPLETED(3)
1797222530 STATION_UPDATE_PRICE()
1797222533 STATION_UPDATE_DESIREDITEMS()
1797222537 SYSTEM_BEST_PRICE(170, 597, 84301)
1797222537 SYSTEM_BEST_PRICE(169, 586, 84301)
1797222537 SYSTEM_BEST_PRICE(168, 569, 81501)
1797222537 SYSTEM_BEST_PRICE(173, 1470, 81501)
1797222537 SYSTEM_BEST_PRICE(167, 256, 84301)
1797222537 SYSTEM_BEST_PRICE(174, 1897, 81501)
1797222537 SYSTEM_BEST_PRICE(166, 256, 81501)
1797222537 SYSTEM_BEST_PRICE(183, 23, 84301)
1797222537 SYSTEM_BEST_PRICE(165, 185, 81501)
1797222537 SYSTEM_BEST_PRICE(180, 166, 81501)
1797222537 SYSTEM_BEST_PRICE(164, 322, 84301)
1797222537 SYSTEM_BEST_PRICE(177, 5, 84301)
1797222537 SYSTEM_BEST_PRICE(163, 178, 84301)
1797222537 SYSTEM_BEST_PRICE(178, 15, 84301)
1797222537 SYSTEM_BEST_PRICE(179, 142, 84301)
1797222537 SYSTEM_BEST_PRICE(161, 42, 81501)
1797222537 SYSTEM_BEST_PRICE(176, 3, 84301)
1797222537 SYSTEM_BEST_PRICE(160, 50, 84301)
1797222537 SYSTEM_BEST_PRICE(175, 1, 84301)
1797222537 SYSTEM_BEST_PRICE(172, 794, 84301)
1797222537 SYSTEM_BEST_PRICE(159, 22, 81501)
1797222537 SYSTEM_BEST_PRICE(158, 53, 81501)
1797222537 SYSTEM_BEST_PRICE(157, 4, 84301)
1797222537 SYSTEM_BEST_PRICE(162, 185, 84301)
1797222537 SYSTEM_BEST_PRICE(171, 708, 84301)
1797222548 INVENTORY_REMOVE(183)
1797222548 TRANSACTION_COMPLETED(4)
1797222588 INVENTORY_ADD(184)
1797222588 TRANSACTION_COMPLETED(5)
1797222588 SYSTEM_BEST_PRICE(184, 23, 84301)
1797222593 STATION_UPDATE_DESIREDITEMS()
1797222597 SYSTEM_BEST_PRICE(170, 597, 84301)
1797222597 SYSTEM_BEST_PRICE(169, 586, 84301)
1797222597 SYSTEM_BEST_PRICE(184, 23, 84301)
1797222597 SYSTEM_BEST_PRICE(168, 569, 81501)
1797222597 SYSTEM_BEST_PRICE(173, 1470, 81501)
1797222597 SYSTEM_BEST_PRICE(167, 256, 84301)
1797222597 SYSTEM_BEST_PRICE(174, 1897, 81501)
1797222597 SYSTEM_BEST_PRICE(166, 256, 81501)
1797222597 SYSTEM_BEST_PRICE(165, 185, 81501)
1797222597 SYSTEM_BEST_PRICE(180, 166, 81501)
1797222597 SYSTEM_BEST_PRICE(164, 322, 84301)
1797222597 SYSTEM_BEST_PRICE(177, 5, 84301)
1797222597 SYSTEM_BEST_PRICE(163, 178, 84301)
1797222597 SYSTEM_BEST_PRICE(178, 15, 84301)
1797222597 SYSTEM_BEST_PRICE(179, 142, 84301)
1797222597 SYSTEM_BEST_PRICE(161, 42, 81501)
1797222597 SYSTEM_BEST_PRICE(176, 3, 84301)
1797222597 SYSTEM_BEST_PRICE(160, 50, 84301)
1797222597 SYSTEM_BEST_PRICE(175, 1, 84301)
1797222597 SYSTEM_BEST_PRICE(172, 794, 84301)
1797222597 SYSTEM_BEST_PRICE(159, 22, 81501)
1797222597 SYSTEM_BEST_PRICE(158, 53, 81501)
1797222597 SYSTEM_BEST_PRICE(157, 4, 84301)
1797222597 SYSTEM_BEST_PRICE(162, 185, 84301)
1797222597 SYSTEM_BEST_PRICE(171, 708, 84301)
1797222623 LEAVING_STATION()
1797222623 SYSTEM_BEST_PRICE(170, 597, 84301)
1797222623 SYSTEM_BEST_PRICE(169, 586, 84301)
1797222623 SYSTEM_BEST_PRICE(184, 23, 84301)
1797222623 SYSTEM_BEST_PRICE(168, 569, 81501)
1797222623 SYSTEM_BEST_PRICE(173, 1470, 81501)
1797222623 SYSTEM_BEST_PRICE(167, 256, 84301)
1797222623 SYSTEM_BEST_PRICE(174, 1897, 81501)
1797222623 SYSTEM_BEST_PRICE(166, 256, 81501)
1797222623 SYSTEM_BEST_PRICE(165, 185, 81501)
1797222623 SYSTEM_BEST_PRICE(180, 166, 81501)
1797222623 SYSTEM_BEST_PRICE(164, 322, 84301)
1797222623 SYSTEM_BEST_PRICE(177, 5, 84301)
1797222623 SYSTEM_BEST_PRICE(163, 178, 84301)
1797222623 SYSTEM_BEST_PRICE(178, 15, 84301)
1797222623 SYSTEM_BEST_PRICE(179, 142, 84301)
1797222623 SYSTEM_BEST_PRICE(161, 42, 81501)
1797222623 SYSTEM_BEST_PRICE(176, 3, 84301)
1797222623 SYSTEM_BEST_PRICE(160, 50, 84301)
1797222623 SYSTEM_BEST_PRICE(175, 1, 84301)
1797222623 SYSTEM_BEST_PRICE(172, 794, 84301)
1797222623 SYSTEM_BEST_PRICE(159, 22, 81501)
1797222623 SYSTEM_BEST_PRICE(158, 53, 81501)
1797222623 SYSTEM_BEST_PRICE(157, 4, 84301)
1797222623 SYSTEM_BEST_PRICE(162, 185, 84301)
1797222623 SYSTEM_BEST_PRICE(171, 708, 84301)
1797222657 SYSTEM_BEST_PRICE(170, 597, 84301)
1797222657 SYSTEM_BEST_PRICE(169, 586, 84301)
1797222657 SYSTEM_BEST_PRICE(184, 23, 84301)
1797222657 SYSTEM_BEST_PRICE(168, 569, 81501)
1797222657 SYSTEM_BEST_PRICE(173, 1470, 81501)
1797222657 SYSTEM_BEST_PRICE(167, 256, 84301)
1797222657 SYSTEM_BEST_PRICE(174, 1897, 81501)
1797222657 SYSTEM_BEST_PRICE(166, 256, 81501)
1797222657 SYSTEM_BEST_PRICE(165, 185, 81501)
1797222657 SYSTEM_BEST_PRICE(180, 166, 81501)
1797222657 SYSTEM_BEST_PRICE(164, 322, 84301)
1797222657 SYSTEM_BEST_PRICE(177, 5, 84301)
1797222657 SYSTEM_BEST_PRICE(163, 178, 84301)
1797222657 SYSTEM_BEST_PRICE(178, 15, 84301)
1797222657 SYSTEM_BEST_PRICE(179, 142, 84301)
1797222657 SYSTEM_BEST_PRICE(161, 42, 81501)
1797222657 SYSTEM_BEST_PRICE(176, 3, 84301)
1797222657 SYSTEM_BEST_PRICE(160, 50, 84301)
1797222657 SYSTEM_BEST_PRICE(175, 1, 84301)
1797222657 SYSTEM_BEST_PRICE(172, 794, 84301)
1797222657 SYSTEM_BEST_PRICE(159, 22, 81501)
1797222657 SYSTEM_BEST_PRICE(158, 53, 81501)
1797222657 SYSTEM_BEST_PRICE(157, 4, 84301)
1797222657 SYSTEM_BEST_PRICE(162, 185, 84301)
1797222657 SYSTEM_BEST_PRICE(171, 708, 84301)
1797222691 SECTOR_CHANGED(813)
1797222691 SYSTEM_BEST_PRICE(170, 597, 81501)
1797222691 SYSTEM_BEST_PRICE(169, 586, 81501)
1797222691 SYSTEM_BEST_PRICE(184, 23, 81501)
1797222691 SYSTEM_BEST_PRICE(168, 569, 81501)
1797222691 SYSTEM_BEST_PRICE(167, 256, 81501)
1797222691 SYSTEM_BEST_PRICE(174, 1897, 81501)
1797222691 SYSTEM_BEST_PRICE(166, 256, 81501)
1797222691 SYSTEM_BEST_PRICE(173, 1470, 81501)
1797222691 SYSTEM_BEST_PRICE(165, 185, 81501)
1797222691 SYSTEM_BEST_PRICE(180, 166, 81501)
1797222691 SYSTEM_BEST_PRICE(164, 322, 81501)
1797222691 SYSTEM_BEST_PRICE(177, 5, 81501)
1797222691 SYSTEM_BEST_PRICE(163, 178, 81501)
1797222691 SYSTEM_BEST_PRICE(178, 15, 81501)
1797222691 SYSTEM_BEST_PRICE(179, 142, 81501)
1797222691 SYSTEM_BEST_PRICE(161, 42, 81501)
1797222691 SYSTEM_BEST_PRICE(176, 3, 81501)
1797222691 SYSTEM_BEST_PRICE(160, 50, 81501)
1797222691 SYSTEM_BEST_PRICE(175, 1, 81501)
1797222691 SYSTEM_BEST_PRICE(172, 794, 81501)
1797222691 SYSTEM_BEST_PRICE(159, 22, 81501)
1797222691 SYSTEM_BEST_PRICE(158, 53, 81501)
1797222691 SYSTEM_BEST_PRICE(157, 4, 81501)
1797222691 SYSTEM_BEST_PRICE(162, 185, 81501)
1797222691 SYSTEM_BEST_PRICE(171, 708, 81501)
1797222709 INVENTORY_UPDATE(108)
1797222710 INVENTORY_UPDATE(108)
1797222726 INVENTORY_UPDATE(108)
1797222751 SYSTEM_BEST_PRICE(170, 597, 81501)
1797222751 SYSTEM_BEST_PRICE(169, 586, 81501)
1797222751 SYSTEM_BEST_PRICE(184, 23, 81501)
1797222751 SYSTEM_BEST_PRICE(168, 569, 81501)
1797222751 SYSTEM_BEST_PRICE(167, 256, 81501)
1797222751 SYSTEM_BEST_PRICE(174, 1897, 81501)
1797222751 SYSTEM_BEST_PRICE(166, 256, 81501)
1797222751 SYSTEM_BEST_PRICE(173, 1470, 81501)
1797222751 SYSTEM_BEST_PRICE(165, 185, 81501)
1797222751 SYSTEM_BEST_PRICE(180, 166, 81501)
1797222751 SYSTEM_BEST_PRICE(164, 322, 81501)
1797222751 SYSTEM_BEST_PRICE(177, 5, 81501)
1797222751 SYSTEM_BEST_PRICE(163, 178, 81501)
1797222751 SYSTEM_BEST_PRICE(178, 15, 81501)
1797222751 SYSTEM_BEST_PRICE(179, 142, 81501)
1797222751 SYSTEM_BEST_PRICE(161, 42, 81501)
1797222751 SYSTEM_BEST_PRICE(176, 3, 81501)
1797222751 SYSTEM_BEST_PRICE(160, 50, 81501)
1797222751 SYSTEM_BEST_PRICE(175, 1, 81501)
1797222751 SYSTEM_BEST_PRICE(172, 794, 81501)
1797222751 SYSTEM_BEST_PRICE(159, 22, 81501)
1797222751 SYSTEM_BEST_PRICE(158, 53, 81501)
1797222751 SYSTEM_BEST_PRICE(157, 4, 81501)
1797222751 SYSTEM_BEST_PRICE(162, 185, 81501)
1797222751 SYSTEM_BEST_PRICE(171, 708, 81501)
1797222776 SECTOR_CHANGED(797)
1797222776 SYSTEM_BEST_PRICE(170, 597, 81501)
1797222776 SYSTEM_BEST_PRICE(169, 586, 81501)
1797222776 SYSTEM_BEST_PRICE(184, 23, 81501)
1797222776 SYSTEM_BEST_PRICE(168, 569, 81501)
1797222776 SYSTEM_BEST_PRICE(167, 256, 81501)
1797222776 SYSTEM_BEST_PRICE(174, 1897, 81501)
1797222776 SYSTEM_BEST_PRICE(166, 256, 81501)
1797222776 SYSTEM_BEST_PRICE(173, 1470, 81501)
1797222776 SYSTEM_BEST_PRICE(165, 185, 81501)
1797222776 SYSTEM_BEST_PRICE(180, 166, 81501)
1797222776 SYSTEM_BEST_PRICE(164, 322, 81501)
1797222776 SYSTEM_BEST_PRICE(177, 5, 81501)
1797222776 SYSTEM_BEST_PRICE(163, 178, 81501)
1797222776 SYSTEM_BEST_PRICE(178, 15, 81501)
1797222776 SYSTEM_BEST_PRICE(179, 142, 81501)
1797222776 SYSTEM_BEST_PRICE(161, 42, 81501)
1797222776 SYSTEM_BEST_PRICE(176, 3, 81501)
1797222776 SYSTEM_BEST_PRICE(160, 50, 81501)
1797222776 SYSTEM_BEST_PRICE(175, 1, 81501)
1797222776 SYSTEM_BEST_PRICE(172, 794, 81501)
1797222776 SYSTEM_BEST_PRICE(159, 22, 81501)
1797222776 SYSTEM_BEST_PRICE(158, 53, 81501)
1797222776 SYSTEM_BEST_PRICE(157, 4, 81501)
1797222776 SYSTEM_BEST_PRICE(162, 185, 81501)
1797222776 SYSTEM_BEST_PRICE(171, 708, 81501)

## Test 5: `/vtrade ping` to a listener on Windows

You need Python 3 on Windows.

1. In a terminal in the repository folder, run `python tools/listen.py`. It prints `Listening on 127.0.0.1:47700`. If Windows Firewall asks, allow access on private networks.
2. In the game, type `/vtrade ping`.
3. **Expect in the game:** `Connected to 127.0.0.1:47700`, then `Ping OK, the line arrived and the listener replied: {"ack": "ping-..."}`, then `Socket closed with: Disconnect` (or another method name).
4. **Expect in the terminal:** a line with `-> {"char":"<your character>", ... "type":"hello" ...}` and a line with `<- {"ack": ...}`.
5. Stop the listener (Ctrl+C) and type `/vtrade ping` again. **Expect:** one line saying `Ping FAILED at connect: ...`, and the game keeps running normally. Copy the error text.
6. Copy the `Socket closed with:` line into api-findings.md. If it says `no close method found`, say so; Phase 1 needs to know.

Results: [x] Passed
  - Output from terminal after ping
PS C:\Games\Vendetta-Plugin\phase-0.2.0\vendetta-trade-plugin-claude-project-thread-gdjfad> python tools/listen.py
Listening on 127.0.0.1:47700. Type /vtrade ping in the game.
22:39:23 connection from 127.0.0.1:55738
22:39:23 127.0.0.1:55738 -> {"char":"Esuni Mitaro","id":"ping-1797223163-172874","payload":{"plugin_version":"0.2.0","test":"ping"},"plugin":"0.2.0","ts":1797223163,"type":"hello","v":1}
22:39:23 127.0.0.1:55738 <- {"ack": "ping-1797223163-172874"}
22:39:23 127.0.0.1:55738 closed

## Test 6: `/vtrade ping` to a Docker container

Docker Desktop must be running.

1. In the repository folder, run one of these:
   - Command Prompt: `docker run --rm -p 127.0.0.1:47700:47700 -v "%cd%\tools:/tools" python:3.12-slim python /tools/listen.py --host 0.0.0.0`
   - PowerShell: `docker run --rm -p 127.0.0.1:47700:47700 -v "${PWD}\tools:/tools" python:3.12-slim python /tools/listen.py --host 0.0.0.0`
2. In the game, type `/vtrade ping`.
3. **Expect** the same results as Test 5. Stop the container with Ctrl+C.

Results: [x] Passed
  - Output below from terminal window
PS C:\Games\Vendetta-Plugin\phase-0.2.0\vendetta-trade-plugin-claude-project-thread-gdjfad> docker run --rm -p 127.0.0.1:47700:47700 -v "${PWD}\tools:/tools" python:3.12-slim python /tools/listen.py --host 0.0.0.0
Unable to find image 'python:3.12-slim' locally
3.12-slim: Pulling from library/python
286d8c291daa: Pull complete
30cf67d7101c: Pull complete
40748add9f4f: Pull complete
e3e428093f5e: Pull complete
21a336b2ac9e: Download complete
111e8faa2bc5: Download complete
Digest: sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
Status: Downloaded newer image for python:3.12-slim
Listening on 0.0.0.0:47700. Type /vtrade ping in the game.
04:49:02 connection from 172.17.0.1:50060
04:49:02 172.17.0.1:50060 -> {"char":"Esuni Mitaro","id":"ping-1797223742-694996","payload":{"plugin_version":"0.2.0","test":"ping"},"plugin":"0.2.0","ts":1797223742,"type":"hello","v":1}
04:49:02 172.17.0.1:50060 <- {"ack": "ping-1797223742-694996"}
04:49:02 172.17.0.1:50060 closed

## Test 7: cache file across a restart

This tests [decision 0008](decisions/0008-outbox-persistence.md): can a dedicated file hold the outbox?

1. Type `/vtrade cachetest write 64`. **Expect:** `Wrote ... bytes ... in 0.xx s` and `Immediate read-back: OK`. Note whether the game paused while writing.
2. Quit the game completely and start it again.
3. Type `/vtrade cachetest read`. **Expect:** `OK: ... bytes, checksum matches`.
4. Repeat steps 1 to 3 with bigger sizes: `512`, then `4096` (4 MB). Stop at the first size that fails or makes the game pause noticeably.
5. Record in api-findings.md: the largest size that worked, the time each write took, and any `DIFFERENT` or `FAILED` lines.
6. When done, type `/vtrade cachetest clear` to empty the test file.

For scale: the outbox cap in the spec is 5,000 messages. A station snapshot is roughly 1 to 3 KB, so a full outbox is a few MB.

Results: [x] Passed
  - All checksums successful. No noticable dips in performance. I was undocked from a station, but there were not a lot of ships around to notice a performance hit at any cachetest size.

## Round 2 (plugin 0.2.1)

Round 1 answered most questions. These tests cover what it left open, mainly what the plugin needs to record trades correctly in Phase 1. Copy the new plugin files over the old ones first and check `/vtrade status` shows `0.2.1`.

New in 0.2.1:
- `/vtrade dump` also shows `itemtype`, `price2` and `local` for merch; `itemtype`, `price2`, `unitcost` and `GetInventoryItemUnitCost` for sellable items; the station ID taken apart as sector and number; and where the best-price location is.
- `/vtrade events on` now hides `SYSTEM_BEST_PRICE` in chat (it is still saved). `/vtrade events all` shows it too. Events now show extra facts: item name, quantity and location for inventory events, credits and the change in credits for trades. The saved log holds the last 1,000 events.
- `/vtrade idscan` looks up every possible station ID in every system and saves the list as CSV.

### Test 8: linking your items to the station's items

1. Dock at a station that sells a commodity you carry, or buy one unit of something.
2. Type `/vtrade dump all`.
3. Find the same goods in the merch list and in the sellable list (for example NanoFeed). Compare their `itemtype` numbers.
4. **Answer:** is `itemtype` the same in both lists? Is the merch `itemid` equal to the merch `itemtype`, or different?
5. For a few sellable items, are `unitcost`, `GetInventoryItemUnitCost` and the second `price(1)` number all equal? Do they match what you paid?
6. Also copy the line `GetStationMerchInfo(0): ...; GetStationMerchInfo(n+1): ...`. Both should be `nil`.

### Test 9: tracing a trade

1. Dock, then type `/vtrade events on`.
2. Buy 3 units of one commodity. Then sell 2 of them back. Then sell the last one.
3. Type `/vtrade events save`, then `/vtrade events off`.
4. Copy the lines from `ENTERED_STATION` to the end. For each trade, check:
   - `ENTERED_STATION ... merch=N`: is N the full merch count (not 0)? This tells us whether the market is ready the moment you dock.
   - `INVENTORY_ADD` / `INVENTORY_UPDATE` / `INVENTORY_REMOVE`: which one fires for a partial sale, and does `qty` show the amount left?
   - `TRANSACTION_COMPLETED ... change=`: is the change in credits exactly quantity × price?

### Test 10: are best prices from other stations real?

1. In Deneb, with some cargo aboard, type `/vtrade events all` and wait about a minute for a `SYSTEM_BEST_PRICE` burst.
2. Note three items whose best price is `at Deneb O-3 station 1` (Ellias Stand) and their prices.
3. Fly to Ellias Stand (Deneb O-3), dock, and type `/vtrade dump all`.
4. **Answer:** does Ellias Stand pay those prices for those items?

### Test 11: station ID scan

1. Type `/vtrade idscan`. It takes a few seconds and prints `Scan done: N stations in M systems.`
2. Copy `settings/<character>/system4772notes.txt` into the repository as `db-batch/seed/station_ids.csv` (or paste it into the thread).
3. **Answer:** how many stations did it find? The seed list has 111. If it found 0, the game only knows stations you are near, which is also useful to know.

### Test 12: details round 1 did not record

1. With `python tools/listen.py` running, type `/vtrade ping` and copy the `Socket closed with:` line from chat.
2. Stop the listener (Ctrl+C should now work), type `/vtrade ping` again and copy the `Ping FAILED at connect:` line.
3. Type `/vtrade cachetest write 4096` and copy the `Wrote ... in N s` line. Then try `/vtrade cachetest write 8192` and copy that line too. Restart and type `/vtrade cachetest read`.
4. Type `/vtrade cachetest clear`.

### Test 13: desired items outside Itani space

1. Dock at a Serco or UIT station and type `/vtrade dump`.
2. **Answer:** is the desired-items list the same as at Esta Outpost and Deneb Meditation? Also note `GetStationFaction`.

## Afterwards

- Tick the Phase 0 items in `docs/DESIGN.md` that passed.
- Write the answers in [api-findings.md](api-findings.md) and add a row to its test log.
- Remove the `GUESS:` comments in the plugin for anything now confirmed.
