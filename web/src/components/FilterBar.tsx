import { useId, useState } from "react";
import {
  ITEM_TYPES,
  SPACES,
  summarize,
  usePreferences,
  useSaveFilters,
  type Filters,
} from "../lib/filters";

/** One line under the page tabs showing the shared filters; click it to
 * change them. They apply to every page and every in-game command. */
export function FilterBar() {
  const prefs = usePreferences();
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const p = prefs.data;
  if (!p) return null;
  return (
    <div className="filter-bar">
      <button
        type="button"
        className="filter-summary"
        aria-expanded={open}
        aria-controls={panelId}
        title="Your filters, used by every page and every in-game command. Click to change them."
        onClick={() => setOpen(!open)}
      >
        <span aria-hidden="true">{open ? "▾" : "▸"}</span> Filters:{" "}
        {summarize(p.filters)}
        {!p.stored && <span className="muted"> (defaults)</span>}
      </button>
      {open && (
        <FilterPanel
          // Saved elsewhere (another tab, or in game) while open: start again from those.
          key={p.updated_at ?? "defaults"}
          id={panelId}
          char={p.char}
          filters={p.filters}
          defaults={p.defaults}
          onDone={() => setOpen(false)}
        />
      )}
    </div>
  );
}

const lines = (v: string[]) => v.join("\n");
const fromLines = (v: string) =>
  v
    .split(/[\n,]/)
    .map((s) => s.trim())
    .filter(Boolean);
const toNumber = (v: string) => (v.trim() === "" ? null : Number(v));

/** Every filter, saved with one Save. */
export function FilterPanel({
  id,
  char,
  filters,
  defaults,
  onDone,
}: {
  id?: string;
  char: string | null;
  filters: Filters;
  defaults: Filters;
  onDone: () => void;
}) {
  const [f, setF] = useState<Filters>(filters);
  const [excludes, setExcludes] = useState(() => ({
    exclude_systems: lines(filters.exclude_systems),
    exclude_stations: lines(filters.exclude_stations),
    exclude_items: lines(filters.exclude_items),
  }));
  // Kept as typed until Save, so clearing the box leaves it empty (#52).
  const [age, setAge] = useState(String(filters.max_price_age_days));
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const save = useSaveFilters();

  const toggle = <T extends string>(
    list: T[],
    v: T,
    on: boolean,
    order: readonly T[],
  ) => order.filter((x) => (x === v ? on : list.includes(x)));

  const reset = () => {
    setF(defaults);
    setAge(String(defaults.max_price_age_days));
    setExcludes({
      exclude_systems: lines(defaults.exclude_systems),
      exclude_stations: lines(defaults.exclude_stations),
      exclude_items: lines(defaults.exclude_items),
    });
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!char) {
      setError(
        "No character is recorded yet: dock once with the plugin running.",
      );
      return;
    }
    const days = Number(age);
    if (age.trim() === "" || !(days > 0)) {
      setError("Price age must be more than 0 days.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await save(
        {
          ...f,
          max_price_age_days: days,
          exclude_systems: fromLines(excludes.exclude_systems),
          exclude_stations: fromLines(excludes.exclude_stations),
          exclude_items: fromLines(excludes.exclude_items),
        },
        char,
      );
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <form
      id={id}
      className="filter-panel"
      aria-label="your filters"
      onSubmit={submit}
    >
      <p className="muted small">
        {char ? `Filters for ${char}. ` : ""}Used by every page and every
        in-game command. A page's own boxes, or a command's flags, change one of
        them for that page or answer only.
      </p>
      <div className="filters">
        <label>
          Max systems from you
          <input
            type="number"
            min={0}
            name="max_systems"
            value={f.max_systems ?? ""}
            placeholder="any"
            onChange={(e) =>
              setF({ ...f, max_systems: toNumber(e.target.value) })
            }
          />
        </label>
        <label>
          Max jumps per route
          <input
            type="number"
            min={0}
            name="max_jumps"
            value={f.max_jumps ?? ""}
            placeholder="any"
            onChange={(e) =>
              setF({ ...f, max_jumps: toNumber(e.target.value) })
            }
          />
        </label>
        <label>
          Price age (days)
          <input
            type="number"
            min={0.1}
            step="any"
            name="max_price_age_days"
            value={age}
            onChange={(e) => setAge(e.target.value)}
          />
        </label>
      </div>
      <fieldset>
        <legend>Goods that count</legend>
        {ITEM_TYPES.map(([t, label]) => (
          <label key={t} className="check">
            <input
              type="checkbox"
              checked={f.item_types.includes(t)}
              onChange={(e) =>
                setF({
                  ...f,
                  item_types: toggle(
                    f.item_types,
                    t,
                    e.target.checked,
                    ITEM_TYPES.map(([x]) => x),
                  ),
                })
              }
            />
            {label}
          </label>
        ))}
      </fieldset>
      <fieldset>
        <legend>Spaces you trade in</legend>
        {SPACES.map((s) => (
          <label key={s} className="check">
            <input
              type="checkbox"
              checked={f.spaces.includes(s)}
              onChange={(e) =>
                setF({
                  ...f,
                  spaces: toggle(f.spaces, s, e.target.checked, SPACES),
                })
              }
            />
            {s}
          </label>
        ))}
        <button
          type="button"
          className="link small"
          onClick={() => setF({ ...f, spaces: ["Itani", "Serco", "UIT"] })}
        >
          Safe space only
        </button>
      </fieldset>
      <div className="filters excludes">
        {(
          [
            ["exclude_systems", "Systems to leave out", "Latos"],
            ["exclude_stations", "Stations to leave out", "Latos M-7"],
            ["exclude_items", "Goods to leave out", "Synthetic Gems"],
          ] as const
        ).map(([key, label, example]) => (
          <label key={key}>
            {label}
            <textarea
              name={key}
              rows={2}
              value={excludes[key]}
              placeholder={`one per line, e.g. ${example}`}
              onChange={(e) =>
                setExcludes({ ...excludes, [key]: e.target.value })
              }
            />
          </label>
        ))}
      </div>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="filter-actions">
        <button type="submit" disabled={saving}>
          {saving ? "Saving…" : "Save"}
        </button>
        <button type="button" onClick={onDone}>
          Cancel
        </button>
        <button type="button" className="link" onClick={reset}>
          Back to defaults
        </button>
      </div>
    </form>
  );
}

/** "Reset to my filters": clears a page's own boxes that override a shared
 * filter, shown only while one is set. */
export function ResetToMyFilters({
  query,
  set,
  keys,
}: {
  query: URLSearchParams;
  set: (patch: Record<string, string | undefined>) => void;
  keys: readonly string[];
}) {
  const active = keys.filter((k) => query.get(k));
  if (active.length === 0) return null;
  return (
    <button
      type="button"
      className="link small"
      title={`This page changes: ${active.join(", ")}`}
      onClick={() => set(Object.fromEntries(active.map((k) => [k, undefined])))}
    >
      Reset to my filters
    </button>
  );
}
