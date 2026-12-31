import { createColumnHelper } from "@tanstack/react-table";
import { useState } from "react";
import { useApi, type S } from "../api/client";
import { DataTable } from "../components/DataTable";
import { ItemLink } from "../components/ItemLink";
import { Station } from "../components/Station";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { credits, dateTime, signed } from "../lib/format";
import { useHash } from "../lib/router";

/** A gain in green, a loss in red, a dash for no change. */
function Change({ value }: { value: number }) {
  if (value === 0) return <>—</>;
  return <span className={value < 0 ? "neg" : "pos"}>{signed(value)}</span>;
}

// The categories of /evo ledger, in its order.
const CATEGORIES = ["trade", "ships", "repairs", "missions", "donations", "other"] as const;
const capital = (s: string) => s[0].toUpperCase() + s.slice(1);

const col = createColumnHelper<S["LedgerEntry"]>();
const columns = [
  col.accessor("ts", { header: "When", cell: (c) => dateTime(c.getValue()) }),
  col.accessor("kind", { header: "Kind" }),
  // What was traded, or the mission that paid.
  col.accessor((r) => r.item_name ?? r.mission, {
    id: "item_name",
    header: "Item",
    cell: (c) => {
      const { item_name, item_type_id, mission } = c.row.original;
      return item_name ? <ItemLink id={item_type_id}>{item_name}</ItemLink> : (mission ?? "—");
    },
  }),
  col.accessor("quantity", { header: "Qty", cell: (c) => c.getValue() ?? "—" }),
  col.accessor("unit_price", { header: "Price", cell: (c) => credits(c.getValue()) }),
  col.accessor("credits_change", {
    header: "Credits",
    cell: (c) => <Change value={c.getValue()} />,
  }),
  col.accessor("crystals_change", {
    header: "Crystals",
    cell: (c) => <Change value={c.getValue()} />,
  }),
  col.accessor("profit", {
    header: "Profit",
    cell: (c) => signed(c.getValue()),
    sortUndefined: "last",
  }),
  // The station with its sector when docked, else only the sector.
  col.accessor((r) => r.station?.name ?? r.sector, {
    id: "sector",
    header: "Sector",
    cell: (c) => {
      const { station, sector } = c.row.original;
      return station || !sector ? <Station s={station} /> : sector;
    },
  }),
];

const PERIODS = [
  ["1", "Last day"],
  ["7", "Last 7 days"],
  ["30", "Last 30 days"],
  ["all", "Everything"],
] as const;

/** Start of the period, rounded to the minute so the request stays stable. */
export function periodStart(days: string, now = Date.now()): string | undefined {
  if (days === "all") return undefined;
  const t = Math.floor(now / 60_000) * 60_000 - Number(days) * 86_400_000;
  return new Date(t).toISOString();
}

export function Ledger() {
  const { query, set } = useHash();
  const days = query.get("days") ?? "7";
  // The start time is fixed when the period is chosen, not on every render.
  const [period, setPeriod] = useState(() => ({ days, start: periodStart(days) }));
  if (period.days !== days) setPeriod({ days, start: periodStart(days) });
  const res = useApi<S["LedgerResponse"]>("/ledger", { from: period.start });
  const t = res.data?.totals;
  const all = res.data?.transactions ?? [];
  // Only categories with something in them; a chosen one stays, to undo it.
  const category = query.get("category") ?? "";
  const present = CATEGORIES.filter((c) => c === category || all.some((r) => r.category === c));
  const shown = category ? all.filter((r) => r.category === category) : all;

  return (
    <section>
      <h1>Ledger</h1>
      <div className="segmented" role="group" aria-label="period">
        {PERIODS.map(([v, label]) => (
          <button
            key={v}
            type="button"
            aria-pressed={days === v}
            onClick={() => set({ days: v === "7" ? undefined : v })}
          >
            {label}
          </button>
        ))}
      </div>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {t && (
        <div className="tiles">
          <div className="tile">
            <div className="label">Net credits</div>
            <div className={`value ${t.net_credits < 0 ? "neg" : "pos"}`}>{signed(t.net_credits)}</div>
          </div>
          <div className="tile">
            <div className="label">Profit on sales</div>
            <div className="value">{signed(t.realized_profit)}</div>
          </div>
          <div className="tile">
            <div className="label">Spent on goods</div>
            <div className="value">{credits(t.spent_on_buys)}</div>
          </div>
          <div className="tile">
            <div className="label">Earned from goods</div>
            <div className="value">{credits(t.earned_from_sales)}</div>
          </div>
          {t.net_crystals !== 0 && (
            <div className="tile">
              <div className="label">Crystals</div>
              <div className={`value ${t.net_crystals < 0 ? "neg" : "pos"}`}>
                {signed(t.net_crystals)}
              </div>
            </div>
          )}
        </div>
      )}
      {t && t.sales_with_unknown_cost > 0 && (
        <p className="muted small">
          {t.sales_with_unknown_cost} sale(s) with an unknown purchase price are left out of the
          profit.
        </p>
      )}
      {t && all.length > 0 && (
        <div className="segmented" role="group" aria-label="category">
          <button type="button" aria-pressed={!category} onClick={() => set({ category: undefined })}>
            All
          </button>
          {present.map((c) => (
            <button
              key={c}
              type="button"
              aria-pressed={category === c}
              onClick={() => set({ category: c })}
            >
              {capital(c)} <Change value={t.by_category[c] ?? 0} />
            </button>
          ))}
        </div>
      )}
      {res.data &&
        (all.length === 0 ? (
          <Empty>Nothing recorded in this period. Trades are recorded as you buy and sell.</Empty>
        ) : (
          <DataTable
            data={shown}
            columns={columns}
            label="transactions"
            initialSort={[{ id: "ts", desc: true }]}
          />
        ))}
    </section>
  );
}
