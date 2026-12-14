# Spec: API and analysis

- **Epic:** trade data capture ([decision 0007](../decisions/0007-trading-first.md))
- **Components:** `backend/src/vtrade/api`, `backend/src/vtrade/analysis`
- **Roadmap:** Phase 2, with deeper analysis in Phase 4
- **Status:** Draft

## Goal

Turn stored observations into answers: where to buy, where to sell, what is stored where, and how much was made.

## Service

**FastAPI**, with automatic OpenAPI docs at `/docs`. Initial endpoints:

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness, and whether the database is reachable |
| `GET /stations`, `GET /stations/{id}` | Station list and detail, including latest market |
| `GET /prices/latest?station=&item=&max_age_days=` | Latest prices |
| `GET /prices/history?station=&item=` | Time series for charts |
| `GET /routes?cargo_cu=&credits=&max_jumps=&max_age_days=&allow_grayspace=&allow_serco=` | Ranked trade routes |
| `GET /producer-map` | Station × commodity classification |
| `GET /stockpile?char=` | Current inventory by location, with value at best known price |
| `GET /ledger?char=&from=&to=` | Transactions and realized profit |
| `GET /shortages?max_age_days=` | Recent shortage lists |
| `WS /live` | Pushes events as they arrive, e.g. "docked at X" and that station's best trades |

## Route ranking (v1)

- For each item, take the cheapest fresh `buy_price` and the highest fresh `sell_price`.
- Units per hold = `min(floor(cargo / volume), floor(credits / buy_price))`.
- Jumps = shortest path in `sector_links`, using `networkx` or a recursive SQL query.
- Sort by profit per hold, with profit per jump and per minute as alternatives.
- Exclude Grayspace and Serco unless allowed.

Later: multi-stop loops (A → B → C → A) and a penalty for price drops from selling large quantities.

## Acceptance checks

- `/routes` returns sensible ranked trades from real captured data, matching what you would work out by hand.
- Route ranking has tests with fixed data.
