import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import nodePolyfills from "rollup-plugin-polyfill-node";
import analyze from "rollup-plugin-analyzer";

export default defineConfig({
  plugins: [react()],
  root: "src",
  build: {
    outDir: "../build",
    emptyOutDir: true,
    rollupOptions: {
      plugins: [
        // Enable rollup polyfills plugin
        // used during production bundling
        nodePolyfills({ include: null }),
        analyze({ limit: 20 }),
      ],
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./setupTests.js"],
    restoreMocks: true,
    unstubGlobals: true,
    // A test that ends without making an assertion fails.
    expect: { requireAssertions: true },
    coverage: {
      // Every source file counts, whether a test loads it or not. Vitest always
      // leaves out the test files and the setup file, so the rule for tests/ is
      // for the code the tests share.
      include: ["**/*.{js,jsx,ts,tsx}"],
      reporter: ["text"],
      thresholds: { statements: 27, "tests/**": { 100: true } },
    },
  },
  // resolve: {
  //   alias: {
  //     "./runtimeConfig": "./runtimeConfig.browser",
  //   },
  // },
});
