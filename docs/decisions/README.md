# Decision records

Each file here records one decision: what was chosen, why, and what else was considered. They are short on purpose. Read them to understand why the project looks the way it does before changing it.

## How to add one

1. Copy `template.md` to the next number, e.g. `0010-short-title.md`.
2. Fill it in. Keep it to a page.
3. Add it to the list below in the same pull request as the change it explains.

A decision is never edited to say something different. To change one, write a new record and set the old one's status to "Replaced by NNNN".

**Status values:** Proposed (waiting on a test or on Blair), Accepted, Replaced by NNNN.

## Index

| # | Decision | Status |
|---|---|---|
| [0001](0001-record-decisions.md) | Keep decisions in short records, specs per epic | Accepted |
| [0002](0002-local-tcp-architecture.md) | Plugin sends NDJSON over TCP to a local Docker back end | Accepted |
| [0003](0003-price-naming.md) | Name prices from the player's side (`buy_price`, `sell_price`) | Accepted |
| [0004](0004-spreadsheet-data.md) | Do not import spreadsheet price data; keep its reference tables | Accepted |
| [0005](0005-seed-folder.md) | Seed CSVs live in `db-batch/seed/` | Accepted |
| [0006](0006-game-ids-as-keys.md) | Key on the game's own IDs; show human names | Accepted |
| [0007](0007-trading-first.md) | Trade data capture is the first epic; mining comes later | Accepted |
| [0008](0008-outbox-persistence.md) | Save the outbox to a dedicated file; warn gently if that fails | Accepted |
| [0009](0009-seed-station-ids.md) | Compute seed station IDs from the formula; confirm them on docking | Accepted |
| [0010](0010-outbox-limits.md) | Outbox limits (5,000 messages, 4 MB) and when the cache file is written | Accepted |
| [0011](0011-price-updates-as-snapshots.md) | Send price changes as full station snapshots, not a separate message | Accepted |
| [0012](0012-react-front-end.md) | Build the web UI as a React + TypeScript app served by the api container | Accepted |
| [0013](0013-in-game-query-commands.md) | Answer in-game query commands from the back end (protocol v2) | Accepted |
| [0014](0014-epics-and-phase-documents.md) | Organise the roadmap as epics with their own phase documents | Accepted |
| [0015](0015-assisted-trading.md) | Allow player-confirmed navigation and trading in an assisted-trading epic | Accepted |
| [0016](0016-shared-filters-and-tree-layout.md) | Keep shared filters in the back end; show long lists as trees | Accepted |
| [0017](0017-rebrand-to-evo.md) | Rebrand to Erum's Virtual Organizer (EVO) with commands split by domain | Proposed |
| [0018](0018-crystals-from-chat.md) | Record crystals from the game's payment messages (protocol v3) | Accepted |
| [0019](0019-six-epics.md) | Split the roadmap into six epics that can run side by side | Accepted |
