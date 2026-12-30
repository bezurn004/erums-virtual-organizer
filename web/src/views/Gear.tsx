import { createColumnHelper } from "@tanstack/react-table";
import { useApi, type S } from "../api/client";
import { Price } from "../components/Age";
import { DataTable } from "../components/DataTable";
import { ItemLink } from "../components/ItemLink";
import { Station } from "../components/Station";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { credits, KIND_LABEL, nameMatches } from "../lib/format";
import { useHash } from "../lib/router";

type Gear = S["GearSummary"];

export const SHIP_CLASSES = ["Fighter", "Assault", "General", "Hauler"];

/** Yes, no, or that EVO cannot tell whether your character may use it. */
export function Met({ met }: { met: boolean | null }) {
  if (met === null)
    return (
      <span className="muted" title="EVO cannot tell: your licences are not known yet, or no station sells it now">
        ?
      </span>
    );
  return met ? <span className="pos">yes</span> : <span className="neg">no</span>;
}

export function ShipClass({ ship }: { ship: S["ShipInfo"] }) {
  return (
    <span title={`${ship.why}${ship.borderline ? " (close to the cut-off)" : ""}`}>
      {ship.ship_class ?? <span className="muted">not known</span>}
      {ship.borderline && <span className="muted small"> borderline</span>}
    </span>
  );
}

/** A price another character saw may not be yours: it can depend on standing. */
export function OtherCharacter({ yours }: { yours: boolean | null }) {
  if (yours !== false) return null;
  return (
    <span className="muted small" title="Seen by another character; your price may differ">
      {" "}
      other character
    </span>
  );
}

const col = createColumnHelper<Gear>();
const name = col.accessor("name", {
  header: "Name",
  cell: (c) => <ItemLink id={c.row.original.item_type_id}>{c.getValue()}</ItemLink>,
});
// undefined sorts last in both directions; null would not.
const sales = [
  col.accessor((g) => g.buy_price ?? undefined, {
    id: "buy_price",
    header: "Cheapest",
    cell: (c) => (
      <>
        <Price value={c.getValue()} at={c.row.original.last_seen_at} />
        <OtherCharacter yours={c.row.original.yours} />
      </>
    ),
    sortUndefined: "last",
  }),
  col.accessor((g) => g.buy_crystals ?? undefined, {
    id: "crystals",
    header: "Crystals",
    cell: (c) => (c.getValue() ? credits(c.getValue()) : "—"),
    sortUndefined: "last",
  }),
  col.accessor((g) => g.station?.name ?? undefined, {
    id: "station",
    header: "At",
    cell: (c) => <Station s={c.row.original.station} />,
    sortUndefined: "last",
  }),
  col.accessor("stations", { header: "Stations" }),
  col.accessor("met", { header: "You can use it", cell: (c) => <Met met={c.getValue()} /> }),
];

const shipColumns = [
  name,
  col.accessor((g) => g.ship?.ship_class ?? undefined, {
    id: "class",
    header: "Class",
    cell: (c) => (c.row.original.ship ? <ShipClass ship={c.row.original.ship} /> : "—"),
    sortUndefined: "last",
  }),
  col.accessor((g) => g.ship?.type ?? undefined, {
    id: "type",
    header: "Type",
    cell: (c) => c.getValue() ?? "—",
    sortUndefined: "last",
  }),
  col.accessor((g) => g.ship?.cargo_cu ?? undefined, {
    id: "cargo",
    header: "Cargo (cu)",
    cell: (c) => credits(c.getValue()),
    sortUndefined: "last",
  }),
  col.accessor((g) => g.ship?.fight_score ?? undefined, {
    id: "fight",
    header: () => (
      <span title="0 to 100, compared with the other ships recorded: acceleration, turning, turbo speed, weapon ports and armour">
        Fight score
      </span>
    ),
    cell: (c) => c.getValue() ?? "—",
    sortUndefined: "last",
  }),
  ...sales,
];

const equipmentColumns = [
  name,
  col.accessor((g) => KIND_LABEL[g.kind] ?? g.kind, { id: "kind", header: "Kind" }),
  col.accessor("group", { header: "Group", cell: (c) => c.getValue() ?? "—" }),
  ...sales,
];

function Search({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <label>
      Name
      <input type="search" value={value} onChange={(e) => onChange(e.target.value)} />
    </label>
  );
}

/** Name search and "hide what I cannot use", kept in the address. The latter
 * also leaves out the stations that would refuse you (issue #79). */
function useGearFilters() {
  const { query, set } = useHash();
  const q = query.get("q") ?? "";
  const mine = query.get("mine") === "1";
  return {
    query,
    set,
    pick: (list: Gear[]) =>
      list
        .filter((g) => nameMatches(g.name, q) && (!mine || g.usable.stations > 0))
        .map((g) => (mine ? { ...g, ...g.usable } : g)),
    boxes: (
      <>
        <Search value={q} onChange={(v) => set({ q: v || undefined })} />
        <label className="check" title="Leaves out ships and equipment you cannot buy, and the stations that would not sell them to you">
          <input
            type="checkbox"
            checked={mine}
            onChange={(e) => set({ mine: e.target.checked ? "1" : undefined })}
          />
          hide what I cannot use
        </label>
      </>
    ),
  };
}

const NOTHING_YET =
  "Nothing recorded yet. Ships and equipment are read when you dock at a station that sells them.";

export function Ships() {
  const { query, set, pick, boxes } = useGearFilters();
  const res = useApi<Gear[]>("/gear", { kind: "ship" });
  const cls = query.get("class");
  const named = pick(res.data ?? []);
  const count = (c: string) => named.filter((g) => g.ship?.ship_class === c).length;
  const shown = named.filter((g) => !cls || g.ship?.ship_class === cls);
  return (
    <section>
      <h1>Ships</h1>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        {boxes}
      </form>
      <div className="segmented">
        <button type="button" aria-pressed={!cls} onClick={() => set({ class: undefined })}>
          All ({named.length})
        </button>
        {SHIP_CLASSES.map((c) => (
          <button key={c} type="button" aria-pressed={cls === c} onClick={() => set({ class: c })}>
            {c} ({count(c)})
          </button>
        ))}
      </div>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {res.data &&
        (res.data.length === 0 ? (
          <Empty>{NOTHING_YET}</Empty>
        ) : shown.length === 0 ? (
          <Empty>No ship matches.</Empty>
        ) : (
          <DataTable data={shown} columns={shipColumns} label="ships" />
        ))}
      <ToFind />
    </section>
  );
}

function ToFind() {
  const d = useApi<S["ShipsToFind"]>("/ships/to-find").data;
  if (!d || d.missing.length === 0) return null;
  return (
    <details className="to-find">
      <summary>
        Still to find: {d.missing.length} of the {d.expected} ships EVO knows by name
      </summary>
      <p className="muted small">
        A ship leaves this list when you dock where it is sold. The maker, from the wiki, is only a
        hint for where to look.
      </p>
      <ul>
        {d.missing.map((s) => (
          <li key={s.name}>
            {s.name}
            {s.maker && <span className="muted"> {s.maker}</span>}
          </li>
        ))}
      </ul>
    </details>
  );
}

export function Equipment() {
  const { query, set, pick, boxes } = useGearFilters();
  const res = useApi<Gear[]>("/gear");
  const kind = query.get("kind") ?? "";
  const all = (res.data ?? []).filter((g) => g.kind !== "ship");
  // The game's kinds in a fixed order; one it adds later comes last.
  const order = Object.keys(KIND_LABEL);
  const rank = (k: string) => (order.includes(k) ? order.indexOf(k) : order.length);
  const kinds = [...new Set(all.map((g) => g.kind))].sort((a, b) => rank(a) - rank(b));
  const named = pick(all);
  const shown = named.filter((g) => !kind || g.kind === kind);
  return (
    <section>
      <h1>Equipment</h1>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        {boxes}
      </form>
      <div className="segmented">
        <button type="button" aria-pressed={!kind} onClick={() => set({ kind: undefined })}>
          All ({named.length})
        </button>
        {kinds.map((k) => (
          <button key={k} type="button" aria-pressed={kind === k} onClick={() => set({ kind: k })}>
            {KIND_LABEL[k] ?? k} ({named.filter((g) => g.kind === k).length})
          </button>
        ))}
      </div>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {res.data &&
        (all.length === 0 ? (
          <Empty>{NOTHING_YET}</Empty>
        ) : shown.length === 0 ? (
          <Empty>No equipment matches.</Empty>
        ) : (
          <DataTable data={shown} columns={equipmentColumns} label="equipment" />
        ))}
    </section>
  );
}
