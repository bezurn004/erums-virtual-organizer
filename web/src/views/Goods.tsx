import { createColumnHelper } from "@tanstack/react-table";
import { useApi, type S } from "../api/client";
import { Price } from "../components/Age";
import { DataTable } from "../components/DataTable";
import { ItemLink } from "../components/ItemLink";
import { Station } from "../components/Station";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { credits, KIND_LABEL, nameMatches } from "../lib/format";
import { useHash } from "../lib/router";

type Goods = S["GoodsSummary"];

const col = createColumnHelper<Goods>();
const columns = [
  col.accessor("name", {
    header: "Name",
    cell: (c) => <ItemLink id={c.row.original.item_type_id}>{c.getValue()}</ItemLink>,
  }),
  col.accessor((g) => g.category ?? undefined, {
    id: "category",
    header: "Category",
    cell: (c) => c.getValue() ?? "—",
    sortUndefined: "last",
  }),
  col.accessor((g) => g.volume_cu ?? undefined, {
    id: "volume",
    header: "Volume (cu)",
    cell: (c) => credits(c.getValue()),
    sortUndefined: "last",
  }),
  col.accessor((g) => g.buy_price ?? undefined, {
    id: "buy",
    header: "Cheapest",
    cell: (c) => <Price value={c.getValue()} at={c.row.original.buy_observed_at} />,
    sortUndefined: "last",
  }),
  col.accessor((g) => g.buy_at?.name ?? undefined, {
    id: "buy_at",
    header: "Sold at",
    cell: (c) => <Station s={c.row.original.buy_at} />,
    sortUndefined: "last",
  }),
  col.accessor((g) => g.sell_price ?? undefined, {
    id: "sell",
    header: "Best pay",
    cell: (c) => (
      <Price
        value={c.getValue()}
        at={c.row.original.sell_observed_at}
        source={c.row.original.sell_source}
      />
    ),
    sortUndefined: "last",
  }),
  col.accessor((g) => g.sell_at?.name ?? undefined, {
    id: "sell_at",
    header: "Paid at",
    cell: (c) => <Station s={c.row.original.sell_at} />,
    sortUndefined: "last",
  }),
];

/** Every trade good and ore, with the best prices known, however old. */
export function Goods() {
  const { query, set } = useHash();
  const res = useApi<Goods[]>("/goods");
  const kind = query.get("kind");
  const q = query.get("q") ?? "";
  const shown = (res.data ?? []).filter(
    (g) => nameMatches(g.name, q) && (!kind || g.kind === kind),
  );
  return (
    <section>
      <h1>Goods and ores</h1>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <label>
          Name
          <input
            type="search"
            value={q}
            onChange={(e) => set({ q: e.target.value || undefined })}
          />
        </label>
      </form>
      <div className="segmented">
        {[undefined, "trade_goods", "ores"].map((k) => (
          <button
            key={k ?? "all"}
            type="button"
            aria-pressed={(kind ?? undefined) === k}
            onClick={() => set({ kind: k })}
          >
            {k ? `${KIND_LABEL[k]}s` : "All"}
          </button>
        ))}
      </div>
      <p className="muted small">
        These are the best of the last prices seen at each station, whatever your filters say.
        Check their age.
      </p>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {res.data &&
        (res.data.length === 0 ? (
          <Empty>No goods recorded yet. Dock at a station to record what it sells.</Empty>
        ) : shown.length === 0 ? (
          <Empty>No goods match.</Empty>
        ) : (
          <DataTable data={shown} columns={columns} label="goods" />
        ))}
    </section>
  );
}
