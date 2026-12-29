import type { S } from "../api/client";
import { signed } from "../lib/format";
import { buildHash } from "../lib/router";

type Faction = S["FactionSummary"];

/** A faction's name, linking to its page. */
export function FactionLink({ f }: { f: Pick<Faction, "faction_id" | "name" | "full_name"> }) {
  return (
    <a href={buildHash("factions", { id: String(f.faction_id) })}>{f.full_name ?? f.name}</a>
  );
}

/** Your standing: the game's number and its word. */
export function Standing({ f }: { f: Pick<Faction, "standing" | "standing_word"> }) {
  if (f.standing === null) return <span className="muted">not known yet</span>;
  const tone = f.standing < 0 ? "neg" : f.standing > 0 ? "pos" : undefined;
  return (
    <>
      <span className={tone}>{signed(f.standing)}</span>
      {f.standing_word && <span className="muted"> {f.standing_word}</span>}
    </>
  );
}
