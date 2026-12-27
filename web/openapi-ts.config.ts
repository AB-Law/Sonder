import { defineConfig } from "@hey-api/openapi-ts";

// `npm run client` runs this. The folder it writes is not saved in git.
export default defineConfig({
  input: "node_modules/.cache/openapi.json",
  output: {
    path: "src/api/generated",
    // The library's own code does not compile with exactOptionalPropertyTypes.
    // This skips errors inside the generated files. Code that uses their types
    // is still checked in full.
    header: ["// @ts-nocheck", "// Made by `npm run client`. Do not edit."],
  },
  plugins: [
    // Without baseUrl: false, the input's folder name ends up in the client.
    { name: "@hey-api/client-fetch", baseUrl: false },
    "@hey-api/typescript",
    "@hey-api/sdk",
  ],
});
