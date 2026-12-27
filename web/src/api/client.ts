/** The only way the app calls the API. Screens import from here. */
import { client } from "./generated/client.gen";

// The development server passes /api on to the backend (see vite.config.ts).
client.setConfig({ baseUrl: "/api" });

export * from "./generated";
