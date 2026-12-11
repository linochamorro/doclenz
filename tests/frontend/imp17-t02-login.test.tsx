/**
 * IMP17-T02 · Designer — `CA-01`/`CA-02`: Login en una sola pantalla con copy claro.
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - el copy ES/EN es el del paquete, sin la palabra «buscables» y sin viñetas
 *   largas que empujen el alto;
 * - la vista se centra verticalmente en el alto entre topbar y footer;
 * - el hero se acota con `clamp(190px, 34vh, 290px)` y `object-fit: contain`;
 * - el hero conserva la imagen y el respaldo SVG, y la tarjeta sigue operativa.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const mocks = vi.hoisted(() => ({
  login: vi.fn(),
  logout: vi.fn(),
}));

vi.mock(import("../../frontend/src/features/auth/AuthProvider"), async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../../frontend/src/features/auth/AuthProvider")
  >();
  return {
    ...actual,
    useAuth: () => ({
      user: null,
      isAuthenticated: false,
      isLoading: false,
      login: mocks.login,
      logout: mocks.logout,
    }),
  };
});

import { LoginView } from "../../frontend/src/features/auth/LoginView";

const ES = {
  eyebrow: "COMPROBANTES SUNAT · BOLETAS Y FACTURAS",
  title: "Organiza tus boletas y facturas en segundos.",
  summary:
    "Extrae datos con OCR local, revisa lotes, encuentra comprobantes al instante y exporta a Excel — todo sin salir de tu equipo.",
};

const EN = {
  eyebrow: "SUNAT RECEIPTS · INVOICES & SALES RECEIPTS",
  title: "Organize your receipts and invoices in seconds.",
  summary:
    "Extract data with local OCR, review batches, find records instantly, and export to Excel — 100% on your machine.",
};

function renderLogin() {
  return render(
    <I18nProvider>
      <LoginView />
    </I18nProvider>,
  );
}

function readStyles(): string {
  return readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
}

/** Extrae el bloque `@media` indicado contando llaves anidadas. */
function mediaBlock(css: string, query: string, needle?: string): string {
  let start = css.indexOf(query);
  expect(start).toBeGreaterThanOrEqual(0);
  while (start !== -1) {
    let depth = 0;
    for (let index = css.indexOf("{", start); index < css.length; index += 1) {
      if (css[index] === "{") {
        depth += 1;
      } else if (css[index] === "}") {
        depth -= 1;
        if (depth === 0) {
          const block = css.slice(start, index + 1);
          if (needle === undefined || block.includes(needle)) {
            return block;
          }
          start = css.indexOf(query, index);
          break;
        }
      }
    }
    if (start === -1) {
      break;
    }
  }
  throw new Error(`Bloque sin cerrar: ${query}`);
}

function ruleFor(css: string, selector: string): string {
  const start = css.indexOf(`${selector} {`);
  expect(start).toBeGreaterThanOrEqual(0);
  const end = css.indexOf("}", start);
  return css.slice(start, end + 1);
}

function loginCssBlock(): string {
  const css = readStyles();
  const start = css.indexOf(".login-split");
  expect(start).toBeGreaterThanOrEqual(0);
  return css.slice(start, start + 5200);
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.login.mockReset();
  mocks.logout.mockReset();
});

describe("IMP17-T02 · CA-02 · copy breve y natural del Login (ES)", () => {
  it("1. muestra el eyebrow, el titular y el subtítulo exactos del paquete", () => {
    renderLogin();

    expect(screen.getByText(ES.eyebrow)).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(ES.title);
    expect(screen.getByText(ES.summary)).toBeInTheDocument();
  });

  it("2. retira «buscables» y las viñetas largas del hero", () => {
    renderLogin();

    const text = screen.getByTestId("login-hero").textContent ?? "";
    expect(text.toLowerCase()).not.toContain("buscables");
    expect(text.toLowerCase()).not.toContain("searchable");
    expect(screen.queryAllByTestId("login-hero-point")).toHaveLength(0);
    expect(screen.getByTestId("login-hero").querySelector("ul")).toBeNull();
  });

  it("3. la tarjeta «Iniciar sesión» conserva su formulario y validación", async () => {
    const user = userEvent.setup();
    renderLogin();

    expect(screen.getByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(screen.getByLabelText("Usuario")).toBeInTheDocument();
    expect(screen.getByLabelText("Contraseña")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(screen.getByRole("alert")).toHaveTextContent("Introduce usuario y contraseña.");
    expect(mocks.login).not.toHaveBeenCalled();
  });

  it("4. el hero mantiene la imagen con su respaldo SVG", () => {
    renderLogin();

    expect(screen.getByTestId("login-hero-image")).toHaveAttribute("src", "/login-hero.png");
    expect(screen.getByTestId("login-hero-fallback")).toBeInTheDocument();

    fireEvent.error(screen.getByTestId("login-hero-image"));

    expect(screen.queryByTestId("login-hero-image")).toBeNull();
    expect(screen.getByTestId("login-hero-fallback")).toBeInTheDocument();
  });
});

describe("IMP17-T02 · CA-02 · copy breve y natural del Login (EN)", () => {
  it("5. paridad ES/EN del eyebrow, titular y subtítulo", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderLogin();

    expect(screen.getByText(EN.eyebrow)).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(EN.title);
    expect(screen.getByText(EN.summary)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.queryAllByTestId("login-hero-point")).toHaveLength(0);
  });
});

describe("IMP17-T02 · CA-01 · Login en una pantalla centrada", () => {
  it("6. centra la vista en el alto entre topbar y footer", () => {
    const css = readStyles();
    const rule = ruleFor(css, ".main-content-login");
    const desktop = mediaBlock(css, "@media (min-width: 960px)", ".main-content-login");

    expect(rule).toMatch(/display: flex/);
    expect(rule).toMatch(/flex-direction: column/);
    expect(rule).toMatch(/padding: 16px/);
    // `.main-content` es `flex: 1`: ocupa el alto restante entre topbar y footer.
    expect(ruleFor(css, ".main-content")).toMatch(/flex: 1/);
    expect(ruleFor(css, ".shell-body")).toMatch(/flex: 1/);
    expect(desktop).toMatch(/\.main-content-login \{\s*justify-content: center;/);
    expect(ruleFor(css, ".login-view")).toMatch(/width: 100%/);
  });

  it("7. acota el hero con clamp(190px, 34vh, 290px) y object-fit contain", () => {
    const block = loginCssBlock();

    expect(block).toMatch(/max-height: clamp\(190px, 34vh, 290px\)/);
    expect(block).toMatch(/object-fit: contain/);
    expect(block).not.toMatch(/object-fit: cover/);
    // El modo escritorio no puede anular la cota del hero.
    const desktop = mediaBlock(readStyles(), "@media (min-width: 960px)");
    expect(desktop).not.toMatch(/max-height: none/);
  });

  it("8. conserva 2 columnas ≥960 px, 1 columna móvil y 0 gradientes", () => {
    const block = loginCssBlock();
    const css = readStyles();

    expect(css).toMatch(/@media \(min-width: 960px\)/);
    expect(mediaBlock(css, "@media (min-width: 960px)")).toMatch(
      /grid-template-columns: repeat\(2, minmax\(0, 1fr\)\)/,
    );
    expect(block).toMatch(/grid-template-columns: minmax\(0, 1fr\)/);
    expect(block).not.toMatch(/gradient\(/i);
    expect(block).toMatch(/overflow: hidden/);
    // Sin alturas fijas que fuercen scroll vertical a 1366×768.
    expect(block).not.toMatch(/min-height: min\(560px/);
  });
});
