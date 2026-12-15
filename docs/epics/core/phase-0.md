# Core epic, Phase 0: prove the risky assumptions (plugin only)

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Complete (2026-12-14)
- **Tests:** [phase-0-testing.md](phase-0-testing.md)

Tick items here as they are finished. Each phase ends with an **exit check**.

Spec: [trade-data-capture.md](../../specs/trade-data-capture.md). Blair tests each item in game, following [phase-0-testing.md](phase-0-testing.md). Plugin 0.2.0 has all the Phase 0 commands; tick an item once its in-game test passes.

- [x] `/vtrade dump` prints to chat on docking: station ID and name, the first 10 merch items with prices, sellable items with prices, and the desired-items list.
- [x] `/vtrade dump` also prints the system ID, sector ID and the result of `SplitSectorID`, checked against the grid label shown in game (e.g. `Itan J-11`), to confirm how IDs map to names ([decision 0006](../../decisions/0006-game-ids-as-keys.md)).
- [x] Log what each event in the capture spec delivers. Write the results in `docs/api-findings.md`, including surprises.
- [x] Minimal TCP test: on `/vtrade ping`, connect to `127.0.0.1:47700` and send one line. On Windows, run a listener with `python -c` using `socket`, or `ncat -l 47700`, and confirm it arrives. Also test against a port published from a Docker container.
- [x] Outbox cache file test: write the outbox to a dedicated file (likely `SaveSystemNotes` with a reserved ID), restart the game and read it back. Record the size limit found ([decision 0008](../../decisions/0008-outbox-persistence.md)).
- [x] Test whether multi-file plugins (`dofile`) work.

Round 2 (plugin 0.2.1), from what round 1 found ([api-findings.md](../../api-findings.md#summary-of-patterns)):

- [x] Link inventory item IDs to station item types (`itemtype`), and confirm what `unitcost` holds.
- [x] Trace a buy and a sale through `INVENTORY_*` events and the change in credits, so the ledger can be built without item data in `TRANSACTION_COMPLETED`.
- [x] Check that `SYSTEM_BEST_PRICE` prices for another station match that station's own prices.
- [x] Run `/vtrade idscan` to get every station ID, for the seed CSVs ([decision 0006](../../decisions/0006-game-ids-as-keys.md)). Ran, but the game names every possible ID, so the scan cannot find real stations. Station IDs come from the seed list and the formula instead ([decision 0009](../../decisions/0009-seed-station-ids.md)).
- [x] Record the details round 1 missed: socket close method, refused-connection text, cache write times.
- [x] Check the desired-items list at a non-Itani station.

Phase 0 is complete (2026-12-14): the exit check passed in both rounds.

**Exit check:** docking prints real market data and IDs, and one line reaches a listener on the host.
