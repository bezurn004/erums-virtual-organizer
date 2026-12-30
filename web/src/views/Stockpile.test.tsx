import { fireEvent, screen } from "@testing-library/react";
import { mockApi, renderWithClient } from "../test/util";
import { nameMatches } from "../lib/format";
import { Stockpile, stockTree } from "./Stockpile";

const ship = { station_id: null, name: "In your ship", location: null };
const item = (inventory_id: number, item_name: string, type: string, quantity: number) => ({
  inventory_id,
  item_type_id: inventory_id,
  item_name,
  kind: type === "gear" ? "ship" : "commodities",
  type,
  quantity,
  location: ship,
  unit_cost: 10,
  sell_price_here: null,
  best_sell_price: 20,
  best_sell_at: null,
});
const ITEMS = [
  item(1, "NanoFeed", "trade_goods", 10),
  item(2, "Premium Ferric Ore", "ores", 5),
  item(3, "Optics", "trade_goods", 30),
  item(4, "Centaur", "gear", 1),
];
const STOCK = {
  char: "Sample",
  taken_at: new Date().toISOString(),
  reason: "dock",
  items: ITEMS,
  totals: { cost: 460, value_at_best_price: 920 },
};

beforeEach(() => {
  window.location.hash = "#/stock";
  localStorage.clear();
});

test("words match in any order", () => {
  expect(nameMatches("Premium Ferric Ore", "ore prem")).toBe(true);
  expect(nameMatches("Premium Ferric Ore", "  ")).toBe(true);
  expect(nameMatches("Premium Ferric Ore", "ore gold")).toBe(false);
});

test("grouped by type with totals, largest quantity first", () => {
  const tree = stockTree(ITEMS as never);
  expect(tree.map((g) => [g.type, g.quantity, g.worth])).toEqual([
    ["trade_goods", 40, 800],
    ["ores", 5, 100],
    ["gear", 1, 20],
  ]);
  expect(tree[0].children!.map((c) => c.name)).toEqual(["Optics", "NanoFeed"]);
});

test("groups start closed; a search opens them and filters", async () => {
  mockApi({ "/stockpile": STOCK });
  renderWithClient(<Stockpile />);
  const goods = (await screen.findByText("Trade goods")).closest("tr")!;
  expect(goods).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByText("Optics")).not.toBeInTheDocument();
  fireEvent.click(goods);
  expect(screen.getByText("Optics")).toBeInTheDocument();

  fireEvent.change(screen.getByRole("searchbox"), { target: { value: "ore prem" } });
  expect(await screen.findByText("Premium Ferric Ore")).toBeInTheDocument();
  expect(screen.queryByText("Optics")).not.toBeInTheDocument();
  expect(window.location.hash).toBe("#/stock?q=ore+prem");
});
