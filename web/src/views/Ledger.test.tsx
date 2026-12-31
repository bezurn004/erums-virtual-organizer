import { fireEvent, screen } from "@testing-library/react";
import { mockApi, renderWithClient } from "../test/util";
import { Ledger } from "./Ledger";

const entry = (kind: string, crystals_change: number, credits_change: number) => ({
  ts: `2026-12-22T10:00:00Z`,
  kind,
  category: kind === "sell" ? "trade" : "missions",
  mission: kind === "mission" ? "Escort Duty" : null,
  item_type_id: null,
  item_name: kind === "sell" ? "Military Research Supplies" : null,
  quantity: null,
  unit_price: null,
  unit_cost: null,
  profit: null,
  credits_change,
  credits_after: null,
  crystals_change,
  station: null,
  sector: "Jallik D-4",
});
const ledger = (net_crystals: number) => ({
  char: "Sample",
  from: null,
  to: null,
  totals: {
    spent_on_buys: 0,
    earned_from_sales: 84997,
    other_credit_changes: 0,
    net_credits: 84997,
    realized_profit: 0,
    sales_with_unknown_cost: 0,
    net_crystals,
    by_category: { trade: 84997, ships: 0, repairs: 0, missions: 0, donations: 0, other: 0 },
  },
  transactions: [entry("sell", net_crystals, 84997)],
});

beforeEach(() => {
  window.location.hash = "#/ledger";
});

test("shows crystals beside the credits and as a total", async () => {
  mockApi({ "/ledger": ledger(7) });
  renderWithClient(<Ledger />);
  const row = (await screen.findByText("Military Research Supplies")).closest("tr")!;
  expect(row).toHaveTextContent("+7");
  expect(document.querySelector(".tiles")).toHaveTextContent("Crystals+7");
});

test("shows the sector of something that happened in space", async () => {
  mockApi({ "/ledger": ledger(1) });
  renderWithClient(<Ledger />);
  const row = (await screen.findByText("Military Research Supplies")).closest("tr")!;
  expect(row).toHaveTextContent("Jallik D-4");
});

test("shows crystals spent as a loss", async () => {
  mockApi({ "/ledger": ledger(-3) });
  renderWithClient(<Ledger />);
  const row = (await screen.findByText("Military Research Supplies")).closest("tr")!;
  expect(row.querySelector(".neg")).toHaveTextContent("-3");
});

test("leaves the crystal total out when there are none", async () => {
  mockApi({ "/ledger": ledger(0) });
  renderWithClient(<Ledger />);
  await screen.findByText("Military Research Supplies");
  expect(document.querySelector(".tiles")).not.toHaveTextContent("Crystals");
});

test("a category button shows its total and leaves the other rows out", async () => {
  const data = ledger(0);
  data.totals.by_category.missions = 35000;
  data.transactions.push(entry("mission", 0, 35000));
  mockApi({ "/ledger": data });
  renderWithClient(<Ledger />);
  // The mission that paid is named where a trade names its goods.
  expect(await screen.findByText("Escort Duty")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /Ships/ })).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Missions +35,000" }));
  expect(screen.queryByText("Military Research Supplies")).not.toBeInTheDocument();
  expect(screen.getByText("Escort Duty")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "All" }));
  expect(screen.getByText("Military Research Supplies")).toBeInTheDocument();
});
