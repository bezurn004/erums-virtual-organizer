import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { vi } from "vitest";

/** Answer fetch() calls from a table of path -> JSON body (or a status). */
export function mockApi(routes: Record<string, unknown | { status: number; detail: string }>) {
  const calls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      calls.push(url);
      const path = url.split("?")[0];
      const body = routes[path];
      if (body === undefined) return new Response("{}", { status: 404 });
      if (body && typeof body === "object" && "status" in body && "detail" in body) {
        const b = body as { status: number; detail: string };
        return new Response(JSON.stringify({ detail: b.detail }), { status: b.status });
      }
      return new Response(JSON.stringify(body), { status: 200 });
    }),
  );
  return calls;
}

export function renderWithClient(ui: ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

export const STATION = {
  station_id: 208641,
  name: "Ellias Stand",
  location: "Deneb O-3",
  dynamic_economy: false,
};
export const ROUTE = {
  item_type_id: 2700000003,
  item_name: "Consumer Electronics",
  volume_cu: 1,
  buy_at: { ...STATION, space: "Itani", price_age_hours: 0.5, price_source: "dock" },
  sell_at: {
    station_id: 243969,
    name: "Aeron's Patience",
    location: "Deneb I-12",
    space: "Itani",
    price_age_hours: 30,
    price_source: "best_price",
  },
  buy_price: 466,
  sell_price: 520,
  profit_per_unit: 54,
  profit_per_cu: 54,
  units: 60,
  profit_per_hold: 3240,
  capital: 27960,
  jumps: null,
  systems: 0,
  profit_per_jump: null,
};
export const ROUTES = {
  params: {
    cargo_cu: 60,
    credits: null,
    max_jumps: null,
    max_systems: null,
    max_age_days: 7,
    spaces: ["Itani", "Serco", "UIT", "Grayspace"],
    allow_grayspace: true,
    allow_serco: true,
    sort: "hold",
  },
  routes: [ROUTE],
  skipped: { no_volume: 0, space_off: 2, excluded: 0, too_far: 0, unaffordable: 0 },
};

export const DEFAULT_FILTERS = {
  max_systems: null,
  max_jumps: null,
  max_price_age_days: 7,
  item_types: ["trade_goods", "ores"],
  spaces: ["Itani", "Serco", "UIT", "Grayspace"],
  exclude_systems: [],
  exclude_stations: [],
  exclude_items: [],
};

/** GET /preferences: the given filters on top of the defaults. */
export function preferences(filters: Partial<typeof DEFAULT_FILTERS> = {}, stored = true) {
  return {
    char: "Sample",
    filters: { ...DEFAULT_FILTERS, ...filters },
    stored,
    updated_at: stored ? "2026-12-20T12:00:00+00:00" : null,
    defaults: DEFAULT_FILTERS,
  };
}
