import { createColumnHelper } from "@tanstack/react-table";
import { useApi, type S } from "../api/client";
import { DataTable } from "../components/DataTable";
import { FactionLink, Standing } from "../components/Faction";
import { Station } from "../components/Station";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { buildHash, useHash } from "../lib/router";

const fac = createColumnHelper<S["FactionSummary"]>();
const columns = [
  fac.accessor((f) => f.full_name ?? f.name, {
    id: "faction",
    header: "Faction",
    cell: (c) => <FactionLink f={c.row.original} />,
  }),
  fac.accessor("standing", {
    header: "Your standing",
    cell: (c) => <Standing f={c.row.original} />,
  }),
  fac.accessor("stations", { header: "Stations" }),
];

const sta = createColumnHelper<S["FactionStation"]>();
const stationColumns = [
  sta.accessor("name", { header: "Station", cell: (c) => <Station s={c.row.original} /> }),
  sta.accessor("station_type", { header: "Type", cell: (c) => c.getValue() ?? "—" }),
  sta.accessor("space", { header: "Space", cell: (c) => c.getValue() ?? "—" }),
];

/** All factions, or one of them with ?id=. */
export function Factions() {
  const { query } = useHash();
  const id = query.get("id");
  return id ? <FactionPage id={id} /> : <FactionList />;
}

function FactionList() {
  const res = useApi<S["FactionSummary"][]>("/factions");
  return (
    <section>
      <h1>Factions</h1>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {res.data &&
        (res.data.length === 0 ? (
          <Empty>
            No factions recorded yet. The game&apos;s list arrives when EVO 0.12.0 or newer connects.
          </Empty>
        ) : (
          <DataTable data={res.data} columns={columns} label="factions" />
        ))}
    </section>
  );
}

function FactionPage({ id }: { id: string }) {
  const res = useApi<S["FactionDetail"]>(`/factions/${encodeURIComponent(id)}`);
  const f = res.data;
  return (
    <section>
      <p className="small">
        <a href={buildHash("factions")}>All factions</a>
      </p>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {f && (
        <>
          <h1>{f.full_name ?? f.name}</h1>
          <p>
            Your standing: <Standing f={f} />
          </p>
          {f.description && <p className="story">{f.description}</p>}
          <h2>Stations ({f.station_list.length})</h2>
          {f.station_list.length === 0 ? (
            <Empty>No known stations.</Empty>
          ) : (
            <DataTable data={f.station_list} columns={stationColumns} label="faction stations" />
          )}
        </>
      )}
    </section>
  );
}
