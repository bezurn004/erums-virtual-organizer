# Core epic, Phase 8: ledger accuracy

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Planned. Needs only [Phase 4](phase-4.md), but comes after Phase 5, which matters more (Blair, 2026-12-28).

Tick items here as they are finished. Each phase ends with an **exit check**.

## Goal

The ledger's balance equals the credits you have in game, and money spent on the ship says what it was for. Where EVO cannot tell, the ledger says so instead of being quietly wrong.

**Scope:** credits only. Finding out what a missed reward was for belongs to the [Missions epic](../missions/README.md) ([#71](https://github.com/bezurn004/erums-virtual-organizer/issues/71)); here it only shows up as `unknown`.

## Ledger kinds this phase adds or changes

| Kind | What it covers | Today |
|---|---|---|
| `initial balance` | The credits you had when EVO started recording | Missing |
| `unknown` | The difference when the ledger and the game do not match | Missing |
| `ship repair` | Repairs, automatic on docking or started by you | Only automatic ones (0.11.1), and an automatic ammo refill gets the same name |
| `ammo-restock` | Ammo refills, automatic on docking or started by you | `ship repair` on docking, `other` by hand |

## Steps

### 1. Match the credits in game ([#72](https://github.com/bezurn004/erums-virtual-organizer/issues/72))

- [ ] A short spec in [api-and-analysis.md](../../specs/api-and-analysis.md) that settles the open questions below.
- [ ] `initial balance`: the first ledger line, worked out from the oldest credits reading EVO has, so players who already use EVO get one too.
- [ ] Check on login and on every docking: compare the credits in game with what the ledger expects, and add an `unknown` line for the difference. No line when they match.
- [ ] Wait a few seconds after docking before comparing, so mission payments and automatic repairs have arrived.
- [ ] Web UI: a Balance figure on the Ledger page. The initial balance counts towards the balance, but not towards Net credits, which stays what you gained or lost in the period.
- [ ] `/evo ledger`: `unknown` on a line of its own, left out when it is 0.

**Why on every docking:** the `docked` message already carries your credits, so the check costs nothing extra. It also keeps the gap small, so an `unknown` line says roughly when the credits moved. The login check covers play without the plugin.

### 2. Tell repairs and ammo apart ([#18](https://github.com/bezurn004/erums-virtual-organizer/issues/18))

- [ ] Probe in game: repair and refill, each by hand and with the automatic setting on, and log the events, the payment lines, and the ship's armour and ammo before and after. Results go in [api-findings.md](../../api-findings.md).
- [ ] Record both as `ship repair` and `ammo-restock`, however they were started.
- [ ] When a repair and a refill happen together, show two lines if the game gives both amounts.
- [ ] `/evo ledger`: a line for each, as planned in [in-game-commands.md](../../specs/in-game-commands.md).

Leads from the [community API reference](https://github.com/haxmeister/Vendetta-Online-API-Docs), not tested by us: `GetAddonItemInfo` gives current and maximum armour for a ship and ammo for a weapon, `GetShipAmmoPrices` gives the cost of ammo, and `SHIP_UPDATED` may fire after either. EVO only watches; it never repairs or refills for you.

## Open questions

- Are the `unknown` lines stored, or worked out from the recorded readings each time? Working them out means a later fix that explains a payment also shrinks the `unknown` line.
- Does a payment that arrives in the same second as the check count before or after it?
- Should crystals get the same check? `GetCrystal()` gives the balance.

**Exit check:** play a session with trades, a mission, a repair and an ammo refill, some automatic and some by hand, and one short session with the plugin off. After the next docking the balance on the Ledger page equals the credits in game, every repair and refill has its own kind, and only what happened with the plugin off, or was never announced by the game, is `unknown`.
