import { defineConfig, devices } from "@playwright/test";

const baseURL = process.env.HA_URL || "http://127.0.0.1:8123";
const artifacts =
  process.env.PLAYWRIGHT_ARTIFACTS ||
  new URL("./artifacts", import.meta.url).pathname;

export default defineConfig({
  testDir: "./tests",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: 1,
  reporter: [
    ["list"],
    ["html", { outputFolder: `${artifacts}/report`, open: "never" }],
  ],
  outputDir: `${artifacts}/test-results`,
  use: {
    baseURL,
    storageState: process.env.HA_STORAGE_STATE || "/work/.ha-storage.json",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    ...devices["Desktop Chrome"],
  },
});
