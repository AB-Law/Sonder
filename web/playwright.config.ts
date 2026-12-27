import { defineConfig, devices } from "@playwright/test";

// Not the ports of `make api` and `npm run dev`, so a test run never reaches them
// or your database.
const WEB_URL = "http://127.0.0.1:5174";
const API_URL = "http://127.0.0.1:8100";
const onCi = process.env.CI !== undefined;

export default defineConfig({
  testDir: "e2e",
  // A test.only left in by mistake would silently skip every other test.
  forbidOnly: onCi,
  // The tests share one database and its one account, so they take turns, in
  // file name order: account.spec.ts creates the account.
  workers: 1,
  reporter: [["list"], ["html", { open: "never" }]],
  use: { baseURL: WEB_URL, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // Playwright starts both programs, waits until each answers, then stops them.
  webServer: [
    {
      // Starts on an empty database each time: see server/tests/e2e_api.py.
      command: "uv run --frozen python -m tests.e2e_api",
      cwd: "../server",
      // "ready" answers only when the API can also reach the database.
      url: `${API_URL}/health/ready`,
      reuseExistingServer: false,
    },
    {
      command: "npm run dev -- --strictPort --port 5174",
      env: { SONDER_API_URL: API_URL },
      url: WEB_URL,
      reuseExistingServer: false,
    },
  ],
});
