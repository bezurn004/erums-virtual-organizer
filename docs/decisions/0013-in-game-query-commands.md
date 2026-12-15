# 0013. Answer in-game query commands from the back end

- **Status:** Proposed
- **Date:** 2026-12-15
- **Proposed by:** Claude, for Blair to accept or change

## Context

Blair wants the plugin to offer the web UI's answers as console commands, so a route or a price can be checked without leaving the game. The plugin already holds one TCP connection to ingest, but the data and the analysis (route ranking, latest prices, stockpile, ledger) live in the back end. The plugin cannot make HTTP requests, and doing the analysis in Lua would duplicate the Python code.

## Decision

Add query commands to the plugin that ask the back end over the existing connection, and print the answer to chat. This is protocol version 2:

- The plugin sends `{"v": 2, "type": "query", "id": ..., "payload": {"name": "routes", "args": {...}}}`. A query is not stored in `raw_events` and not kept in the outbox; if the back end is not connected, the command says so at once.
- Ingest calls the same analysis code the API uses and replies on the same connection with `{"reply": "<id>", "lines": ["...", "..."]}`: chat lines already formatted, short enough for the chat window (at most about 10 lines). The plugin prints them as they are, so formatting changes need no plugin update.
- Ingest keeps accepting version 1 messages.

First commands: `/vtrade routes` (best routes from here for the current ship), `/vtrade here` (what this station pays for your cargo, and the best place to sell each item instead), `/vtrade best <item>` (cheapest seller and best payer), `/vtrade stock` (stockpile summary) and `/vtrade ledger` (today's profit).

The commands only display information. They never buy, sell or fly.

## Alternatives considered

- **Ranking in Lua inside the plugin:** works without the back end, but duplicates the analysis and needs the price history in the game client. Not chosen.
- **The back end sends structured data and the plugin formats it:** smaller replies, but every wording change needs a plugin update and a reload in game. Not chosen.

## Consequences

- Protocol v2, documented in `docs/protocol.md`, with tests for both versions.
- The ingest service gains a read path next to its write path; the analysis functions stay shared with the API.
- Built in Phase 3, after the web UI's views exist, so both use the same answers.
