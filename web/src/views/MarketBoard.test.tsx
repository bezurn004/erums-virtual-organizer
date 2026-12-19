import { fireEvent, screen } from "@testing-library/react";
import { mockApi, renderWithClient } from "../test/util";
import { MarketBoard } from "./MarketBoard";

const station = (station_id: number, name: string) => ({
  station_id,
  name,
  location: "Deneb K-5",
  system_id: 7,
  system_name: "Deneb",
  sector_id: 843,
  station_type: null,
  items_priced: 1,
  last_docked_at: new Date().toISOString(),
});
const price = (station_id: number, name: string) => ({
  item_type_id: 5,
  item_name: "Optics",
  station: { station_id, name, location: "Deneb K-5" },
  buy_price: 750,
  buy_observed_at: new Date().toISOString(),
  sell_price: null,
  sell_observed_at: null,
  sell_source: null,
});

beforeEach(() => {
  window.location.hash = "#/market";
  localStorage.clear();
});

test("stations start collapsed, open one at a time or all, and stay open", async () => {
  mockApi({
    "/stations": [station(1, "Deneb Meditation"), station(2, "Ellias Stand")],
    "/state": {},
    "/prices/latest": [price(1, "Deneb Meditation"), price(2, "Ellias Stand")],
  });
  const { unmount } = renderWithClient(<MarketBoard />);
  const first = await screen.findByRole("button", { name: /Deneb Meditation/ });
  await screen.findAllByText(/^1 price/);
  expect(first).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByRole("table")).not.toBeInTheDocument();

  fireEvent.click(first);
  expect(screen.getByRole("table", { name: "prices at Deneb Meditation" })).toBeInTheDocument();
  expect(screen.queryByRole("table", { name: "prices at Ellias Stand" })).toBeNull();

  fireEvent.click(screen.getByText("Expand all"));
  expect(screen.getAllByRole("table")).toHaveLength(2);
  fireEvent.click(screen.getByText("Collapse all"));
  expect(screen.queryByRole("table")).toBeNull();

  fireEvent.click(screen.getByRole("button", { name: /Ellias Stand/ }));
  unmount();
  renderWithClient(<MarketBoard />);
  expect(await screen.findByRole("table", { name: "prices at Ellias Stand" })).toBeInTheDocument();
});
