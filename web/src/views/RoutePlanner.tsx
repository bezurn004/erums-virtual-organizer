import { createColumnHelper, type Row } from "@tanstack/react-table";
import { useMemo } from "react";
import { ApiError, useApi, type S } from "../api/client";
import { Price } from "../components/Age";
import { ResetToMyFilters } from "../components/FilterBar";
import { TreeTable } from "../components/TreeTable";
import { Station } from "../components/Station";
import { StationPicker, stationLabel } from "../components/StationPicker";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { OVERRIDE_KEYS, usePreferences } from "../lib/filters";
import { credits } from "../lib/format";
import { buildHash, useHash } from "../lib/router";

const col = createColumnHelper<S["Route"]>();

export const routeColumns = [
  col.accessor("item_name", {
    header: "Item",
    // Child rows are more routes for the same item: the name is on the group row.
    cell: (c) =>
      c.row.depth > 0 ? null : (
        <a href={buildHash("history", { item: String(c.row.original.item_type_id) })}>
          {c.getValue()}
        </a>
      ),
  }),
  col.accessor("profit_per_hold", {
    header: "Per hold",
    cell: (c) => <strong>{credits(c.getValue())}</strong>,
  }),
  col.accessor((r) => r.buy_at.name, {
    id: "buy_at",
    header: "Buy at",
    cell: (c) => <Station s={c.row.original.buy_at} />,
  }),
  col.accessor("buy_price", {
    header: "Buy",
    cell: (c) => (
      <Price
        value={c.getValue()}
        hours={c.row.original.buy_at.price_age_hours}
        source={c.row.original.buy_at.price_source}
      />
    ),
  }),
  col.accessor((r) => r.sell_at.name, {
    id: "sell_at",
    header: "Sell at",
    cell: (c) => <Station s={c.row.original.sell_at} />,
  }),
  col.accessor("sell_price", {
    header: "Sell",
    cell: (c) => (
      <Price
        value={c.getValue()}
        hours={c.row.original.sell_at.price_age_hours}
        source={c.row.original.sell_at.price_source}
      />
    ),
  }),
  col.accessor("profit_per_unit", { header: "Per unit", cell: (c) => credits(c.getValue()) }),
  col.accessor("units", { header: "Units" }),
  col.accessor("capital", { header: "Capital", cell: (c) => credits(c.getValue()) }),
  col.accessor("jumps", {
    header: "Jumps",
    cell: (c) => c.getValue() ?? <span title="no recorded path">?</span>,
    sortUndefined: "last",
  }),
  col.accessor("systems", {
    header: "Systems",
    cell: (c) => c.getValue() ?? <span title="no recorded path">?</span>,
    sortUndefined: "last",
  }),
];

type Route = S["Route"];

const routeKey = (r: Route) => `${r.buy_at.station_id}>${r.sell_at.station_id}`;

/** Routes grouped by item (/routes?group=item): one row per item, its best
 * route, opening to the item's other routes. Falls back to a flat list. */
export function RouteTree({
  data,
  storageKey,
  label,
}: {
  data: S["RoutesResponse"];
  storageKey: string;
  label: string;
}) {
  const { rows, children } = useMemo(() => {
    const children = new Map<Route, Route[]>();
    const rows = data.items
      ? data.items.map((g) => {
          children.set(g.best, g.routes.slice(1));
          return g.best;
        })
      : data.routes;
    return { rows, children };
  }, [data]);
  return (
    <TreeTable
      data={rows}
      columns={routeColumns}
      getSubRows={(r) => children.get(r)}
      getRowId={(r: Route, _i: number, parent?: Row<Route>) =>
        parent ? `${parent.id}:${routeKey(r)}` : `${r.item_type_id}`
      }
      storageKey={storageKey}
      label={label}
      countLabel={(n) => `+ ${n} more route${n === 1 ? "" : "s"}`}
    />
  );
}

/** The in-game -t codes the page offers (sc, ship components, comes with the Phase 5 probe). */
const TYPES = [
  ["tg", "Trade goods"],
  ["or", "Ores"],
] as const;

/** The page's boxes. Max jumps, max systems and price age override your
 * shared filters for this page; their placeholders show the filter's value. */
const FIELDS = [
  ["cargo_cu", "Cargo (cu)"],
  ["credits", "Credits"],
  ["max_jumps", "Max jumps"],
  ["max_systems", "Max systems"],
  ["max_age_days", "Price age (days)"],
  ["limit", "Items shown"],
] as const;

const LEFT_OUT: Record<string, string> = {
  no_volume: "no volume known",
  space_off: "in a space you switched off",
  excluded: "left out by your filters",
  unsafe: "not safe for you",
  too_far: "too far",
  unaffordable: "unaffordable",
};

export function RoutePlanner() {
  const { query, set } = useHash();
  const q = (k: string) => query.get(k) ?? undefined;
  const mine = usePreferences().data?.filters;
  const placeholder: Record<(typeof FIELDS)[number][0], string> = {
    cargo_cu: "your ship",
    credits: "no limit",
    max_jumps: mine?.max_jumps != null ? String(mine.max_jumps) : "any",
    max_systems: mine?.max_systems != null ? String(mine.max_systems) : "any",
    max_age_days: String(mine?.max_price_age_days ?? 7),
    limit: "20",
  };
  // TanStack Query compares these by value, so a new object each render is fine.
  const params = {
    cargo_cu: q("cargo_cu"),
    credits: q("credits"),
    max_jumps: q("max_jumps"),
    max_systems: q("max_systems"),
    max_age_days: q("max_age_days"),
    limit: q("limit"),
    sort: q("sort") ?? "hold",
    group: "item",
    from_station: q("from_station"),
    to_station: q("to_station"),
    this_system: q("this_system"),
    buy_here: q("buy_here"),
    safe: q("safe"),
    types: q("types"),
  };
  // Item types as the in-game -t flag; none ticked means your filters' item types.
  const types = new Set((q("types") ?? "").split(",").filter(Boolean));
  const toggleType = (code: string, on: boolean) => {
    const next = new Set(types);
    if (on) next.add(code);
    else next.delete(code);
    set({ types: [...TYPES.map(([c]) => c)].filter((c) => next.has(c)).join(",") || undefined });
  };
  const res = useApi<S["RoutesResponse"]>("/routes", params);
  const stations = useApi<S["StationSummary"][]>("/stations").data ?? [];
  const from = stations.find((s) => String(s.station_id) === params.from_station);
  const to = stations.find((s) => String(s.station_id) === params.to_station);
  // Both ends named: range, spaces and left-out stations do not apply (#53).
  const isPair = Boolean((params.from_station || params.buy_here) && params.to_station);
  const noPrices = [from, to].filter((s) => s?.items_priced === 0);
  const needsCargo =
    res.error instanceof ApiError &&
    res.error.status === 422 &&
    res.error.detail.includes("cargo_cu");
  const skipped = res.data
    ? Object.entries(res.data.skipped).filter(([, n]) => n > 0)
    : [];

  return (
    <section>
      <h1>Route planner</h1>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        {FIELDS.map(([key, label]) => (
          <label key={key}>
            {label}
            <input
              type="number"
              min={0}
              name={key}
              value={q(key) ?? ""}
              placeholder={placeholder[key]}
              onChange={(e) => set({ [key]: e.target.value || undefined })}
            />
          </label>
        ))}
        <label>
          Sort by
          <select value={params.sort} onChange={(e) => set({ sort: e.target.value })}>
            <option value="hold">profit per hold</option>
            <option value="unit">profit per unit</option>
            <option value="cu">profit per cu</option>
            <option value="jump">profit per jump</option>
          </select>
        </label>
        <ResetToMyFilters query={query} set={set} keys={OVERRIDE_KEYS} />
      </form>
      <form className="filters" onSubmit={(e) => e.preventDefault()} aria-label="like the command">
        <label className="check" title="Like /evot routes -l">
          <input
            type="checkbox"
            checked={q("this_system") === "true"}
            onChange={(e) => set({ this_system: e.target.checked ? "true" : undefined })}
          />
          This system only
        </label>
        <label className="check" title="Like /evot routes -bl">
          <input
            type="checkbox"
            checked={q("buy_here") === "true"}
            onChange={(e) =>
              set(
                e.target.checked
                  ? { buy_here: "true", from_station: undefined }
                  : { buy_here: undefined },
              )
            }
          />
          Buy at the station I'm docked at
        </label>
        <label
          className="check"
          title="Like /evot routes -s: leaves out Grayspace and the stations of factions where your standing is -600 or lower"
        >
          <input
            type="checkbox"
            checked={q("safe") === "true"}
            onChange={(e) => set({ safe: e.target.checked ? "true" : undefined })}
          />
          Safe stations only
        </label>
        {TYPES.map(([code, label]) => (
          <label key={code} className="check" title={`Like /evot routes -t ${code}`}>
            <input
              type="checkbox"
              checked={types.has(code)}
              onChange={(e) => toggleType(code, e.target.checked)}
            />
            {label}
          </label>
        ))}
        <span className="muted small">
          {types.size === 0 ? "item types from your filters" : ""} (as <code>-l</code>,{" "}
          <code>-bl</code>, <code>-s</code>,{" "}
          <code>-t</code>)
        </span>
      </form>

      <form
        className="filters"
        onSubmit={(e) => e.preventDefault()}
        aria-label="between two stations"
      >
        <StationPicker
          label="Buy at"
          stations={stations}
          value={params.from_station}
          onChange={(id) => set({ from_station: id, ...(id ? { buy_here: undefined } : {}) })}
        />
        <button
          type="button"
          title="Swap the two stations, for the way back"
          disabled={!params.from_station && !params.to_station}
          onClick={() => set({ from_station: params.to_station, to_station: params.from_station })}
        >
          ⇄ Swap
        </button>
        <StationPicker
          label="Sell at"
          stations={stations}
          value={params.to_station}
          onChange={(id) => set({ to_station: id })}
        />
        {(params.from_station || params.to_station) && (
          <button
            type="button"
            className="link"
            onClick={() => set({ from_station: undefined, to_station: undefined })}
          >
            Any stations
          </button>
        )}
      </form>
      {isPair && (
        <p className="muted small">
          The best goods to carry between these two stations. Range, spaces, safety and stations you
          left out don't count here; item types and price age do.
        </p>
      )}

      {needsCargo ? (
        <Empty>
          Enter your cargo space above, or dock once with the plugin running so your ship's
          size is recorded.
        </Empty>
      ) : (
        <ErrorBox error={res.error} />
      )}
      {res.isLoading && <Loading />}
      {res.data && (
        <>
          <p className="muted small">
            {res.data.params.cargo_cu} cu hold
            {res.data.params.credits != null
              ? `, ${credits(res.data.params.credits)} cr`
              : ", no credit limit"}
            {skipped.length > 0 &&
              ` · left out: ${skipped
                .map(([k, n]) => `${n} ${LEFT_OUT[k] ?? k.replace("_", " ")}`)
                .join(", ")}`}
          </p>
          {res.data.routes.length === 0 ? (
            <Empty>
              {noPrices.length > 0
                ? `No prices are recorded yet at ${noPrices.map((s) => stationLabel(s!)).join(" or ")}. Dock there once to record them.`
                : isPair
                  ? "Nothing is known to make a profit on this trip. Prices older than your price age are not used; try Swap for the way back."
                  : "No profitable routes with these filters. Dock at more stations to record their prices, or widen the filters."}
            </Empty>
          ) : (
            <RouteTree data={res.data} storageKey="routes" label="routes" />
          )}
        </>
      )}
    </section>
  );
}
