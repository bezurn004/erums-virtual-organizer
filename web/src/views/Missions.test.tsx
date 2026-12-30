import { fireEvent, screen, within } from "@testing-library/react";
import { mockApi, renderWithClient, STATION } from "../test/util";
import { MissionPage, Missions } from "./Missions";

const FERRIC = {
  mission_id: 1,
  name: "Premium Ferric wanted",
  type: "mining",
  station: STATION,
  place: null,
  offers: 1,
  description: "Offering 400/cu",
  last_seen_at: "2026-12-29T09:00:00Z",
  yours: true,
};
const SKIRMISH = { ...FERRIC, mission_id: 2, name: "Hive Skirmish", type: "combat", offers: 45 };
const RACE = { ...FERRIC, mission_id: 3, name: "Race", type: "general", station: null };
const OLD = { ...FERRIC, mission_id: 4, name: "Steel Forge", type: "trade", offers: 0 };
const OFFER = {
  description: "Offering 400/cu",
  char: "Sample",
  board: STATION,
  first_seen_at: "2026-12-29T08:00:00Z",
  last_seen_at: "2026-12-29T09:00:00Z",
  gone_at: null,
};

const names = () =>
  within(screen.getByRole("table", { name: "missions" }))
    .getAllByRole("link")
    .map((a) => a.textContent);

beforeEach(() => {
  window.location.hash = "";
});

test("missions by type, name or station, with those gone on request", async () => {
  mockApi({ "/missions": [FERRIC, SKIRMISH, RACE, OLD] });
  renderWithClient(<Missions />);
  await screen.findByRole("table", { name: "missions" });
  expect(names()).toEqual(["Premium Ferric wanted", "Hive Skirmish", "Race"]);
  expect(screen.getByText("45 different offers")).toBeInTheDocument();
  expect(screen.getByText("no station")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Combat" }));
  expect(names()).toEqual(["Hive Skirmish"]);
  fireEvent.click(screen.getByRole("button", { name: "All" }));
  fireEvent.click(screen.getByRole("checkbox"));
  expect(names()).toContain("Steel Forge");
  expect(screen.getByText("no longer offered")).toBeInTheDocument();
  fireEvent.change(screen.getByRole("searchbox"), { target: { value: `${STATION.name} ferric` } });
  expect(names()).toEqual(["Premium Ferric wanted"]);
});

test("without missions the page says how to record them", async () => {
  mockApi({ "/missions": [] });
  renderWithClient(<Missions />);
  expect(await screen.findByText(/open its Mission Board/)).toBeInTheDocument();
});

test("one mission lists what it offers now and offered before", async () => {
  window.location.hash = "#/mission?id=1";
  const before = { ...OFFER, description: "Offering 350/cu", gone_at: "2026-12-29T08:30:00Z" };
  mockApi({ "/missions/1": { ...FERRIC, offer_list: [OFFER, before] } });
  renderWithClient(<MissionPage />);
  expect(await screen.findByRole("table", { name: "offers" })).toHaveTextContent("Offering 400/cu");
  expect(screen.getByText("Earlier offers (1)")).toBeInTheDocument();
  expect(screen.getByRole("table", { name: "earlier offers", hidden: true })).toHaveTextContent(
    "Offering 350/cu",
  );
});
