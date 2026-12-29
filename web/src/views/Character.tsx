import { createColumnHelper } from "@tanstack/react-table";
import { useApi, type S } from "../api/client";
import { DataTable } from "../components/DataTable";
import { FactionLink, Standing } from "../components/Faction";
import { Empty, ErrorBox, Loading } from "../components/Status";
import { credits, dateTime } from "../lib/format";

type Licence = S["LicenceLevel"];

/** Experience within the current level, as the game's character screen shows it. */
export function levelProgress(l: Licence): { done: number; needed: number } | null {
  if (l.xp === null || l.xp_next === null) return null;
  const start = l.xp_level ?? 0;
  const needed = l.xp_next - start;
  return needed > 0 ? { done: l.xp - start, needed } : null;
}

function Progress({ done, needed, label }: { done: number; needed: number; label: string }) {
  return (
    <span className="progress">
      <progress value={Math.max(0, done)} max={needed} aria-label={label} />{" "}
      {credits(done)} of {credits(needed)}
    </span>
  );
}

const lic = createColumnHelper<Licence>();
const licenceColumns = [
  lic.accessor("name", { header: "Licence" }),
  lic.accessor("level", { header: "Level" }),
  lic.display({
    id: "progress",
    header: "To the next level",
    cell: (c) => {
      const p = levelProgress(c.row.original);
      return p ? <Progress {...p} label={`${c.row.original.name} progress`} /> : "—";
    },
  }),
  lic.accessor("xp", { header: "Experience", cell: (c) => credits(c.getValue()) }),
];

const fac = createColumnHelper<S["FactionSummary"]>();
const standingColumns = [
  fac.accessor((f) => f.full_name ?? f.name, {
    id: "faction",
    header: "Faction",
    cell: (c) => <FactionLink f={c.row.original} />,
  }),
  fac.accessor("standing", {
    header: "Standing",
    cell: (c) => <Standing f={c.row.original} />,
  }),
  fac.accessor("standing_since", { header: "Since", cell: (c) => dateTime(c.getValue()) }),
];

const ach = createColumnHelper<S["AchievementEntry"]>();
const achievementColumns = [
  ach.accessor((a) => a.title ?? a.name ?? `Achievement ${a.type}`, {
    id: "title",
    header: "Achievement",
  }),
  ach.accessor("category", { header: "Category", cell: (c) => c.getValue() ?? "—" }),
  ach.display({
    id: "progress",
    header: "To the next level",
    cell: (c) => {
      const { progress, goal, title, name } = c.row.original;
      if (progress === null || !goal) return "—";
      return <Progress done={progress} needed={goal} label={`${title ?? name ?? ""} progress`} />;
    },
  }),
];

export function Character() {
  const res = useApi<S["CharacterResponse"]>("/character");
  const d = res.data;
  return (
    <section>
      <h1>{d?.char ?? "Character"}</h1>
      <ErrorBox error={res.error} />
      {res.isLoading && <Loading />}
      {d && !d.checked_at && (
        <Empty>
          Nothing recorded yet. Your licences, standings and achievements are read when you dock
          with EVO 0.12.0 or newer.
        </Empty>
      )}
      {d?.checked_at && (
        <>
          <p className="muted small">
            {d.faction && <>{d.faction} · </>}last change {dateTime(d.checked_at)}
          </p>
          <h2>Licences</h2>
          <DataTable data={d.licences} columns={licenceColumns} label="licences" />
          <h2>Faction standing</h2>
          <DataTable data={d.standings} columns={standingColumns} label="standings" />
          <h2>Achievements</h2>
          {d.achievements.length === 0 ? (
            <Empty>None yet.</Empty>
          ) : (
            <DataTable data={d.achievements} columns={achievementColumns} label="achievements" />
          )}
        </>
      )}
    </section>
  );
}
