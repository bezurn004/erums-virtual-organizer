import { useMemo, useState } from "react";
import { ApiError, useApi, type S } from "../api/client";
import { Age, Price } from "../components/Age";
import { DataTable } from "../components/DataTable";
import { Station } from "../components/Station";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { credits, signed } from "../lib/format";
import { buildHash } from "../lib/router";
import { routeColumns } from "./RoutePlanner";

/** Spaces the route planner leaves out unless asked (decision 0011's
 * allow_grayspace / allow_serco). */
const RISKY: Record<string, "allow_grayspace" | "allow_serco"> = {
  Grayspace: "allow_grayspace",
  Serco: "allow_serco",
};

/** Home page: where you are, what this station pays for your cargo, and
 * the best next stops. Refreshes by itself when you dock (WS /live). */
export function DockPanel() {
  const [showGear, setShowGear] = useState(false);
  // Docked in grey or Serco space: you are already there, so routes from
  // here include that space unless you turn it off.
  const [skipRisky, setSkipRisky] = useState(false);
  const state = useApi<S["StateResponse"]>("/state");
  const s = state.data;
  const stationId = s?.docked ? s.station?.station_id : undefined;
  const risky =
    s?.docked && s.station_space ? RISKY[s.station_space] : undefined;
  const market = useApi<S["StationDetail"]>(
    stationId ? `/stations/${stationId}` : null,
  );
  const stock = useApi<S["StockpileResponse"]>("/stockpile");
  const routes = useApi<S["RoutesResponse"]>("/routes", {
    from_station: stationId,
    limit: 5,
    ...(risky && !skipRisky ? { [risky]: true } : {}),
  });

  const cargo = useMemo(() => {
    const here = new Map(
      (market.data?.market ?? []).map((m) => [m.item_type_id, m] as const),
    );
    const best = new Map(
      (stock.data?.items ?? [])
        .filter((i) => i.location.station_id == null && i.item_type_id != null)
        .map((i) => [i.item_type_id!, i] as const),
    );
    return (s?.cargo ?? []).map((c) => ({
      ...c,
      here: c.item_type_id != null ? here.get(c.item_type_id) : undefined,
      best: c.item_type_id != null ? best.get(c.item_type_id) : undefined,
    }));
  }, [s?.cargo, market.data, stock.data]);
  const gear = cargo.filter((c) => !c.trade_good).length;
  const shown = showGear ? cargo : cargo.filter((c) => c.trade_good);

  if (state.isLoading) return <Loading />;
  if (state.error) return <ErrorBox error={state.error} />;
  if (!s?.char) {
    return (
      <section>
        <h1>Dock panel</h1>
        <Empty>
          Nothing recorded yet. Start the game with the plugin installed and
          dock at a station; this page then shows where you are and where to go
          next.
        </Empty>
      </section>
    );
  }

  const noCargoSize =
    routes.error instanceof ApiError && routes.error.status === 422;

  return (
    <section>
      <h1>
        {s.docked && s.station ? (
          <>
            Docked at <Station s={s.station} />
          </>
        ) : (
          <>In space{s.sector ? `, ${s.sector}` : ""}</>
        )}
      </h1>
      <div className="tiles">
        <div className="tile">
          <div className="label">Pilot</div>
          <div className="value">{s.char}</div>
        </div>
        <div className="tile">
          <div className="label">Credits</div>
          <div className="value">{credits(s.credits)}</div>
        </div>
        <div className="tile">
          <div className="label">Ship</div>
          <div className="value">
            {s.ship ?? "?"}
            {s.cargo_max != null && (
              <span className="muted small">
                {" "}
                {s.cargo_used ?? "?"}/{s.cargo_max} cu
              </span>
            )}
          </div>
        </div>
        <div className="tile">
          <div className="label">{s.docked ? "Docked" : "Since"}</div>
          <div className="value">
            <Age at={s.docked ? s.docked_at : s.sector_since} /> ago
          </div>
        </div>
      </div>

      <h2>
        {s.docked ? "What this station pays for your cargo" : "Your cargo"}
      </h2>
      {gear > 0 && (
        <label className="small">
          <input
            type="checkbox"
            checked={showGear}
            onChange={(e) => setShowGear(e.target.checked)}
          />{" "}
          Show your ship and equipment ({gear})
        </label>
      )}
      {shown.length === 0 ? (
        <Empty>
          Your ship carries no cargo, as of the last inventory.{" "}
          <a href={buildHash("routes")}>The route planner</a> suggests what to
          buy.
        </Empty>
      ) : (
        <div className="table-wrap">
          <table aria-label="cargo">
            <thead>
              <tr>
                <th>Item</th>
                <th>Qty</th>
                {s.docked && <th>Pays here</th>}
                <th>Best price</th>
                <th>Best at</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((c, i) => {
                const herePrice = c.here?.sell_price;
                const bestPrice = c.best?.best_sell_price;
                const better =
                  herePrice != null &&
                  bestPrice != null &&
                  bestPrice > herePrice;
                return (
                  <tr key={`${c.item_type_id}-${i}`}>
                    <td>{c.item_name ?? "?"}</td>
                    <td>{c.quantity ?? "?"}</td>
                    {s.docked && (
                      <td>
                        {c.here ? (
                          <Price
                            value={herePrice}
                            at={c.here.sell_observed_at}
                            source={c.here.sell_source}
                          />
                        ) : (
                          <span className="muted">not bought</span>
                        )}
                      </td>
                    )}
                    <td>
                      {credits(bestPrice)}
                      {better && herePrice != null && bestPrice != null && (
                        <span className="pos small">
                          {" "}
                          ({signed(bestPrice - herePrice)})
                        </span>
                      )}
                    </td>
                    <td>
                      {c.best?.best_sell_at?.station_id === stationId ? (
                        "here"
                      ) : (
                        <Station s={c.best?.best_sell_at} />
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <h2>{s.docked ? "Best trades from here" : "Best trades"}</h2>
      {risky && (
        <label className="small">
          <input
            type="checkbox"
            checked={!skipRisky}
            onChange={(e) => setSkipRisky(!e.target.checked)}
          />{" "}
          Include {s.station_space} space (this station is in it)
        </label>
      )}
      {noCargoSize ? (
        <Empty>
          Dock once with the plugin running so your ship's cargo size is
          recorded.
        </Empty>
      ) : (
        <ErrorBox error={routes.error} />
      )}
      {routes.data &&
        (routes.data.routes.length === 0 ? (
          <Empty>
            {s.docked
              ? "Nothing bought here sells for more anywhere recorded. Dock at more stations to record their prices."
              : "No profitable routes recorded yet. Dock at more stations to record their prices."}
          </Empty>
        ) : (
          <DataTable
            data={routes.data.routes}
            columns={routeColumns}
            label="next stops"
          />
        ))}
      <p className="small">
        <a
          href={buildHash(
            "routes",
            stationId ? { from_station: String(stationId) } : {},
          )}
        >
          More routes in the route planner
        </a>
      </p>
    </section>
  );
}
