/**
 * Complete Home Assistant onboarding and add the Floppy config entry.
 *
 * Runs once inside the Playwright container before the browser tests. The
 * browser tests log in through the real frontend, so no token is shared with
 * them except for optional API assertions.
 */
import { writeFile } from "node:fs/promises";

const HA = (process.env.HA_URL || "http://ha:8123").replace(/\/$/, "");
const MOCK = (process.env.MOCK_URL || "http://mock:8787").replace(/\/$/, "");
const API_KEY = process.env.FLOPPY_API_KEY || "e2e-api-key";
const USERNAME = process.env.HA_USERNAME || "e2e";
const PASSWORD = process.env.HA_PASSWORD || "floppy-e2e-password";
const TOKEN_FILE = process.env.HA_TOKEN_FILE || "/work/.ha-token";
const STORAGE_STATE = process.env.HA_STORAGE_STATE || "/work/.ha-storage.json";

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function request(path, { method = "GET", token, body, form, allowError = false } = {}) {
  const headers = { accept: "application/json" };
  if (token) headers.authorization = `Bearer ${token}`;
  let payload;
  if (form) {
    headers["content-type"] = "application/x-www-form-urlencoded";
    payload = new URLSearchParams(form);
  } else if (body !== undefined) {
    headers["content-type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const response = await fetch(`${HA}${path}`, { method, headers, body: payload });
  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!response.ok && !allowError) {
    throw new Error(`${method} ${path} -> ${response.status}: ${text.slice(0, 500)}`);
  }
  return { status: response.status, data };
}

async function waitFor(label, fn, timeoutMs = 240_000, intervalMs = 2_000) {
  const deadline = Date.now() + timeoutMs;
  let lastError;
  while (Date.now() < deadline) {
    try {
      const value = await fn();
      if (value) return value;
    } catch (error) {
      lastError = error;
    }
    await sleep(intervalMs);
  }
  throw new Error(`Timed out waiting for ${label}: ${lastError?.message || "no result"}`);
}

async function main() {
  console.log(`Waiting for Home Assistant at ${HA}`);
  await waitFor("onboarding API", async () => {
    const { status } = await request("/api/onboarding", { allowError: true });
    return status === 200;
  });

  const status = (await request("/api/onboarding")).data;
  const done = Object.fromEntries(status.map((step) => [step.step, step.done]));
  console.log("Onboarding steps:", done);

  let token;
  let refreshToken;
  if (!done.user) {
    const { data } = await request("/api/onboarding/users", {
      method: "POST",
      body: {
        client_id: `${HA}/`,
        name: "Floppy E2E",
        username: USERNAME,
        password: PASSWORD,
        language: "en",
      },
    });
    const auth = await request("/auth/token", {
      method: "POST",
      form: {
        grant_type: "authorization_code",
        code: data.auth_code,
        client_id: `${HA}/`,
      },
    });
    token = auth.data.access_token;
    refreshToken = auth.data.refresh_token;
  }

  if (!token) {
    throw new Error("Onboarding already completed but no token is available");
  }

  for (const [path, body] of [
    ["/api/onboarding/core_config", {}],
    ["/api/onboarding/analytics", {}],
    [
      "/api/onboarding/integration",
      { client_id: `${HA}/`, redirect_uri: `${HA}/?auth_callback=1` },
    ],
  ]) {
    const result = await request(path, { method: "POST", token, body, allowError: true });
    if (![200, 403].includes(result.status)) {
      throw new Error(`Onboarding step ${path} failed: ${JSON.stringify(result.data)}`);
    }
  }

  const states = await request("/api/states", { token });
  const existing = states.data.find(
    (state) => state.entity_id === "sensor.floppy_upcoming_episodes"
  );
  if (!existing) {
    const flow = await request("/api/config/config_entries/flow", {
      method: "POST",
      token,
      body: { handler: "floppy" },
    });
    if (flow.data.type !== "form") {
      throw new Error(`Unexpected Floppy flow: ${JSON.stringify(flow.data)}`);
    }
    const result = await request(
      `/api/config/config_entries/flow/${flow.data.flow_id}`,
      {
        method: "POST",
        token,
        body: { url: MOCK, api_key: API_KEY, scan_interval: 30 },
      }
    );
    if (result.data.type !== "create_entry") {
      throw new Error(`Could not create Floppy entry: ${JSON.stringify(result.data)}`);
    }
  }

  const state = await waitFor("Floppy entities", async () => {
    const response = await request("/api/states/sensor.floppy_upcoming_episodes", {
      token,
      allowError: true,
    });
    if (response.status !== 200) return false;
    if (["unknown", "unavailable"].includes(response.data.state)) return false;
    return response.data;
  });
  console.log(
    `Floppy ready: ${state.state} upcoming episodes (${state.attributes.source})`
  );

  await writeFile(TOKEN_FILE, token, { mode: 0o600 });
  const storage = {
    cookies: [],
    origins: [
      {
        origin: HA,
        localStorage: [
          {
            name: "hassTokens",
            value: JSON.stringify({
              access_token: token,
              refresh_token: refreshToken || "",
              token_type: "Bearer",
              expires_in: 1800,
              hassUrl: HA,
            }),
          },
        ],
      },
    ],
  };
  await writeFile(STORAGE_STATE, JSON.stringify(storage), { mode: 0o600 });
  console.log(`Wrote access token to ${TOKEN_FILE}`);
  console.log(`Wrote browser storage state to ${STORAGE_STATE}`);
}

main().catch((error) => {
  console.error(error.stack || error);
  process.exit(1);
});
