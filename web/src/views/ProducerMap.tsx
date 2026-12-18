import { createColumnHelper } from "@tanstack/react-table";
import { useMemo } from "react";
import { useApi, type S } from "../api/client";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { TreeTable } from "../components/TreeTable";
import { buildHash, useHash } from "../lib/router";

export const CLASS_INFO: Record<string, { short: string; css: string; text: string }> = {
  "produces (cheap)": { short: "P", css: "cls-produces", text: "produces (sells cheaply)" },
  sells: { short: "S", css: "cls-sells", text: "sells at an ordinary price" },
  "pays a premium": { short: "$+", css: "cls-premium", text: "pays a premium" },
  buys: { short: "B", css: "cls-buys", text: "buys at an ordinary price" },
};
const CLASSES = Object.keys(CLASS_INFO);
const info = (cls: string) => CLASS_INFO[cls] ?? { short: "?", css: "", text: cls };

/** A row of the producer tree: an item, one of its classes, or a station. */
type Node = {
  id: string;
  kind: "item" | "class" | "station";
  itemId: number;
  name: string;
  cls?: string;
  counts?: [string, number][];
  row?: S["ProducerRow"];
  children?: Node[];
};

/** What a station charges, or else what it pays. */
const price = (r: S["ProducerRow"]) => r.buy_price ?? r.sell_price ?? 0;

/** Items, then their classes (produces, sells, pays a premium, buys), then
 * stations: cheapest first where they sell, best-paying first where they buy. */
export function producerTree(rows: S["ProducerRow"][]): Node[] {
  const byItem = new Map<number, S["ProducerRow"][]>();
  for (const r of rows) {
    if (r.station.station_id == null) continue;
    byItem.set(r.item_type_id, [...(byItem.get(r.item_type_id) ?? []), r]);
  }
  const items = [...byItem.entries()].map(([itemId, rs]): Node => {
    const name = rs[0].item_name ?? `Item ${itemId}`;
    const children = CLASSES.flatMap((cls): Node[] => {
      const here = rs.filter((r) => r.class === cls);
      if (here.length === 0) return [];
      const selling = here[0].buy_price != null;
      here.sort((a, b) => (selling ? price(a) - price(b) : price(b) - price(a)));
      return [
        {
          id: `${itemId}:${info(cls).short}`,
          kind: "class",
          itemId,
          name,
          cls,
          children: here.map((r) => ({
            id: `${itemId}:${info(cls).short}:${r.station.station_id}`,
            kind: "station",
            itemId,
            name,
            cls,
            row: r,
          })),
        },
      ];
    });
    return {
      id: String(itemId),
      kind: "item",
      itemId,
      name,
      counts: children.map((c) => [c.cls!, c.children!.length]),
      children,
    };
  });
  return items.sort((a, b) => a.name.localeCompare(b.name));
}

const col = createColumnHelper<Node>();
const columns = [
  col.display({
    id: "what",
    header: "Item / station",
    cell: ({ row: { original: n } }) => {
      if (n.kind === "item") {
        return (
          <>
            <a href={buildHash("history", { item: String(n.itemId) })}>{n.name}</a>{" "}
            <span className="counts small">
              {n.counts!.map(([cls, k]) => (
                <span key={cls} className={`cls ${info(cls).css}`} title={info(cls).text}>
                  {info(cls).short} {k}
                </span>
              ))}
            </span>
          </>
        );
      }
      if (n.kind === "class") {
        return (
          <>
            <span className={`cls ${info(n.cls!).css}`}>{info(n.cls!).short}</span>{" "}
            {info(n.cls!).text}{" "}
            <span className="muted small">({n.children!.length})</span>
          </>
        );
      }
      const st = n.row!.station;
      return (
        <span title={`station ${st.station_id}`}>
          {st.name} <span className="loc-inline muted small">{st.location}</span>
        </span>
      );
    },
  }),
  col.display({
    id: "price",
    header: "Price",
    cell: ({ row: { original: n } }) => {
      if (n.kind !== "station") return null;
      const r = n.row!;
      return r.buy_price != null ? (
        <span title="what the station charges">{r.buy_price.toLocaleString("en-US")}</span>
      ) : (
        <span title="what the station pays">pays {(r.sell_price ?? 0).toLocaleString("en-US")}</span>
      );
    },
  }),
];

export function ProducerMap() {
  const { query, set } = useHash();
  const filter = (query.get("q") ?? "").toLowerCase();
  const system = query.get("system") ?? "";
  const rows = useApi<S["ProducerRow"][]>("/producer-map", {
    max_age_days: query.get("max_age_days") ?? undefined,
  });

  const tree = useMemo(
    () =>
      producerTree(
        (rows.data ?? []).filter(
          (r) =>
            (!filter || (r.item_name ?? "").toLowerCase().includes(filter)) &&
            (!system || (r.station.location ?? "").startsWith(`${system} `)),
        ),
      ),
    [rows.data, filter, system],
  );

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
      {rows.data && tree.length === 0 && (
        <Empty>No recent prices. Dock at stations to record what they sell and pay.</Empty>
      )}
      {tree.length > 0 && (
        <TreeTable
          data={tree}
          columns={columns}
          getSubRows={(n) => n.children}
          getRowId={(n) => n.id}
          storageKey="producers"
          label="producer map"
          countLabel={null}
        />
      )}
    </section>
  );
}
