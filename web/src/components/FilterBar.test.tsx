import { fireEvent, screen, waitFor } from "@testing-library/react";
import { expect, test, vi } from "vitest";
import { summarize } from "../lib/filters";
import { DEFAULT_FILTERS, mockApi, preferences, renderWithClient } from "../test/util";
import { FilterBar, ResetToMyFilters } from "./FilterBar";

type F = Parameters<typeof summarize>[0];

test("the filters in one line", () => {
  expect(summarize(DEFAULT_FILTERS as F)).toBe(
    "Whole universe · trade goods, ores · all spaces · 7 days",
  );
  expect(
    summarize({
      ...DEFAULT_FILTERS,
      max_systems: 3,
      max_jumps: 12,
      item_types: ["ores"],
      spaces: ["Itani", "UIT"],
      max_price_age_days: 1,
      exclude_systems: ["Latos"],
      exclude_items: ["NanoFeed", "Optics"],
    } as F),
  ).toBe("Within 3 systems · at most 12 jumps · ores · Itani, UIT · 1 day · 3 left out");
  expect(summarize({ ...DEFAULT_FILTERS, max_systems: 0 } as F)).toMatch(/^This system/);
});

test("the bar opens a panel that saves every filter", async () => {
  mockApi({ "/preferences": preferences({}, false) });
  const sent: { url: string; body: unknown }[] = [];
  const get = globalThis.fetch as ReturnType<typeof vi.fn>;
  const getImpl = get.getMockImplementation() as (url: string) => Promise<Response>;
  get.mockImplementation(async (url: string, init?: RequestInit) => {
    if (init?.method === "PUT") {
      sent.push({ url, body: JSON.parse(String(init.body)) });
      return new Response(JSON.stringify(preferences({ spaces: ["Itani", "Serco", "UIT"] })), {
        status: 200,
      });
    }
    return getImpl(url);
  });
  renderWithClient(<FilterBar />);
  const bar = await screen.findByRole("button", { name: /Filters: Whole universe/ });
  expect(bar).toHaveTextContent("(defaults)");
  expect(bar).toHaveAttribute("aria-expanded", "false");
  fireEvent.click(bar);
  const form = screen.getByRole("form", { name: "your filters" });
  expect(form).toHaveTextContent("Filters for Sample");

  fireEvent.click(screen.getByRole("button", { name: "Safe space only" }));
  expect(screen.getByLabelText("Grayspace")).not.toBeChecked();
  fireEvent.change(screen.getByLabelText("Max systems from you"), { target: { value: "3" } });
  fireEvent.click(screen.getByLabelText("gear"));
  fireEvent.change(screen.getByLabelText("Systems to leave out"), {
    target: { value: "Latos\n Sedina \n" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));

  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0].url).toBe("/preferences?char=Sample");
  expect(sent[0].body).toEqual({
    ...DEFAULT_FILTERS,
    max_systems: 3,
    item_types: ["trade_goods", "ores", "gear"],
    spaces: ["Itani", "Serco", "UIT"],
    exclude_systems: ["Latos", "Sedina"],
  });
  await waitFor(() =>
    expect(screen.queryByRole("form", { name: "your filters" })).not.toBeInTheDocument(),
  );
});

test("a refused save shows why and keeps the panel open", async () => {
  mockApi({ "/preferences": preferences() });
  const get = globalThis.fetch as ReturnType<typeof vi.fn>;
  const getImpl = get.getMockImplementation() as (url: string) => Promise<Response>;
  get.mockImplementation(async (url: string, init?: RequestInit) =>
    init?.method === "PUT"
      ? new Response(JSON.stringify({ detail: "no system called 'Nowhere'" }), { status: 422 })
      : getImpl(url),
  );
  renderWithClient(<FilterBar />);
  fireEvent.click(await screen.findByRole("button", { name: /Filters:/ }));
  fireEvent.change(screen.getByLabelText("Systems to leave out"), {
    target: { value: "Nowhere" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("no system called 'Nowhere'");
  expect(screen.getByRole("form", { name: "your filters" })).toBeInTheDocument();
});

test("price age can be cleared and retyped (#52)", async () => {
  mockApi({ "/preferences": preferences() });
  const sent: unknown[] = [];
  const get = globalThis.fetch as ReturnType<typeof vi.fn>;
  const getImpl = get.getMockImplementation() as (url: string) => Promise<Response>;
  get.mockImplementation(async (url: string, init?: RequestInit) => {
    if (init?.method === "PUT") {
      sent.push(JSON.parse(String(init.body)));
      return new Response(JSON.stringify(preferences({ max_price_age_days: 30 })), {
        status: 200,
      });
    }
    return getImpl(url);
  });
  renderWithClient(<FilterBar />);
  fireEvent.click(await screen.findByRole("button", { name: /Filters:/ }));
  const box = screen.getByLabelText("Price age (days)");
  fireEvent.change(box, { target: { value: "" } });
  expect(box).toHaveValue(null); // empty, not 0
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("more than 0 days");
  fireEvent.change(box, { target: { value: "30" } });
  expect(box).toHaveValue(30);
  fireEvent.click(screen.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0]).toMatchObject({ max_price_age_days: 30 });
});

test("reset to my filters clears only the page's overrides", () => {
  const set = vi.fn();
  const { rerender } = renderWithClient(
    <ResetToMyFilters
      query={new URLSearchParams("sort=unit")}
      set={set}
      keys={["max_systems", "max_age_days"]}
    />,
  );
  expect(screen.queryByRole("button", { name: "Reset to my filters" })).not.toBeInTheDocument();
  rerender(
    <ResetToMyFilters
      query={new URLSearchParams("sort=unit&max_systems=2&max_age_days=3")}
      set={set}
      keys={["max_systems", "max_age_days"]}
    />,
  );
  fireEvent.click(screen.getByRole("button", { name: "Reset to my filters" }));
  expect(set).toHaveBeenCalledWith({ max_systems: undefined, max_age_days: undefined });
});
