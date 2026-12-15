import { useMemo } from "react";
import { useApi, type S } from "../api/client";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { buildHash, useHash } from "../lib/router";

export const CLASS_INFO: Record<string, { short: string; css: string; text: string }> = {
  "produces (cheap)": { short: "P", css: "cls-produces", text: "produces (sells cheaply)" },
  sells: { short: "S", css: "cls-sells", text: "sells at an ordinary price" },
  "pays a premium": { short: "$+", css: "cls-premium", text: "pays a premium" },
  buys: { short: "B", css: "cls-buys", text: "buys at an ordinary price" },
};

export function ProducerMap() {
  const { query, set } = useHash();
  const filter = (query.get("q") ?? "").toLowerCase();
  const system = query.get("system") ?? "";
  const rows = useApi<S["ProducerRow"][]>("/producer-map", {
    max_age_days: query.get("max_age_days") ?? undefined,
  });

  const grid = useMemo(() => {
    const data = (rows.data ?? []).filter(
      (r) =>
        (!filter || (r.item_name ?? "").toLowerCase().includes(filter)) &&
        (!system || (r.station.location ?? "").startsWith(`${system} `)),
    );
    const stations = new Map<number, S["StationRef"]>();
    const items = new Map<number, string>();
    const cells = new Map<string, S["ProducerRow"]>();
    for (const r of data) {
      if (r.station.station_id == null) continue;
      stations.set(r.station.station_id, r.station);
      items.set(r.item_type_id, r.item_name ?? `Item ${r.item_type_id}`);
      cells.set(`${r.item_type_id}:${r.station.station_id}`, r);
    }
    const st = [...stations.values()].sort((a, b) =>
      (a.location ?? "").localeCompare(b.location ?? ""),
    );
    const it = [...items.entries()].sort((a, b) => a[1].localeCompare(b[1]));
    return { stations: st, items: it, cells };
  }, [rows.data, filter, system]);

  const systems = useMemo(
    () =>
      [...new Set((rows.data ?? []).map((r) => (r.station.location ?? "").split(" ").slice(0, -1).join(" ")))]
        .filter(Boolean)
        .sort(),
    [rows.data],
  );

  return (
    <section>
      <h1>Producer map</h1>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <label>
          Item contains
          <input
            value={query.get("q") ?? ""}
            onChange={(e) => set({ q: e.target.value || undefined })}
          />
        </label>
        <label>
          System
          <select value={system} onChange={(e) => set({ system: e.target.value || undefined })}>
            <option value="">All</option>
            {systems.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
      </form>
      <p className="legend small">
        {Object.entries(CLASS_INFO).map(([k, v]) => (
          <span key={k} className={`cls ${v.css}`}>
            {v.short} {v.text}
          </span>
        ))}
      </p>
      <ErrorBox error={rows.error} />
      {rows.isLoading && <Loading />}
      {rows.data && grid.items.length === 0 && (
        <Empty>No recent prices. Dock at stations to record what they sell and pay.</Empty>
      )}
      {grid.items.length > 0 && (
        <div className="table-wrap">
          <table className="grid" aria-label="producer map">
            <thead>
              <tr>
                <th>Item</th>
                {grid.stations.map((s) => (
                  <th key={s.station_id} title={`station ${s.station_id}`}>
                    {s.name}
                    <div className="loc">{s.location}</div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {grid.items.map(([id, name]) => (
                <tr key={id}>
                  <th scope="row">
                    <a href={buildHash("history", { item: String(id) })}>{name}</a>
                  </th>
                  {grid.stations.map((s) => {
                    const c = grid.cells.get(`${id}:${s.station_id}`);
                    if (!c) return <td key={s.station_id} />;
                    const info = CLASS_INFO[c.class] ?? { short: "?", css: "", text: c.class };
                    const price = c.buy_price ?? c.sell_price;
                    return (
                      <td
                        key={s.station_id}
                        className={`cls ${info.css}`}
                        title={`${s.name}: ${info.text}`}
                      >
                        {info.short} {price?.toLocaleString("en-US")}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
