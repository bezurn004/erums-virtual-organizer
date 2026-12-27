# Core epic, Phase 7: price recovery

- **Epic:** [Core: market data and analysis](README.md)
- **Status:** Planned. Can start at any time; it needs no other phase, but it does need many recorded sales.

Tick items here as they are finished. Each phase ends with an **exit check**.

Selling a lot of one good drives a station's price down, and it climbs back over time. How fast is unknown. This phase measures it, so routes can avoid stations that are still recovering.

- [ ] Back end: `price_recovery`, the prices a station paid after each large sale ([ingest-and-database.md](../../specs/ingest-and-database.md)).
- [ ] Testing: agree what counts as a large sale, then record sales of different sizes and goods, and the prices on later visits.
- [ ] Estimate the drop per unit sold and the time to recover, per good where there is enough data. Show how many sales each estimate rests on.
- [ ] Use the estimate in routes: lower the expected profit of a large load, and mark stations still recovering.

**Exit check:** for at least three goods, the estimated price after a large sale is within 10% of the price seen on a later visit.
