import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vitest/config";

const testSetup = fileURLToPath(new URL("../tests/frontend/setup.ts", import.meta.url));
const testingLibraries = fileURLToPath(
  new URL("./node_modules/@testing-library/", import.meta.url),
).replaceAll("\\", "/");
const installedModules = fileURLToPath(new URL("./node_modules/", import.meta.url)).replaceAll(
  "\\",
  "/",
);

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: {
    alias: [
      { find: /^@testing-library\/(.*)$/, replacement: `${testingLibraries}$1` },
      { find: /^react\/(.*)$/, replacement: `${installedModules}react/$1` },
      { find: /^react$/, replacement: `${installedModules}react` },
      { find: /^react-dom\/(.*)$/, replacement: `${installedModules}react-dom/$1` },
      { find: /^react-dom$/, replacement: `${installedModules}react-dom` },
    ],
  },
  server: {
    fs: {
      allow: [".."],
    },
  },
  test: {
    environment: "jsdom",
    environmentOptions: {
      jsdom: {
        url: "http://localhost/",
      },
    },
    include: ["../tests/frontend/**/*.test.{ts,tsx}"],
    setupFiles: [testSetup],
  },
});
