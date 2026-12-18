<!-- Title: use Conventional Commits, e.g. "feat(web): group routes by item". CI checks it. -->

## What and why

<!-- What this changes, for whom, and why. Link the issue: "Fixes #12" closes it on merge. -->

Fixes #

## How it was tested

<!-- Commands run, and any in-game or browser steps. -->

- [ ] `ruff check .` and `ruff format --check .`
- [ ] `pytest` in `backend/` and `pytest plugins/tests -p no:asyncio`
- [ ] Web UI (if changed): `npm run lint`, `npm run typecheck`, `npm test` in `web/`
- [ ] In game or in the browser (steps below, or a link to the phase test document)

## Checklist

- [ ] Specs, `docs/protocol.md` and decision records updated if this changes a design
- [ ] README and `docs/user-guide.md` updated if user-facing behaviour changed
- [ ] `CHANGELOG.md` has a line under **Unreleased**
- [ ] Phase document checkboxes ticked for finished items
