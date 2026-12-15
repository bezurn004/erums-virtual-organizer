// A small hash router: pages live at /#/<page>?<filters>. Hash URLs keep
// the app's pages apart from the API's own paths (/routes, /ledger, ...),
// and filters in the address can be bookmarked or reopened after a restart.
import { useCallback, useSyncExternalStore } from "react";

export interface HashLocation {
  page: string;
  query: URLSearchParams;
}

export function parseHash(hash: string): HashLocation {
  const raw = hash.replace(/^#\/?/, "");
  const [path, qs = ""] = raw.split("?", 2);
  return { page: path.replace(/\/+$/, ""), query: new URLSearchParams(qs) };
}

export function buildHash(page: string, query: Record<string, string | undefined> = {}): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(query)) if (v !== undefined && v !== "") q.set(k, v);
  const qs = q.toString();
  return `#/${page}${qs ? `?${qs}` : ""}`;
}

function subscribe(cb: () => void) {
  window.addEventListener("hashchange", cb);
  return () => window.removeEventListener("hashchange", cb);
}

export function useHash(): HashLocation & {
  set: (patch: Record<string, string | undefined>) => void;
} {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash);
  const loc = parseHash(hash);
  const set = useCallback(
    (patch: Record<string, string | undefined>) => {
      const cur = parseHash(window.location.hash);
      const next: Record<string, string | undefined> = Object.fromEntries(cur.query);
      Object.assign(next, patch);
      const h = buildHash(cur.page, next);
      // replaceState keeps Back for moving between pages, not every filter tweak.
      window.history.replaceState(null, "", h);
      window.dispatchEvent(new HashChangeEvent("hashchange"));
    },
    [],
  );
  return { ...loc, set };
}
