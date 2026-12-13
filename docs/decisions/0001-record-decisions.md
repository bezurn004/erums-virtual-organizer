# 0001. Keep decisions in short records, specs per epic

- **Status:** Accepted
- **Date:** 2026-12-13
- **Decided by:** Blair

## Context

The first design document (`docs/DESIGN.md`, draft v0.1) held everything in one file: goals, architecture, protocol, database plan, UI ideas, roadmap and open questions. It was a good start, but a single large file is hard to review, decisions get lost in the text, and every change touches the same file.

## Decision

Split the documentation by purpose:

- `docs/DESIGN.md`: a short overview of goals, architecture and the roadmap with its checklists. Start here.
- `docs/decisions/`: one short record per decision (this folder).
- `docs/specs/`: one spec per epic or component, with scope and acceptance checks.
- `docs/protocol.md`: the wire protocol, since the plugin and the back end both depend on it.
- `docs/api-findings.md`: what the game's API really does, written during Phase 0.

## Alternatives considered

- Keep one design document. Simple, but it grows without limit and hides decisions.
- A wiki. Separates docs from code, so they drift and cannot be reviewed in pull requests.

## Consequences

- A change to a feature updates its spec, not the whole design.
- Changing a decision means writing a new record, so the history stays visible.
- GitHub Issues and Milestones (one per phase) can be added later to track work outside the docs.
