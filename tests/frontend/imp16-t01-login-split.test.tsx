/**
 * IMP16-T01 · Designer — `CA-01` Login en 2 columnas con hero visual.
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - en escritorio el login se divide en un panel visual y la tarjeta de acceso;
 * - el hero carga `/login-hero.png` y cae a una ilustración SVG si el recurso
 *   falta o falla (`naturalWidth === 0`), sin dejar nunca una imagen rota;
 * - el titular y el resumen ES/EN del paquete están presentes con 3 puntos;
 * - la tarjeta conserva su formulario, validación y accesibilidad;
 * - la hoja de estilos declara dos columnas desde 960 px y una columna sin
 *   desbordes en móvil, sin gradientes.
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

/** Extrae el bloque CSS del login para inspeccionarlo sin depender del resto. */
function loginCssBlock(): string {
  const css = readStyles();
  const start = css.indexOf(".login-split");
  expect(start).toBeGreaterThanOrEqual(0);
  return css.slice(start, start + 6000);
}

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.login.mockReset();
  mocks.logout.mockReset();
});

describe("IMP16-T01 · CA-01 · Login dividido (ES)", () => {
  it("1. muestra el hero, el titular de impacto y el copy vigente (IMP17-T02)", () => {
    renderLogin();

    const hero = screen.getByTestId("login-hero");
    expect(hero).toHaveAttribute("data-hero-state", "fallback");
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Organiza tus boletas y facturas en segundos.",
    );
    expect(
      screen.getByText(
        "Extrae datos con OCR local, revisa lotes, encuentra comprobantes al instante y exporta a Excel — todo sin salir de tu equipo.",
      ),
    ).toBeInTheDocument();
    // IMP17-T02 (`CA-02`): las viñetas largas se retiran del hero.
    expect(screen.queryAllByTestId("login-hero-point")).toHaveLength(0);
  });

  it("2. conserva la tarjeta «Iniciar sesión» con su formulario y validación", async () => {
    const user = userEvent.setup();
    renderLogin();

    expect(screen.getByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(screen.getByLabelText("Usuario")).toBeInTheDocument();
    expect(screen.getByLabelText("Contraseña")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(screen.getByRole("alert")).toHaveTextContent("Introduce usuario y contraseña.");
    expect(mocks.login).not.toHaveBeenCalled();
  });

  it("3. intenta cargar /login-hero.png antes de usar la ilustración", () => {
    renderLogin();

    const image = screen.getByTestId("login-hero-image") as HTMLImageElement;
    expect(image).toHaveAttribute("src", "/login-hero.png");
    // El SVG de respaldo ya está debajo mientras la imagen carga.
    expect(screen.getByTestId("login-hero-fallback")).toBeInTheDocument();
  });

  it("4. si el recurso falta o falla, retira la imagen rota y deja el SVG", () => {
    renderLogin();

    fireEvent.error(screen.getByTestId("login-hero-image"));

    expect(screen.queryByTestId("login-hero-image")).toBeNull();
    expect(screen.getByTestId("login-hero-fallback")).toBeInTheDocument();
    expect(screen.getByTestId("login-hero")).toHaveAttribute("data-hero-state", "fallback");
  });

  it("5. con una imagen real (`naturalWidth > 0`) el hero pasa a modo imagen", () => {
    renderLogin();

    const image = screen.getByTestId("login-hero-image") as HTMLImageElement;
    Object.defineProperty(image, "naturalWidth", { configurable: true, value: 1200 });
    fireEvent.load(image);

    expect(screen.getByTestId("login-hero")).toHaveAttribute("data-hero-state", "image");
    expect(screen.getByTestId("login-hero-image")).toHaveAttribute("src", "/login-hero.png");
  });

  it("6. una imagen que carga sin dimensiones nunca se muestra", () => {
    renderLogin();

    const image = screen.getByTestId("login-hero-image") as HTMLImageElement;
    Object.defineProperty(image, "naturalWidth", { configurable: true, value: 0 });
    fireEvent.load(image);

    expect(screen.queryByTestId("login-hero-image")).toBeNull();
    expect(screen.getByTestId("login-hero")).toHaveAttribute("data-hero-state", "fallback");
  });

  it("7. la hoja de estilos declara 2 columnas ≥960 px, 1 columna móvil y 0 gradientes", () => {
    const block = loginCssBlock();
    const css = readStyles();

    expect(css).toMatch(/@media \(min-width: 960px\)/);
    expect(block).toMatch(/grid-template-columns: repeat\(2, minmax\(0, 1fr\)\)/);
    expect(block).toMatch(/grid-template-columns: minmax\(0, 1fr\)/);
    expect(block).not.toMatch(/gradient\(/i);
    // Sin overflow horizontal en móvil: el hero recorta su propia imagen.
    expect(block).toMatch(/overflow: hidden/);
  });
});

describe("IMP16-T01 · CA-01 · Login dividido (EN)", () => {
  it("8. paridad ES/EN del titular, resumen y tarjeta", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderLogin();

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Organize your receipts and invoices in seconds.",
    );
    expect(
      screen.getByText(
        "Extract data with local OCR, review batches, find records instantly, and export to Excel — 100% on your machine.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
    // IMP17-T02 (`CA-02`): sin viñetas largas tampoco en inglés.
    expect(screen.queryAllByTestId("login-hero-point")).toHaveLength(0);
  });
});
