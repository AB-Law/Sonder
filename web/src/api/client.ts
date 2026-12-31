/** The only way the app calls the API. Screens import from here. */
import { client } from "./generated/client.gen";
import { keepToOneAccount } from "./sameAccount";

// The development server passes /api on to the backend (see vite.config.ts).
client.setConfig({ baseUrl: "/api" });
keepToOneAccount();

export * from "./generated";
