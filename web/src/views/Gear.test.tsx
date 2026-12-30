import { fireEvent, screen, within } from "@testing-library/react";
import { mockApi, renderWithClient, STATION } from "../test/util";
import { Equipment, Ships } from "./Gear";
import { Goods } from "./Goods";
import { ItemPage } from "./ItemPage";

const SALE = {
  stations: 2,
  buy_price: 2000,
  buy_crystals: 0,
  station: STATION,
  last_seen_at: "2026-12-29T09:00:00Z",
  yours: true,
};
const NO_SALE = {
  stations: 0,
  buy_price: null,
  buy_crystals: null,
  station: null,
  last_seen_at: null,
  yours: null,
};
const VULTURE = {
  item_type_id: 1,
  name: "Vulture",
  kind: "ship",
  group: null,
  short_desc: "Vulture Light Fighter",
  volume_cu: 150,
  mass_kg: 4200,
  ship: {
    type: "Light Fighter",
    ship_class: "Fighter",
    why: "its licences are for combat, and it weighs 4,200 kg",
    borderline: false,
    cargo_cu: 2,
    fight_score: 47,
  },
  met: true,
  ...SALE,
  usable: { ...SALE, stations: 1, buy_price: 2300, yours: false },
};
const ATLAS = {
  ...VULTURE,
  item_type_id: 2,
  name: "Atlas X",
  met: false,
  usable: NO_SALE,
  ship: { ...VULTURE.ship, type: "Medium Transport", ship_class: "Hauler", borderline: true },
};
const CANNON = {
  ...VULTURE,
  item_type_id: 3,
  name: "Plasma Cannon",
  kind: "heavyweapon",
  group: "Laser",
  ship: null,
  met: null,
};
const TO_FIND = { seen: 2, expected: 75, missing: [{ name: "Raptor", maker: "TPG" }] };

const names = (table: string) =>
  within(screen.getByRole("table", { name: table }))
    .getAllByRole("link")
    .map((a) => a.textContent);

beforeEach(() => {
  window.location.hash = "";
});

test("ships by class, by name and by what you can use", async () => {
  mockApi({ "/gear": [VULTURE, ATLAS], "/ships/to-find": TO_FIND });
  renderWithClient(<Ships />);
  expect(await screen.findByRole("table", { name: "ships" })).toHaveTextContent("Light Fighter");
  expect(names("ships")).toEqual(["Vulture", "Atlas X"]);
  expect(screen.getByRole("link", { name: "Vulture" })).toHaveAttribute("href", "#/item?id=1");
  expect(screen.getByText("borderline")).toBeInTheDocument();
  expect(await screen.findByText(/Still to find: 1 of the 75/)).toBeInTheDocument();

  fireEvent.click(screen.getByRole("button", { name: "Hauler (1)" }));
  expect(names("ships")).toEqual(["Atlas X"]);
  fireEvent.click(screen.getByRole("button", { name: "All (2)" }));
  expect(screen.getByRole("table", { name: "ships" })).toHaveTextContent("2,000");
  expect(screen.queryByText("other character")).not.toBeInTheDocument();
  // Only the station that sells it to you is left, with its price.
  fireEvent.click(screen.getByRole("checkbox"));
  expect(names("ships")).toEqual(["Vulture"]);
  expect(screen.getByRole("table", { name: "ships" })).toHaveTextContent(/2,300.*other character/);
  expect(screen.getByRole("table", { name: "ships" })).not.toHaveTextContent("2,000");
  fireEvent.change(screen.getByRole("searchbox"), { target: { value: "atlas" } });
  expect(screen.getByText("No ship matches.")).toBeInTheDocument();
});

test("equipment leaves ships out and filters by kind", async () => {
  const battery = { ...CANNON, item_type_id: 4, name: "Power Cell", kind: "battery" };
  mockApi({ "/gear": [VULTURE, CANNON, battery] });
  renderWithClient(<Equipment />);
  await screen.findByRole("table", { name: "equipment" });
  expect(names("equipment")).toEqual(["Plasma Cannon", "Power Cell"]);
  fireEvent.click(screen.getByRole("button", { name: "Battery (1)" }));
  expect(names("equipment")).toEqual(["Power Cell"]);
});

test("a ship's page compares what it needs with your character", async () => {
  window.location.hash = "#/item?id=1";
  mockApi({
    "/gear/1": {
      ...VULTURE,
      stats: [
        { label: "Armor", text: "8300/8300", number: 8300, unit: null },
        { label: null, text: "A line of text", number: null, unit: null },
      ],
      story: "A popular fighter.",
      offers: [
        {
          station: STATION,
          buy_price: 2000,
          buy_crystals: 0,
          yours: true,
          locally_produced: true,
          last_seen_at: "2026-12-29T09:00:00Z",
          needs: {
            licences: [{ licence: 1, name: "Combat", level: 2, have: 1, met: false }],
            standings: [{ faction_id: 5, name: "BioCom", standing: 499, have: 600, met: true }],
            missions: [{ name: "mentor", level: 3, met: false }],
            met: false,
          },
        },
      ],
      prices: [
        {
          station: STATION,
          char: "Trader",
          standing: -200,
          buy_price: 2400,
          buy_crystals: 0,
          observed_at: "2026-12-29T09:00:00Z",
          last_seen_at: "2026-12-29T09:00:00Z",
        },
      ],
    },
  });
  renderWithClient(<ItemPage />);
  expect(await screen.findByRole("heading", { name: "Vulture" })).toBeInTheDocument();
  expect(screen.getByRole("table", { name: "statistics" })).toHaveTextContent("8300/8300");
  expect(screen.getByText("Combat 2 (you: 1)")).toHaveClass("neg");
  expect(screen.getByText("BioCom standing +499 (you: +600)")).toHaveClass("pos");
  expect(screen.getByText("mission mentor 3")).toHaveClass("neg");
  const seen = screen.getByRole("table", { name: "prices seen", hidden: true });
  expect(seen).toHaveTextContent("Trader-2002,400");
  expect(screen.getByText("A popular fighter.")).toBeInTheDocument();
});

const DYES = {
  item_type_id: 9,
  name: "Dyes",
  kind: "trade_goods",
  category: "Consumer Goods",
  volume_cu: 1,
  mass_kg: 50,
};

test("goods list and a good's page, and an unknown item", async () => {
  mockApi({
    "/goods": [
      {
        ...DYES,
        buy_price: 5,
        buy_observed_at: "2026-12-29T09:00:00Z",
        buy_at: STATION,
        sell_price: null,
        sell_observed_at: null,
        sell_source: null,
        sell_at: null,
      },
    ],
    "/goods/9": { ...DYES, trade_xp: 6, description: "Colours", prices: [] },
  });
  const list = renderWithClient(<Goods />);
  await screen.findByRole("table", { name: "goods" });
  expect(names("goods")).toEqual(["Dyes"]);
  fireEvent.click(screen.getByRole("button", { name: "Ores" }));
  expect(screen.getByText("No goods match.")).toBeInTheDocument();
  list.unmount();

  window.location.hash = "#/item?id=9";
  const page = renderWithClient(<ItemPage />);
  expect(await screen.findByRole("heading", { name: "Dyes" })).toBeInTheDocument();
  expect(screen.getByText("Colours")).toBeInTheDocument();
  expect(screen.getByText(/6 trade experience/)).toBeInTheDocument();
  page.unmount();

  window.location.hash = "#/item?id=77";
  renderWithClient(<ItemPage />);
  expect(await screen.findByText(/no details of this item/)).toBeInTheDocument();
});
