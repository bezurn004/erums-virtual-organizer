# 0014. Organise the roadmap as epics with their own phase documents

- **Status:** Accepted
- **Date:** 2026-12-15
- **Decided by:** Blair

## Context

DESIGN.md held one roadmap, Phases 0 to 5, with mining tucked into Phase 4. Blair wants the project to grow into a play aid as well as a data tool: player-confirmed navigation and trading, mining, and perhaps missions, factions and capital ships later. Adding those to one roadmap would blur what the core system is for.

## Decision

Split the work into epics, each with one purpose, in `docs/epics/<epic>/`: a README (goal, scope, rules, phase list) and one document per phase (checklist, exit check), with that phase's test steps beside it. DESIGN.md keeps the overview, architecture and an epic index. Shared component specs stay in `docs/specs/`.

The first three epics: **Core: market data and analysis** (the existing Phases 0 to 5, observe only), **Assisted trading** (phases A1 to A3) and **Mining** (later). Trading remains the main focus.

## Alternatives considered

- **One roadmap with more phases:** simple, but mixes purposes and makes the observe-only rule unclear. Not chosen.

## Consequences

- The Phase 0–2 test documents moved to `docs/epics/core/`.
- Checkboxes are ticked in the phase documents, not in DESIGN.md.
- New features are placed in an epic by purpose; anything that fits none is raised with Blair first.
