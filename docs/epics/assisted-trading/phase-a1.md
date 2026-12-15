# Assisted trading, Phase A1: plot routes

- **Epic:** [Assisted trading](README.md)
- **Status:** Planned

- [ ] Probe: does `NavRoute.SetFinalDestination(sectorid)` plot across systems by itself, or is the full sector list needed (`NavRoute.SetFullRoute`)? Record in [api-findings.md](../../api-findings.md).
- [ ] The plugin remembers the last list a query command printed. `-n N` plots row N: first to the buy station, then the sell station.
- [ ] Back end: return the sector path for a route when the game cannot plot it.
- [ ] Check every argument before calling `NavRoute` (a wrong type breaks the HUD, per the wiki).

**Exit check:** `/vtrade routes` then `/vtrade routes -n 1` shows the course in the PDA, and the player can fly it without plotting by hand.
