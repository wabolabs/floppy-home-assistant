import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";

const USERNAME = process.env.HA_USERNAME || "e2e";
const PASSWORD = process.env.HA_PASSWORD || "floppy-e2e-password";
const TOKEN_FILE = process.env.HA_TOKEN_FILE || "/work/.ha-token";
const MOCK_URL = process.env.MOCK_URL || "http://mock:8787";

function collectPageErrors(page) {
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  return errors;
}

async function login(page) {
  await page.goto("/");
  await page.waitForLoadState("domcontentloaded");

  for (let attempt = 0; attempt < 2 && page.url().includes("/auth/"); attempt += 1) {
    const username = page.locator('input[name="username"]').first();
    await username.waitFor({ state: "visible", timeout: 30_000 });
    await username.fill(USERNAME);

    const password = page.locator('input[name="password"]').first();
    await password.fill(PASSWORD);
    await page.getByRole("button", { name: /log in/i }).click();

    try {
      await page.waitForFunction(
        () => Boolean(document.querySelector("ha-panel-lovelace")),
        null,
        { timeout: 30_000 }
      );
    } catch {
      await page.waitForTimeout(3000);
    }
  }

  await page
    .waitForFunction(() => !location.pathname.startsWith("/auth/"), null, {
      timeout: 30_000,
    })
    .catch(() => page.waitForTimeout(2000));
  await page.waitForTimeout(3000);
}

async function openDashboard(page) {
  for (const path of ["/home", "/lovelace/home", "/lovelace/0"]) {
    try {
      await page.goto(path, { waitUntil: "domcontentloaded" });
      await page.waitForTimeout(2000);
      if (await page.locator("floppy-upcoming-card").first().isVisible().catch(() => false)) {
        break;
      }
    } catch (error) {
      if (error.name !== "Error" || !String(error.message).includes("interrupted")) {
        throw error;
      }
      await page.waitForTimeout(2000);
    }
  }
  await expect(page.locator("floppy-upcoming-card").first()).toBeVisible();
  await page.waitForFunction(() =>
    Boolean(customElements.get("floppy-upcoming-card"))
  );
}

test("renders the bundled card in an authenticated Home Assistant", async ({
  page,
}) => {
  const errors = collectPageErrors(page);
  await login(page);
  await openDashboard(page);

  const card = page.locator("floppy-upcoming-card").first();
  await expect(card.locator(".title")).toHaveText("Upcoming TV");
  await expect(card.locator(".ep-title")).toHaveCount(3);
  await expect(card.locator(".ep-title").filter({ hasText: "Chicago Med" })).toBeVisible();
  await expect(card.locator(".ep-title").filter({ hasText: "The Gilded Age" })).toBeVisible();
  await expect(card.locator(".ep-title").filter({ hasText: "Jeopardy!" })).toBeVisible();
  expect(errors).toEqual([]);
});

test("library and history cards render in Home Assistant", async ({ page }) => {
  await login(page);
  await openDashboard(page);

  const library = page.locator("floppy-library-card").first();
  await expect(library.locator(".title")).toHaveText("Tracked movies");
  await expect(library.locator(".item-title").filter({ hasText: "The Matrix" })).toBeVisible();

  const history = page.locator("floppy-history-card").first();
  await expect(history.locator(".row-title").filter({ hasText: "Jeopardy!" })).toBeVisible();
  await history.getByRole("button", { name: "Movies" }).click();
  await expect(history.locator(".row-title")).toHaveCount(1);
  await expect(history.locator(".row-title")).toHaveText("The Matrix");
});

test("card filters, layout switch and details dialog work in Home Assistant", async ({
  page,
}) => {
  await login(page);
  await openDashboard(page);
  const card = page.locator("floppy-upcoming-card").first();

  await card.getByRole("button", { name: "In progress" }).click();
  await expect(card.locator(".ep-title")).toHaveCount(1);
  await expect(card.locator(".ep-title")).toHaveText("Chicago Med");

  await card.getByRole("button", { name: "All", exact: true }).first().click();
  await card.getByRole("button", { name: "Flat list" }).click();
  await expect(card.locator(".list")).toBeVisible();
  await expect(card.locator(".ep-title")).toHaveCount(3);

  await card.locator(".row .ep-meta").first().click();
  const dialog = page.locator("ha-dialog").last();
  await expect(dialog.locator(".dialog-title")).toBeVisible();
  await expect(dialog.locator(".dialog-meta")).toBeVisible();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toBeHidden();
});

test("config entry and entity states are visible in Home Assistant", async ({
  page,
  request,
}) => {
  await login(page);
  await page.goto("/config/integrations/integration/floppy");
  await expect(page.getByText("Floppy").first()).toBeVisible();

  const token = readFileSync(TOKEN_FILE, "utf8").trim();
  const response = await request.get("/api/states", {
    headers: { authorization: `Bearer ${token}` },
  });
  expect(response.ok()).toBeTruthy();
  const ids = (await response.json()).map((state) => state.entity_id);
  expect(ids).toContain("calendar.floppy_calendar");
  expect(ids).toContain("sensor.floppy_upcoming_episodes");
  expect(ids).toContain("sensor.floppy_next_episode");
  expect(ids).toContain("sensor.floppy_next_movie");
  expect(ids).toContain("sensor.floppy_movie_library");
  expect(ids).toContain("sensor.floppy_recent_history");
  expect(ids).toContain("media_player.floppy_now_playing");
});

test("calendar and write services work through the real Home Assistant APIs", async ({
  request,
}) => {
  const token = readFileSync(TOKEN_FILE, "utf8").trim();
  const headers = { authorization: `Bearer ${token}` };

  const start = new Date(Date.now() - 86_400_000).toISOString();
  const end = new Date(Date.now() + 7 * 86_400_000).toISOString();
  const calendar = await request.get(
    `/api/calendars/calendar.floppy_calendar?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`,
    { headers }
  );
  expect(calendar.ok()).toBeTruthy();
  const events = await calendar.json();
  expect(events.some((event) => event.summary.includes("Chicago Med"))).toBe(true);

  await request.post(`${MOCK_URL}/__reset`);
  const service = await request.post("/api/services/floppy/watch_episode", {
    headers,
    data: { media_id: "2912", season: 43, episode: 57 },
  });
  expect(service.ok()).toBeTruthy();

  const recorded = await request.get(`${MOCK_URL}/__requests`);
  const requests = await recorded.json();
  const watch = requests.find(
    (entry) => entry.method === "POST" && entry.path.includes("/episodes/57/watch/")
  );
  expect(watch).toBeTruthy();
  expect(watch.authenticated).toBe(true);
});
