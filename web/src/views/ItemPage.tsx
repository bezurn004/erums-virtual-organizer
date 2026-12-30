import { createColumnHelper } from "@tanstack/react-table";
import { ApiError, useApi, type S } from "../api/client";
import { Age, Price } from "../components/Age";
import { DataTable } from "../components/DataTable";
import { Station } from "../components/Station";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { credits, KIND_LABEL, signed } from "../lib/format";
import { buildHash, useHash } from "../lib/router";
import { Met, ShipClass } from "./Gear";

type Offer = S["GearOffer"];

/** One ship, component, trade good or ore: #/item?id=. Links need only the
 * item's ID, so both kinds are asked for and one of them answers. */
export function ItemPage() {
  const { query } = useHash();
  const id = query.get("id");
  const path = id ? encodeURIComponent(id) : null;
  const gear = useApi<S["GearDetail"]>(path && `/gear/${path}`);
  const goods = useApi<S["GoodsDetail"]>(path && `/goods/${path}`);
  // While another item loads, the previous one is still in data.
  if (gear.data && !gear.isPlaceholderData && !gear.error) return <GearView g={gear.data} />;
  if (goods.data && !goods.isPlaceholderData && !goods.error) return <GoodsView g={goods.data} />;
  if (id && (gear.isFetching || goods.isFetching)) return <Loading />;
  const failed = [gear.error, goods.error].find(
    (e) => e && !(e instanceof ApiError && [404, 422].includes(e.status)),
  );
  if (failed) return <ErrorBox error={failed} />;
  return (
    <Empty>
      EVO has no details of this item. They are recorded when you dock at a station that sells it.
    </Empty>
  );
}

function Back({ page, children }: { page: string; children: string }) {
  return (
    <p className="small">
      <a href={buildHash(page)}>{children}</a>
    </p>
  );
}

function Story({ text }: { text: string | null }) {
  return text ? (
    <>
      <h2>Description</h2>
      <p className="story">{text}</p>
    </>
  ) : null;
}

function Needs({ needs }: { needs: S["GearNeeds"] }) {
  const mark = (met: boolean | null) => (met === null ? "muted" : met ? "pos" : "neg");
  const items = [
    ...needs.licences.map((l) => (
      <li key={`l${l.licence}`} className={mark(l.met)}>
        {l.name} {l.level}
        {l.have !== null && ` (you: ${l.have})`}
      </li>
    )),
    ...needs.standings.map((s) => (
      <li key={`s${s.faction_id}`} className={mark(s.met)}>
        {s.name} standing {signed(s.standing)}
        {s.have !== null && ` (you: ${signed(s.have)})`}
      </li>
    )),
    ...needs.missions.map((m) => (
      <li key={`m${m.name}`} className="muted" title="The game's internal name; EVO cannot check it">
        mission {m.name}
        {m.level !== null && ` ${m.level}`}
      </li>
    )),
  ];
  return items.length ? <ul className="needs">{items}</ul> : <span className="muted">nothing</span>;
}

const off = createColumnHelper<Offer>();
const offerColumns = [
  off.accessor((o) => o.station.name, {
    id: "station",
    header: "Station",
    cell: (c) => <Station s={c.row.original.station} />,
  }),
  off.accessor("buy_price", { header: "Price", cell: (c) => credits(c.getValue()) }),
  off.accessor("buy_crystals", {
    header: "Crystals",
    cell: (c) => (c.getValue() ? credits(c.getValue()) : "—"),
  }),
  off.accessor("last_seen_at", { header: "Seen", cell: (c) => <Age at={c.getValue()} /> }),
  off.accessor((o) => o.needs.met, {
    id: "met",
    header: "You can use it",
    cell: (c) => <Met met={c.row.original.needs.met} />,
  }),
  off.display({
    id: "needs",
    header: "Needs",
    cell: (c) => <Needs needs={c.row.original.needs} />,
  }),
];

function GearView({ g }: { g: S["GearDetail"] }) {
  const ship = g.ship;
  return (
    <section>
      <Back page={ship ? "ships" : "equipment"}>{ship ? "All ships" : "All equipment"}</Back>
      <h1>{g.name}</h1>
      <p className="muted">
        {[g.short_desc !== g.name && g.short_desc, !ship && (KIND_LABEL[g.kind] ?? g.kind), g.group]
          .filter(Boolean)
          .join(" · ")}
      </p>
      {ship && (
        <p>
          Class: <strong><ShipClass ship={ship} /></strong>{" "}
          <span className="muted small">({ship.why})</span>
          {ship.type && <> · Type: {ship.type}</>}
          {ship.fight_score !== null && <> · Fight score: {ship.fight_score} of 100</>}
        </p>
      )}
      {g.stats.length > 0 && (
        <>
          <h2>Statistics</h2>
          <div className="table-wrap stats">
            <table aria-label="statistics">
              <tbody>
                {g.stats.map((s, i) => (
                  <tr key={i}>
                    {s.label === null ? (
                      <td colSpan={2}>{s.text}</td>
                    ) : (
                      <>
                        <th scope="row">{s.label}</th>
                        <td>{s.text}</td>
                      </>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      <h2>Where it is sold ({g.offers.length})</h2>
      {g.offers.length === 0 ? (
        <Empty>No station you visited sells it now.</Empty>
      ) : (
        <DataTable data={g.offers} columns={offerColumns} label="where it is sold" />
      )}
      <Story text={g.story} />
    </section>
  );
}

const pri = createColumnHelper<S["GoodsPrice"]>();
const priceColumns = [
  pri.accessor((p) => p.station.name, {
    id: "station",
    header: "Station",
    cell: (c) => <Station s={c.row.original.station} />,
  }),
  pri.accessor((p) => p.buy_price ?? undefined, {
    id: "buy",
    header: "Charges you",
    cell: (c) => <Price value={c.getValue()} at={c.row.original.buy_observed_at} />,
    sortUndefined: "last",
  }),
  pri.accessor((p) => p.sell_price ?? undefined, {
    id: "sell",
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

function GoodsView({ g }: { g: S["GoodsDetail"] }) {
  const facts = [
    KIND_LABEL[g.kind],
    g.category !== "Ores" && g.category,
    g.volume_cu !== null && `${credits(g.volume_cu)} cu`,
    g.mass_kg !== null && `${credits(g.mass_kg)} kg`,
    g.trade_xp !== null && `${g.trade_xp} trade experience`,
  ];
  return (
    <section>
      <Back page="goods">All goods and ores</Back>
      <h1>{g.name}</h1>
      <p className="muted">{facts.filter(Boolean).join(" · ")}</p>
      {g.description && <p className="story">{g.description}</p>}
      <h2>Prices ({g.prices.length})</h2>
      {g.prices.length === 0 ? (
        <Empty>No station&apos;s price is known yet.</Empty>
      ) : (
        <>
          <p className="small">
            <a href={buildHash("history", { item: String(g.item_type_id) })}>Price history</a>
          </p>
          <DataTable data={g.prices} columns={priceColumns} label="prices" />
        </>
      )}
    </section>
  );
}
