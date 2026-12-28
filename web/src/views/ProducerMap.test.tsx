import { fireEvent, screen, within } from "@testing-library/react";
import { mockApi, renderWithClient } from "../test/util";
import { ProducerMap, producerTree } from "./ProducerMap";

const st = (station_id: number, name: string, location: string) => ({
  station_id,
  name,
  location,
  dynamic_economy: false,
});
const row = (
  station: ReturnType<typeof st>,
  cls: string,
  buy_price: number | null,
  sell_price: number | null,
) => ({
  item_type_id: 5,
  item_name: "Optics",
  station,
  buy_price,
  sell_price,
  class: cls,
});
const ROWS = [
  row(st(1, "Pricey Mart", "Deneb O-3"), "sells", 900, null),
  row(st(2, "Deneb Meditation", "Deneb K-5"), "produces (cheap)", 750, null),
  row(st(3, "Cheap Sells", "Deneb M-3"), "sells", 800, null),
  row(st(4, "Ellias Stand", "Deneb O-3"), "pays a premium", null, 1470),
  row(st(5, "Low Payer", "Latos I-8"), "buys", null, 900),
  row(st(6, "Better Payer", "Latos M-7"), "buys", null, 1000),
];

beforeEach(() => {
  window.location.hash = "#/producers";
  localStorage.clear();
});

test("tree: item, then classes in order, then stations by best price", () => {
  const [optics] = producerTree(ROWS);
  expect(optics.counts).toEqual([
    ["produces (cheap)", 1],
    ["sells", 2],
    ["pays a premium", 1],
    ["buys", 2],
  ]);
  const names = (cls: string) =>
    optics.children!.find((c) => c.cls === cls)!.children!.map((n) => n.row!.station.name);
  // Cheapest seller first; best payer first.
  expect(names("sells")).toEqual(["Cheap Sells", "Pricey Mart"]);
  expect(names("buys")).toEqual(["Better Payer", "Low Payer"]);
});

test("every station is two clicks away, and the system filter applies", async () => {
  mockApi({ "/producer-map": ROWS });
  renderWithClient(<ProducerMap />);
  const item = (await screen.findByText("Optics")).closest("tr")!;
  expect(within(item).getByText("B 2")).toBeInTheDocument();
  expect(screen.queryByText("Better Payer")).not.toBeInTheDocument();
  fireEvent.click(item);
  const buys = screen.getByText("buys at an ordinary price").closest("tr")!;
  expect(buys).toHaveAttribute("aria-expanded", "false");
  fireEvent.click(buys);
  expect(screen.getByText("Better Payer")).toBeInTheDocument();
  expect(screen.getByText("pays 1,000")).toBeInTheDocument();

  fireEvent.change(screen.getByRole("combobox"), { target: { value: "Latos" } });
  expect(await screen.findByText("Low Payer")).toBeInTheDocument();
  expect(screen.queryByText("produces (sells cheaply)", { selector: "td *" })).toBeNull();
});
