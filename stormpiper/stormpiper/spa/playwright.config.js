import { defineConfig } from "@playwright/test";

// The browser smoke test in e2e/. `make smoke`, run from the repository root, seeds
// the test database, starts the app and runs this in the `smoke` image.
export default defineConfig({
  testDir: "e2e",
  reporter: "list",
  timeout: 60_000,
  use: {
    baseURL: "http://localhost",
    viewport: { width: 1440, height: 900 },
    // The container has no GPU. These let Chromium draw the map in software.
    launchOptions: {
      args: ["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
    },
  },
});
