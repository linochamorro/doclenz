/**
 * IMP23-T02 · Designer — `CA-04`: fallback de versión del Footer sincronizado
 * a `1.0.7` (desde `frontend/package.json`, sin `1.0.0` hardcodeado).
 *
 * RED → GREEN con datos sintéticos: con `/health` cargando o fallando el
 * Footer muestra `DocLenz v1.0.7` en ES y EN; se conservan los estilos de
 * Footer/Login (sin gradientes, sin alturas fijas que fuercen scroll).
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { act, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  AuthProvider: ({ children }: { children: ReactNode }) => children,
  useAuth: () => ({ user: null, isAuthenticated: false, isLoading: false, login: vi.fn(), logout: vi.fn() }),
}));

import { Footer } from "../../frontend/src/features/shell/Footer";

const packageJson = JSON.parse(
  readFileSync(join(process.cwd(), "package.json"), "utf8"),
) as { version: string };

const healthFetch = vi.fn();

function wrap(node: ReactNode) {
  return render(
    <QueryProvider retry={0}>
      <I18nProvider>
        <ThemeProvider>{node}</ThemeProvider>
      </I18nProvider>
    </QueryProvider>,
  );
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  window.localStorage.setItem("doclenz.theme", "light");
  healthFetch.mockReset();
  vi.stubGlobal("fetch", healthFetch);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP23-T02 · CA-04 · Footer fallback v1.0.7", () => {
  it("1. package.json está en 1.0.7 y Footer no tiene versiones viejas hardcodeadas", () => {
    expect(packageJson.version).toBe("1.0.7");
    const source = readFileSync(
      join(process.cwd(), "src", "features", "shell", "Footer.tsx"),
      "utf8",
    );
    expect(source).toContain('from "../../../package.json"');
    expect(source).not.toMatch(/["'`]1\.0\.(?:0|1|2|5|6)["'`]/);
  });

  it("2. con /health cargando muestra DocLenz v1.0.7 (fallback ES)", () => {
    healthFetch.mockImplementation(() => new Promise(() => undefined));
    wrap(<Footer />);

    const version = screen.getByTestId("footer-version");
    expect(packageJson.version).toBe("1.0.7");
    expect(version).toHaveTextContent("DocLenz v1.0.7");
    expect(version).toHaveAttribute("aria-label", "Versión de DocLenz: v1.0.7");
    expect(version.textContent).not.toContain("undefined");
    expect(version.textContent).not.toContain("v1.0.0");
  });

  it("3. si /health falla mantiene DocLenz v1.0.7 y el selector ES/EN sigue usable", async () => {
    healthFetch.mockRejectedValue(new Error("sin red"));
    wrap(<Footer />);

    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    const version = screen.getByTestId("footer-version");
    expect(version).toHaveTextContent("DocLenz v1.0.7");
    expect(version.textContent).not.toMatch(/undefined|v—|v1\.0\.0/);
    expect(screen.getByRole("group", { name: "Idioma" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "English" })).toBeEnabled();
  });

  it("4. en inglés el fallback y su etiqueta accesible usan v1.0.7", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const user = userEvent.setup();
    healthFetch.mockImplementation(() => new Promise(() => undefined));
    wrap(<Footer />);

    const footer = screen.getByRole("contentinfo", { name: "Footer" });
    const version = within(footer).getByTestId("footer-version");
    expect(version).toHaveTextContent("DocLenz v1.0.7");
    expect(version).toHaveAttribute("aria-label", "DocLenz version: v1.0.7");
    await user.click(within(footer).getByRole("button", { name: "Español" }));
    expect(screen.getByTestId("footer-version")).toHaveTextContent("DocLenz v1.0.7");
    expect(document.documentElement).toHaveAttribute("lang", "es");
  });

  it("5. estilos del Footer/Login sin regresiones (0 gradientes, una pantalla, 360 px)", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);

    const footer = css.match(/\.footer\s*\{([\s\S]*?)\n\}/);
    expect(footer).not.toBeNull();
    expect(footer![1]).toMatch(/display:\s*flex/);
    expect(footer![1]).toMatch(/flex-wrap:\s*wrap/);
    expect(footer![1]).toMatch(/min-height:\s*48px/);

    const version = css.match(/\.footer-version\s*\{([\s\S]*?)\n\}/);
    expect(version).not.toBeNull();
    expect(version![1]).toMatch(/min-width:\s*0/);
    expect(version![1]).toMatch(/overflow-wrap:\s*anywhere/);

    // Login en una pantalla: contenedor flexible y sin alturas fijas del hero.
    const loginMain = css.match(/\.main-content-login\s*\{([\s\S]*?)\n\}/);
    expect(loginMain).not.toBeNull();
    expect(loginMain![1]).toMatch(/display:\s*flex/);
    expect(loginMain![1]).toMatch(/flex-direction:\s*column/);
    expect(css).toMatch(/\.main-content\s*\{[^}]*flex:\s*1/);
    expect(css).toMatch(/\.shell-body\s*\{[^}]*flex:\s*1/);

    const loginSplit = css.match(/\.login-split\s*\{([\s\S]*?)\n\}/);
    expect(loginSplit).not.toBeNull();
    expect(loginSplit![1]).toMatch(/grid-template-columns:\s*minmax\(0,\s*1fr\)/);
    expect(loginSplit![1]).not.toMatch(/gradient\(/i);

    const heroMedia = css.match(/\.login-hero-media\s*\{([\s\S]*?)\n\}/);
    expect(heroMedia).not.toBeNull();
    expect(heroMedia![1]).toMatch(/max-height:\s*clamp\(190px,\s*34vh,\s*290px\)/);
    expect(heroMedia![1]).toMatch(/overflow:\s*hidden/);
  });
});
