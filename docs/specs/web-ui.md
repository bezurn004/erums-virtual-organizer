# Spec: web UI

- **Roadmap:** Phase 3
- **Status:** Draft. The front-end choice is open and must be confirmed before Phase 3.

## Technology

**Proposed:** React + TypeScript with Vite, a charting library (ECharts or Recharts) and D3 for a map. *Open decision: confirm before Phase 3.* A simpler option for the first iteration is server-rendered pages (FastAPI + Jinja2 + HTMX), which keeps everything in Python.

## Initial views

1. **Live dock panel:** current station, what it pays for your cargo, best next stops.
2. **Market board:** pick a system to see the latest prices per station, shaded by age.
3. **Route planner:** filters for ship and cargo size, credits, maximum jumps and risk.
4. **Price history:** a chart per item and station, including recovery after sales.
5. **Producer map:** a station × commodity grid.
6. **Stockpile and ledger:** what is stored where, its value, and profit over time.
7. Later: a **universe map** with routes drawn on it.

## Acceptance checks

- A play session can be run with the browser open beside the game, and it shows where to go next.
