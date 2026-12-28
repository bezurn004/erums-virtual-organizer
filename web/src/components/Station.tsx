import type { S } from "../api/client";

/** An orange D: the station's stock and prices change with what players sell. */
export function DynamicBadge() {
  return (
    <abbr
      className="dynamic"
      title="Dynamic economy: stock and prices here change with what players sell, so they go out of date quickly"
    >
      D
    </abbr>
  );
}

/** A station by its name and sector, as in game; the ID is in the tooltip. */
export function Station({ s }: { s: S["StationRef"] | S["RouteStation"] | null | undefined }) {
  if (!s) return <span className="muted">—</span>;
  return (
    <span className="station" title={s.station_id ? `station ${s.station_id}` : undefined}>
      {s.name ?? `Station ${s.station_id}`}
      {s.dynamic_economy ? <> <DynamicBadge /></> : null}
      {s.location ? <span className="loc"> {s.location}</span> : null}
    </span>
  );
}
