import { screen } from "@testing-library/react";
import { mockApi, renderWithClient } from "../test/util";
import { Ledger } from "./Ledger";

const entry = (kind: string, crystals_change: number, credits_change: number) => ({
  ts: `2026-12-22T10:00:00Z`,
  kind,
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
