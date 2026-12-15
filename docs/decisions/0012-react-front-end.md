# 0012. Build the web UI as a React + TypeScript app

- **Status:** Accepted
- **Date:** 2026-12-15
- **Decided by:** Blair

## Context

Phase 3 adds a browser UI on top of the Phase 2 API: market board, route planner, price history, producer map, stockpile, ledger and a live dock panel. The two options were server-rendered Python pages (FastAPI + Jinja2 + htmx), which keep the whole project in one language, or a separate React + TypeScript app that talks to the API.

## Decision

Build the web UI as a React + TypeScript single-page app in `web/`, built with Vite. It only calls the existing read-only API and `WS /live`; it never writes to the database.

So that nothing new has to be installed on the Windows PC, the Docker build compiles the app in a Node stage and the `api` container serves the built files at `http://127.0.0.1:8000/`. The API keeps its current paths, so `/docs` and the JSON endpoints still work. During development, the Vite dev server proxies API calls to port 8000.

## Alternatives considered

- **Python pages with htmx:** fewer moving parts and one language, but interactive views (sortable tables, linked charts, a map, live updates) get harder to build as the UI grows. Not chosen.

## Consequences

- A second toolchain (Node, npm) in the repo and in CI: lint, type check, tests and a build for `web/`.
- The TypeScript types for API responses are generated from the API's OpenAPI schema, so a change to the API shows up as a type error in the UI.
- The Docker image build takes longer, and needs the npm registry the first time.
- Charts, tables and a later universe map are easier to make rich and interactive.
