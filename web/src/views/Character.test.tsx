import { screen, within } from "@testing-library/react";
import { mockApi, renderWithClient } from "../test/util";
import { Character, levelProgress } from "./Character";
import { Factions } from "./Factions";

const TPG = {
  faction_id: 4,
  name: "TPG",
  full_name: "TPG Corporation",
  description: "A corporation.",
  standing: -200,
  standing_word: "Dislike",
  standing_since: "2026-12-29T09:00:00Z",
  stations: 1,
};
const COMBAT = { licence: 1, name: "Combat", level: 3, xp: 11113, xp_level: 8500, xp_next: 16250 };
const CHARACTER = {
  char: "Sample",
  checked_at: "2026-12-29T09:00:00Z",
  faction: "Itani Nation",
  licences: [COMBAT],
  standings: [TPG],
  achievements: [
    {
      type: 24,
      level: 1,
      name: "First Kill",
      title: "First Kill",
      category: "combat",
      progress: 0,
      goal: 0,
    },
  ],
};

test("licence progress counts within the level, as in game", () => {
  expect(levelProgress(COMBAT)).toEqual({ done: 2613, needed: 7750 });
  expect(levelProgress({ ...COMBAT, xp_next: null })).toBeNull();
});

test("shows licences, standings and achievements", async () => {
  mockApi({ "/character": CHARACTER });
  renderWithClient(<Character />);
  expect(await screen.findByRole("table", { name: "licences" })).toHaveTextContent(
    "2,613 of 7,750",
  );
  const standings = screen.getByRole("table", { name: "standings" });
  expect(standings).toHaveTextContent("-200 Dislike");
  expect(within(standings).getByRole("link", { name: "TPG Corporation" })).toHaveAttribute(
    "href",
    "#/factions?id=4",
  );
  expect(screen.getByRole("table", { name: "achievements" })).toHaveTextContent("First Kill");
});

test("says what to do before anything is recorded", async () => {
  mockApi({
    "/character": {
      ...CHARACTER,
      checked_at: null,
      licences: [],
      standings: [],
      achievements: [],
    },
  });
  renderWithClient(<Character />);
  expect(await screen.findByText(/read when you dock/)).toBeInTheDocument();
});

test("one faction shows its story and stations", async () => {
  window.location.hash = "#/factions?id=4";
  const station = {
    station_id: 1,
    name: "Esta Outpost",
    location: "Eo J-11",
    dynamic_economy: false,
    station_type: "Mining",
    space: "UIT",
  };
  mockApi({ "/factions/4": { ...TPG, station_list: [station] } });
  renderWithClient(<Factions />);
  expect(await screen.findByRole("heading", { name: "TPG Corporation" })).toBeInTheDocument();
  expect(screen.getByText("A corporation.")).toBeInTheDocument();
  expect(screen.getByRole("table", { name: "faction stations" })).toHaveTextContent("Esta Outpost");
});
