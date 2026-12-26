import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // There is no sign-in yet, so the app is only served to this computer.
  server: { host: "127.0.0.1", port: 5173 },
  test: { environment: "jsdom" },
});
