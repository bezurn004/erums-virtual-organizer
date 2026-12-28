import { useId, useState } from "react";
import type { S } from "../api/client";

type Summary = S["StationSummary"];

export const stationLabel = (s: Summary) => `${s.name} (${s.location})`;

/** As compared: no capitals, punctuation or extra spaces, like the command. */
const plain = (s: string | null | undefined) =>
  (s ?? "")
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s]/gu, "")
    .trim()
    .replace(/\s+/g, " ");

/** The station typed, by its full label, or by its name or location when only
 * one station has it. */
export function findStation(stations: Summary[], typed: string): Summary | undefined {
  const t = plain(typed);
  if (!t) return undefined;
  const label = stations.find((s) => plain(stationLabel(s)) === t);
  if (label) return label;
  const same = stations.filter(
    (s) => plain(s.name) === t || plain(s.location) === t,
  );
  return same.length === 1 ? same[0] : undefined;
}

/** A text box that suggests stations as you type; the value is a station ID. */
export function StationPicker({
  label,
  stations,
  value,
  onChange,
}: {
  label: string;
  stations: Summary[];
  value: string | undefined;
  onChange: (stationId: string | undefined) => void;
}) {
  const list = useId();
  const chosen = stations.find((s) => String(s.station_id) === value);
  const shown = chosen ? stationLabel(chosen) : value ? `Station ${value}` : "";
  // What is being typed, until it names a station; otherwise the choice shows.
  const [draft, setDraft] = useState<string>();

  const type = (typed: string) => {
    // Only a whole label is taken while typing: "Ellias" may not be finished.
    const s = stations.find((x) => stationLabel(x).toLowerCase() === typed.toLowerCase());
    setDraft(s || !typed ? undefined : typed);
    if (s || !typed.trim()) onChange(s && String(s.station_id));
  };
  const settle = () => {
    if (draft === undefined) return;
    const s = findStation(stations, draft);
    if (s) onChange(String(s.station_id));
    setDraft(undefined);
  };

  return (
    <label className="station-picker">
      {label}
      <input
        type="search"
        list={list}
        value={draft ?? shown}
        placeholder="any station"
        // A name typed before the list has arrived would match nothing.
        disabled={stations.length === 0}
        onChange={(e) => type(e.target.value)}
        onBlur={settle}
        onKeyDown={(e) => e.key === "Enter" && settle()}
      />
      <datalist id={list}>
        {stations.map((s) => (
          <option key={s.station_id} value={stationLabel(s)} />
        ))}
      </datalist>
    </label>
  );
}
