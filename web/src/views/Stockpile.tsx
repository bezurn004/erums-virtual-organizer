import { createColumnHelper } from "@tanstack/react-table";
import { useApi, type S } from "../api/client";
import { Age } from "../components/Age";
import { DataTable } from "../components/DataTable";
import { Station } from "../components/Station";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { credits } from "../lib/format";

const col = createColumnHelper<S["StockItem"]>();
const columns = [
  col.accessor("item_name", { header: "Item", cell: (c) => c.getValue() ?? "?" }),
  col.accessor("quantity", { header: "Qty" }),
  col.accessor((r) => r.location.name, {
    id: "where",
    header: "Where",
    cell: (c) => <Station s={c.row.original.location} />,
  }),
  col.accessor("unit_cost", {
    header: "Paid",
    cell: (c) => credits(c.getValue()),
    sortUndefined: "last",
  }),
  col.accessor("sell_price_here", {
    header: "Pays there",
    cell: (c) => credits(c.getValue()),
    sortUndefined: "last",
  }),
  col.accessor("best_sell_price", {
    header: "Best price",
    cell: (c) => credits(c.getValue()),
    sortUndefined: "last",
  }),
  col.accessor((r) => r.best_sell_at?.name, {
    id: "best_at",
    header: "Best at",
    cell: (c) => <Station s={c.row.original.best_sell_at} />,
  }),
  col.accessor((r) => (r.best_sell_price ?? 0) * (r.quantity ?? 0) || null, {
    id: "value",
    header: "Worth",
    cell: (c) => credits(c.getValue()),
    sortUndefined: "last",
  }),
];

export function Stockpile() {
  const res = useApi<S["StockpileResponse"]>("/stockpile");
  const d = res.data;
  return (
    <section>
      <h1>Stockpile</h1>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {d && !d.taken_at && (
        <Empty>
          No inventory recorded yet. Log in or dock with the plugin running, or type{" "}
          <code>/vtrade sync</code> in game.
        </Empty>
      )}
      {d?.taken_at && (
        <>
          <div className="tiles">
            <div className="tile">
              <div className="label">Paid</div>
              <div className="value">{credits(d.totals.cost)}</div>
            </div>
            <div className="tile">
              <div className="label">Worth at best prices</div>
              <div className="value">{credits(d.totals.value_at_best_price)}</div>
            </div>
            <div className="tile">
              <div className="label">As of</div>
              <div className="value">
                <Age at={d.taken_at} /> ago
              </div>
            </div>
          </div>
          {d.items.length === 0 ? (
            <Empty>Nothing owned, as of the last inventory.</Empty>
          ) : (
            <DataTable
              data={d.items}
              columns={columns}
              label="stockpile"
              initialSort={[{ id: "quantity", desc: true }]}
            />
          )}
          <p className="muted small">
            Character {d.char}. "Paid" is what you paid per unit, when the game reports it.
          </p>
        </>
      )}
    </section>
  );
}
