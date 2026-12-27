import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Each person runs their own copy, so it is only served to this computer.
  server: {
    host: "127.0.0.1",
    port: 5173,
    // The browser calls /api on the app's own address, so no CORS is needed.
    proxy: {
      "/api": {
        // The browser tests point this at an API of their own.
        target: process.env.SONDER_API_URL ?? "http://127.0.0.1:8000",
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
  // Files ending .spec.ts in e2e/ belong to Playwright, not to Vitest.
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"],
    setupFiles: ["src/test/browser.ts"],
  },
});
