import { expect, test } from "@playwright/test";

// The API has the two sample files loaded (tools/fake_client.py samples/*.ndjson).
// The samples are from December 2026, so price filters allow old data.

test("dock panel shows where you are and what to do next", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto("/");
  // Ellias Stand on fresh sample data; the last test below docks elsewhere.
  await expect(page.getByRole("heading", { name: /Docked at/ })).toBeVisible();
  await expect(page.getByText("Centaur")).toBeVisible();
  await expect(page.getByRole("table", { name: "cargo" }).getByText("NanoFeed")).toBeVisible();
  await expect(page.locator(".live")).toHaveText(/live/);
  expect(errors).toEqual([]);
});

test("every page loads", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  await page.goto("/#/routes?max_age_days=100000");
  await expect(page.getByRole("table", { name: "routes" })).toContainText("Consumer Electronics");
  await page.goto("/#/market?max_age_days=100000");
  await page.getByRole("button", { name: /Deneb Meditation/ }).click();
  await expect(page.getByRole("table", { name: "prices at Deneb Meditation" })).toContainText(
    "Optics",
  );
  await page.goto("/#/history?item=1119407124&days=100000");
  await expect(page.getByRole("img", { name: "price chart" })).toBeVisible();
  await page.goto("/#/producers?max_age_days=100000");
  await expect(page.getByRole("table", { name: "producer map" })).toContainText("Carbonic Ore");
  await page.goto("/#/stock");
  await expect(page.getByRole("table", { name: "stockpile" })).toContainText("Trade goods");
  await page.getByRole("searchbox").fill("opt");
  await expect(page.getByRole("table", { name: "stockpile" })).toContainText("Optics");
  await page.goto("/#/ledger?days=all");
  await expect(page.getByRole("table", { name: "transactions" })).toContainText("NanoFeed");
  await page.goto("/#/character");
  await expect(page.getByRole("table", { name: "licences" })).toContainText("2,613 of 7,750");
  await page.getByRole("link", { name: "TPG Corporation" }).click();
  await expect(page.getByRole("heading", { name: "TPG Corporation" })).toBeVisible();
  await expect(page.getByRole("table", { name: "faction stations" })).toBeVisible();
  await page.goto("/#/ships");
  await expect(page.getByRole("table", { name: "ships" })).toContainText("Fighter");
  await page.getByRole("link", { name: "Vulture - Anniversary Edition" }).click();
  await expect(page.getByRole("table", { name: "statistics" })).toContainText("8300/8300");
  await expect(page.getByRole("table", { name: "where it is sold" })).toContainText("2,000");
  await page.goto("/#/equipment");
  await page.getByRole("link", { name: "Plasma Devastator MkII" }).click();
  await expect(page.getByRole("table", { name: "where it is sold" })).toContainText(
    "Heavy Weapons 2 (you: 2)",
  );
  await page.goto("/#/goods");
  await page.getByRole("searchbox").fill("precious");
  await page.getByRole("link", { name: "Precious Metals" }).click();
  await expect(page.getByText("Extracted in small quantities")).toBeVisible();
  await expect(page.getByRole("table", { name: "prices" })).toBeVisible();
  await page.goto("/#/missions");
  await page.getByRole("searchbox").fill("odia mining");
  const missions = page.getByRole("table", { name: "missions" });
  await expect(missions).toContainText("Growing Nanites");
  await expect(missions).not.toContainText("Scrap Yard");
  await page.getByRole("link", { name: "Premium Ferric wanted" }).click();
  await expect(page.getByRole("table", { name: "offers" })).toContainText("Offering 350/cu");
  expect(errors).toEqual([]);
});

test("best goods between two chosen stations, and back", async ({ page }) => {
  await page.goto("/#/routes?max_age_days=100000");
  await page.getByLabel("Buy at", { exact: true }).fill("Ellias Stand");
  await page.getByLabel("Sell at", { exact: true }).fill("Aeron's Patience");
  await page.getByLabel("Sell at", { exact: true }).press("Enter");
  await expect(page.getByText(/best goods to carry between/)).toBeVisible();
  await expect(page.getByRole("table", { name: "routes" })).toContainText("Consumer Electronics");
  await page.getByRole("button", { name: /Swap/ }).click();
  await expect(page.getByLabel("Buy at", { exact: true })).toHaveValue(/^Aeron's Patience/);
  await expect(page.getByText(/Nothing is known to make a profit|No prices are recorded/)).toBeVisible();
});

test("the API's own pages still work beside the app", async ({ request }) => {
  expect((await request.get("/health")).ok()).toBe(true);
  expect((await request.get("/docs")).ok()).toBe(true);
});

test("saving a filter changes every page", async ({ page }) => {
  await page.goto("/#/routes?max_age_days=100000");
  const routes = page.getByRole("table", { name: "routes" });
  await expect(routes).toContainText("Consumer Electronics");
  await page.getByRole("button", { name: /Filters:/ }).click();
  await page.getByLabel("Goods to leave out").fill("consumer electronics");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("button", { name: /Filters:.*1 left out/ })).toBeVisible();
  await expect(routes).not.toContainText("Consumer Electronics");
  // Back to the defaults, for the other tests.
  await page.getByRole("button", { name: /Filters:/ }).click();
  await page.getByRole("button", { name: "Back to defaults" }).click();
  await page.getByRole("button", { name: "Save" }).click();
  await expect(routes).toContainText("Consumer Electronics");
});

// Runs last: it adds a docking. Sends it to ingest the way the plugin does.
test("the dock panel follows a new docking without a reload", async ({ page }) => {
  const net = await import("node:net");
  await page.goto("/");
  await expect(page.locator(".live")).toHaveText(/live/);
  const ts = Math.floor(Date.now() / 1000);
  const msg = {
    v: 1,
    id: `e2e-dock-${ts}`,
    type: "docked",
    ts,
    char: "Sample",
    payload: {
      station_id: 215809,
      station_name: "Deneb Meditation",
      sector_id: 843,
      system_id: 4,
      credits: 99999,
      ship: "Centaur",
      cargo_max: 60,
      cargo_used: 12,
    },
  };
  const reply = await new Promise<string>((resolve, reject) => {
    const sock = net.createConnection(Number(process.env.EVO_INGEST_PORT ?? 47700), "127.0.0.1");
    sock.on("error", reject);
    sock.on("data", (d) => {
      resolve(String(d));
      sock.end();
    });
    sock.write(JSON.stringify(msg) + "\n");
  });
  expect(reply).toContain("ack");
  await expect(page.getByRole("heading", { name: /Docked at Deneb Meditation/ })).toBeVisible({
    timeout: 5000,
  });
});
