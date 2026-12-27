import { createColumnHelper } from "@tanstack/react-table";
import { useMemo } from "react";
import { useApi, type S } from "../api/client";
import { DynamicBadge } from "../components/Station";
import { Age, Price } from "../components/Age";
import { DataTable } from "../components/DataTable";
import { ResetToMyFilters } from "../components/FilterBar";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { useStoredExpanded } from "../components/TreeTable";
import { usePreferences } from "../lib/filters";
import { buildHash, useHash } from "../lib/router";

const col = createColumnHelper<S["PriceRow"]>();
const columns = [
  col.accessor("item_name", {
    header: "Item",
    cell: (c) => (
      <a
        href={buildHash("history", {
          item: String(c.row.original.item_type_id),
          station: String(c.row.original.station.station_id),
        })}
      >
        {c.getValue() ?? `Item ${c.row.original.item_type_id}`}
      </a>
    ),
  }),
  col.accessor("buy_price", {
    header: "Charges you",
    cell: (c) => <Price value={c.getValue()} at={c.row.original.buy_observed_at} />,
    sortUndefined: "last",
  }),
  col.accessor("sell_price", {
    header: "Pays you",
    cell: (c) => (
      <Price
        value={c.getValue()}
        at={c.row.original.sell_observed_at}
        source={c.row.original.sell_source}
      />
    ),
    sortUndefined: "last",
  }),
];

export function MarketBoard() {
  const { query, set } = useHash();
  const maxAge = query.get("max_age_days") ?? undefined;
  const mine = usePreferences().data?.filters;
  const stations = useApi<S["StationSummary"][]>("/stations");
  const state = useApi<S["StateResponse"]>("/state");
  const prices = useApi<S["PriceRow"][]>("/prices/latest", { max_age_days: maxAge });
  // Stations start collapsed; what is open is remembered (shared-filters.md, part 2).
  const [open, setOpen] = useStoredExpanded("market");

  const systems = useMemo(() => {
    const m = new Map<number, { name: string; priced: number }>();
    for (const s of stations.data ?? []) {
      const cur = m.get(s.system_id) ?? { name: s.system_name ?? `System ${s.system_id}`, priced: 0 };
      cur.priced += s.items_priced;
      m.set(s.system_id, cur);
    }
    return [...m.entries()].sort((a, b) => a[1].name.localeCompare(b[1].name));
  }, [stations.data]);

  const here = state.data?.station?.station_id
    ? stations.data?.find((s) => s.station_id === state.data?.station?.station_id)?.system_id
    : undefined;
  const firstPriced = systems.find(([, v]) => v.priced > 0)?.[0];
  const system = Number(query.get("system") ?? here ?? firstPriced ?? systems[0]?.[0]);

  const inSystem = (stations.data ?? []).filter((s) => s.system_id === system);
  const byStation = useMemo(() => {
    const m = new Map<number, S["PriceRow"][]>();
    for (const p of prices.data ?? []) {
      const id = p.station.station_id;
      if (id == null) continue;
      m.set(id, [...(m.get(id) ?? []), p]);
    }
    return m;
  }, [prices.data]);

  return (
    <section>
      <h1>Market board</h1>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <label>
          System
          <select value={system || ""} onChange={(e) => set({ system: e.target.value })}>
            {systems.map(([id, v]) => (
              <option key={id} value={id}>
                {v.name}
                {v.priced > 0 ? ` (${v.priced} prices)` : ""}
              </option>
            ))}
          </select>
        </label>
        <label>
          Price age (days)
          <input
            type="number"
            min={0}
            placeholder={String(mine?.max_price_age_days ?? 7)}
            value={maxAge ?? ""}
            onChange={(e) => set({ max_age_days: e.target.value || undefined })}
          />
        </label>
        <ResetToMyFilters query={query} set={set} keys={["max_age_days"]} />
      </form>
      <ErrorBox error={stations.error ?? prices.error} />
      {(stations.isLoading || prices.isLoading) && <Loading />}
      {inSystem.length > 0 && (
        <p className="tree-tools small">
          <button
            type="button"
            className="link"
            onClick={() =>
              setOpen({ ...open, ...Object.fromEntries(inSystem.map((s) => [s.station_id, true])) })
            }
          >
            Expand all
          </button>{" "}
          ·{" "}
          <button
            type="button"
            className="link"
            onClick={() => {
              const next = { ...open };
              for (const s of inSystem) delete next[s.station_id];
              setOpen(next);
            }}
          >
            Collapse all
          </button>
        </p>
      )}
      {inSystem.map((s) => {
        const rows = byStation.get(s.station_id) ?? [];
        const isOpen = !!open[s.station_id];
        const newest = rows
          .flatMap((r) => [r.buy_observed_at, r.sell_observed_at])
          .filter((t): t is string => !!t)
          .sort()
          .at(-1);
        return (
          <article key={s.station_id} className="card">
            <h2 title={`station ${s.station_id}`}>
              <button
                type="button"
                className="section-toggle"
                aria-expanded={isOpen}
                onClick={() => {
                  const next = { ...open };
                  if (isOpen) delete next[s.station_id];
                  else next[s.station_id] = true;
                  setOpen(next);
                }}
              >
                <span className="tree-toggle" aria-hidden="true">
                  {isOpen ? "−" : "+"}
                </span>
                {s.name} <span className="loc">{s.location}</span>
              </button>{" "}
              {s.dynamic_economy && <><DynamicBadge />{" "}</>}
              <span className="muted small">
                {rows.length} price{rows.length === 1 ? "" : "s"}
                {newest && (
                  <>
                    {" · newest "}
                    <Age at={newest} />
                  </>
                )}
              </span>
            </h2>
            {isOpen && (
              <>
                <p className="muted small">
                  {s.last_docked_at ? (
                    <>
                      Last docked <Age at={s.last_docked_at} /> ago
                    </>
                  ) : (
                    "Never docked here"
                  )}
                  {s.station_type ? ` · ${s.station_type}` : ""}
                  {s.dynamic_economy
                    ? " · Dynamic economy: stock and prices change with what players sell"
                    : ""}
                </p>
                {rows.length > 0 ? (
                  <DataTable data={rows} columns={columns} label={`prices at ${s.name}`} />
                ) : (
                  <Empty>No recent prices. Dock here to record what it sells and pays.</Empty>
                )}
              </>
            )}
          </article>
        );
      })}
    </section>
  );
}
