import { useMemo } from "react";
import { useApi, type S } from "../api/client";
import { Chart, type ChartOption } from "../components/Chart";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { useHash } from "../lib/router";

export function historySeries(points: S["HistoryPoint"][]) {
  // One line per station and side (buy / sell); best-price reports are
  // their own points (triangles), apart from docked prices.
  const series = new Map<
    string,
    { name: string; kind: "buy" | "sell" | "report"; data: [string, number][] }
  >();
  for (const p of points) {
    const st = p.station.name ?? `Station ${p.station.station_id}`;
    const add = (kind: "buy" | "sell" | "report", v: number | null) => {
      if (v == null) return;
      const label = kind === "buy" ? "charges" : kind === "sell" ? "pays" : "pays (report)";
      const key = `${st} ${label}`;
      const s = series.get(key) ?? { name: key, kind, data: [] };
      s.data.push([p.observed_at, v]);
      series.set(key, s);
    };
    if (p.source === "best_price") add("report", p.sell_price);
    else {
      add("buy", p.buy_price);
      add("sell", p.sell_price);
    }
  }
  return [...series.values()];
}

export function PriceHistory() {
  const { query, set } = useHash();
  const item = query.get("item") ?? undefined;
  const station = query.get("station") ?? undefined;
  const days = query.get("days") ?? undefined;
  const items = useApi<S["Item"][]>("/items", { priced: true, max_age_days: 90 });
  const hist = useApi<S["HistoryPoint"][]>(item ? "/prices/history" : null, {
    item,
    station,
    max_age_days: days,
  });

  const stations = useMemo(() => {
    const m = new Map<number, string>();
    for (const p of hist.data ?? [])
      if (p.station.station_id != null)
        m.set(p.station.station_id, `${p.station.name ?? ""} ${p.station.location ?? ""}`);
    return [...m.entries()];
  }, [hist.data]);

  const option = useMemo<ChartOption>(() => {
    const series = historySeries(hist.data ?? []);
    return {
      tooltip: { trigger: "item" },
      legend: { type: "scroll", top: 0 },
      grid: { left: 50, right: 16, top: 40, bottom: 60 },
      xAxis: { type: "time" },
      yAxis: { type: "value", scale: true, name: "cr" },
      dataZoom: [{ type: "inside" }, { type: "slider", height: 18, bottom: 8 }],
      series: series.map((s) => ({
        name: s.name,
        type: s.kind === "report" ? "scatter" : "line",
        step: s.kind === "report" ? undefined : "end",
        symbol: s.kind === "report" ? "triangle" : s.kind === "buy" ? "circle" : "rect",
        symbolSize: 8,
        lineStyle: s.kind === "buy" ? { type: "dashed" } : undefined,
        data: s.data,
      })),
    };
  }, [hist.data]);

  const itemName = items.data?.find((i) => String(i.item_type_id) === item)?.item_name;

  return (
    <section>
      <h1>Price history{itemName ? `: ${itemName}` : ""}</h1>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <label>
          Item
          <select
            value={item ?? ""}
            onChange={(e) => set({ item: e.target.value || undefined, station: undefined })}
          >
            <option value="">Choose an item…</option>
            {(items.data ?? []).map((i) => (
              <option key={i.item_type_id} value={i.item_type_id}>
                {i.item_name} ({i.priced_at})
              </option>
            ))}
          </select>
        </label>
        <label>
          Station
          <select value={station ?? ""} onChange={(e) => set({ station: e.target.value || undefined })}>
            <option value="">All stations</option>
            {stations.map(([id, name]) => (
              <option key={id} value={id}>
                {name}
              </option>
            ))}
            {station && !stations.some(([id]) => String(id) === station) && (
              <option value={station}>Station {station}</option>
            )}
          </select>
        </label>
        <label>
          Days
          <input
            type="number"
            min={1}
            placeholder="90"
            value={days ?? ""}
            onChange={(e) => set({ days: e.target.value || undefined })}
          />
        </label>
      </form>
      <p className="muted small">
        Solid lines: what a station pays you; dashed: what it charges you. Triangles are
        best-price reports, seen from another station rather than docked.
      </p>
      <ErrorBox error={items.error ?? hist.error} />
      {!item ? (
        items.data?.length === 0 ? (
          <Empty>No prices recorded yet. Dock at a station to record its prices.</Empty>
        ) : (
          <Empty>Choose an item to see its prices over time.</Empty>
        )
      ) : hist.isLoading ? (
        <Loading />
      ) : (hist.data?.length ?? 0) === 0 ? (
        <Empty>No prices for this item in that period.</Empty>
      ) : (
        <Chart option={option} />
      )}
    </section>
  );
}
