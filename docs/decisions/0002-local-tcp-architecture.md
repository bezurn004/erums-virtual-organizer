# 0002. Plugin sends NDJSON over TCP to a local Docker back end

- **Status:** Accepted
- **Date:** 2026-12-13 (recorded from DESIGN.md draft v0.1)
- **Decided by:** Blair

## Context

The plugin runs inside the Vendetta Online client's Lua 5.1 sandbox. The game offers a plain, non-blocking `TCPSocket` class. HTTPS to an outside service is not known to be possible from a plugin. Analysis needs a real database and is too heavy to run inside the game.

## Decision

- The plugin stays thin: it captures events and sends one JSON message per line (NDJSON) over TCP to `127.0.0.1:47700`.
- A Python `ingest` service in Docker receives them, stores them in PostgreSQL and replies with an acknowledgement per message.
- A FastAPI service and a browser UI read from the database.
- Everything runs locally on one Windows PC with Docker Desktop (WSL 2). Container ports are published on `127.0.0.1` only.

## Alternatives considered

- Analysis inside the plugin: limited by the sandbox and would slow the game.
- Writing files from the plugin for a back end to pick up: file-writing options in the API are limited and indirect.
- A cloud service: needs HTTPS or a relay, and is out of scope until the local version works.

## Consequences

- The game never depends on the back end. The plugin must buffer, retry and fail quietly (see [0008](0008-outbox-persistence.md)).
- The protocol is a contract between two components and is versioned (see `docs/protocol.md`).
