import { defineConfig } from "@hey-api/openapi-ts";

// `make client` runs this. CLIENT_OUT is not passed as --output, because that
// would replace the whole output setting below.
export default defineConfig({
  input: "node_modules/.cache/openapi.json",
  output: {
    path: process.env.CLIENT_OUT ?? "src/api/generated",
    // The library's own code does not compile with exactOptionalPropertyTypes.
    // This skips errors inside the generated files. Code that uses their types
    // is still checked in full.
    header: ["// @ts-nocheck", "// Made by `make client`. Do not edit."],
  },
  plugins: [
    // Without baseUrl: false, the input's folder name ends up in the client.
    { name: "@hey-api/client-fetch", baseUrl: false },
    "@hey-api/typescript",
    "@hey-api/sdk",
  ],
});
