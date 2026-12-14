# Specs

One spec per epic or component. A spec says what to build, its scope and how to know it is done. Decisions that shape a spec live in [`../decisions/`](../decisions/).

| Spec | Covers | Phase |
|---|---|---|
| [trade-data-capture.md](trade-data-capture.md) | Lua plugin: what to capture, outbox, commands, settings | 0–2 |
| [ingest-and-database.md](ingest-and-database.md) | Ingest service, database tables, seed data | 1 |
| [api-and-analysis.md](api-and-analysis.md) | REST API, route ranking, analysis views | 2, 4 |
| [web-ui.md](web-ui.md) | Browser dashboards | 3 |
| [community-use.md](community-use.md) | Sharing with other players (notes only) | 5+ |

Mining will get its own spec when that epic starts ([decision 0007](../decisions/0007-trading-first.md)).

## Writing a spec

Use these headings: a short header (epic, components, roadmap phase, status), **Goal**, the design itself, **Acceptance checks**, and **Open questions**. Keep the wire protocol in [`../protocol.md`](../protocol.md), not in specs.
