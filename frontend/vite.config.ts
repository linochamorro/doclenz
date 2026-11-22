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
    // El arranque local documentado sirve la UI en 5173 y la API en 8000.
    // Sin este proxy, /api/v1/* devuelve el index.html de Vite y la app no
    // puede hablar con el backend real.
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: false,
      },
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
