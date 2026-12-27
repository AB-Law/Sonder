import { defineConfig, devices } from "@playwright/test";

const WEB_URL = "http://127.0.0.1:5173";
const API_URL = "http://127.0.0.1:8000";
const onCi = process.env.CI !== undefined;

export default defineConfig({
  testDir: "e2e",
  // A test.only left in by mistake would silently skip every other test.
  forbidOnly: onCi,
  reporter: [["list"], ["html", { open: "never" }]],
  use: { baseURL: WEB_URL, trace: "retain-on-failure" },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  // Playwright starts both programs, waits until each answers, then stops them.
  webServer: [
    {
      command:
        "uv run --frozen uvicorn --factory sonder.api.app:create_app --port 8000",
      cwd: "../server",
      // "ready" answers only when the API can also reach the database.
      url: `${API_URL}/health/ready`,
      reuseExistingServer: !onCi,
    },
    {
      command: "npm run dev -- --strictPort",
      url: WEB_URL,
      reuseExistingServer: !onCi,
    },
  ],
});
