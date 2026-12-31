import { fireEvent, screen, waitFor } from "@testing-library/react";
import { mockApi, renderWithClient, ROUTE, ROUTES } from "../test/util";
import { RoutePlanner } from "./RoutePlanner";

beforeEach(() => {
  window.location.hash = "#/routes";
  localStorage.clear();
});

// Two more Consumer Electronics routes, then one NanoFeed route.
const SLOWER = {
  ...ROUTE,
  sell_at: { ...ROUTE.sell_at, station_id: 1, name: "Slow Buyer" },
  profit_per_hold: 1200,
};
const SLOWEST = {
  ...ROUTE,
  sell_at: { ...ROUTE.sell_at, station_id: 2, name: "Slowest Buyer" },
  profit_per_hold: 600,
};
const FEED = { ...ROUTE, item_type_id: 7, item_name: "NanoFeed", profit_per_hold: 360 };
const GROUPED = {
  ...ROUTES,
  routes: [ROUTE, FEED],
  items: [
    {
      item_type_id: ROUTE.item_type_id,
      item_name: ROUTE.item_name,
      best: ROUTE,
      routes: [ROUTE, SLOWER, SLOWEST],
    },
    { item_type_id: 7, item_name: "NanoFeed", best: FEED, routes: [FEED] },
  ],
};

test("one row per item; other routes for the item open under it", async () => {
  mockApi({ "/routes": GROUPED });
  const { unmount } = renderWithClient(<RoutePlanner />);
  await screen.findByText("NanoFeed");
  expect(screen.queryByText("Slow Buyer")).not.toBeInTheDocument();
  const group = screen.getByText("+ 2 more routes").closest("tr")!;
  expect(group).toHaveAttribute("aria-expanded", "false");
  // NanoFeed has one route: nothing to open.
  expect(screen.getByText("NanoFeed").closest("tr")).not.toHaveAttribute("aria-expanded");

  fireEvent.click(group);
  expect(group).toHaveAttribute("aria-expanded", "true");
  expect(screen.getByText("Slow Buyer")).toBeInTheDocument();
  expect(screen.getByText("Slowest Buyer")).toBeInTheDocument();
  // The item name is not repeated on its other routes.
  expect(screen.getAllByText("Consumer Electronics")).toHaveLength(1);

  // Still open after a reload.
  unmount();
  renderWithClient(<RoutePlanner />);
  expect(await screen.findByText("Slow Buyer")).toBeInTheDocument();
});

test("groups open with the keyboard, and expand all / collapse all work", async () => {
  mockApi({ "/routes": GROUPED });
  renderWithClient(<RoutePlanner />);
  const group = (await screen.findByText("+ 2 more routes")).closest("tr")!;
  fireEvent.keyDown(group, { key: "Enter" });
  expect(screen.getByText("Slow Buyer")).toBeInTheDocument();
  fireEvent.keyDown(group, { key: " " });
  expect(screen.queryByText("Slow Buyer")).not.toBeInTheDocument();
  fireEvent.click(screen.getByText("Expand all"));
  expect(screen.getByText("Slowest Buyer")).toBeInTheDocument();
  fireEvent.click(screen.getByText("Collapse all"));
  expect(screen.queryByText("Slowest Buyer")).not.toBeInTheDocument();
});

test("shows ranked routes from the API, with names and price ages", async () => {
  mockApi({ "/routes": ROUTES });
  renderWithClient(<RoutePlanner />);
  expect(await screen.findByText("Consumer Electronics")).toHaveAttribute(
    "href",
    "#/history?item=2700000003",
  );
  expect(screen.getByText("3,240")).toBeInTheDocument();
  expect(screen.getByText("Ellias Stand")).toHaveAttribute("title", "station 208641");
  expect(screen.getByText("≈ 30 h")).toBeInTheDocument();
  expect(screen.getByText(/left out: 2 in a space you switched off/)).toBeInTheDocument();
});

test("filters go into the address and the request", async () => {
  const calls = mockApi({ "/routes": ROUTES });
  renderWithClient(<RoutePlanner />);
  await screen.findByText("Consumer Electronics");
  fireEvent.change(screen.getByPlaceholderText("your ship"), { target: { value: "24" } });
  expect(window.location.hash).toBe("#/routes?cargo_cu=24");
  await screen.findByText("Consumer Electronics");
  expect(calls.at(-1)).toBe("/routes?cargo_cu=24&sort=hold&group=item");
});

test("explains what to do when the cargo size is unknown", async () => {
  mockApi({ "/routes": { status: 422, detail: "cargo_cu is needed" } });
  renderWithClient(<RoutePlanner />);
  expect(await screen.findByText(/dock once with the plugin running/)).toBeInTheDocument();
});

test("empty result says how to get data", async () => {
  mockApi({ "/routes": { ...ROUTES, routes: [] } });
  renderWithClient(<RoutePlanner />);
  expect(await screen.findByText(/Dock at more stations/)).toBeInTheDocument();
});

test("boxes like the command flags -l, -bl, -s and -t go into the request", async () => {
  const calls = mockApi({ "/routes": ROUTES });
  renderWithClient(<RoutePlanner />);
  await screen.findByText("Consumer Electronics");
  fireEvent.click(screen.getByLabelText("This system only"));
  fireEvent.click(screen.getByLabelText("Buy at the station I'm docked at"));
  fireEvent.click(screen.getByLabelText("Safe stations only"));
  fireEvent.click(screen.getByLabelText("Ores"));
  fireEvent.click(screen.getByLabelText("Trade goods"));
  await screen.findByText("Consumer Electronics");
  // Types keep the command's order (tg before or), whatever order they were ticked in.
  expect(calls.at(-1)).toBe(
    "/routes?sort=hold&group=item&this_system=true&buy_here=true&safe=true&types=tg%2Cor",
  );
  fireEvent.click(screen.getByLabelText("Ores"));
  await screen.findByText("Consumer Electronics");
  expect(calls.at(-1)).toMatch(/&types=tg$/);
});

test("buy here while in space explains itself", async () => {
  mockApi({ "/routes": { status: 422, detail: "buy_here needs you docked at a station" } });
  window.location.hash = "#/routes?buy_here=true";
  renderWithClient(<RoutePlanner />);
  expect(await screen.findByText(/buy_here needs you docked/)).toBeInTheDocument();
});

const STATIONS = [
  { station_id: 208641, name: "Ellias Stand", location: "Deneb O-3", items_priced: 9 },
  { station_id: 243969, name: "Aeron's Patience", location: "Deneb I-12", items_priced: 2 },
  { station_id: 5, name: "Kannik Hold", location: "Verasi C-4", items_priced: 0 },
];
const lastRoutes = (calls: string[]) => calls.filter((c) => c.startsWith("/routes")).at(-1);

test("pick two stations, then swap them for the way back", async () => {
  const calls = mockApi({ "/stations": STATIONS, "/routes": ROUTES });
  renderWithClient(<RoutePlanner />);
  await screen.findByText("Consumer Electronics");
  fireEvent.click(screen.getByLabelText("Buy at the station I'm docked at"));
  const buy = screen.getByLabelText("Buy at");
  const sell = screen.getByLabelText("Sell at");
  // Choosing a suggestion fills in its whole label.
  fireEvent.change(buy, { target: { value: "Ellias Stand (Deneb O-3)" } });
  // A name or location typed by hand counts when you leave the box.
  fireEvent.change(sell, { target: { value: "AERONS patience" } });
  fireEvent.blur(sell);
  expect(sell).toHaveValue("Aeron's Patience (Deneb I-12)");
  expect(window.location.hash).toBe("#/routes?from_station=208641&to_station=243969");
  expect(await screen.findByText(/best goods to carry between/)).toBeInTheDocument();
  await waitFor(() =>
    expect(lastRoutes(calls)).toMatch(/from_station=208641&to_station=243969/),
  );

  fireEvent.click(screen.getByText("⇄ Swap"));
  expect(buy).toHaveValue("Aeron's Patience (Deneb I-12)");
  expect(sell).toHaveValue("Ellias Stand (Deneb O-3)");
  await waitFor(() =>
    expect(lastRoutes(calls)).toMatch(/from_station=243969&to_station=208641/),
  );

  // An unknown name goes back to the last choice; Any stations clears both.
  fireEvent.change(buy, { target: { value: "Nowhere" } });
  fireEvent.blur(buy);
  expect(buy).toHaveValue("Aeron's Patience (Deneb I-12)");
  fireEvent.click(screen.getByText("Any stations"));
  expect(buy).toHaveValue("");
  expect(window.location.hash).toBe("#/routes");
});

test("a picked station without prices says so", async () => {
  mockApi({ "/stations": STATIONS, "/routes": { ...ROUTES, routes: [] } });
  window.location.hash = "#/routes?from_station=208641&to_station=5";
  renderWithClient(<RoutePlanner />);
  expect(await screen.findByText(/No prices are recorded yet at Kannik Hold/)).toBeInTheDocument();
});

test("the station boxes wait for the station list", async () => {
  mockApi({ "/stations": STATIONS, "/routes": ROUTES });
  const answer = globalThis.fetch;
  let release = () => {};
  const listed = new Promise<void>((resolve) => (release = resolve));
  vi.stubGlobal("fetch", async (url: string) => {
    if (url.startsWith("/stations")) await listed;
    return answer(url);
  });
  renderWithClient(<RoutePlanner />);
  await screen.findByText("Consumer Electronics");
  expect(screen.getByLabelText("Buy at")).toBeDisabled();
  release();
  await waitFor(() => expect(screen.getByLabelText("Buy at")).toBeEnabled());
  expect(screen.getByLabelText("Sell at")).toBeEnabled();
});
