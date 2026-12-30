import { createColumnHelper } from "@tanstack/react-table";
import { useApi, type S } from "../api/client";
import { Age } from "../components/Age";
import { DataTable } from "../components/DataTable";
import { Station } from "../components/Station";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { dateTime, nameMatches } from "../lib/format";
import { buildHash, useHash } from "../lib/router";

type Mission = S["MissionItem"];

const title = (type: string) => type.charAt(0).toUpperCase() + type.slice(1);

/** Whose mission it is. Races and convoys belong to no station. */
function Where({ m }: { m: Mission }) {
  if (m.station) return <Station s={m.station} />;
  return <span className="muted">{m.place ?? "no station"}</span>;
}

const col = createColumnHelper<Mission>();
const columns = [
  col.accessor("name", {
    header: "Name",
    cell: (c) => (
      <a href={buildHash("mission", { id: String(c.row.original.mission_id) })}>{c.getValue()}</a>
    ),
  }),
  col.accessor((m) => m.type ?? undefined, {
    id: "type",
    header: "Type",
    cell: (c) => (c.row.original.type ? title(c.row.original.type) : "—"),
    sortUndefined: "last",
  }),
  col.accessor((m) => m.station?.name ?? m.place ?? undefined, {
    id: "station",
    header: "Station",
    cell: (c) => <Where m={c.row.original} />,
    sortUndefined: "last",
  }),
  col.accessor((m) => m.description ?? undefined, {
    id: "offer",
    header: "Offer",
    cell: (c) => {
      const m = c.row.original;
      if (m.offers > 1) return `${m.offers} different offers`;
      return (
        <>
          {m.description ?? "—"}
          {m.offers === 0 && <span className="muted small"> no longer offered</span>}
        </>
      );
    },
    sortUndefined: "last",
  }),
  col.accessor("last_seen_at", { header: "Seen", cell: (c) => <Age at={c.getValue()} /> }),
];

/** Every mission a Mission Board showed, with the station that offers it. */
export function Missions() {
  const { query, set } = useHash();
  const res = useApi<Mission[]>("/missions");
  const type = query.get("type");
  const q = query.get("q") ?? "";
  const gone = query.get("gone") === "1";
  const all = res.data ?? [];
  const types = [...new Set(all.map((m) => m.type).filter((t) => t !== null))].sort();
  const shown = all.filter(
    (m) =>
      nameMatches([m.name, m.station?.name, m.station?.location, m.place].join(" "), q) &&
      (!type || m.type === type) &&
      (gone || m.offers > 0),
  );
  return (
    <section>
      <h1>Missions</h1>
      <form className="filters" onSubmit={(e) => e.preventDefault()}>
        <label>
          Name or station
          <input
            type="search"
            value={q}
            onChange={(e) => set({ q: e.target.value || undefined })}
          />
        </label>
        <label className="check">
          <input
            type="checkbox"
            checked={gone}
            onChange={(e) => set({ gone: e.target.checked ? "1" : undefined })}
          />
          show missions no longer offered
        </label>
      </form>
      <div className="segmented">
        {[undefined, ...types].map((t) => (
          <button
            key={t ?? "all"}
            type="button"
            aria-pressed={(type ?? undefined) === t}
            onClick={() => set({ type: t })}
          >
            {t ? title(t) : "All"}
          </button>
        ))}
      </div>
      <p className="muted small">
        Recorded when you open the Mission Board at a station. Choose All there: EVO sees only the
        category the board shows. Skirmishes change quickly, so check the age.
      </p>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {res.data &&
        (all.length === 0 ? (
          <Empty>No missions recorded yet. Dock at a station and open its Mission Board.</Empty>
        ) : shown.length === 0 ? (
          <Empty>No missions match.</Empty>
        ) : (
          <DataTable data={shown} columns={columns} label="missions" />
        ))}
    </section>
  );
}

const off = createColumnHelper<S["MissionOffer"]>();
const offerColumns = [
  off.accessor("description", { header: "Offer", cell: (c) => c.getValue() || "—" }),
  off.accessor("char", { header: "Character" }),
  off.accessor((o) => o.board?.name ?? undefined, {
    id: "board",
    header: "Read at",
    cell: (c) => <Station s={c.row.original.board} />,
    sortUndefined: "last",
  }),
  off.accessor("first_seen_at", { header: "First seen", cell: (c) => dateTime(c.getValue()) }),
  off.accessor("last_seen_at", { header: "Last seen", cell: (c) => dateTime(c.getValue()) }),
];

/** One mission: #/mission?id=. */
export function MissionPage() {
  const { query } = useHash();
  const id = query.get("id");
  const res = useApi<S["MissionDetail"]>(id && `/missions/${encodeURIComponent(id)}`);
  const m = res.data;
  if (res.error) return <ErrorBox error={res.error} />;
  // While another mission loads, the previous one is still in data.
  if (!m || res.isPlaceholderData) return id ? <Loading /> : <Empty>No mission chosen.</Empty>;
  const open = m.offer_list.filter((o) => o.gone_at === null);
  const past = m.offer_list.filter((o) => o.gone_at !== null);
  return (
    <section>
      <p className="small">
        <a href={buildHash("missions")}>All missions</a>
      </p>
      <h1>{m.name}</h1>
      <p className="muted">
        {m.type && `${title(m.type)} · `}
        <Where m={m} />
      </p>
      <h2>On offer ({open.length})</h2>
      {open.length === 0 ? (
        <Empty>The board no longer had it when you last looked.</Empty>
      ) : (
        <DataTable data={open} columns={offerColumns} label="offers" />
      )}
      {past.length > 0 && (
        <details className="to-find">
          <summary>Earlier offers ({past.length})</summary>
          <DataTable data={past} columns={offerColumns} label="earlier offers" />
        </details>
      )}
    </section>
  );
}
