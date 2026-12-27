import { historySeries } from "./PriceHistory";

const st = (name: string) => ({ station_id: 1, name, location: "Deneb K-5", dynamic_economy: false });

test("docked prices and best-price reports are separate series", () => {
  const series = historySeries([
    { observed_at: "a", station: st("Meditation"), buy_price: 125, sell_price: 118, source: "dock" },
    { observed_at: "b", station: st("Meditation"), buy_price: 126, sell_price: null, source: "dock" },
    { observed_at: "c", station: st("Ellias"), buy_price: null, sell_price: 131, source: "best_price" },
  ]);
  expect(series.map((s) => [s.name, s.kind, s.data.length])).toEqual([
    ["Meditation charges", "buy", 2],
    ["Meditation pays", "sell", 1],
    ["Ellias pays (report)", "report", 1],
  ]);
});
