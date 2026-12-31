"""The API service: endpoints over the database.

Run with `evo-api` (uvicorn on API_HOST:API_PORT, 0.0.0.0:8000 in the
container, published as 127.0.0.1:8000). Interactive docs are at /docs.
The ingest service owns the schema: it runs the migrations. This service
reads game data and writes only the player's shared filters
(PUT /preferences, decision 0016).
"""

from __future__ import annotations

import json
import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request, Response, WebSocket
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from sqlalchemy import desc, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine

from evo import __version__, config, ids
from evo import filters as flt
from evo.analysis import markets, routes
from evo.api import models
from evo.api.live import LiveHub, local_origin
from evo.data import (
    Names,
    UnknownItem,
    character_data,
    default_char,
    factions_data,
    gear_detail,
    gear_list,
    goods_detail,
    goods_list,
    last_cargo_max,
    last_event,
    ledger_data,
    load_links,
    load_quotes,
    load_system_links,
    mission_detail,
    missions_list,
    ships_to_find,
    station_faction,
    stockpile_data,
    unsafe_stations,
)
from evo.db.schema import (
    best_price_observations,
    desired_items,
    inventory_items,
    inventory_snapshots,
    latest_prices,
    price_observations,
    raw_events,
    stations,
    systems,
    transactions,
)

# rank_routes limit when grouping: every route, so each item keeps all of its own.
ALL_ROUTES = 100_000


def create_app(engine: AsyncEngine | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        own = engine is None
        app.state.engine = engine or create_async_engine(config.database_url(), pool_pre_ping=True)
        app.state.live = LiveHub(_url(app.state.engine))
        yield
        await app.state.live.close()
        if own:
            await app.state.engine.dispose()

    app = FastAPI(
        title="EVO API",
        version=__version__,
        description="Prices, trade routes, stockpile and ledger from your Vendetta Online "
        "play. buy_price is what a station charges you; sell_price is what it pays you.",
        lifespan=lifespan,
    )
    if engine is not None:
        app.state.engine = engine  # tests call the app without running lifespan
        app.state.live = LiveHub(_url(engine))

    @app.exception_handler(UnknownItem)
    async def unknown_item(_request: Request, exc: UnknownItem):
        return JSONResponse({"detail": str(exc)}, status_code=404)

    _add_routes(app)
    _add_web(app)
    return app


def _add_web(app: FastAPI) -> None:
    """Serve the web UI built into web/dist (the Docker image builds it).

    The app uses hash URLs (/#/routes?...), so its pages never clash with
    the API's own paths and only / and /assets are needed here.
    """
    web = config.web_dir()
    index = web / "index.html"

    @app.get("/", include_in_schema=False)
    async def home():
        if index.is_file():
            return FileResponse(index, headers={"Cache-Control": "no-cache"})
        return HTMLResponse(
            "<p>EVO API. The web UI is not built into this image; "
            'see <a href="/docs">/docs</a> for the API.</p>'
        )

    if (web / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=web / "assets"), name="assets")


def _url(engine: AsyncEngine) -> str:
    return engine.url.render_as_string(hide_password=False)


async def _sector_exists(conn: AsyncConnection, sector_id: int | None) -> bool:
    if sector_id is None:
        return False
    system = ids.split_sector_id(sector_id)[0]
    q = select(systems.c.system_id).where(systems.c.system_id == system)
    return (await conn.execute(q)).first() is not None


async def _whereabouts(conn: AsyncConnection, char: str | None):
    """Newest dock, whether you are docked, your sector and since when."""
    docked = await last_event(conn, char, "docked")
    moved = await last_event(conn, char, "sector_changed")
    dp = docked.message["payload"] if docked else {}
    mp = moved.message["payload"] if moved else {}
    is_docked = docked is not None and (
        moved is None or (moved.ts, moved.id) < (docked.ts, docked.id)
    )
    # Plugins before 0.10.0 worked a capital ship's sector out from its ID, which
    # gives a sector that does not exist: use the last jump instead.
    sector_known = "to_sector_id" not in mp or await _sector_exists(conn, dp.get("sector_id"))
    if (is_docked and sector_known) or moved is None:
        sector_id, sector_since = dp.get("sector_id"), docked.ts if docked else None
    else:
        sector_id, sector_since = mp.get("to_sector_id"), moved.ts
    return docked, is_docked, sector_id, sector_since


async def _conn(request: Request) -> AsyncIterator[AsyncConnection]:
    async with request.app.state.engine.connect() as conn:
        yield conn


Conn = Annotated[AsyncConnection, Depends(_conn)]
MaxAge = Annotated[
    float | None,
    Query(gt=0, description="Ignore prices older than this many days. Default: your filters"),
]
MaxSystems = Annotated[
    int | None,
    Query(ge=0, description="Only stations within this many systems of you. Default: your filters"),
]
SpacesParam = Annotated[
    str | None,
    Query(
        pattern="^[A-Za-z]+(,[A-Za-z]+)*$",
        description="Spaces a station may be in, comma-separated (Itani,Serco,UIT,Grayspace). "
        "Default: your filters",
    ),
]
FiltersOff = Annotated[
    Literal["none"] | None,
    Query(
        alias="filters",
        description="none: ignore your stored filters for this answer (every type and space, "
        "no range)",
    ),
]
Char = Annotated[
    str | None, Query(description="Whose filters and position to use. Default: the last seen")
]
FILTERS_HEADER = "X-EVO-Filters"


def _spaces(value: str | None) -> list[str] | None:
    """A spaces parameter in the game's spelling; unknown names are left for
    Filters to refuse."""
    if value is None:
        return None
    known = {s.lower(): s for s in flt.SPACES}
    return [known.get(v.strip().lower(), v.strip()) for v in value.split(",") if v.strip()]


def _bad_filters(exc: ValidationError) -> HTTPException:
    first = exc.errors()[0]
    where = ".".join(str(p) for p in first["loc"])
    return HTTPException(422, f"{where}: {first['msg']}")


def _scope(stored, names, char, updated_at, off, **overrides) -> flt.Scope:
    try:
        return flt.make_scope(
            stored, names, char=char, updated_at=updated_at, off=off == "none", **overrides
        )
    except ValidationError as exc:
        raise _bad_filters(exc) from exc


async def _resolve(conn, names, char, off, **overrides) -> flt.Scope:
    stored, updated_at = await flt.load(conn, char)
    return _scope(stored, names, char, updated_at, off, **overrides)


async def _station_ok(
    conn: AsyncConnection, names: Names, scope: flt.Scope
) -> Callable[[int], bool]:
    """Whether prices from a station count: its space, the exclusions, and
    max_systems from where you are (when that is known)."""
    reach = None
    if scope.filters.max_systems is not None:
        here = (await _whereabouts(conn, scope.char))[2]
        if here is not None:
            params = routes.RouteParams(
                cargo_cu=1, max_systems=scope.filters.max_systems, near_sector=here
            )
            reach = routes.Reach(await load_links(conn), params, await load_system_links(conn))

    def ok(station_id: int) -> bool:
        st = names.stations.get(station_id)
        if st is None:
            return True
        return scope.station_ok(st) and (reach is None or reach.in_range(st))

    return ok


def _local(request: Request) -> bool:
    """Only pages served from this PC (or tools with no Origin) may write:
    a web site open in the same browser must not change your filters."""
    return local_origin(request.headers.get("origin"))


def _tell(response: Response, scope: flt.Scope) -> None:
    """List answers carry the applied filters in a header (the body is a list)."""
    response.headers[FILTERS_HEADER] = json.dumps(scope.describe())


def _now() -> datetime:
    return datetime.now(UTC)


def _iso(t: datetime | None) -> str | None:
    return t.isoformat() if t else None


def _add_routes(app: FastAPI) -> None:
    @app.get("/health", tags=["service"])
    async def health(request: Request) -> models.Health:
        """Whether the API is up and the database reachable."""
        try:
            async with request.app.state.engine.connect() as conn:
                revision = (
                    await conn.execute(text("SELECT version_num FROM alembic_version"))
                ).scalar()
                events = (await conn.execute(select(func.count()).select_from(raw_events))).scalar()
                plugin = (
                    await conn.execute(
                        select(raw_events.c.plugin_version)
                        .where(raw_events.c.type == "hello")
                        .order_by(raw_events.c.id.desc())
                        .limit(1)
                    )
                ).scalar()
        except Exception as exc:  # noqa: BLE001 - reported, not raised
            return {"status": "degraded", "version": __version__, "database": f"error: {exc}"}
        return {
            "status": "ok",
            "version": __version__,
            "database": "ok",
            "schema_revision": revision,
            "raw_events": events,
            "plugin_version": plugin,
        }

    @app.websocket("/live")
    async def live(ws: WebSocket) -> None:
        """Short events as ingest stores data, so the web UI knows what to refresh."""
        await ws.app.state.live.serve(ws)

    @app.get("/state", tags=["you"])
    async def state(conn: Conn, char: str | None = None) -> models.StateResponse:
        """Where you are, your credits and what your ship carries, from the newest events."""
        char = await default_char(conn, char)
        names = await Names(conn).load()
        docked, is_docked, sector_id, sector_since = await _whereabouts(conn, char)
        dp = docked.message["payload"] if docked else {}
        at, kind = dp.get("station_id"), dp.get("dock_kind")
        station = names.station(at)
        dock_kind = None if at is None else "station"
        if at is not None and names.is_capship(at, kind):
            dock_kind = "capship"
            station = {
                "station_id": None,
                # Without dock_kind the name was made up from the ID.
                "name": dp.get("station_name") if kind else "Capital ship",
                "location": names.sector_label(sector_id) if is_docked else None,
            }

        credits, credits_at = dp.get("credits"), docked.ts if docked else None
        trade = (
            await conn.execute(
                select(transactions.c.credits_after, transactions.c.ts)
                .where(transactions.c.char == char, transactions.c.credits_after.is_not(None))
                .order_by(desc(transactions.c.ts), desc(transactions.c.id))
                .limit(1)
            )
        ).first()
        if trade is not None and (credits_at is None or trade.ts >= credits_at):
            credits, credits_at = trade.credits_after, trade.ts

        snap = (
            await conn.execute(
                select(inventory_snapshots)
                .where(inventory_snapshots.c.char == char)
                .order_by(desc(inventory_snapshots.c.taken_at), desc(inventory_snapshots.c.id))
                .limit(1)
            )
        ).first()
        cargo = []
        if snap is not None:
            rows = (
                await conn.execute(
                    select(inventory_items).where(
                        inventory_items.c.snapshot_id == snap.id,
                        inventory_items.c.location_station_id.is_(None),
                        inventory_items.c.item_kind.is_distinct_from("ship"),
                    )
                )
            ).all()
            cargo = [
                {
                    "item_type_id": r.item_type_id,
                    "item_name": r.item_name or names.item_name(r.item_type_id),
                    "quantity": r.quantity,
                    "unit_cost": r.unit_cost,
                    "trade_good": names.is_trade_good(r.item_type_id),
                }
                for r in rows
            ]
            cargo.sort(key=lambda c: c["item_name"] or "")
        return {
            "char": char,
            "docked": is_docked,
            "dock_kind": dock_kind,
            "station": station,
            "station_space": names.space(at) if dock_kind == "station" else None,
            "docked_at": _iso(docked.ts) if docked else None,
            "sector_id": sector_id,
            "sector": names.sector_label(sector_id),
            "sector_since": _iso(sector_since),
            "credits": credits,
            "credits_at": _iso(credits_at),
            "ship": dp.get("ship"),
            "cargo_max": dp.get("cargo_max"),
            "cargo_used": dp.get("cargo_used"),
            "cargo": cargo,
            "inventory_at": _iso(snap.taken_at) if snap else None,
        }

    # Shared filters ------------------------------------------------------

    @app.get("/preferences", tags=["you"])
    async def get_preferences(conn: Conn, char: Char = None) -> models.Preferences:
        """Your shared filters: the stored ones, or the defaults if none are saved."""
        char = await default_char(conn, char)
        stored, updated_at = await flt.load(conn, char)
        return {
            "char": char,
            "filters": stored,
            "stored": updated_at is not None,
            "updated_at": _iso(updated_at),
            "defaults": flt.DEFAULTS,
        }

    @app.put("/preferences", tags=["you"])
    async def put_preferences(
        request: Request,
        new: Annotated[
            flt.Filters, Body(description="Every filter; a missing one gets its default")
        ],
        char: Char = None,
    ) -> models.Preferences:
        """Replace your shared filters. Names of excluded systems, stations and
        items are checked and stored as the game spells them. Open pages are
        told on WS /live ({"type": "preferences"})."""
        if not _local(request):
            raise HTTPException(403, "filters can only be changed from this PC")
        async with request.app.state.engine.begin() as conn:
            char = await default_char(conn, char)
            if char is None:
                raise HTTPException(422, "char is needed: no character is recorded yet")
            names = await Names(conn).load()
            try:
                new = flt.canonical(new, names)
            except flt.UnknownNames as exc:
                raise HTTPException(422, str(exc)) from exc
            updated_at = await flt.save(conn, char, new)
        return {
            "char": char,
            "filters": new,
            "stored": True,
            "updated_at": _iso(updated_at),
            "defaults": flt.DEFAULTS,
        }

    # Stations ------------------------------------------------------------

    @app.get("/stations", tags=["stations"])
    async def list_stations(
        conn: Conn, confirmed: bool | None = None
    ) -> list[models.StationSummary]:
        """Every known station. confirmed=true: only stations you have docked at."""
        names = await Names(conn).load()
        q = select(stations).order_by(stations.c.system_id, stations.c.sector_id)
        if confirmed is True:
            q = q.where(stations.c.confirmed_at.is_not(None))
        elif confirmed is False:
            q = q.where(stations.c.confirmed_at.is_(None))
        counts = dict(
            (
                await conn.execute(
                    select(latest_prices.c.station_id, func.count()).group_by(
                        latest_prices.c.station_id
                    )
                )
            ).all()
        )
        out = []
        for r in (await conn.execute(q)).all():
            s = names.stations[r.station_id]
            out.append(
                {
                    "station_id": r.station_id,
                    "name": r.name,
                    "location": s.label,
                    "sector_id": r.sector_id,
                    "system_id": r.system_id,
                    "system_name": names.system_names.get(r.system_id),
                    "space": s.space,
                    "station_type": r.station_type,
                    "faction": r.faction,
                    "confirmed_at": _iso(r.confirmed_at),
                    "last_docked_at": _iso(r.last_docked_at),
                    "items_priced": counts.get(r.station_id, 0),
                    "dynamic_economy": s.dynamic,
                }
            )
        return out

    @app.get("/stations/{station_id}", tags=["stations"])
    async def station_detail(station_id: int, conn: Conn) -> models.StationDetail:
        """One station, with the latest price of every item seen there."""
        names = await Names(conn).load()
        row = (
            await conn.execute(select(stations).where(stations.c.station_id == station_id))
        ).first()
        if row is None:
            raise HTTPException(404, f"no station {station_id}")
        market = [
            _price_row(r, names)
            for r in (
                await conn.execute(
                    select(latest_prices).where(latest_prices.c.station_id == station_id)
                )
            ).all()
        ]
        market.sort(key=lambda m: m["item_name"] or "")
        return {
            **names.station(station_id),
            "sector_id": row.sector_id,
            "system_id": row.system_id,
            "space": names.stations[station_id].space,
            "station_type": row.station_type,
            "faction": row.faction,
            "confirmed_at": _iso(row.confirmed_at),
            "last_docked_at": _iso(row.last_docked_at),
            "market": market,
        }

    # Prices ----------------------------------------------------------------

    @app.get("/prices/latest", tags=["prices"])
    async def prices_latest(
        conn: Conn,
        response: Response,
        station: Annotated[
            int | None, Query(description="One station; its prices skip the station filters")
        ] = None,
        item: Annotated[
            str | None,
            Query(description="Item type ID or name; a named item skips the item filters"),
        ] = None,
        max_age_days: MaxAge = None,
        max_systems: MaxSystems = None,
        spaces: SpacesParam = None,
        filters: FiltersOff = None,
        char: Char = None,
    ) -> list[models.PriceRow]:
        """The newest buy and sell price per station and item, within your filters.

        The applied filters are in the X-EVO-Filters header."""
        names = await Names(conn).load()
        char = await default_char(conn, char)
        scope = await _resolve(
            conn,
            names,
            char,
            filters,
            max_price_age_days=max_age_days,
            max_systems=max_systems,
            spaces=_spaces(spaces),
        )
        _tell(response, scope)
        since = _now() - timedelta(days=scope.max_age_days)
        q = select(latest_prices).where(
            or_(latest_prices.c.buy_observed_at >= since, latest_prices.c.sell_observed_at >= since)
        )
        station_ok = await _station_ok(conn, names, scope)
        item_ok = scope.item_ok
        if station is not None:
            q = q.where(latest_prices.c.station_id == station)
            station_ok = lambda _s: True  # noqa: E731 - you asked for this station
        if item is not None:
            q = q.where(latest_prices.c.item_type_id == names.item_id(item))
            item_ok = lambda _i: True  # noqa: E731 - you asked for this item
        out = [
            _price_row(r, names, since)
            for r in (await conn.execute(q)).all()
            if station_ok(r.station_id) and item_ok(r.item_type_id)
        ]
        out.sort(key=lambda m: (m["item_name"] or "", m["station"]["name"] or ""))
        return out

    @app.get("/items", tags=["prices"])
    async def list_items(
        conn: Conn,
        response: Response,
        max_age_days: MaxAge = None,
        priced: Annotated[
            bool, Query(description="Only items with a fresh price somewhere")
        ] = False,
        max_systems: MaxSystems = None,
        spaces: SpacesParam = None,
        filters: FiltersOff = None,
        char: Char = None,
    ) -> list[models.Item]:
        """Commodities with a known item type, and how many stations have a price for each.

        Items and stations outside your filters are not counted (X-EVO-Filters header)."""
        names = await Names(conn).load()
        char = await default_char(conn, char)
        scope = await _resolve(
            conn,
            names,
            char,
            filters,
            max_price_age_days=max_age_days,
            max_systems=max_systems,
            spaces=_spaces(spaces),
        )
        _tell(response, scope)
        since = _now() - timedelta(days=scope.max_age_days)
        station_ok = await _station_ok(conn, names, scope)
        lp = latest_prices
        counts: dict[int, int] = {}
        for tid, sid in (
            await conn.execute(
                select(lp.c.item_type_id, lp.c.station_id).where(
                    or_(lp.c.buy_observed_at >= since, lp.c.sell_observed_at >= since)
                )
            )
        ).all():
            if station_ok(sid):
                counts[tid] = counts.get(tid, 0) + 1
        out = [
            {
                "item_type_id": i.item_type_id,
                "item_name": i.name,
                "volume_cu": i.volume_cu,
                "priced_at": counts.get(i.item_type_id, 0),
            }
            for i in names.items.values()
            if scope.item_ok(i.item_type_id) and (not priced or counts.get(i.item_type_id))
        ]
        out.sort(key=lambda r: r["item_name"].lower())
        return out

    @app.get("/prices/history", tags=["prices"])
    async def prices_history(
        conn: Conn,
        item: Annotated[str, Query(description="Item type ID or name")],
        station: int | None = None,
        max_age_days: Annotated[float, Query(gt=0)] = 90.0,
    ) -> list[models.HistoryPoint]:
        """Every price seen for an item, oldest first, for charts."""
        names = await Names(conn).load()
        item_type_id = names.item_id(item)
        since = _now() - timedelta(days=max_age_days)
        po = price_observations
        q = select(po).where(po.c.item_type_id == item_type_id, po.c.observed_at >= since)
        bp = best_price_observations
        qb = select(bp).where(
            bp.c.item_type_id == item_type_id,
            bp.c.observed_at >= since,
            bp.c.quantity.is_not(None),  # 0.4.0 rows may be stack totals
        )
        if station is not None:
            q = q.where(po.c.station_id == station)
            qb = qb.where(bp.c.station_id == station)
        out = [
            {
                "observed_at": _iso(r.observed_at),
                "station": names.station(r.station_id),
                "buy_price": r.buy_price,
                "sell_price": r.sell_price,
                "source": r.source,
            }
            for r in (await conn.execute(q)).all()
        ] + [
            {
                "observed_at": _iso(r.observed_at),
                "station": names.station(r.station_id),
                "buy_price": None,
                "sell_price": r.price,
                "source": "best_price",
            }
            for r in (await conn.execute(qb)).all()
        ]
        out.sort(key=lambda r: r["observed_at"])
        return out

    # Analysis --------------------------------------------------------------

    @app.get("/routes", tags=["analysis"])
    async def get_routes(
        conn: Conn,
        cargo_cu: Annotated[
            float | None,
            Query(gt=0, description="Cargo space in cu. Default: your ship at the last dock"),
        ] = None,
        credits: Annotated[
            int | None, Query(ge=0, description="Credits to spend. Default: no limit")
        ] = None,
        max_jumps: Annotated[
            int | None,
            Query(ge=0, description="Only routes with a recorded path of at most this many jumps"),
        ] = None,
        max_systems: Annotated[
            int | None,
            Query(
                ge=0,
                description="System hops (recorded jumps). With near_sector: both stations "
                "within this many systems of it; without: between the two stations",
            ),
        ] = None,
        near_sector: Annotated[
            int | None, Query(description="Where you are, for max_systems")
        ] = None,
        max_age_days: MaxAge = None,
        spaces: SpacesParam = None,
        allow_grayspace: Annotated[
            bool | None,
            Query(description="Deprecated: true adds Grayspace to spaces, false drops it"),
        ] = None,
        allow_serco: Annotated[
            bool | None, Query(description="Deprecated: true adds Serco to spaces, false drops it")
        ] = None,
        from_station: Annotated[
            int | None, Query(description="Only goods bought at this station")
        ] = None,
        to_station: Annotated[
            int | None,
            Query(
                description="Only goods sold at this station. With from_station (or buy_here): "
                "the best goods to carry between the two, whatever their space, distance or "
                "exclusion; item types and price age still count"
            ),
        ] = None,
        sort: Annotated[str, Query(pattern="^(hold|unit|cu|jump)$")] = "hold",
        limit: Annotated[
            int, Query(ge=1, le=500, description="Routes to return; with group=item, items")
        ] = 20,
        this_system: Annotated[
            bool,
            Query(description="Only stations in the system you are in (the in-game -l flag)"),
        ] = False,
        buy_here: Annotated[
            bool,
            Query(description="Only goods bought at the station you are docked at (-bl)"),
        ] = False,
        safe: Annotated[
            bool,
            Query(
                description="Leave out Grayspace and the stations of factions where your "
                "standing is -600 or lower (-s)"
            ),
        ] = False,
        types: Annotated[
            str | None,
            Query(
                pattern="^(tg|or|sc)(,(tg|or|sc))*$",
                description="Item types, as the in-game -t flag: tg (trade goods), or (ores), "
                "sc (ship components). Default: the item types in your filters",
            ),
        ] = None,
        group: Annotated[
            Literal["item"] | None,
            Query(
                description="item: one group per item, items ranked by their best route; "
                "within an item, by profit, then nearest buy station, then nearest sell station"
            ),
        ] = None,
        filters: FiltersOff = None,
        char: Char = None,
    ) -> models.RoutesResponse:
        """Ranked trades: buy at one station, sell at another, best first.

        Your stored filters apply; each parameter given overrides one of them
        for this answer, and filters=none turns them all off."""
        char = await default_char(conn, char)
        if cargo_cu is None:
            cargo_cu = await last_cargo_max(conn, char)
            if not cargo_cu:
                raise HTTPException(
                    422, "cargo_cu is needed: no docking with a known cargo size is recorded yet"
                )
        names = await Names(conn).load()
        now = _now()
        if this_system or buy_here:
            docked, is_docked, here_sector, _ = await _whereabouts(conn, char)
            if this_system:
                if here_sector is None:
                    raise HTTPException(422, "this_system needs your position: dock or jump once")
                near_sector, max_systems = here_sector, 0
            if buy_here:
                if not is_docked:
                    raise HTTPException(422, "buy_here needs you docked at a station")
                dp = docked.message["payload"]
                from_station = dp.get("station_id")
                if from_station is not None and names.is_capship(from_station, dp.get("dock_kind")):
                    raise HTTPException(
                        422, "buy_here: you are docked in a capital ship, which has no prices"
                    )
        stored, updated_at = await flt.load(conn, char)
        space_list = _spaces(spaces)
        if allow_grayspace is not None or allow_serco is not None:
            base = space_list or (flt.NO_FILTERS if filters == "none" else stored).spaces
            space_list = flt.with_spaces(base, grayspace=allow_grayspace, serco=allow_serco)
        scope = _scope(
            stored,
            names,
            char,
            updated_at,
            filters,
            max_jumps=max_jumps,
            max_systems=max_systems,
            max_price_age_days=max_age_days,
            spaces=space_list,
        )
        if safe:
            unsafe = await unsafe_stations(conn, char, names)
            if unsafe is None:
                raise HTTPException(422, "safe needs your faction standings: dock once")
            scope.unsafe_stations = unsafe
        if types:
            scope.from_request = sorted({*scope.from_request, "item_types"})
            kinds = set(types.split(","))

            def keep(tid: int) -> bool:
                return tid not in scope.excluded_items and names.command_type(tid) in kinds
        else:
            keep = scope.item_ok
        buys, sells = await load_quotes(conn, now - timedelta(days=scope.max_age_days))
        buys = [q for q in buys if keep(q.item_type_id)]
        sells = [q for q in sells if keep(q.item_type_id)]
        # A stored range counts from where you are; one given here keeps its
        # old meaning (around near_sector, or else between the two stations).
        max_systems = scope.filters.max_systems
        if "max_systems" not in scope.from_request and max_systems is not None:
            if near_sector is None:
                near_sector = (await _whereabouts(conn, char))[2]
            if near_sector is None:
                max_systems = None  # where you are is not known yet
        links = await load_links(conn)
        sys_links = await load_system_links(conn)
        params = scope.route_params(
            cargo_cu=cargo_cu,
            credits=credits,
            max_systems=max_systems,
            near_sector=near_sector,
            from_station=from_station,
            to_station=to_station,
            sort=sort,
            limit=ALL_ROUTES if group else limit,
        )
        ranked, skipped = routes.rank_routes(
            buys, sells, names.items, names.stations, links, params, now, sys_links
        )
        groups = None
        if group == "item":
            here = near_sector
            if here is None:
                here = (await _whereabouts(conn, char))[2]
            groups = routes.group_by_item(ranked, links, sort, here, sys_links)[:limit]
            ranked = [g.best for g in groups]
        return {
            "params": {
                "cargo_cu": cargo_cu,
                "credits": credits,
                "max_jumps": scope.filters.max_jumps,
                "max_systems": max_systems,
                "max_age_days": scope.max_age_days,
                "spaces": scope.filters.spaces,
                "allow_grayspace": "Grayspace" in scope.filters.spaces,
                "allow_serco": "Serco" in scope.filters.spaces,
                "sort": sort,
                "from_station": from_station,
                "to_station": to_station,
                "types": types,
                "safe": safe,
            },
            "routes": [r.as_dict() for r in ranked],
            "items": None
            if groups is None
            else [
                {
                    "item_type_id": g.item.item_type_id,
                    "item_name": g.item.name,
                    "best": g.best.as_dict(),
                    "routes": [r.as_dict() for r in g.routes],
                }
                for g in groups
            ],
            "skipped": skipped,
            "filters": scope.describe(),
        }

    @app.get("/producer-map", tags=["analysis"])
    async def producer_map(
        conn: Conn,
        response: Response,
        max_age_days: MaxAge = None,
        item: Annotated[
            str | None,
            Query(description="Item type ID or name; a named item skips the item filters"),
        ] = None,
        max_systems: MaxSystems = None,
        spaces: SpacesParam = None,
        filters: FiltersOff = None,
        char: Char = None,
    ) -> list[models.ProducerRow]:
        """Which stations make an item cheaply, and which pay well for it.

        Only stations and items within your filters (X-EVO-Filters header)."""
        names = await Names(conn).load()
        char = await default_char(conn, char)
        scope = await _resolve(
            conn,
            names,
            char,
            filters,
            max_price_age_days=max_age_days,
            max_systems=max_systems,
            spaces=_spaces(spaces),
        )
        _tell(response, scope)
        since = _now() - timedelta(days=scope.max_age_days)
        station_ok = await _station_ok(conn, names, scope)
        item_ok = scope.item_ok
        q = select(latest_prices)
        if item is not None:
            q = q.where(latest_prices.c.item_type_id == names.item_id(item))
            item_ok = lambda _i: True  # noqa: E731 - you asked for this item
        rows = []
        for r in (await conn.execute(q)).all():
            if not (station_ok(r.station_id) and item_ok(r.item_type_id)):
                continue
            buy = r.buy_price if r.buy_observed_at and r.buy_observed_at >= since else None
            sell = r.sell_price if r.sell_observed_at and r.sell_observed_at >= since else None
            if buy or sell:
                rows.append(markets.MarketRow(r.station_id, r.item_type_id, buy, sell))
        out = [
            {
                "item_type_id": row.item_type_id,
                "item_name": names.item_name(row.item_type_id),
                "station": names.station(row.station_id),
                "buy_price": row.buy_price,
                "sell_price": row.sell_price,
                "class": cls,
            }
            for row, cls in markets.classify(rows)
        ]
        out.sort(key=lambda m: (m["item_name"] or "", m["station"]["name"] or ""))
        return out

    @app.get("/shortages", tags=["analysis"])
    async def shortages(
        conn: Conn,
        station: Annotated[
            int | None,
            Query(description="One station; its list is given at any age unless you set one"),
        ] = None,
        max_age_days: MaxAge = None,
        char: Char = None,
    ) -> list[models.ShortageList]:
        """Each station's newest "reserves running low" list, last seen first."""
        names = await Names(conn).load()
        di = desired_items
        newest = select(func.max(di.c.id)).group_by(di.c.station_id)
        query = select(di).where(di.c.msg_id.in_(select(di.c.msg_id).where(di.c.id.in_(newest))))
        if station is not None:
            query = query.where(di.c.station_id == station)
        elif max_age_days is None:
            stored, _ = await flt.load(conn, await default_char(conn, char))
            max_age_days = stored.max_price_age_days
        if max_age_days is not None:
            query = query.where(di.c.last_seen_at >= _now() - timedelta(days=max_age_days))
        rows = await conn.execute(
            query.order_by(desc(di.c.last_seen_at), di.c.station_id, di.c.rank)
        )
        lists: dict[int, dict] = {}
        for r in rows:
            entry = lists.setdefault(
                r.station_id,
                {
                    "station": names.station(r.station_id),
                    "observed_at": _iso(r.observed_at),
                    "last_seen_at": _iso(r.last_seen_at),
                    "items": [],
                },
            )
            entry["items"].append(r.item_name)
        return list(lists.values())

    # Your goods and trades -------------------------------------------------

    @app.get("/stockpile", tags=["you"])
    async def stockpile(
        conn: Conn,
        char: Char = None,
        max_age_days: MaxAge = None,
        max_systems: MaxSystems = None,
        spaces: SpacesParam = None,
        filters: FiltersOff = None,
    ) -> models.StockpileResponse:
        """What you own and where, from the newest inventory snapshot, with its value.

        Everything you own is listed; the best sell price comes only from
        stations within your filters."""
        char = await default_char(conn, char)
        names = await Names(conn).load()
        scope = await _resolve(
            conn,
            names,
            char,
            filters,
            max_price_age_days=max_age_days,
            max_systems=max_systems,
            spaces=_spaces(spaces),
        )
        data = await stockpile_data(
            conn, char, scope.max_age_days, await _station_ok(conn, names, scope)
        )
        return {**data, "filters": scope.describe()}

    @app.get("/ledger", tags=["you"])
    async def ledger(
        conn: Conn,
        char: str | None = None,
        from_: Annotated[datetime | None, Query(alias="from")] = None,
        to: datetime | None = None,
    ) -> models.LedgerResponse:
        """Your trades in a time range, with credits spent, earned and profit."""
        char = await default_char(conn, char)
        return await ledger_data(conn, char, from_, to)

    @app.get("/character", tags=["you"])
    async def character(conn: Conn, char: str | None = None) -> models.CharacterResponse:
        """Your licences, standings and achievements, as the game last showed them."""
        return await character_data(conn, await default_char(conn, char))

    @app.get("/gear", tags=["gear"])
    async def gear(
        conn: Conn,
        kind: str | None = None,
        q: Annotated[str | None, Query(description="Words in the name, in any order")] = None,
        station_id: Annotated[int | None, Query(description="Only what it sells")] = None,
        char: str | None = None,
    ) -> list[models.GearSummary]:
        """Ships and equipment, with the cheapest known station."""
        return await gear_list(conn, kind, q, station_id, await default_char(conn, char))

    @app.get("/ships/to-find", tags=["gear"])
    async def to_find(conn: Conn) -> models.ShipsToFind:
        """Ships the wiki names that no station you visited sells."""
        return await ships_to_find(conn)

    @app.get("/goods", tags=["goods"])
    async def goods(conn: Conn) -> list[models.GoodsSummary]:
        """Trade goods and ores, with the lowest and highest price known, of any age."""
        return await goods_list(conn)

    @app.get("/goods/{item_type_id}", tags=["goods"])
    async def goods_item(conn: Conn, item_type_id: int) -> models.GoodsDetail:
        """One trade good or ore: description, and each station's newest prices."""
        found = await goods_detail(conn, item_type_id)
        if found is None:
            raise HTTPException(404, f"no trade good or ore {item_type_id}")
        return found

    @app.get("/gear/{item_type_id}", tags=["gear"])
    async def gear_item(
        conn: Conn, item_type_id: int, char: str | None = None
    ) -> models.GearDetail:
        """One ship or component: statistics, story, where it is sold and what it needs."""
        found = await gear_detail(conn, item_type_id, await default_char(conn, char))
        if found is None:
            raise HTTPException(404, f"no ship or equipment {item_type_id}")
        return found

    @app.get("/missions", tags=["missions"])
    async def missions(conn: Conn, char: str | None = None) -> list[models.MissionItem]:
        """Every mission seen on a Mission Board; offers is 0 for those no longer there."""
        return await missions_list(conn, await default_char(conn, char))

    @app.get("/missions/{mission_id}", tags=["missions"])
    async def mission(conn: Conn, mission_id: int, char: str | None = None) -> models.MissionDetail:
        """One mission, with every text it was offered with."""
        found = await mission_detail(conn, mission_id, await default_char(conn, char))
        if found is None:
            raise HTTPException(404, f"no mission {mission_id}")
        return found

    @app.get("/factions", tags=["factions"])
    async def factions(conn: Conn, char: str | None = None) -> list[models.FactionSummary]:
        """Every faction, with your standing and its number of stations."""
        return await factions_data(conn, await default_char(conn, char))

    @app.get("/factions/{faction_id}", tags=["factions"])
    async def faction(conn: Conn, faction_id: int, char: str | None = None) -> models.FactionDetail:
        """One faction, with the stations it owns."""
        everyone = await factions_data(conn, await default_char(conn, char))
        found = next((f for f in everyone if f["faction_id"] == faction_id), None)
        if found is None:
            raise HTTPException(404, f"no faction {faction_id}")
        names = await Names(conn).load()
        numbers = {f["name"]: f["faction_id"] for f in everyone}
        owned = [
            {
                **names.station(s.station_id),
                "station_type": s.station_type,
                "space": names.stations[s.station_id].space,
            }
            for s in (await conn.execute(select(stations))).all()
            if station_faction(s, numbers) == faction_id
        ]
        owned.sort(key=lambda s: (s["location"], s["name"]))
        return {**found, "station_list": owned}


def _price_row(r, names: Names, since: datetime | None = None) -> dict:
    def fresh(t: datetime | None) -> bool:
        return t is not None and (since is None or t >= since)

    buy_ok, sell_ok = fresh(r.buy_observed_at), fresh(r.sell_observed_at)
    return {
        "item_type_id": r.item_type_id,
        "item_name": names.item_name(r.item_type_id),
        "station": names.station(r.station_id),
        "buy_price": r.buy_price if buy_ok else None,
        "buy_observed_at": _iso(r.buy_observed_at) if buy_ok else None,
        "sell_price": r.sell_price if sell_ok else None,
        "sell_observed_at": _iso(r.sell_observed_at) if sell_ok else None,
        "sell_source": r.sell_source if sell_ok else None,
    }


app = create_app()


def main() -> None:
    import uvicorn

    uvicorn.run(
        "evo.api.app:app",
        host=os.environ.get("API_HOST", "0.0.0.0"),
        port=int(os.environ.get("API_PORT", "8000")),
        log_level="info",
    )
