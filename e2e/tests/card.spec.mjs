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
  await expect(page.locator("floppy-upcoming-card")).toBeVisible();
  await expect(page.locator(".title")).toHaveText("Upcoming TV");
  await expect(page.locator(".ep-title").filter({ hasText: "Chicago Med" })).toBeVisible();
  await expect(page.locator(".ep-title").filter({ hasText: "The Gilded Age" })).toBeVisible();
  await expect(page.locator(".day-head")).toHaveCount(3);
  await expect(page.locator(".footnote")).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("filter mode switches to the matching Floppy sensor", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "In progress" }).click();
  await expect(page.locator(".ep-title")).toHaveCount(1);
  await expect(page.locator(".ep-title")).toHaveText("Chicago Med");
});

test("layout control switches from grouped to flat list", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Flat list" }).click();
  await expect(page.locator(".list")).toBeVisible();
  await expect(page.locator(".grid")).toHaveCount(0);
  await expect(page.locator(".ep-title")).toHaveCount(4);
});

test("empty filter renders its empty state", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Planning" }).click();
  await expect(page.locator(".ep-title")).toHaveCount(1);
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
  await expect(page.locator(".empty")).toBeVisible();
});
