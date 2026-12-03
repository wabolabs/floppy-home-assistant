import { test, expect } from "@playwright/test";

function collectErrors(page) {
  const errors = [];
  page.on("pageerror", (error) => errors.push(`pageerror: ${error.message}`));
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(`console: ${message.text()}`);
  });
  return errors;
}

test("renders grouped upcoming episodes without browser errors", async ({ page }) => {
  const errors = collectErrors(page);
  await page.goto("/");
  const card = page.locator("floppy-upcoming-card");
  await expect(card).toBeVisible();
  await expect(card.locator(".title")).toHaveText("Upcoming TV");
  await expect(card.locator(".ep-title").filter({ hasText: "Chicago Med" })).toBeVisible();
  await expect(card.locator(".ep-title").filter({ hasText: "The Gilded Age" })).toBeVisible();
  await expect(card.locator(".day-head")).toHaveCount(3);
  await expect(card.locator(".footnote")).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("filter mode switches to the matching Floppy sensor", async ({ page }) => {
  await page.goto("/");
  const card = page.locator("floppy-upcoming-card");
  await card.getByRole("button", { name: "In progress" }).click();
  await expect(card.locator(".ep-title")).toHaveCount(1);
  await expect(card.locator(".ep-title")).toHaveText("Chicago Med");
});

test("layout control switches from grouped to flat list", async ({ page }) => {
  await page.goto("/");
  const card = page.locator("floppy-upcoming-card");
  await card.getByRole("button", { name: "Flat list" }).click();
  await expect(card.locator(".list")).toBeVisible();
  await expect(card.locator(".grid")).toHaveCount(0);
  await expect(card.locator(".ep-title")).toHaveCount(4);
});

test("empty filter renders its empty state", async ({ page }) => {
  await page.goto("/");
  const card = page.locator("floppy-upcoming-card");
  await card.getByRole("button", { name: "Planning" }).click();
  await expect(card.locator(".ep-title")).toHaveCount(1);
  await page.evaluate(() => {
    const card = document.getElementById("card");
    card.hass = {
      ...card.hass,
      states: {
        ...card.hass.states,
        "sensor.floppy_upcoming_planning": {
          state: "0",
          attributes: { results: [], source: "live", connection_status: "online" },
        },
      },
    };
    card.requestUpdate();
  });
  await expect(card.locator(".empty")).toBeVisible();
});

test("library card renders movies with progress", async ({ page }) => {
  const errors = collectErrors(page);
  await page.goto("/");
  const card = page.locator("floppy-library-card");
  await expect(card.locator(".title")).toHaveText("Tracked movies");
  await expect(card.locator(".item-title")).toHaveCount(2);
  await expect(card.locator(".item-title").filter({ hasText: "The Matrix" })).toBeVisible();
  await expect(card.locator(".item-sub").filter({ hasText: "35%" })).toBeVisible();
  expect(errors).toEqual([]);
});

test("history card filters by media type", async ({ page }) => {
  await page.goto("/");
  const card = page.locator("floppy-history-card");
  await expect(card.locator(".row-title")).toHaveCount(3);
  await card.getByRole("button", { name: "Movies" }).click();
  await expect(card.locator(".row-title")).toHaveCount(1);
  await expect(card.locator(".row-title")).toHaveText("The Matrix");
  await card.getByRole("button", { name: "TV" }).click();
  await expect(card.locator(".row-title")).toHaveText("Chicago Med");
  await card.getByRole("button", { name: "Podcasts" }).click();
  await expect(card.locator(".row-title")).toHaveText("The Daily");
});
