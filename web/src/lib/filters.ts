// Shared filters (docs/specs/shared-filters.md): one set per character, kept
// by the back end (GET/PUT /preferences) and used by every page and every
// in-game command. Saving one sends {"type": "preferences"} on WS /live, which
// refreshes every open page.
import { type QueryClient, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";
import { ApiError, useApi, type S } from "../api/client";

/** As the API sends them: every field present (the schema marks defaults optional). */
export type Filters = Required<S["Filters"]>;
export type Space = Filters["spaces"][number];
export type ItemType = Filters["item_types"][number];

export const SPACES: Space[] = ["Itani", "Serco", "UIT", "Grayspace"];
export const ITEM_TYPES: [ItemType, string][] = [
  ["trade_goods", "trade goods"],
  ["ores", "ores"],
  ["gear", "gear"],
];

/** The filters in one line: "Within 3 systems · trade goods, ores · Itani, UIT · 7 days". */
export function summarize(f: Filters): string {
  const parts: string[] = [];
  if (f.max_systems == null) parts.push("Whole universe");
  else if (f.max_systems === 0) parts.push("This system");
  else
    parts.push(
      `Within ${f.max_systems} system${f.max_systems === 1 ? "" : "s"}`,
    );
  if (f.max_jumps != null) parts.push(`at most ${f.max_jumps} jumps`);
  parts.push(
    ITEM_TYPES.filter(([t]) => f.item_types.includes(t))
      .map(([, label]) => label)
      .join(", "),
  );
  parts.push(
    f.spaces.length === SPACES.length ? "all spaces" : f.spaces.join(", "),
  );
  const days = f.max_price_age_days;
  parts.push(`${days} day${days === 1 ? "" : "s"}`);
  const excluded =
    f.exclude_systems.length +
    f.exclude_stations.length +
    f.exclude_items.length;
  if (excluded) parts.push(`${excluded} left out`);
  return parts.join(" · ");
}

export type Preferences = Omit<S["Preferences"], "filters" | "defaults"> & {
  filters: Filters;
  defaults: Filters;
};

export function usePreferences() {
  return useApi<Preferences>("/preferences");
}

export async function putFilters(
  filters: Filters,
  char?: string | null,
): Promise<Preferences> {
  const url = char
    ? `/preferences?char=${encodeURIComponent(char)}`
    : "/preferences";
  const res = await fetch(url, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(filters),
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      else if (Array.isArray(body?.detail))
        detail = body.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch {
      // not JSON: keep the status text
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as Preferences;
}

/** Save the filters, then refresh every page (WS /live does the same for
 * other tabs and for changes made in game). */
export function useSaveFilters() {
  const client = useQueryClient();
  return useCallback(
    async (filters: Filters, char?: string | null) => {
      const saved = await putFilters(filters, char);
      await refreshAfterSave(client);
      return saved;
    },
    [client],
  );
}

function refreshAfterSave(client: QueryClient): Promise<void> {
  return client.invalidateQueries();
}

/** Page parameters that override a shared filter for that page only. */
export const OVERRIDE_KEYS = [
  "max_systems",
  "max_jumps",
  "max_age_days",
  "types",
  "spaces",
] as const;
