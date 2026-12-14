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
  - Output below for Carbonic Ore: itemtype in buy list (station stock) is the foreign key for itemid in the sell list (player cargo)
  itemid=177 itemtype=3228163295 name="Carbonic Ore" qty=1 location=0 price(1)=5,6 info.price=5 price2=0 unitcost=6 GetInventoryItemUnitCost=6
  [23] itemid=3228163295 itemtype=3228163295 name="Carbonic Ore" price=6 price2=0 vol=1 mass=0.15000000596046 type="commodities" group="ore" local=false
4. **Answer:** is `itemtype` the same in both lists? Is the merch `itemid` equal to the merch `itemtype`, or different?
5. For a few sellable items, are `unitcost`, `GetInventoryItemUnitCost` and the second `price(1)` number all equal? Do they match what you paid?
  - Yes
6. Also copy the line `GetStationMerchInfo(0): ...; GetStationMerchInfo(n+1): ...`. Both should be `nil`.
  - Yes

  - Full output from number 2 below
=== VendettaTrade dump, plugin 0.2.1 ===
os.time(): 1797256238
GetCurrentSystemid(): 4
GetCurrentSectorid(): 815
SystemNames[systemid]: "Deneb"
LocationStr(sectorid): "Deneb System, Sector O-3"
ShortLocationStr(sectorid): "Deneb O-3"
AbbrLocationStr(sectorid): "Den O3"
SplitSectorID(sectorid): systemid=4 h=15 v=3
Computed label: Deneb O-3  (MATCHES ShortLocationStr)
Formula (sys-1)*256+(v-1)*16+h = 815  (MATCHES sectorid)
GetSystemID(sectorid): 4
GetCurrentStationID(): 208641
GetStationName(stationid): "Ellias Stand"
GetSectorIDOfStation(stationid): 815
GetStationFaction(stationid): 1
GetCurrentStationType(): 0
GetStationLocation(stationid): 208641
Station ID as sectorid*256+n: sector 815 (Deneb O-3), n=1  (MATCHES this sector)
GetPlayerName(): "Esuni Mitaro"
GetMoney(): 214129
GetActiveShipName(): "Revenant MkII"
GetActiveShipCargoCount(): 26
GetActiveShipMaxCargo(): 26
--- Merch (what the station sells; price = buy_price) ---
GetNumStationMerch(): 118
GetStationMerchInfo(0): nil; GetStationMerchInfo(n+1): nil
  fields of item 1: desc, extendeddesc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, itemid, itemtype, locallyproduced, longdesc, mass, meshfile, meshname, name, prereqs, price, price2, type, usable, volume
  [1] itemid=1836165617 itemtype=1836165617 name="Deneb Rum" price=25 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=true
  [2] itemid=3290029016 itemtype=3290029016 name="Plasma Cannon MkIII" price=300 price2=0 vol=1 mass=0.30000001192093 type="lightweapon" group="Laser" local=true
  [3] itemid=457908666 itemtype=457908666 name="Vulture" price=817 price2=1 vol=150 mass=4.1999998092651 type="ship" group=nil local=true
  [4] itemid=1655475306 itemtype=1655475306 name="Starflare Rocket Launcher" price=1367 price2=1 vol=1 mass=0.60000002384186 type="lightweapon" group="Rocket" local=true
  [5] itemid=2102217647 itemtype=2102217647 name="MagnetoTwin Mining Beam" price=2078 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [6] itemid=3512269203 itemtype=3512269203 name="Valkyrie Vengeance" price=42000 price2=12 vol=150 mass=3.0999999046326 type="ship" group=nil local=true
  [7] itemid=2952643315 itemtype=2952643315 name="Plasma Devastator MkII" price=2168 price2=1 vol=1 mass=1.2000000476837 type="heavyweapon" group="Laser" local=true
  [8] itemid=3301744742 itemtype=3301744742 name="Ultra Charge Power Cell" price=2208 price2=5 vol=3 mass=0.11500000208616 type="battery" group="Battery" local=true
  [9] itemid=2341916540 itemtype=2341916540 name="Mining Beam MkII" price=792 price2=1 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [10] itemid=2150363876 itemtype=2150363876 name="Government-Issued Plasma Cannon" price=0 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [11] itemid=1143203211 itemtype=1143203211 name="IDF Valkyrie Vigilant" price=48000 price2=15 vol=150 mass=3 type="ship" group=nil local=true
  [12] itemid=580662589 itemtype=580662589 name="Atlas MkII" price=5499 price2=5 vol=200 mass=9.5 type="ship" group=nil local=true
  [13] itemid=1119407124 itemtype=1119407124 name="NanoFeed" price=24 price2=0 vol=1 mass=0.059999998658895 type="commodities" group=nil local=false
  [14] itemid=595219148 itemtype=595219148 name="DeniPhase Mining Beam" price=3176 price2=4 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [15] itemid=1510697003 itemtype=1510697003 name="Flechette Cannon" price=2850 price2=1 vol=1 mass=0.5 type="lightweapon" group="Laser" local=true
  [16] itemid=1911378431 itemtype=1911378431 name="Radiation Containment Kit" price=3300 price2=0 vol=3 mass=0.25999999046326 type="commodities" group=nil local=true
  [17] itemid=2282438610 itemtype=2282438610 name="Purified Water" price=5 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=false
  [18] itemid=413148306 itemtype=413148306 name="Inert Chemicals" price=18 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=false
  [19] itemid=859300209 itemtype=859300209 name="Mineral Scanner" price=136 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Scanner" local=true
  [20] itemid=3214413161 itemtype=3214413161 name="Centurion" price=242 price2=1 vol=150 mass=4.1999998092651 type="ship" group=nil local=true
  [21] itemid=3902155700 itemtype=3902155700 name="Vulture MkIII" price=7499 price2=7 vol=150 mass=4 type="ship" group=nil local=true
  [22] itemid=549698116 itemtype=549698116 name="Vulture MkII" price=2349 price2=3 vol=150 mass=4.1999998092651 type="ship" group=nil local=true
  [23] itemid=3228163295 itemtype=3228163295 name="Carbonic Ore" price=6 price2=0 vol=1 mass=0.15000000596046 type="commodities" group="ore" local=false
  [24] itemid=2149261779 itemtype=2149261779 name="Pentric Mining Beam" price=2776 price2=3 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [25] itemid=1004549788 itemtype=1004549788 name="Warthog MkIII" price=8399 price2=5 vol=150 mass=5.5 type="ship" group=nil local=true
  [26] itemid=4070921951 itemtype=4070921951 name="Gauss Cannon" price=4264 price2=3 vol=1 mass=1 type="lightweapon" group="Laser" local=true
  [27] itemid=953583670 itemtype=953583670 name="Ragnarok MkIII" price=60000 price2=10 vol=250 mass=16 type="ship" group=nil local=true
  [28] itemid=1548740570 itemtype=1548740570 name="Neutron Blaster MkIII" price=1250 price2=4 vol=1 mass=0.40000000596046 type="lightweapon" group="Laser" local=true
  [29] itemid=1270036326 itemtype=1270036326 name="Positron Blaster" price=2937 price2=2 vol=1 mass=0.5 type="lightweapon" group="Laser" local=true
  [30] itemid=2836556204 itemtype=2836556204 name="High-Density Mining Beam" price=2463 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [31] itemid=463341380 itemtype=463341380 name="Gemini Homing Missile Launcher" price=1384 price2=3 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket" local=true
  [32] itemid=3026614685 itemtype=3026614685 name="Ragnarok" price=9000 price2=5 vol=250 mass=16 type="ship" group=nil local=true
  [33] itemid=3745464393 itemtype=3745464393 name="Repair Module MkII" price=2636 price2=1 vol=1 mass=2.4000000953674 type="heavyweapon" group="Charge" local=true
  [34] itemid=2610979508 itemtype=2610979508 name="Revenant MkII" price=1499 price2=2 vol=200 mass=10 type="ship" group=nil local=true
  [35] itemid=1039533688 itemtype=1039533688 name="Centurion MkIII" price=4995 price2=5 vol=150 mass=4.1999998092651 type="ship" group=nil local=true
  [36] itemid=3038547509 itemtype=3038547509 name="Revenant MkIII" price=4399 price2=3 vol=200 mass=9.8000001907349 type="ship" group=nil local=true
  [37] itemid=962542523 itemtype=962542523 name="Plasma Eliminator MkII" price=2270 price2=0 vol=1 mass=1.3999999761581 type="heavyweapon" group="Laser" local=false
  [38] itemid=3607229514 itemtype=3607229514 name="Protective Outerwear" price=1280 price2=0 vol=1 mass=0.059999998658895 type="commodities" group=nil local=true
  [39] itemid=2917335489 itemtype=2917335489 name="Silicate Ore" price=4 price2=0 vol=1 mass=0.15000000596046 type="commodities" group="ore" local=false
  [40] itemid=4213090619 itemtype=4213090619 name="Improved Mining Beam" price=225 price2=0 vol=1 mass=0.5 type="lightweapon" group="MiningGun" local=true
  [41] itemid=4097096271 itemtype=4097096271 name="EC-107" price=995 price2=0 vol=125 mass=3.7000000476837 type="ship" group=nil local=true
  [42] itemid=1436583647 itemtype=1436583647 name="Mining Beam" price=271 price2=0 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [43] itemid=3508925831 itemtype=3508925831 name="Hornet MkII" price=5995 price2=2 vol=150 mass=6 type="ship" group=nil local=true
  [44] itemid=601413773 itemtype=601413773 name="Consumer Electronics" price=466 price2=0 vol=1 mass=0.079999998211861 type="commodities" group=nil local=true
  [45] itemid=77667222 itemtype=77667222 name="Concussion Mine Launcher" price=1644 price2=2 vol=1 mass=1.2000000476837 type="heavyweapon" group="Mine" local=true
  [46] itemid=3598361449 itemtype=3598361449 name="Plasma Cannon MkII" price=140 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [47] itemid=1740144867 itemtype=1740144867 name="Heliocene Mining Beam" price=2661 price2=3 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [48] itemid=41411643 itemtype=41411643 name="Xithricite Mining Beam" price=1114 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [49] itemid=428478490 itemtype=428478490 name="Hornet MkIII" price=18199 price2=4 vol=150 mass=5.8000001907349 type="ship" group=nil local=true
  [50] itemid=4213859531 itemtype=4213859531 name="Jackhammer Rocket Launcher" price=1340 price2=1 vol=1 mass=1.2000000476837 type="heavyweapon" group="Rocket" local=true
  [51] itemid=2391005996 itemtype=2391005996 name="Gauss Cannon MkII" price=4217 price2=4 vol=1 mass=1 type="lightweapon" group="Laser" local=true
  [52] itemid=1532578740 itemtype=1532578740 name="Centaur" price=3444 price2=7 vol=250 mass=15 type="ship" group=nil local=true
  [53] itemid=1862394597 itemtype=1862394597 name="Iceflare Rocket Launcher" price=869 price2=1 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket" local=true
  [54] itemid=3975170640 itemtype=3975170640 name="Behemoth" price=60000 price2=12 vol=300 mass=30 type="ship" group=nil local=true
  [55] itemid=340963927 itemtype=340963927 name="Centaur MkIII" price=36000 price2=9 vol=250 mass=14 type="ship" group=nil local=true
  [56] itemid=3172286824 itemtype=3172286824 name="Warthog Mineral Extractor" price=38500 price2=5 vol=150 mass=6 type="ship" group=nil local=true
  [57] itemid=3446621494 itemtype=3446621494 name="IoPhase Mining Beam" price=3007 price2=4 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [58] itemid=2752581042 itemtype=2752581042 name="EC-98" price=109 price2=0 vol=125 mass=4 type="ship" group=nil local=true
  [59] itemid=2019591226 itemtype=2019591226 name="Chaos Swarm Missile Launcher" price=7037 price2=1 vol=1 mass=2.5 type="heavyweapon" group="Rocket" local=true
  [60] itemid=212968906 itemtype=212968906 name="Vulture MkIV" price=15950 price2=7 vol=150 mass=3.9000000953674 type="ship" group=nil local=true
  [61] itemid=1331469930 itemtype=1331469930 name="Pilot Safety Harness" price=2750 price2=0 vol=3 mass=0.23000000417233 type="commodities" group=nil local=true
  [62] itemid=2618205854 itemtype=2618205854 name="Neutron Blaster MkII" price=2706 price2=3 vol=1 mass=0.60000002384186 type="lightweapon" group="Laser" local=true
  [63] itemid=3986267413 itemtype=3986267413 name="Warthog" price=1462 price2=1 vol=150 mass=6 type="ship" group=nil local=true
  [64] itemid=2809086257 itemtype=2809086257 name="Warthog MkII" price=4495 price2=3 vol=150 mass=5.6999998092651 type="ship" group=nil local=true
  [65] itemid=638614288 itemtype=638614288 name="YellowJacket Missile Launcher" price=2584 price2=0 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket" local=true
  [66] itemid=1298903958 itemtype=1298903958 name="Locust Swarm Missile Launcher" price=4821 price2=1 vol=1 mass=2.5 type="heavyweapon" group="Rocket" local=true
  [67] itemid=2248893269 itemtype=2248893269 name="Gatling Cannon MkII" price=3300 price2=1 vol=1 mass=2 type="heavyweapon" group="Laser" local=true
  [68] itemid=3647720907 itemtype=3647720907 name="Gatling Cannon" price=3201 price2=1 vol=1 mass=0.80000001192093 type="heavyweapon" group="Laser" local=true
  [69] itemid=188024242 itemtype=188024242 name="Free Power Cell" price=0 price2=0 vol=3 mass=0.10000000149012 type="battery" group="Battery" local=true
  [70] itemid=1419899310 itemtype=1419899310 name="Light Power Cell" price=104 price2=0 vol=3 mass=0.050000000745058 type="battery" group="Battery" local=true
  [71] itemid=1412248534 itemtype=1412248534 name="EC-89" price=0 price2=0 vol=125 mass=4.1999998092651 type="ship" group=nil local=true
  [72] itemid=1387144557 itemtype=1387144557 name="Plasma Devastator" price=2453 price2=1 vol=1 mass=1.2000000476837 type="heavyweapon" group="Laser" local=true
  [73] itemid=638966112 itemtype=638966112 name="EC-104" price=1095 price2=0 vol=125 mass=4.5 type="ship" group=nil local=true
  [74] itemid=1020703052 itemtype=1020703052 name="Stingray Homing Missile Launcher" price=325 price2=2 vol=1 mass=0.40000000596046 type="heavyweapon" group="Rocket" local=true
  [75] itemid=1325946855 itemtype=1325946855 name="Airlock Maintenance Supplies" price=1750 price2=0 vol=4 mass=0.40000000596046 type="commodities" group=nil local=true
  [76] itemid=755535116 itemtype=755535116 name="Atlas MkIII" price=10995 price2=6 vol=200 mass=9.5 type="ship" group=nil local=true
  [77] itemid=742529670 itemtype=742529670 name="Repair Module" price=2636 price2=0 vol=1 mass=2.4000000953674 type="heavyweapon" group="Charge" local=true
  [78] itemid=365528699 itemtype=365528699 name="Concussion Railgun" price=4000 price2=0 vol=1 mass=2 type="heavyweapon" group="Cannon" local=true
  [79] itemid=1251662104 itemtype=1251662104 name="Phase Blaster MkII" price=316 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [80] itemid=1902226171 itemtype=1902226171 name="Rail Gun" price=2263 price2=1 vol=1 mass=0.80000001192093 type="lightweapon" group="Laser" local=true
  [81] itemid=737610202 itemtype=737610202 name="Warthog MkIV" price=11200 price2=6 vol=150 mass=5.5999999046326 type="ship" group=nil local=true
  [82] itemid=1688368011 itemtype=1688368011 name="Centurion MkII" price=2295 price2=3 vol=150 mass=4.8000001907349 type="ship" group=nil local=true
  [83] itemid=2258938650 itemtype=2258938650 name="Lightning Mine Launcher" price=3572 price2=5 vol=1 mass=2.4000000953674 type="heavyweapon" group="Mine" local=true
  [84] itemid=3985120455 itemtype=3985120455 name="Sunflare Rocket Launcher" price=3911 price2=3 vol=1 mass=1 type="lightweapon" group="Rocket" local=true
  [85] itemid=1091875738 itemtype=1091875738 name="Ineubis Raven Ion Blaster" price=500 price2=1 vol=1 mass=0.28000000119209 type="lightweapon" group="Laser" local=false
  [86] itemid=1380986790 itemtype=1380986790 name="Textured Vegetable Protein" price=110 price2=0 vol=3 mass=0.20000000298023 type="commodities" group=nil local=true
  [87] itemid=522575964 itemtype=522575964 name="Heavy Power Cell" price=2191 price2=2 vol=3 mass=0.125 type="battery" group="Battery" local=true
  [88] itemid=1809525866 itemtype=1809525866 name="Phase Blaster" price=226 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [89] itemid=3595600054 itemtype=3595600054 name="Itani Valkyrie" price=25000 price2=8 vol=150 mass=3 type="ship" group=nil local=true
  [90] itemid=3093887551 itemtype=3093887551 name="Revenant" price=473 price2=1 vol=200 mass=10 type="ship" group=nil local=true
  [91] itemid=737806043 itemtype=737806043 name="Atlas" price=2472 price2=4 vol=200 mass=10 type="ship" group=nil local=true
  [92] itemid=3352478797 itemtype=3352478797 name="Gauss Cannon MkIII" price=8379 price2=1 vol=1 mass=1 type="lightweapon" group="Laser" local=false
  [93] itemid=2154435543 itemtype=2154435543 name="Extravehicular Suits" price=890 price2=0 vol=2 mass=0.25 type="commodities" group=nil local=true
  [94] itemid=251951976 itemtype=251951976 name="Mining Beam" price=199 price2=0 vol=1 mass=0.5 type="lightweapon" group="MiningGun" local=true
  [95] itemid=1999049615 itemtype=1999049615 name="Neutron Blaster" price=2680 price2=2 vol=1 mass=0.60000002384186 type="lightweapon" group="Laser" local=true
  [96] itemid=2681131428 itemtype=2681131428 name="Ion Blaster MkIII" price=308 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [97] itemid=1619354841 itemtype=1619354841 name="EC-101" price=204 price2=0 vol=125 mass=4.5 type="ship" group=nil local=true
  [98] itemid=4262137077 itemtype=4262137077 name="Rail Gun MkII" price=2552 price2=1 vol=1 mass=0.80000001192093 type="lightweapon" group="Laser" local=true
  [99] itemid=856393194 itemtype=856393194 name="Firefly Homing Missile Launcher" price=2976 price2=2 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket" local=true
  [100] itemid=1639945362 itemtype=1639945362 name="Apicene Mining Beam" price=1480 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [101] itemid=3138650974 itemtype=3138650974 name="Ion Blaster" price=174 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [102] itemid=2476608260 itemtype=2476608260 name="Fast Charge Power Cell" price=3462 price2=4 vol=3 mass=0.10999999940395 type="battery" group="Battery" local=true
  [103] itemid=2369575105 itemtype=2369575105 name="Hornet" price=1874 price2=1 vol=150 mass=6 type="ship" group=nil local=true
  [104] itemid=1882430918 itemtype=1882430918 name="Charged Cannon" price=1598 price2=1 vol=1 mass=0.40000000596046 type="lightweapon" group="Charge" local=true
  [105] itemid=935842249 itemtype=935842249 name="Screamer Rocket Launcher" price=1753 price2=1 vol=1 mass=1.2000000476837 type="heavyweapon" group="Rocket" local=true
  [106] itemid=2156484399 itemtype=2156484399 name="Rail Gun Advanced" price=4671 price2=1 vol=1 mass=1.5 type="lightweapon" group="Laser" local=true
  [107] itemid=31289832 itemtype=31289832 name="Medium Power Cell" price=461 price2=1 vol=3 mass=0.075000002980232 type="battery" group="Battery" local=true
  [108] itemid=861026829 itemtype=861026829 name="Centurion Itani Border Guardian" price=64995 price2=7 vol=150 mass=3 type="ship" group=nil local=true
  [109] itemid=3013538069 itemtype=3013538069 name="Valkyrie Rune" price=35000 price2=10 vol=150 mass=3 type="ship" group=nil local=true
  [110] itemid=2559105963 itemtype=2559105963 name="Aquean Ore" price=2 price2=0 vol=1 mass=0.070000000298023 type="commodities" group="ore" local=false
  [111] itemid=2655632578 itemtype=2655632578 name="Ragnarok MkII" price=27000 price2=7 vol=250 mass=16 type="ship" group=nil local=true
  [112] itemid=2901466851 itemtype=2901466851 name="Synthetic Hydrocarbons" price=27 price2=0 vol=1 mass=0.090000003576279 type="commodities" group=nil local=true
  [113] itemid=685031863 itemtype=685031863 name="Centaur MkII" price=12000 price2=8 vol=250 mass=15 type="ship" group=nil local=true
  [114] itemid=3059587820 itemtype=3059587820 name="Plasma Eliminator" price=1895 price2=0 vol=1 mass=1.3999999761581 type="heavyweapon" group="Laser" local=false
  [115] itemid=1144427907 itemtype=1144427907 name="Ferric Ore" price=16 price2=0 vol=1 mass=0.20000000298023 type="commodities" group="ore" local=false
  [116] itemid=1136493941 itemtype=1136493941 name="Fire-suppression system" price=6100 price2=0 vol=4 mass=0.375 type="commodities" group=nil local=true
  [117] itemid=3729538090 itemtype=3729538090 name="Plasma Cannon HX" price=434 price2=1 vol=1 mass=0.30000001192093 type="lightweapon" group="Laser" local=true
  [118] itemid=1253383522 itemtype=1253383522 name="Proximity Mine Launcher" price=1911 price2=2 vol=1 mass=1.5 type="heavyweapon" group="Mine" local=true
--- Sellable (what the station pays you; sell_price) ---
  fields of sellable 1: desc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, is_ammorepair, itemid, itemtype, locallyproduced, longdesc, name, neededlevels, prereqs, price, price2, type, unitcost
  itemid=170 itemtype=3732907868 name="Vismetal" qty=1 location=0 price(1)=597,228 info.price=597 price2=0 unitcost=228 GetInventoryItemUnitCost=228
  itemid=99 itemtype=2248866831 name="Hive Fast Charge Power Cell" qty=1 location=0 price(1)=0,0 info.price=0 price2=0 unitcost=0 GetInventoryItemUnitCost=0
  itemid=169 itemtype=3809258446 name="NanoPigments" qty=1 location=0 price(1)=586,224 info.price=586 price2=0 unitcost=224 GetInventoryItemUnitCost=224
  itemid=184 itemtype=1836165617 name="Deneb Rum" qty=1 location=0 price(1)=23,25 info.price=23 price2=0 unitcost=25 GetInventoryItemUnitCost=25
  itemid=168 itemtype=2087568746 name="Amplification Module" qty=1 location=0 price(1)=569,155 info.price=569 price2=0 unitcost=155 GetInventoryItemUnitCost=155
  itemid=157 itemtype=2282438610 name="Purified Water" qty=1 location=0 price(1)=4,5 info.price=4 price2=0 unitcost=5 GetInventoryItemUnitCost=5
  itemid=167 itemtype=3073802295 name="Simple Plastics" qty=1 location=0 price(1)=256,97 info.price=256 price2=0 unitcost=97 GetInventoryItemUnitCost=97
  itemid=108 itemtype=2610979508 name="Revenant MkII" qty=1 location=0 price(1)=1422,1499 info.price=1422 price2=0 unitcost=1499 GetInventoryItemUnitCost=1499
  itemid=166 itemtype=1925324580 name="Superconductors" qty=1 location=0 price(1)=256,80 info.price=256 price2=0 unitcost=80 GetInventoryItemUnitCost=80
  itemid=158 itemtype=408170900 name="Food" qty=1 location=0 price(1)=53,9 info.price=53 price2=0 unitcost=9 GetInventoryItemUnitCost=9
  itemid=165 itemtype=4178085631 name="Gyroscopes" qty=1 location=0 price(1)=185,75 info.price=185 price2=0 unitcost=75 GetInventoryItemUnitCost=75
  itemid=180 itemtype=2335176582 name="Ishik Ore" qty=1 location=0 price(1)=166,30 info.price=166 price2=0 unitcost=30 GetInventoryItemUnitCost=30
  itemid=164 itemtype=820585916 name="Precious Metals" qty=1 location=0 price(1)=322,63 info.price=322 price2=0 unitcost=63 GetInventoryItemUnitCost=63
  itemid=174 itemtype=2903120419 name="Synthetic Gems" qty=1 location=0 price(1)=1897,1000 info.price=1897 price2=0 unitcost=1000 GetInventoryItemUnitCost=1000
  itemid=163 itemtype=3495655899 name="Steel" qty=1 location=0 price(1)=178,34 info.price=178 price2=0 unitcost=34 GetInventoryItemUnitCost=34
  itemid=178 itemtype=1144427907 name="Ferric Ore" qty=1 location=0 price(1)=15,12 info.price=15 price2=0 unitcost=12 GetInventoryItemUnitCost=12
  itemid=109 itemtype=1739319622 name="revenantMkII Engine" qty=1 location=0 price(1)=0,0 info.price=0 price2=0 unitcost=0 GetInventoryItemUnitCost=0
  itemid=179 itemtype=1211558946 name="VanAzek Ore" qty=1 location=0 price(1)=142,20 info.price=142 price2=0 unitcost=20 GetInventoryItemUnitCost=20
  itemid=161 itemtype=1558153203 name="Bearing Grease" qty=1 location=0 price(1)=42,32 info.price=42 price2=0 unitcost=32 GetInventoryItemUnitCost=32
  itemid=176 itemtype=2917335489 name="Silicate Ore" qty=1 location=0 price(1)=3,3 info.price=3 price2=0 unitcost=3 GetInventoryItemUnitCost=3
  itemid=110 itemtype=1436583647 name="Mining Beam" qty=1 location=0 price(1)=257,271 info.price=257 price2=0 unitcost=271 GetInventoryItemUnitCost=271
  itemid=177 itemtype=3228163295 name="Carbonic Ore" qty=1 location=0 price(1)=5,6 info.price=5 price2=0 unitcost=6 GetInventoryItemUnitCost=6
  itemid=175 itemtype=2559105963 name="Aquean Ore" qty=1 location=0 price(1)=1,2 info.price=1 price2=0 unitcost=2 GetInventoryItemUnitCost=2
  itemid=159 itemtype=1119407124 name="NanoFeed" qty=1 location=0 price(1)=22,21 info.price=22 price2=0 unitcost=21 GetInventoryItemUnitCost=21
  itemid=111 itemtype=859300209 name="Mineral Scanner" qty=1 location=0 price(1)=129,136 info.price=129 price2=0 unitcost=136 GetInventoryItemUnitCost=136
  itemid=160 itemtype=2901466851 name="Synthetic Hydrocarbons" qty=2 location=0 price(1)=25,25 info.price=25 price2=0 unitcost=25 GetInventoryItemUnitCost=25
  itemid=173 itemtype=2502000664 name="Optics" qty=1 location=0 price(1)=1470,750 info.price=1470 price2=0 unitcost=750 GetInventoryItemUnitCost=750
  itemid=112 itemtype=3729538090 name="Plasma Cannon HX" qty=1 location=0 price(1)=411,434 info.price=411 price2=0 unitcost=434 GetInventoryItemUnitCost=434
  itemid=172 itemtype=3404947306 name="Silksteel" qty=1 location=0 price(1)=794,296 info.price=794 price2=0 unitcost=296 GetInventoryItemUnitCost=296
  itemid=162 itemtype=1949156050 name="Volatile Chemicals" qty=1 location=0 price(1)=185,33 info.price=185 price2=0 unitcost=33 GetInventoryItemUnitCost=33
  itemid=171 itemtype=2547531819 name="Plasteel" qty=1 location=0 price(1)=708,265 info.price=708 price2=0 unitcost=265 GetInventoryItemUnitCost=265
  sellable items: 31
--- Desired items ---
GetNumStationDesiredItems(): 10
  [1] "Doppler Array"
  [2] "Military Research Supplies"
  [3] "Surveillance Equipment"
  [4] "Xang Xi Advanced Robotics"
  [5] "Basic Robotic Equipment"
  [6] "Industrial Research Supplies"
  [7] "Agricultural Research Supplies"
  [8] "Basic Research Supplies"
  [9] "Exhaust Manifold"
  [10] "Escape Hatch System"
--- Best sell price in system for cargo (first 3 sellable) ---
  GetBestPriceInfoOfItem(170): 597, station 81501 = Deneb O-3 station 1
  GetBestPriceInfoOfItem(99): nil, station nil
  GetBestPriceInfoOfItem(169): 586, station 81501 = Deneb O-3 station 1

### Test 9: tracing a trade

1. Dock, then type `/vtrade events on`.
2. Buy 3 units of one commodity. Then sell 2 of them back. Then sell the last one.
3. Type `/vtrade events save`, then `/vtrade events off`.
4. Copy the lines from `ENTERED_STATION` to the end. For each trade, check:
   - `ENTERED_STATION ... merch=N`: is N the full merch count (not 0)? This tells us whether the market is ready the moment you dock.
     Yes
   - `INVENTORY_ADD` / `INVENTORY_UPDATE` / `INVENTORY_REMOVE`: which one fires for a partial sale, and does `qty` show the amount left?
   - `TRANSACTION_COMPLETED ... change=`: is the change in credits exactly quantity × price?

  - Output from events log right before docking at a station
1797259035 LEAVING_STATION()
1797259094 ENTERING_STATION()
1797259094 ENTERED_STATION() station=208641 merch=118
1797259094 TRANSACTION_COMPLETED(0) credits=213793 change=+0
1797259095 INVENTORY_UPDATE(108) name="Revenant MkII" qty=1 location=0 unitcost=1499
1797259095 TRANSACTION_COMPLETED(1) credits=213793 change=+0
1797259096 STATION_UPDATE_DESIREDITEMS()
1797259133 INVENTORY_ADD(188) name="Consumer Electronics" qty=3 location=0 unitcost=466
1797259133 SYSTEM_BEST_PRICE(188, 6263, 95301) name="Consumer Electronics" at Deneb I-12 station 1
1797259133 TRANSACTION_COMPLETED(2) credits=212395 change=-1398
1797259146 TRANSACTION_COMPLETED(3) credits=212395 change=+0
1797259146 STATION_UPDATE_PRICE()
1797259153 INVENTORY_UPDATE(188) name="Consumer Electronics" qty=1 location=0 unitcost=466
1797259153 SYSTEM_BEST_PRICE(188, 2091, 95301) name="Consumer Electronics" at Deneb I-12 station 1
1797259153 TRANSACTION_COMPLETED(4) credits=213279 change=+884
1797259156 STATION_UPDATE_DESIREDITEMS()
1797259156 TRANSACTION_COMPLETED(5) credits=213279 change=+0
1797259156 STATION_UPDATE_PRICE()
1797259156 SYSTEM_BEST_PRICE(188, 2091, 95301) name="Consumer Electronics" at Deneb I-12 station 1
1797259168 INVENTORY_REMOVE(188) name="Consumer Electronics" qty=0 location=nil unitcost=0
1797259168 TRANSACTION_COMPLETED(6) credits=213721 change=+442

### Test 10: are best prices from other stations real?

1. In Deneb, with some cargo aboard, type `/vtrade events all` and wait about a minute for a `SYSTEM_BEST_PRICE` burst.
2. Note three items whose best price is `at Deneb O-3 station 1` (Ellias Stand) and their prices.
3. Fly to Ellias Stand (Deneb O-3), dock, and type `/vtrade dump all`.
4. **Answer:** does Ellias Stand pay those prices for those items?
  - Yes

  - Output from `/vtrade events on` (partial with best station price of Deneb O-3)
1797256996 SYSTEM_BEST_PRICE(175, 1, 81501) name="Aquean Ore" at Deneb O-3 station 1
1797256996 SYSTEM_BEST_PRICE(172, 794, 81501) name="Silksteel" at Deneb O-3 station 1
1797256996 SYSTEM_BEST_PRICE(159, 22, 81501) name="NanoFeed" at Deneb O-3 station 1

  - Output from `/vtrade dump all`
=== VendettaTrade dump, plugin 0.2.1 ===
os.time(): 1797259695
GetCurrentSystemid(): 4
GetCurrentSectorid(): 815
SystemNames[systemid]: "Deneb"
LocationStr(sectorid): "Deneb System, Sector O-3"
ShortLocationStr(sectorid): "Deneb O-3"
AbbrLocationStr(sectorid): "Den O3"
SplitSectorID(sectorid): systemid=4 h=15 v=3
Computed label: Deneb O-3  (MATCHES ShortLocationStr)
Formula (sys-1)*256+(v-1)*16+h = 815  (MATCHES sectorid)
GetSystemID(sectorid): 4
GetCurrentStationID(): 208641
GetStationName(stationid): "Ellias Stand"
GetSectorIDOfStation(stationid): 815
GetStationFaction(stationid): 1
GetCurrentStationType(): 0
GetStationLocation(stationid): 208641
Station ID as sectorid*256+n: sector 815 (Deneb O-3), n=1  (MATCHES this sector)
GetPlayerName(): "Esuni Mitaro"
GetMoney(): 213721
GetActiveShipName(): "Revenant MkII"
GetActiveShipCargoCount(): 26
GetActiveShipMaxCargo(): 26
--- Merch (what the station sells; price = buy_price) ---
GetNumStationMerch(): 118
GetStationMerchInfo(0): nil; GetStationMerchInfo(n+1): nil
  fields of item 1: desc, extendeddesc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, itemid, itemtype, locallyproduced, longdesc, mass, meshfile, meshname, name, prereqs, price, price2, type, usable, volume
  [1] itemid=1836165617 itemtype=1836165617 name="Deneb Rum" price=25 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=true
  [2] itemid=3290029016 itemtype=3290029016 name="Plasma Cannon MkIII" price=300 price2=0 vol=1 mass=0.30000001192093 type="lightweapon" group="Laser" local=true
  [3] itemid=457908666 itemtype=457908666 name="Vulture" price=817 price2=1 vol=150 mass=4.1999998092651 type="ship" group=nil local=true
  [4] itemid=1655475306 itemtype=1655475306 name="Starflare Rocket Launcher" price=1367 price2=1 vol=1 mass=0.60000002384186 type="lightweapon" group="Rocket" local=true
  [5] itemid=2102217647 itemtype=2102217647 name="MagnetoTwin Mining Beam" price=2078 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [6] itemid=3512269203 itemtype=3512269203 name="Valkyrie Vengeance" price=42000 price2=12 vol=150 mass=3.0999999046326 type="ship" group=nil local=true
  [7] itemid=2952643315 itemtype=2952643315 name="Plasma Devastator MkII" price=2168 price2=1 vol=1 mass=1.2000000476837 type="heavyweapon" group="Laser" local=true
  [8] itemid=3301744742 itemtype=3301744742 name="Ultra Charge Power Cell" price=2208 price2=5 vol=3 mass=0.11500000208616 type="battery" group="Battery" local=true
  [9] itemid=2341916540 itemtype=2341916540 name="Mining Beam MkII" price=792 price2=1 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [10] itemid=2150363876 itemtype=2150363876 name="Government-Issued Plasma Cannon" price=0 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [11] itemid=1143203211 itemtype=1143203211 name="IDF Valkyrie Vigilant" price=48000 price2=15 vol=150 mass=3 type="ship" group=nil local=true
  [12] itemid=580662589 itemtype=580662589 name="Atlas MkII" price=5499 price2=5 vol=200 mass=9.5 type="ship" group=nil local=true
  [13] itemid=1119407124 itemtype=1119407124 name="NanoFeed" price=24 price2=0 vol=1 mass=0.059999998658895 type="commodities" group=nil local=false
  [14] itemid=595219148 itemtype=595219148 name="DeniPhase Mining Beam" price=3176 price2=4 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [15] itemid=1510697003 itemtype=1510697003 name="Flechette Cannon" price=2850 price2=1 vol=1 mass=0.5 type="lightweapon" group="Laser" local=true
  [16] itemid=1911378431 itemtype=1911378431 name="Radiation Containment Kit" price=3300 price2=0 vol=3 mass=0.25999999046326 type="commodities" group=nil local=true
  [17] itemid=2282438610 itemtype=2282438610 name="Purified Water" price=5 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=false
  [18] itemid=413148306 itemtype=413148306 name="Inert Chemicals" price=18 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=false
  [19] itemid=859300209 itemtype=859300209 name="Mineral Scanner" price=136 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Scanner" local=true
  [20] itemid=3214413161 itemtype=3214413161 name="Centurion" price=242 price2=1 vol=150 mass=4.1999998092651 type="ship" group=nil local=true
  [21] itemid=3902155700 itemtype=3902155700 name="Vulture MkIII" price=7499 price2=7 vol=150 mass=4 type="ship" group=nil local=true
  [22] itemid=549698116 itemtype=549698116 name="Vulture MkII" price=2349 price2=3 vol=150 mass=4.1999998092651 type="ship" group=nil local=true
  [23] itemid=3228163295 itemtype=3228163295 name="Carbonic Ore" price=6 price2=0 vol=1 mass=0.15000000596046 type="commodities" group="ore" local=false
  [24] itemid=2149261779 itemtype=2149261779 name="Pentric Mining Beam" price=2776 price2=3 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [25] itemid=1004549788 itemtype=1004549788 name="Warthog MkIII" price=8399 price2=5 vol=150 mass=5.5 type="ship" group=nil local=true
  [26] itemid=4070921951 itemtype=4070921951 name="Gauss Cannon" price=4264 price2=3 vol=1 mass=1 type="lightweapon" group="Laser" local=true
  [27] itemid=953583670 itemtype=953583670 name="Ragnarok MkIII" price=60000 price2=10 vol=250 mass=16 type="ship" group=nil local=true
  [28] itemid=1548740570 itemtype=1548740570 name="Neutron Blaster MkIII" price=1250 price2=4 vol=1 mass=0.40000000596046 type="lightweapon" group="Laser" local=true
  [29] itemid=1270036326 itemtype=1270036326 name="Positron Blaster" price=2937 price2=2 vol=1 mass=0.5 type="lightweapon" group="Laser" local=true
  [30] itemid=2836556204 itemtype=2836556204 name="High-Density Mining Beam" price=2463 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [31] itemid=463341380 itemtype=463341380 name="Gemini Homing Missile Launcher" price=1384 price2=3 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket" local=true
  [32] itemid=3026614685 itemtype=3026614685 name="Ragnarok" price=9000 price2=5 vol=250 mass=16 type="ship" group=nil local=true
  [33] itemid=3745464393 itemtype=3745464393 name="Repair Module MkII" price=2636 price2=1 vol=1 mass=2.4000000953674 type="heavyweapon" group="Charge" local=true
  [34] itemid=2610979508 itemtype=2610979508 name="Revenant MkII" price=1499 price2=2 vol=200 mass=10 type="ship" group=nil local=true
  [35] itemid=1039533688 itemtype=1039533688 name="Centurion MkIII" price=4995 price2=5 vol=150 mass=4.1999998092651 type="ship" group=nil local=true
  [36] itemid=3038547509 itemtype=3038547509 name="Revenant MkIII" price=4399 price2=3 vol=200 mass=9.8000001907349 type="ship" group=nil local=true
  [37] itemid=962542523 itemtype=962542523 name="Plasma Eliminator MkII" price=2270 price2=0 vol=1 mass=1.3999999761581 type="heavyweapon" group="Laser" local=false
  [38] itemid=3607229514 itemtype=3607229514 name="Protective Outerwear" price=1280 price2=0 vol=1 mass=0.059999998658895 type="commodities" group=nil local=true
  [39] itemid=2917335489 itemtype=2917335489 name="Silicate Ore" price=4 price2=0 vol=1 mass=0.15000000596046 type="commodities" group="ore" local=false
  [40] itemid=4213090619 itemtype=4213090619 name="Improved Mining Beam" price=225 price2=0 vol=1 mass=0.5 type="lightweapon" group="MiningGun" local=true
  [41] itemid=4097096271 itemtype=4097096271 name="EC-107" price=995 price2=0 vol=125 mass=3.7000000476837 type="ship" group=nil local=true
  [42] itemid=1436583647 itemtype=1436583647 name="Mining Beam" price=271 price2=0 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [43] itemid=3508925831 itemtype=3508925831 name="Hornet MkII" price=5995 price2=2 vol=150 mass=6 type="ship" group=nil local=true
  [44] itemid=601413773 itemtype=601413773 name="Consumer Electronics" price=466 price2=0 vol=1 mass=0.079999998211861 type="commodities" group=nil local=true
  [45] itemid=77667222 itemtype=77667222 name="Concussion Mine Launcher" price=1644 price2=2 vol=1 mass=1.2000000476837 type="heavyweapon" group="Mine" local=true
  [46] itemid=3598361449 itemtype=3598361449 name="Plasma Cannon MkII" price=140 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [47] itemid=1740144867 itemtype=1740144867 name="Heliocene Mining Beam" price=2661 price2=3 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [48] itemid=41411643 itemtype=41411643 name="Xithricite Mining Beam" price=1114 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [49] itemid=428478490 itemtype=428478490 name="Hornet MkIII" price=18199 price2=4 vol=150 mass=5.8000001907349 type="ship" group=nil local=true
  [50] itemid=4213859531 itemtype=4213859531 name="Jackhammer Rocket Launcher" price=1340 price2=1 vol=1 mass=1.2000000476837 type="heavyweapon" group="Rocket" local=true
  [51] itemid=2391005996 itemtype=2391005996 name="Gauss Cannon MkII" price=4217 price2=4 vol=1 mass=1 type="lightweapon" group="Laser" local=true
  [52] itemid=1532578740 itemtype=1532578740 name="Centaur" price=3444 price2=7 vol=250 mass=15 type="ship" group=nil local=true
  [53] itemid=1862394597 itemtype=1862394597 name="Iceflare Rocket Launcher" price=869 price2=1 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket" local=true
  [54] itemid=3975170640 itemtype=3975170640 name="Behemoth" price=60000 price2=12 vol=300 mass=30 type="ship" group=nil local=true
  [55] itemid=340963927 itemtype=340963927 name="Centaur MkIII" price=36000 price2=9 vol=250 mass=14 type="ship" group=nil local=true
  [56] itemid=3172286824 itemtype=3172286824 name="Warthog Mineral Extractor" price=38500 price2=5 vol=150 mass=6 type="ship" group=nil local=true
  [57] itemid=3446621494 itemtype=3446621494 name="IoPhase Mining Beam" price=3007 price2=4 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [58] itemid=2752581042 itemtype=2752581042 name="EC-98" price=109 price2=0 vol=125 mass=4 type="ship" group=nil local=true
  [59] itemid=2019591226 itemtype=2019591226 name="Chaos Swarm Missile Launcher" price=7037 price2=1 vol=1 mass=2.5 type="heavyweapon" group="Rocket" local=true
  [60] itemid=212968906 itemtype=212968906 name="Vulture MkIV" price=15950 price2=7 vol=150 mass=3.9000000953674 type="ship" group=nil local=true
  [61] itemid=1331469930 itemtype=1331469930 name="Pilot Safety Harness" price=2750 price2=0 vol=3 mass=0.23000000417233 type="commodities" group=nil local=true
  [62] itemid=2618205854 itemtype=2618205854 name="Neutron Blaster MkII" price=2706 price2=3 vol=1 mass=0.60000002384186 type="lightweapon" group="Laser" local=true
  [63] itemid=3986267413 itemtype=3986267413 name="Warthog" price=1462 price2=1 vol=150 mass=6 type="ship" group=nil local=true
  [64] itemid=2809086257 itemtype=2809086257 name="Warthog MkII" price=4495 price2=3 vol=150 mass=5.6999998092651 type="ship" group=nil local=true
  [65] itemid=638614288 itemtype=638614288 name="YellowJacket Missile Launcher" price=2584 price2=0 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket" local=true
  [66] itemid=1298903958 itemtype=1298903958 name="Locust Swarm Missile Launcher" price=4821 price2=1 vol=1 mass=2.5 type="heavyweapon" group="Rocket" local=true
  [67] itemid=2248893269 itemtype=2248893269 name="Gatling Cannon MkII" price=3300 price2=1 vol=1 mass=2 type="heavyweapon" group="Laser" local=true
  [68] itemid=3647720907 itemtype=3647720907 name="Gatling Cannon" price=3201 price2=1 vol=1 mass=0.80000001192093 type="heavyweapon" group="Laser" local=true
  [69] itemid=188024242 itemtype=188024242 name="Free Power Cell" price=0 price2=0 vol=3 mass=0.10000000149012 type="battery" group="Battery" local=true
  [70] itemid=1419899310 itemtype=1419899310 name="Light Power Cell" price=104 price2=0 vol=3 mass=0.050000000745058 type="battery" group="Battery" local=true
  [71] itemid=1412248534 itemtype=1412248534 name="EC-89" price=0 price2=0 vol=125 mass=4.1999998092651 type="ship" group=nil local=true
  [72] itemid=1387144557 itemtype=1387144557 name="Plasma Devastator" price=2453 price2=1 vol=1 mass=1.2000000476837 type="heavyweapon" group="Laser" local=true
  [73] itemid=638966112 itemtype=638966112 name="EC-104" price=1095 price2=0 vol=125 mass=4.5 type="ship" group=nil local=true
  [74] itemid=1020703052 itemtype=1020703052 name="Stingray Homing Missile Launcher" price=325 price2=2 vol=1 mass=0.40000000596046 type="heavyweapon" group="Rocket" local=true
  [75] itemid=1325946855 itemtype=1325946855 name="Airlock Maintenance Supplies" price=1750 price2=0 vol=4 mass=0.40000000596046 type="commodities" group=nil local=true
  [76] itemid=755535116 itemtype=755535116 name="Atlas MkIII" price=10995 price2=6 vol=200 mass=9.5 type="ship" group=nil local=true
  [77] itemid=742529670 itemtype=742529670 name="Repair Module" price=2636 price2=0 vol=1 mass=2.4000000953674 type="heavyweapon" group="Charge" local=true
  [78] itemid=365528699 itemtype=365528699 name="Concussion Railgun" price=4000 price2=0 vol=1 mass=2 type="heavyweapon" group="Cannon" local=true
  [79] itemid=1251662104 itemtype=1251662104 name="Phase Blaster MkII" price=316 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [80] itemid=1902226171 itemtype=1902226171 name="Rail Gun" price=2263 price2=1 vol=1 mass=0.80000001192093 type="lightweapon" group="Laser" local=true
  [81] itemid=737610202 itemtype=737610202 name="Warthog MkIV" price=11200 price2=6 vol=150 mass=5.5999999046326 type="ship" group=nil local=true
  [82] itemid=1688368011 itemtype=1688368011 name="Centurion MkII" price=2295 price2=3 vol=150 mass=4.8000001907349 type="ship" group=nil local=true
  [83] itemid=2258938650 itemtype=2258938650 name="Lightning Mine Launcher" price=3572 price2=5 vol=1 mass=2.4000000953674 type="heavyweapon" group="Mine" local=true
  [84] itemid=3985120455 itemtype=3985120455 name="Sunflare Rocket Launcher" price=3911 price2=3 vol=1 mass=1 type="lightweapon" group="Rocket" local=true
  [85] itemid=1091875738 itemtype=1091875738 name="Ineubis Raven Ion Blaster" price=500 price2=1 vol=1 mass=0.28000000119209 type="lightweapon" group="Laser" local=false
  [86] itemid=1380986790 itemtype=1380986790 name="Textured Vegetable Protein" price=110 price2=0 vol=3 mass=0.20000000298023 type="commodities" group=nil local=true
  [87] itemid=522575964 itemtype=522575964 name="Heavy Power Cell" price=2191 price2=2 vol=3 mass=0.125 type="battery" group="Battery" local=true
  [88] itemid=1809525866 itemtype=1809525866 name="Phase Blaster" price=226 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [89] itemid=3595600054 itemtype=3595600054 name="Itani Valkyrie" price=25000 price2=8 vol=150 mass=3 type="ship" group=nil local=true
  [90] itemid=3093887551 itemtype=3093887551 name="Revenant" price=473 price2=1 vol=200 mass=10 type="ship" group=nil local=true
  [91] itemid=737806043 itemtype=737806043 name="Atlas" price=2472 price2=4 vol=200 mass=10 type="ship" group=nil local=true
  [92] itemid=3352478797 itemtype=3352478797 name="Gauss Cannon MkIII" price=8379 price2=1 vol=1 mass=1 type="lightweapon" group="Laser" local=false
  [93] itemid=2154435543 itemtype=2154435543 name="Extravehicular Suits" price=890 price2=0 vol=2 mass=0.25 type="commodities" group=nil local=true
  [94] itemid=251951976 itemtype=251951976 name="Mining Beam" price=199 price2=0 vol=1 mass=0.5 type="lightweapon" group="MiningGun" local=true
  [95] itemid=1999049615 itemtype=1999049615 name="Neutron Blaster" price=2680 price2=2 vol=1 mass=0.60000002384186 type="lightweapon" group="Laser" local=true
  [96] itemid=2681131428 itemtype=2681131428 name="Ion Blaster MkIII" price=308 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [97] itemid=1619354841 itemtype=1619354841 name="EC-101" price=204 price2=0 vol=125 mass=4.5 type="ship" group=nil local=true
  [98] itemid=4262137077 itemtype=4262137077 name="Rail Gun MkII" price=2552 price2=1 vol=1 mass=0.80000001192093 type="lightweapon" group="Laser" local=true
  [99] itemid=856393194 itemtype=856393194 name="Firefly Homing Missile Launcher" price=2976 price2=2 vol=1 mass=0.40000000596046 type="lightweapon" group="Rocket" local=true
  [100] itemid=1639945362 itemtype=1639945362 name="Apicene Mining Beam" price=1480 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [101] itemid=3138650974 itemtype=3138650974 name="Ion Blaster" price=174 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [102] itemid=2476608260 itemtype=2476608260 name="Fast Charge Power Cell" price=3462 price2=4 vol=3 mass=0.10999999940395 type="battery" group="Battery" local=true
  [103] itemid=2369575105 itemtype=2369575105 name="Hornet" price=1874 price2=1 vol=150 mass=6 type="ship" group=nil local=true
  [104] itemid=1882430918 itemtype=1882430918 name="Charged Cannon" price=1598 price2=1 vol=1 mass=0.40000000596046 type="lightweapon" group="Charge" local=true
  [105] itemid=935842249 itemtype=935842249 name="Screamer Rocket Launcher" price=1753 price2=1 vol=1 mass=1.2000000476837 type="heavyweapon" group="Rocket" local=true
  [106] itemid=2156484399 itemtype=2156484399 name="Rail Gun Advanced" price=4671 price2=1 vol=1 mass=1.5 type="lightweapon" group="Laser" local=true
  [107] itemid=31289832 itemtype=31289832 name="Medium Power Cell" price=461 price2=1 vol=3 mass=0.075000002980232 type="battery" group="Battery" local=true
  [108] itemid=861026829 itemtype=861026829 name="Centurion Itani Border Guardian" price=64995 price2=7 vol=150 mass=3 type="ship" group=nil local=true
  [109] itemid=3013538069 itemtype=3013538069 name="Valkyrie Rune" price=35000 price2=10 vol=150 mass=3 type="ship" group=nil local=true
  [110] itemid=2559105963 itemtype=2559105963 name="Aquean Ore" price=2 price2=0 vol=1 mass=0.070000000298023 type="commodities" group="ore" local=false
  [111] itemid=2655632578 itemtype=2655632578 name="Ragnarok MkII" price=27000 price2=7 vol=250 mass=16 type="ship" group=nil local=true
  [112] itemid=2901466851 itemtype=2901466851 name="Synthetic Hydrocarbons" price=27 price2=0 vol=1 mass=0.090000003576279 type="commodities" group=nil local=true
  [113] itemid=685031863 itemtype=685031863 name="Centaur MkII" price=12000 price2=8 vol=250 mass=15 type="ship" group=nil local=true
  [114] itemid=3059587820 itemtype=3059587820 name="Plasma Eliminator" price=1895 price2=0 vol=1 mass=1.3999999761581 type="heavyweapon" group="Laser" local=false
  [115] itemid=1144427907 itemtype=1144427907 name="Ferric Ore" price=16 price2=0 vol=1 mass=0.20000000298023 type="commodities" group="ore" local=false
  [116] itemid=1136493941 itemtype=1136493941 name="Fire-suppression system" price=6100 price2=0 vol=4 mass=0.375 type="commodities" group=nil local=true
  [117] itemid=3729538090 itemtype=3729538090 name="Plasma Cannon HX" price=434 price2=1 vol=1 mass=0.30000001192093 type="lightweapon" group="Laser" local=true
  [118] itemid=1253383522 itemtype=1253383522 name="Proximity Mine Launcher" price=1911 price2=2 vol=1 mass=1.5 type="heavyweapon" group="Mine" local=true
--- Sellable (what the station pays you; sell_price) ---
  fields of sellable 1: containerid, desc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, is_ammorepair, itemid, itemtype, locallyproduced, longdesc, name, neededlevels, prereqs, price, price2, type, unitcost
  itemid=170 itemtype=3732907868 name="Vismetal" qty=1 location=0 price(1)=597,228 info.price=597 price2=0 unitcost=228 GetInventoryItemUnitCost=228
  itemid=99 itemtype=2248866831 name="Hive Fast Charge Power Cell" qty=1 location=0 price(1)=0,0 info.price=0 price2=0 unitcost=0 GetInventoryItemUnitCost=0
  itemid=169 itemtype=3809258446 name="NanoPigments" qty=1 location=0 price(1)=586,224 info.price=586 price2=0 unitcost=224 GetInventoryItemUnitCost=224
  itemid=184 itemtype=1836165617 name="Deneb Rum" qty=1 location=0 price(1)=23,25 info.price=23 price2=0 unitcost=25 GetInventoryItemUnitCost=25
  itemid=168 itemtype=2087568746 name="Amplification Module" qty=1 location=0 price(1)=569,155 info.price=569 price2=0 unitcost=155 GetInventoryItemUnitCost=155
  itemid=157 itemtype=2282438610 name="Purified Water" qty=1 location=0 price(1)=4,5 info.price=4 price2=0 unitcost=5 GetInventoryItemUnitCost=5
  itemid=167 itemtype=3073802295 name="Simple Plastics" qty=1 location=0 price(1)=256,97 info.price=256 price2=0 unitcost=97 GetInventoryItemUnitCost=97
  itemid=108 itemtype=2610979508 name="Revenant MkII" qty=1 location=0 price(1)=1422,1499 info.price=1422 price2=0 unitcost=1499 GetInventoryItemUnitCost=1499
  itemid=166 itemtype=1925324580 name="Superconductors" qty=1 location=0 price(1)=256,80 info.price=256 price2=0 unitcost=80 GetInventoryItemUnitCost=80
  itemid=158 itemtype=408170900 name="Food" qty=1 location=0 price(1)=53,9 info.price=53 price2=0 unitcost=9 GetInventoryItemUnitCost=9
  itemid=165 itemtype=4178085631 name="Gyroscopes" qty=1 location=0 price(1)=185,75 info.price=185 price2=0 unitcost=75 GetInventoryItemUnitCost=75
  itemid=180 itemtype=2335176582 name="Ishik Ore" qty=1 location=0 price(1)=166,30 info.price=166 price2=0 unitcost=30 GetInventoryItemUnitCost=30
  itemid=164 itemtype=820585916 name="Precious Metals" qty=1 location=0 price(1)=322,63 info.price=322 price2=0 unitcost=63 GetInventoryItemUnitCost=63
  itemid=174 itemtype=2903120419 name="Synthetic Gems" qty=1 location=0 price(1)=1897,1000 info.price=1897 price2=0 unitcost=1000 GetInventoryItemUnitCost=1000
  itemid=163 itemtype=3495655899 name="Steel" qty=1 location=0 price(1)=178,34 info.price=178 price2=0 unitcost=34 GetInventoryItemUnitCost=34
  itemid=178 itemtype=1144427907 name="Ferric Ore" qty=1 location=0 price(1)=15,12 info.price=15 price2=0 unitcost=12 GetInventoryItemUnitCost=12
  itemid=109 itemtype=1739319622 name="revenantMkII Engine" qty=1 location=0 price(1)=0,0 info.price=0 price2=0 unitcost=0 GetInventoryItemUnitCost=0
  itemid=179 itemtype=1211558946 name="VanAzek Ore" qty=1 location=0 price(1)=142,20 info.price=142 price2=0 unitcost=20 GetInventoryItemUnitCost=20
  itemid=161 itemtype=1558153203 name="Bearing Grease" qty=1 location=0 price(1)=42,32 info.price=42 price2=0 unitcost=32 GetInventoryItemUnitCost=32
  itemid=176 itemtype=2917335489 name="Silicate Ore" qty=1 location=0 price(1)=3,3 info.price=3 price2=0 unitcost=3 GetInventoryItemUnitCost=3
  itemid=110 itemtype=1436583647 name="Mining Beam" qty=1 location=0 price(1)=257,271 info.price=257 price2=0 unitcost=271 GetInventoryItemUnitCost=271
  itemid=177 itemtype=3228163295 name="Carbonic Ore" qty=1 location=0 price(1)=5,6 info.price=5 price2=0 unitcost=6 GetInventoryItemUnitCost=6
  itemid=175 itemtype=2559105963 name="Aquean Ore" qty=1 location=0 price(1)=1,2 info.price=1 price2=0 unitcost=2 GetInventoryItemUnitCost=2
  itemid=159 itemtype=1119407124 name="NanoFeed" qty=1 location=0 price(1)=22,21 info.price=22 price2=0 unitcost=21 GetInventoryItemUnitCost=21
  itemid=111 itemtype=859300209 name="Mineral Scanner" qty=1 location=0 price(1)=129,136 info.price=129 price2=0 unitcost=136 GetInventoryItemUnitCost=136
  itemid=160 itemtype=2901466851 name="Synthetic Hydrocarbons" qty=2 location=0 price(1)=25,25 info.price=25 price2=0 unitcost=25 GetInventoryItemUnitCost=25
  itemid=173 itemtype=2502000664 name="Optics" qty=1 location=0 price(1)=1470,750 info.price=1470 price2=0 unitcost=750 GetInventoryItemUnitCost=750
  itemid=112 itemtype=3729538090 name="Plasma Cannon HX" qty=1 location=0 price(1)=411,434 info.price=411 price2=0 unitcost=434 GetInventoryItemUnitCost=434
  itemid=172 itemtype=3404947306 name="Silksteel" qty=1 location=0 price(1)=794,296 info.price=794 price2=0 unitcost=296 GetInventoryItemUnitCost=296
  itemid=162 itemtype=1949156050 name="Volatile Chemicals" qty=1 location=0 price(1)=185,33 info.price=185 price2=0 unitcost=33 GetInventoryItemUnitCost=33
  itemid=171 itemtype=2547531819 name="Plasteel" qty=1 location=0 price(1)=708,265 info.price=708 price2=0 unitcost=265 GetInventoryItemUnitCost=265
  sellable items: 31
--- Desired items ---
GetNumStationDesiredItems(): 10
  [1] "Doppler Array"
  [2] "Military Research Supplies"
  [3] "Surveillance Equipment"
  [4] "Xang Xi Advanced Robotics"
  [5] "Basic Robotic Equipment"
  [6] "Industrial Research Supplies"
  [7] "Agricultural Research Supplies"
  [8] "Basic Research Supplies"
  [9] "Exhaust Manifold"
  [10] "Escape Hatch System"
--- Best sell price in system for cargo (first 3 sellable) ---
  GetBestPriceInfoOfItem(170): 597, station 81501 = Deneb O-3 station 1
  GetBestPriceInfoOfItem(99): nil, station nil
  GetBestPriceInfoOfItem(169): 586, station 81501 = Deneb O-3 station 1

### Test 11: station ID scan

1. Type `/vtrade idscan`. It takes a few seconds and prints `Scan done: N stations in M systems.`
2. Copy `settings/<character>/system4772notes.txt` into the repository as `db-batch/seed/station_ids.csv` (or paste it into the thread).
3. **Answer:** how many stations did it find? The seed list has 111. If it found 0, the game only knows stations you are near, which is also useful to know.
  - There are over 30,000 stations listed in the idscan results. This suggests that these ID's are not accurate for "space stations". It could be there is a station ID for each sector, sometimes duplicated. This could be because capital ships have docking ports, so each capital ship in a sector needs a station ID to associate with the docking procedure. Additional work to map the stationIDs will be needed for the static space stations that have the trade goods available. (I am not sure if capital ships allow trading)

### Test 12: details round 1 did not record

1. With `python tools/listen.py` running, type `/vtrade ping` and copy the `Socket closed with:` line from chat.
2. Stop the listener (Ctrl+C should now work), type `/vtrade ping` again and copy the `Ping FAILED at connect:` line.
3. Type `/vtrade cachetest write 4096` and copy the `Wrote ... in N s` line. Then try `/vtrade cachetest write 8192` and copy that line too. Restart and type `/vtrade cachetest read`.
4. Type `/vtrade cachetest clear`.
  - Screenshots taken, in-game chat does not allow copy and pasting of the output directly

### Test 13: desired items outside Itani space

1. Dock at a Serco or UIT station and type `/vtrade dump`.
2. **Answer:** is the desired-items list the same as at Esta Outpost and Deneb Meditation? Also note `GetStationFaction`.

  - Output at UIT station Verasi Crossroads (Verasi O-7)
=== VendettaTrade dump, plugin 0.2.1 ===
os.time(): 1797266367
GetCurrentSystemid(): 15
GetCurrentSectorid(): 3695
SystemNames[systemid]: "Verasi"
LocationStr(sectorid): "Verasi System, Sector O-7"
ShortLocationStr(sectorid): "Verasi O-7"
AbbrLocationStr(sectorid): "Ver O7"
SplitSectorID(sectorid): systemid=15 h=15 v=7
Computed label: Verasi O-7  (MATCHES ShortLocationStr)
Formula (sys-1)*256+(v-1)*16+h = 3695  (MATCHES sectorid)
GetSystemID(sectorid): 15
GetCurrentStationID(): 945921
GetStationName(stationid): "Verasi Crossroads"
GetSectorIDOfStation(stationid): 3695
GetStationFaction(stationid): 3
GetCurrentStationType(): 0
GetStationLocation(stationid): 945921
Station ID as sectorid*256+n: sector 3695 (Verasi O-7), n=1  (MATCHES this sector)
GetPlayerName(): "Esuni Mitaro"
GetMoney(): 213720
GetActiveShipName(): "Revenant MkII"
GetActiveShipCargoCount(): 26
GetActiveShipMaxCargo(): 26
--- Merch (what the station sells; price = buy_price) ---
GetNumStationMerch(): 62
GetStationMerchInfo(0): nil; GetStationMerchInfo(n+1): nil
  fields of item 1: desc, extendeddesc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, itemid, itemtype, locallyproduced, longdesc, mass, meshfile, meshname, name, prereqs, price, price2, type, usable, volume
  [1] itemid=2643870323 itemtype=2643870323 name="Ship Paint" price=21 price2=0 vol=1 mass=0.045000001788139 type="commodities" group=nil local=true
  [2] itemid=4212844623 itemtype=4212844623 name="Warthog Territorial Defender" price=44950 price2=8 vol=150 mass=5.3000001907349 type="ship" group=nil local=true
  [3] itemid=1626045848 itemtype=1626045848 name="Basic Targeting Systems" price=147 price2=0 vol=3 mass=0.30000001192093 type="commodities" group=nil local=true
  [4] itemid=886046616 itemtype=886046616 name="Verasi Specialty Foods" price=5290 price2=0 vol=1 mass=0.019999999552965 type="commodities" group=nil local=true
  [5] itemid=820585916 itemtype=820585916 name="Precious Metals" price=69 price2=0 vol=1 mass=0.12999999523163 type="commodities" group=nil local=false
  [6] itemid=1940244165 itemtype=1940244165 name="Recycled Plastic" price=133 price2=0 vol=2 mass=0.059999998658895 type="commodities" group=nil local=true
  [7] itemid=3301744742 itemtype=3301744742 name="Ultra Charge Power Cell" price=2208 price2=5 vol=3 mass=0.11500000208616 type="battery" group="Battery" local=true
  [8] itemid=2150363876 itemtype=2150363876 name="Government-Issued Plasma Cannon" price=0 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Laser" local=true
  [9] itemid=580662589 itemtype=580662589 name="Atlas MkII" price=5499 price2=5 vol=200 mass=9.5 type="ship" group=nil local=true
  [10] itemid=1119407124 itemtype=1119407124 name="NanoFeed" price=29 price2=0 vol=1 mass=0.059999998658895 type="commodities" group=nil local=false
  [11] itemid=3073802295 itemtype=3073802295 name="Simple Plastics" price=97 price2=0 vol=1 mass=0.029999999329448 type="commodities" group=nil local=false
  [12] itemid=2282438610 itemtype=2282438610 name="Purified Water" price=6 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=false
  [13] itemid=1364447684 itemtype=1364447684 name="SynthWood" price=217 price2=0 vol=1 mass=0.019999999552965 type="commodities" group=nil local=false
  [14] itemid=413148306 itemtype=413148306 name="Inert Chemicals" price=18 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=false
  [15] itemid=859300209 itemtype=859300209 name="Mineral Scanner" price=136 price2=0 vol=1 mass=0.10000000149012 type="lightweapon" group="Scanner" local=true
  [16] itemid=147006980 itemtype=147006980 name="Unassembled Cargo Crates" price=110 price2=0 vol=6 mass=0.050000000745058 type="commodities" group=nil local=true
  [17] itemid=3228163295 itemtype=3228163295 name="Carbonic Ore" price=6 price2=0 vol=1 mass=0.15000000596046 type="commodities" group="ore" local=false
  [18] itemid=3495655899 itemtype=3495655899 name="Steel" price=52 price2=0 vol=1 mass=0.20000000298023 type="commodities" group=nil local=false
  [19] itemid=3025477475 itemtype=3025477475 name="Holo Disks" price=2100 price2=0 vol=1 mass=0.014999999664724 type="commodities" group=nil local=true
  [20] itemid=2612669286 itemtype=2612669286 name="Xithricite Ore" price=34 price2=0 vol=1 mass=0.30000001192093 type="commodities" group="ore" local=false
  [21] itemid=3192730048 itemtype=3192730048 name="XiRite Alloy" price=113 price2=0 vol=1 mass=0.30000001192093 type="commodities" group=nil local=false
  [22] itemid=3745464393 itemtype=3745464393 name="Repair Module MkII" price=2636 price2=1 vol=1 mass=2.4000000953674 type="heavyweapon" group="Charge" local=true
  [23] itemid=441893141 itemtype=441893141 name="Civilian Textiles" price=530 price2=0 vol=1 mass=0.029999999329448 type="commodities" group=nil local=true
  [24] itemid=3660930169 itemtype=3660930169 name="TPG Raptor UDV" price=65000 price2=8 vol=150 mass=3.7999999523163 type="ship" group=nil local=false
  [25] itemid=3393643870 itemtype=3393643870 name="Stabilizing Systems" price=464 price2=0 vol=3 mass=0.20000000298023 type="commodities" group=nil local=false
  [26] itemid=2917335489 itemtype=2917335489 name="Silicate Ore" price=6 price2=0 vol=1 mass=0.15000000596046 type="commodities" group="ore" local=false
  [27] itemid=4213090619 itemtype=4213090619 name="Improved Mining Beam" price=225 price2=0 vol=1 mass=0.5 type="lightweapon" group="MiningGun" local=true
  [28] itemid=1949156050 itemtype=1949156050 name="Volatile Chemicals" price=49 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=false
  [29] itemid=2547531819 itemtype=2547531819 name="Plasteel" price=265 price2=0 vol=1 mass=0.079999998211861 type="commodities" group=nil local=false
  [30] itemid=601413773 itemtype=601413773 name="Consumer Electronics" price=466 price2=0 vol=1 mass=0.079999998211861 type="commodities" group=nil local=true
  [31] itemid=4134250601 itemtype=4134250601 name="Biotechnology Research Supplies" price=15100 price2=0 vol=6 mass=0.41999998688698 type="commodities" group=nil local=true
  [32] itemid=2224969455 itemtype=2224969455 name="UIT Marauder" price=30000 price2=7 vol=250 mass=4.8000001907349 type="ship" group=nil local=true
  [33] itemid=729096217 itemtype=729096217 name="Janitorial Supplies" price=310 price2=0 vol=1 mass=0.17499999701977 type="commodities" group=nil local=true
  [34] itemid=1148747953 itemtype=1148747953 name="Ion Core" price=683 price2=0 vol=3 mass=0.60000002384186 type="commodities" group=nil local=false
  [35] itemid=89061401 itemtype=89061401 name="Oxygen Recycling System" price=271 price2=0 vol=3 mass=0.5 type="commodities" group=nil local=true
  [36] itemid=2019591226 itemtype=2019591226 name="Chaos Swarm Missile Launcher" price=7037 price2=1 vol=1 mass=2.5 type="heavyweapon" group="Rocket" local=true
  [37] itemid=851617804 itemtype=851617804 name="Coolant" price=16 price2=0 vol=1 mass=0.125 type="commodities" group=nil local=true
  [38] itemid=188024242 itemtype=188024242 name="Free Power Cell" price=0 price2=0 vol=3 mass=0.10000000149012 type="battery" group="Battery" local=true
  [39] itemid=1419899310 itemtype=1419899310 name="Light Power Cell" price=104 price2=0 vol=3 mass=0.050000000745058 type="battery" group="Battery" local=true
  [40] itemid=1412248534 itemtype=1412248534 name="EC-89" price=0 price2=0 vol=125 mass=4.1999998092651 type="ship" group=nil local=true
  [41] itemid=638966112 itemtype=638966112 name="EC-104" price=1095 price2=0 vol=125 mass=4.5 type="ship" group=nil local=true
  [42] itemid=1211558946 itemtype=1211558946 name="VanAzek Ore" price=22 price2=0 vol=1 mass=0.25 type="commodities" group="ore" local=false
  [43] itemid=4170105747 itemtype=4170105747 name="Luxury Goods" price=1550 price2=0 vol=1 mass=0.059999998658895 type="commodities" group=nil local=true
  [44] itemid=1020703052 itemtype=1020703052 name="Stingray Homing Missile Launcher" price=325 price2=2 vol=1 mass=0.40000000596046 type="heavyweapon" group="Rocket" local=true
  [45] itemid=365528699 itemtype=365528699 name="Concussion Railgun" price=4000 price2=0 vol=1 mass=2 type="heavyweapon" group="Cannon" local=true
  [46] itemid=737610202 itemtype=737610202 name="Warthog MkIV" price=11200 price2=6 vol=150 mass=5.5999999046326 type="ship" group=nil local=true
  [47] itemid=581779362 itemtype=581779362 name="Emergency Repair Kit" price=280 price2=0 vol=2 mass=0.18999999761581 type="commodities" group=nil local=true
  [48] itemid=522575964 itemtype=522575964 name="Heavy Power Cell" price=2191 price2=2 vol=3 mass=0.125 type="battery" group="Battery" local=true
  [49] itemid=251951976 itemtype=251951976 name="Mining Beam" price=199 price2=0 vol=1 mass=0.5 type="lightweapon" group="MiningGun" local=true
  [50] itemid=2631201166 itemtype=2631201166 name="Cooling Systems" price=288 price2=0 vol=3 mass=0.20000000298023 type="commodities" group=nil local=false
  [51] itemid=1639945362 itemtype=1639945362 name="Apicene Mining Beam" price=1480 price2=2 vol=1 mass=0.5 type="heavyweapon" group="MiningGun" local=true
  [52] itemid=2476608260 itemtype=2476608260 name="Fast Charge Power Cell" price=3462 price2=4 vol=3 mass=0.10999999940395 type="battery" group="Battery" local=true
  [53] itemid=31289832 itemtype=31289832 name="Medium Power Cell" price=461 price2=1 vol=3 mass=0.075000002980232 type="battery" group="Battery" local=true
  [54] itemid=2335176582 itemtype=2335176582 name="Ishik Ore" price=34 price2=0 vol=1 mass=0.15000000596046 type="commodities" group="ore" local=false
  [55] itemid=2559105963 itemtype=2559105963 name="Aquean Ore" price=2 price2=0 vol=1 mass=0.070000000298023 type="commodities" group="ore" local=false
  [56] itemid=849680194 itemtype=849680194 name="Agricultural Research Supplies" price=9075 price2=0 vol=6 mass=0.47999998927116 type="commodities" group=nil local=true
  [57] itemid=3809258446 itemtype=3809258446 name="NanoPigments" price=224 price2=0 vol=1 mass=0.10000000149012 type="commodities" group=nil local=false
  [58] itemid=2901466851 itemtype=2901466851 name="Synthetic Hydrocarbons" price=33 price2=0 vol=1 mass=0.090000003576279 type="commodities" group=nil local=false
  [59] itemid=1144427907 itemtype=1144427907 name="Ferric Ore" price=19 price2=0 vol=1 mass=0.20000000298023 type="commodities" group="ore" local=false
  [60] itemid=3413407418 itemtype=3413407418 name="Commercial Textiles" price=235 price2=0 vol=1 mass=0.064999997615814 type="commodities" group=nil local=true
  [61] itemid=3210399420 itemtype=3210399420 name="Consumer Robotics" price=950 price2=0 vol=3 mass=0.20000000298023 type="commodities" group=nil local=true
  [62] itemid=3732907868 itemtype=3732907868 name="Vismetal" price=228 price2=0 vol=1 mass=0.11999999731779 type="commodities" group=nil local=false
--- Sellable (what the station pays you; sell_price) ---
  fields of sellable 1: desc, iapRequiredToEquip, iapRequiredToPurchase, iapRequiredToReload, iapRequiredToRepair, icon, is_ammorepair, itemid, itemtype, locallyproduced, longdesc, name, neededlevels, prereqs, price, price2, type, unitcost
  itemid=170 itemtype=3732907868 name="Vismetal" qty=1 location=0 price(1)=208,228 info.price=208 price2=0 unitcost=228 GetInventoryItemUnitCost=228
  itemid=99 itemtype=2248866831 name="Hive Fast Charge Power Cell" qty=1 location=0 price(1)=0,0 info.price=0 price2=0 unitcost=0 GetInventoryItemUnitCost=0
  itemid=169 itemtype=3809258446 name="NanoPigments" qty=1 location=0 price(1)=204,224 info.price=204 price2=0 unitcost=224 GetInventoryItemUnitCost=224
  itemid=184 itemtype=1836165617 name="Deneb Rum" qty=1 location=0 price(1)=256,25 info.price=256 price2=0 unitcost=25 GetInventoryItemUnitCost=25
  itemid=168 itemtype=2087568746 name="Amplification Module" qty=1 location=0 price(1)=548,155 info.price=548 price2=0 unitcost=155 GetInventoryItemUnitCost=155
  itemid=164 itemtype=820585916 name="Precious Metals" qty=1 location=0 price(1)=63,63 info.price=63 price2=0 unitcost=63 GetInventoryItemUnitCost=63
  itemid=167 itemtype=3073802295 name="Simple Plastics" qty=1 location=0 price(1)=88,97 info.price=88 price2=0 unitcost=97 GetInventoryItemUnitCost=97
  itemid=159 itemtype=1119407124 name="NanoFeed" qty=1 location=0 price(1)=26,21 info.price=26 price2=0 unitcost=21 GetInventoryItemUnitCost=21
  itemid=166 itemtype=1925324580 name="Superconductors" qty=1 location=0 price(1)=246,80 info.price=246 price2=0 unitcost=80 GetInventoryItemUnitCost=80
  itemid=172 itemtype=3404947306 name="Silksteel" qty=1 location=0 price(1)=704,296 info.price=704 price2=0 unitcost=296 GetInventoryItemUnitCost=296
  itemid=165 itemtype=4178085631 name="Gyroscopes" qty=1 location=0 price(1)=178,75 info.price=178 price2=0 unitcost=75 GetInventoryItemUnitCost=75
  itemid=180 itemtype=2335176582 name="Ishik Ore" qty=1 location=0 price(1)=31,30 info.price=31 price2=0 unitcost=30 GetInventoryItemUnitCost=30
  itemid=108 itemtype=2610979508 name="Revenant MkII" qty=1 location=0 price(1)=1646,1499 info.price=1646 price2=0 unitcost=1499 GetInventoryItemUnitCost=1499
  itemid=160 itemtype=2901466851 name="Synthetic Hydrocarbons" qty=2 location=0 price(1)=30,25 info.price=30 price2=0 unitcost=25 GetInventoryItemUnitCost=25
  itemid=163 itemtype=3495655899 name="Steel" qty=1 location=0 price(1)=47,34 info.price=47 price2=0 unitcost=34 GetInventoryItemUnitCost=34
  itemid=178 itemtype=1144427907 name="Ferric Ore" qty=1 location=0 price(1)=17,12 info.price=17 price2=0 unitcost=12 GetInventoryItemUnitCost=12
  itemid=109 itemtype=1739319622 name="revenantMkII Engine" qty=1 location=0 price(1)=0,0 info.price=0 price2=0 unitcost=0 GetInventoryItemUnitCost=0
  itemid=179 itemtype=1211558946 name="VanAzek Ore" qty=1 location=0 price(1)=20,20 info.price=20 price2=0 unitcost=20 GetInventoryItemUnitCost=20
  itemid=161 itemtype=1558153203 name="Bearing Grease" qty=1 location=0 price(1)=41,32 info.price=41 price2=0 unitcost=32 GetInventoryItemUnitCost=32
  itemid=176 itemtype=2917335489 name="Silicate Ore" qty=1 location=0 price(1)=5,3 info.price=5 price2=0 unitcost=3 GetInventoryItemUnitCost=3
  itemid=110 itemtype=1436583647 name="Mining Beam" qty=1 location=0 price(1)=309,271 info.price=309 price2=0 unitcost=271 GetInventoryItemUnitCost=271
  itemid=177 itemtype=3228163295 name="Carbonic Ore" qty=1 location=0 price(1)=5,6 info.price=5 price2=0 unitcost=6 GetInventoryItemUnitCost=6
  itemid=175 itemtype=2559105963 name="Aquean Ore" qty=1 location=0 price(1)=1,2 info.price=1 price2=0 unitcost=2 GetInventoryItemUnitCost=2
  itemid=173 itemtype=2502000664 name="Optics" qty=1 location=0 price(1)=1417,750 info.price=1417 price2=0 unitcost=750 GetInventoryItemUnitCost=750
  itemid=111 itemtype=859300209 name="Mineral Scanner" qty=1 location=0 price(1)=124,136 info.price=124 price2=0 unitcost=136 GetInventoryItemUnitCost=136
  itemid=174 itemtype=2903120419 name="Synthetic Gems" qty=1 location=0 price(1)=1829,1000 info.price=1829 price2=0 unitcost=1000 GetInventoryItemUnitCost=1000
  itemid=158 itemtype=408170900 name="Food" qty=1 location=0 price(1)=51,9 info.price=51 price2=0 unitcost=9 GetInventoryItemUnitCost=9
  itemid=112 itemtype=3729538090 name="Plasma Cannon HX" qty=1 location=0 price(1)=495,434 info.price=495 price2=0 unitcost=434 GetInventoryItemUnitCost=434
  itemid=157 itemtype=2282438610 name="Purified Water" qty=1 location=0 price(1)=5,5 info.price=5 price2=0 unitcost=5 GetInventoryItemUnitCost=5
  itemid=162 itemtype=1949156050 name="Volatile Chemicals" qty=1 location=0 price(1)=44,33 info.price=44 price2=0 unitcost=33 GetInventoryItemUnitCost=33
  itemid=171 itemtype=2547531819 name="Plasteel" qty=1 location=0 price(1)=242,265 info.price=242 price2=0 unitcost=265 GetInventoryItemUnitCost=265
  sellable items: 31
--- Desired items ---
GetNumStationDesiredItems(): 10
  [1] "Doppler Array"
  [2] "Military Research Supplies"
  [3] "Surveillance Equipment"
  [4] "Xang Xi Advanced Robotics"
  [5] "Industrial Research Supplies"
  [6] "Basic Robotic Equipment"
  [7] "Basic Research Supplies"
  [8] "Exhaust Manifold"
  [9] "Airlock Maintenance Supplies"
  [10] "Fire-suppression system"
--- Best sell price in system for cargo (first 3 sellable) ---
  GetBestPriceInfoOfItem(170): 208, station 369501 = Verasi O-7 station 1
  GetBestPriceInfoOfItem(99): nil, station nil
  GetBestPriceInfoOfItem(169): 204, station 369501 = Verasi O-7 station 1

## Afterwards

- Tick the Phase 0 items in `docs/DESIGN.md` that passed.
- Write the answers in [api-findings.md](api-findings.md) and add a row to its test log.
- Remove the `GUESS:` comments in the plugin for anything now confirmed.
