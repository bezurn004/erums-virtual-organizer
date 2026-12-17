import { fireEvent, screen } from "@testing-library/react";
import { mockApi, renderWithClient, ROUTES } from "../test/util";
import { RoutePlanner } from "./RoutePlanner";

beforeEach(() => {
  window.location.hash = "#/routes";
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
  expect(screen.getByText(/left out: 2 risky space/)).toBeInTheDocument();
});

test("filters go into the address and the request", async () => {
  const calls = mockApi({ "/routes": ROUTES });
  renderWithClient(<RoutePlanner />);
  await screen.findByText("Consumer Electronics");
  fireEvent.change(screen.getByPlaceholderText("your ship"), { target: { value: "24" } });
  expect(window.location.hash).toBe("#/routes?cargo_cu=24");
  await screen.findByText("Consumer Electronics");
  expect(calls.at(-1)).toBe("/routes?cargo_cu=24&sort=hold");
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
