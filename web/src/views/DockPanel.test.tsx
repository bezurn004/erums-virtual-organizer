import { fireEvent, screen } from "@testing-library/react";
import { mockApi, preferences, renderWithClient, ROUTES, STATION } from "../test/util";
import { DockPanel } from "./DockPanel";

const STATE = {
  char: "Sample",
  docked: true,
  dock_kind: "station",
  station: STATION,
  docked_at: new Date().toISOString(),
  sector_id: 815,
  sector: "Deneb O-3",
  sector_since: null,
  credits: 152252,
  credits_at: null,
  ship: "Centaur",
  cargo_max: 60,
  cargo_used: 12,
  station_space: "Itani",
  cargo: [
    {
      item_type_id: 1,
      item_name: "NanoFeed",
      quantity: 10,
      unit_cost: 110,
      trade_good: true,
    },
    {
      item_type_id: 2,
      item_name: "Precious Metals",
      quantity: 2,
      unit_cost: 63,
      trade_good: true,
    },
    {
      item_type_id: 3,
      item_name: "Mineral Scanner",
      quantity: 1,
      unit_cost: 0,
      trade_good: false,
    },
  ],
  inventory_at: null,
};

test("nothing recorded yet: says what to do in game", async () => {
  mockApi({
    "/state": { ...STATE, char: null, docked: false, cargo: [] },
    "/routes": ROUTES,
  });
  renderWithClient(<DockPanel />);
  expect(await screen.findByText(/dock at a station/)).toBeInTheDocument();
});

test("docked: what this station pays, the best price elsewhere and next stops", async () => {
  mockApi({
    "/state": STATE,
    "/stations/208641": {
      ...STATION,
      market: [
        {
          item_type_id: 1,
          item_name: "NanoFeed",
          station: STATION,
          buy_price: null,
          buy_observed_at: null,
          sell_price: 131,
          sell_observed_at: new Date().toISOString(),
          sell_source: "dock",
        },
      ],
    },
    "/stockpile": {
      char: "Sample",
      taken_at: "2026-12-14T00:00:00Z",
      items: [
        {
          inventory_id: 1,
          item_type_id: 2,
          item_name: "Precious Metals",
          kind: "commodities",
          quantity: 2,
          location: { station_id: null, name: "In your ship", location: null },
          unit_cost: 63,
          sell_price_here: null,
          best_sell_price: 340,
          best_sell_at: {
            station_id: 215809,
            name: "Deneb Meditation",
            location: "Deneb K-5",
          },
        },
      ],
      totals: {},
    },
    "/routes": ROUTES,
  });
  renderWithClient(<DockPanel />);
  expect(await screen.findByText("Docked at")).toBeInTheDocument();
  expect(screen.getByText("152,252")).toBeInTheDocument();
  expect(await screen.findByText("131")).toBeInTheDocument();
  expect(screen.getByText("not bought")).toBeInTheDocument();
  expect(await screen.findByText("Deneb Meditation")).toBeInTheDocument();
  expect(await screen.findByText("Consumer Electronics")).toBeInTheDocument();
});

test("ship and equipment are hidden until asked for", async () => {
  mockApi({
    "/state": STATE,
    "/stockpile": { items: [], totals: {} },
    "/routes": ROUTES,
  });
  renderWithClient(<DockPanel />);
  expect(await screen.findByText("NanoFeed")).toBeInTheDocument();
  expect(screen.queryByText("Mineral Scanner")).not.toBeInTheDocument();
  fireEvent.click(screen.getByLabelText(/Show your ship and equipment \(1\)/));
  expect(screen.getByText("Mineral Scanner")).toBeInTheDocument();
});

test("docked in a space your filters switch off: routes include it, with a switch to leave it out", async () => {
  const calls = mockApi({
    "/state": { ...STATE, station_space: "Grayspace" },
    "/stockpile": { items: [], totals: {} },
    "/routes": ROUTES,
    "/preferences": preferences({ spaces: ["Itani", "UIT"] }),
  });
  renderWithClient(<DockPanel />);
  const box = await screen.findByLabelText(/Include Grayspace space/);
  expect(box).toBeChecked();
  expect(calls.some((c) => c.includes("spaces=Itani%2CUIT%2CGrayspace"))).toBe(true);
  fireEvent.click(box);
  expect(box).not.toBeChecked();
});

test("docked in a space your filters allow: no switch", async () => {
  mockApi({
    "/state": { ...STATE, station_space: "Grayspace" },
    "/stockpile": { items: [], totals: {} },
    "/routes": ROUTES,
    "/preferences": preferences(),
  });
  renderWithClient(<DockPanel />);
  expect(await screen.findByText("Consumer Electronics")).toBeInTheDocument();
  expect(screen.queryByLabelText(/Include Grayspace space/)).not.toBeInTheDocument();
});

test("docked in a capital ship: says so, and shows no station prices", async () => {
  const calls = mockApi({
    "/state": {
      ...STATE,
      dock_kind: "capship",
      station: {
        station_id: null,
        name: "*IDV Sample",
        location: "Deneb A-9",
        dynamic_economy: false,
      },
      station_space: null,
    },
    "/stockpile": { items: [], totals: {} },
    "/routes": ROUTES,
  });
  renderWithClient(<DockPanel />);
  expect(await screen.findByText("*IDV Sample")).toBeInTheDocument();
  expect(screen.getByText("· capital ship")).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Your cargo" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Best trades" })).toBeInTheDocument();
  expect(screen.queryByText("Pays here")).not.toBeInTheDocument();
  expect(screen.queryByText("here")).not.toBeInTheDocument();
  expect(calls.some((c) => c.startsWith("/stations/"))).toBe(false);
  expect(calls.some((c) => c.includes("from_station"))).toBe(false);
});

test("a dynamic-economy station has a D badge", async () => {
  mockApi({
    "/state": { ...STATE, station: { ...STATION, dynamic_economy: true } },
    "/stockpile": { items: [], totals: {} },
    "/routes": ROUTES,
  });
  renderWithClient(<DockPanel />);
  expect(await screen.findByTitle(/Dynamic economy/)).toHaveTextContent("D");
});
