import type { S } from "../api/client";

/** A station by its name and sector, as in game; the ID is in the tooltip. */
export function Station({ s }: { s: S["StationRef"] | S["RouteStation"] | null | undefined }) {
  if (!s) return <span className="muted">—</span>;
  return (
    <span className="station" title={s.station_id ? `station ${s.station_id}` : undefined}>
      {s.name ?? `Station ${s.station_id}`}
      {s.location ? <span className="loc"> {s.location}</span> : null}
    </span>
  );
}
