/**
 * IMP-T02 · CA-06 — Auth sin vista fantasma, /login dedicado, Topbar,
 * Footer, navegación e Inicio con resumen real.
 *
 * RED → GREEN → REFACTOR. Sin muletas: se comprueba el estado real del
 * AuthProvider, el DOM renderizado y la persistencia en localStorage.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../../frontend/src/App";
import { AuthProvider, useAuth } from "../../frontend/src/features/auth/AuthProvider";
import { RequireAuth } from "../../frontend/src/features/auth/RequireAuth";
import { Topbar } from "../../frontend/src/features/shell/Topbar";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { MemoryRouter } from "../../frontend/src/shared/routing/MemoryRouter";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";

interface TestUser {
  id: string;
  username: string;
  display_name: string;
  role: "admin" | "user";
  email: string | null;
  is_active: boolean;
  preferred_language: string;
  preferred_theme: string;
}

const admin: TestUser = {
  id: "u-admin",
  username: "admin",
  display_name: "Ana Admin",
  role: "admin",
  email: null,
  is_active: true,
  preferred_language: "es",
  preferred_theme: "light",
};

const regularUser: TestUser = {
  ...admin,
  id: "u-user",
  username: "luis",
  display_name: "Luis Usuario",
  role: "user",
};

const fullSummary = {
  total_count: 12,
  boleta_count: 7,
  factura_count: 5,
  totals_by_currency: [
    { currency: "PEN", total: "1234.50" },
    { currency: "USD", total: "80.00" },
  ],
  recent: [
    {
      id: "r1",
      document_id: "doc-1",
      receipt_type: "factura",
      receipt_number: "F001-00012345",
      issuer_name: "Proveedor S.A.C.",
      issuer_ruc: "20123456789",
      issue_date: "2026-11-20",
      total_amount: "123.50",
      currency: "PEN",
    },
  ],
  generated_at: "2026-11-23T10:00:00Z",
};

const emptySummary = {
  total_count: 0,
  boleta_count: 0,
  factura_count: 0,
  totals_by_currency: [],
  recent: [],
  generated_at: null,
};

const fetchMock = vi.fn();

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
    blob: async () => new Blob(),
    headers: new Headers(),
  });
}

function pendingResponse(): Promise<Response> {
  return new Promise<Response>(() => undefined);
}

/**
 * Enrutador mínimo de fetch: distingue /me, /summary y /logout. La sesión
 * vive en la cookie; `/me` es la única fuente de verdad y `logout` la revoca.
 */
function routeFetch(options: {
  user?: TestUser | null;
  summary?: unknown;
  meStatus?: number;
  mePending?: boolean;
  summaryPending?: boolean;
} = {}) {
  const state = { loggedIn: true };
  fetchMock.mockImplementation((input: unknown, init?: RequestInit) => {
    const url = String(input ?? "");
    const method = init?.method ?? "GET";
    if (method === "POST" && url.includes(endpoints.logout())) {
      state.loggedIn = false;
      return jsonResponse({});
    }
    if (url.includes(endpoints.me())) {
      if (options.mePending) {
        return pendingResponse();
      }
      if (options.meStatus && options.meStatus !== 200) {
        return jsonResponse({ error: { code: "unauthorized" } }, options.meStatus);
      }
      if (!state.loggedIn) {
        return jsonResponse({ error: { code: "unauthorized" } }, 401);
      }
      return jsonResponse(options.user ?? admin);
    }
    if (url.includes(endpoints.receiptsSummary())) {
      if (options.summaryPending) {
        return pendingResponse();
      }
      return jsonResponse(options.summary ?? emptySummary);
    }
    return jsonResponse({});
  });
}

function AuthState() {
  const { user, isAuthenticated, isLoading } = useAuth();
  return (
    <span data-testid="auth-state">
      {JSON.stringify({
        isAuthenticated,
        isLoading,
        user: user?.display_name ?? null,
      })}
    </span>
  );
}

/** Arnés con el AuthProvider REAL para inspeccionar su estado. */
function AuthHarness({ children }: { children?: ReactNode }) {
  return (
    <QueryProvider retry={0}>
      <I18nProvider>
        <AuthProvider>
          <ThemeProvider>
            <MemoryRouter>
              <AuthState />
              <RequireAuth>{children ?? <div>Área protegida</div>}</RequireAuth>
            </MemoryRouter>
          </ThemeProvider>
        </AuthProvider>
      </I18nProvider>
    </QueryProvider>
  );
}

/** Topbar aislado con el AuthProvider real (sin sidebar ni router de la App). */
function TopbarHarness() {
  return (
    <QueryProvider retry={0}>
      <I18nProvider>
        <AuthProvider>
          <ThemeProvider>
            <MemoryRouter>
              <button type="button">Fuera del menú</button>
              <Topbar menuOpen={false} onToggleMenu={() => undefined} />
            </MemoryRouter>
          </ThemeProvider>
        </AuthProvider>
      </I18nProvider>
    </QueryProvider>
  );
}

async function openUserMenu(user: ReturnType<typeof userEvent.setup>): Promise<HTMLElement> {
  const trigger = await screen.findByRole("button", { name: /Ana Admin|Luis Usuario/ });
  trigger.focus();
  await user.click(trigger);
  return trigger;
}

describe("IMP-T02 · CA-06 · Auth, login, header, footer, navegación e Inicio", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.localStorage.setItem("doclenz.locale", "es");
    window.history.pushState({}, "", "/");
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  /* ---------------------- AuthProvider / vista fantasma ---------------------- */

  it("1. con la cookie pendiente de resolver muestra isLoading=true, user=null y NO renderiza la vista protegida", async () => {
    routeFetch({ mePending: true });
    render(<AuthHarness />);

    const state = screen.getByTestId("auth-state");
    expect(state).toHaveTextContent('"isAuthenticated":false');
    expect(state).toHaveTextContent('"isLoading":true');
    expect(state).toHaveTextContent('"user":null');
    expect(screen.queryByText("Área protegida")).not.toBeInTheDocument();
  });

  it("2. tras resolver useMe con éxito muestra la vista protegida y el usuario", async () => {
    routeFetch({ user: admin });
    render(<AuthHarness />);

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"isLoading":false');
    });
    expect(screen.getByTestId("auth-state")).toHaveTextContent('"user":"Ana Admin"');
    expect(screen.getByText("Área protegida")).toBeInTheDocument();
  });

  it("3. ante 401 baja isAuthenticated y user sin dejar sesión local", async () => {
    routeFetch({ meStatus: 401 });
    render(<AuthHarness />);

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"isAuthenticated":false');
    });
    expect(screen.getByTestId("auth-state")).toHaveTextContent('"user":null');
    expect(screen.queryByText("Área protegida")).not.toBeInTheDocument();
    expect(window.localStorage.getItem("doclenz.session")).toBeNull();
  });

  it("4. ante un error de useMe distinto de 401 también limpia la sesión", async () => {
    routeFetch({ meStatus: 500 });
    render(<AuthHarness />);

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"isAuthenticated":false');
    });
    expect(screen.getByTestId("auth-state")).toHaveTextContent('"user":null');
  });

  /* ------------------------- /login sin sidebar ----------------------------- */

  it("5. sin sesión, '/' resuelve el 401 y redirige a /login sin Sidebar", async () => {
    routeFetch({ meStatus: 401 });
    window.history.pushState({}, "", "/");
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(document.getElementById("app-sidebar")).not.toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Navegación" })).not.toBeInTheDocument();
  });

  it("6. sin sesión, una ruta protegida (/settings) redirige a /login sin Sidebar", async () => {
    routeFetch({ meStatus: 401 });
    window.history.pushState({}, "", "/settings");
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(document.getElementById("app-sidebar")).not.toBeInTheDocument();
    expect(window.location.pathname).toBe("/login");
  });

  it("7. /login conserva Topbar y Footer con el selector Español / English", async () => {
    routeFetch({ meStatus: 401 });
    window.history.pushState({}, "", "/login");
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(screen.getByRole("banner", { name: "Barra superior" })).toBeInTheDocument();
    const footer = screen.getByRole("contentinfo");
    expect(within(footer).getByRole("group", { name: /idioma|language/i })).toBeInTheDocument();
    expect(within(footer).getByRole("button", { name: "Español" })).toBeInTheDocument();
    expect(within(footer).getByRole("button", { name: "English" })).toBeInTheDocument();
  });

  /* ----------------------------- Topbar ------------------------------------ */

  it("8. sin sesión el Topbar muestra [👤 Login] como enlace a /login con icono", async () => {
    routeFetch({ meStatus: 401 });
    render(<TopbarHarness />);

    const link = await screen.findByRole("link", { name: "Login" });
    expect(link).toHaveAttribute("href", "/login");
    expect(link.querySelector("svg")).not.toBeNull();
    expect(screen.queryByRole("img", { name: "Avatar del usuario actual" })).not.toBeInTheDocument();
  });

  it("9. con sesión admin el Topbar muestra el nombre y un menú con rol, Configuración y Cerrar sesión", async () => {
    routeFetch({ user: admin });
    const user = userEvent.setup();
    render(<TopbarHarness />);

    const trigger = await openUserMenu(user);
    expect(trigger).toHaveAttribute("aria-haspopup", "menu");
    expect(trigger).toHaveAttribute("aria-expanded", "true");

    const menu = screen.getByRole("menu");
    expect(within(menu).getByText("Administrador")).toBeInTheDocument();
    expect(within(menu).getByRole("menuitem", { name: /Configuración/ })).toHaveAttribute(
      "href",
      "/settings",
    );
    expect(
      within(menu).getByRole("menuitem", { name: /Cerrar sesión/ }),
    ).toBeInTheDocument();
  });

  it("10. con sesión user el menú muestra el rol «Usuario» y el nombre visible", async () => {
    routeFetch({ user: regularUser });
    const user = userEvent.setup();
    render(<TopbarHarness />);

    await openUserMenu(user);
    const menu = screen.getByRole("menu");
    expect(within(menu).getByText("Usuario")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Luis Usuario/ })).toBeInTheDocument();
  });

  it("11. el menú se cierra con Escape y devuelve el foco al disparador", async () => {
    routeFetch({ user: admin });
    const user = userEvent.setup();
    render(<TopbarHarness />);

    const trigger = await openUserMenu(user);
    await user.keyboard("{Escape}");

    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
    expect(trigger).toHaveAttribute("aria-expanded", "false");
  });

  it("12. el menú se cierra al hacer clic fuera", async () => {
    routeFetch({ user: admin });
    const user = userEvent.setup();
    render(<TopbarHarness />);

    await openUserMenu(user);
    await user.click(screen.getByRole("button", { name: "Fuera del menú" }));

    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("13. Cerrar sesión limpia la sesión y vuelve a /login", async () => {
    routeFetch({ user: admin });
    const user = userEvent.setup();
    render(<App />);

    await screen.findByRole("button", { name: /Ana Admin/ });
    await openUserMenu(user);
    await user.click(
      within(screen.getByRole("menu")).getByRole("menuitem", { name: /Cerrar sesión/ }),
    );

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    });
    expect(window.localStorage.getItem("doclenz.session")).toBeNull();
  });

  /* --------------------------- Footer i18n --------------------------------- */

  it("14. el selector del Footer cambia ES/EN y persiste en localStorage", async () => {
    window.history.pushState({}, "", "/login");
    const user = userEvent.setup();
    render(<App />);

    await user.click(
      within(screen.getByRole("contentinfo")).getByRole("button", { name: "English" }),
    );

    // `B08`: LoginRoute espera a `isLoading`; el formulario aparece tras resolver.
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(window.localStorage.getItem("doclenz.locale")).toBe("en");
  });

  /* ------------------------- Navegación / Perfiles -------------------------- */

  it("15. «Perfiles» no aparece en la navegación autenticada", async () => {
    routeFetch({ user: regularUser, summary: emptySummary });
    render(<App />);

    const nav = await screen.findByRole("navigation", { name: "Navegación" });
    const labels = Array.from(nav.querySelectorAll("a")).map((link) => link.textContent?.trim());
    expect(labels).toEqual(["Inicio", "Biblioteca", "Búsqueda", "Evals", "Configuración"]);
    expect(within(nav).queryByText("Perfiles")).not.toBeInTheDocument();
  });

  it("16. /profiles redirige a /library cuando hay sesión", async () => {
    routeFetch({ user: regularUser, summary: emptySummary });
    window.history.pushState({}, "", "/profiles");
    render(<App />);

    // Esperar al usuario resuelto y al <h1> de LibraryView: el encabezado solo
    // aparece cuando useDocuments() resuelve (caché fría = "Cargando…").
    await screen.findByRole("button", { name: /Luis Usuario/ });
    await waitFor(() => expect(window.location.pathname).toBe("/library"));
    expect(await screen.findByRole("heading", { name: "Biblioteca" })).toBeInTheDocument();
  });

  /* ------------------------------ Inicio ----------------------------------- */

  it("17. Inicio muestra tarjetas reales, tabla de recientes y accesos rápidos", async () => {
    routeFetch({ user: admin, summary: fullSummary });
    render(<App />);

    expect(await screen.findByText("12")).toBeInTheDocument();
    expect(screen.getByText("7")).toBeInTheDocument();
    expect(screen.getByText("5")).toBeInTheDocument();
    expect(screen.getByText("PEN")).toBeInTheDocument();
    expect(screen.getByText("1234.50")).toBeInTheDocument();
    expect(screen.getByText("F001-00012345")).toBeInTheDocument();
    expect(screen.getByText("Proveedor S.A.C.")).toBeInTheDocument();
    // `IMP19-T02` (`CA-03`): la fecha de emisión visible usa DD-MM-AAAA.
    expect(screen.getByText("20-11-2026")).toBeInTheDocument();

    const quick = screen.getByRole("region", { name: /accesos rápidos/i });
    // `IMP8-T01` (`CA-01`): los accesos rápidos ejecutan la acción real.
    expect(
      within(quick).getByRole("button", { name: "Subir comprobante" }),
    ).toBeInTheDocument();
    expect(
      within(quick).getByRole("button", { name: "Importar carpeta" }),
    ).toBeInTheDocument();
    expect(within(quick).getByRole("link", { name: "Buscar" })).toHaveAttribute(
      "href",
      "/search?focus=query",
    );
    expect(within(quick).getByTestId("home-upload-input")).toHaveAttribute(
      "type",
      "file",
    );
  });

  it("18. Inicio muestra un estado vacío accionable cuando no hay comprobantes", async () => {
    routeFetch({ user: admin, summary: emptySummary });
    render(<App />);

    expect(await screen.findByText(/todavía no hay comprobantes/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /subir tu primer comprobante/i })).toHaveAttribute(
      "href",
      "/library",
    );
  });

  it("19. Inicio muestra el estado de carga mientras llega el resumen", async () => {
    routeFetch({ user: admin, summaryPending: true });
    render(<App />);

    await waitFor(() => {
      expect(
        screen
          .getAllByRole("status")
          .some((node) => (node.textContent ?? "").toLowerCase().includes("cargando")),
      ).toBe(true);
    });
    expect(screen.queryByText("F001-00012345")).not.toBeInTheDocument();
  });

  it("20. Inicio muestra el estado de error del resumen sin datos parciales", async () => {
    fetchMock.mockImplementation((input: unknown) => {
      const url = String(input ?? "");
      if (url.includes(endpoints.me())) {
        return jsonResponse(admin);
      }
      if (url.includes(endpoints.receiptsSummary())) {
        return jsonResponse({ error: { code: "internal" } }, 500);
      }
      return jsonResponse({});
    });
    render(<App />);

    await screen.findByRole("button", { name: /Ana Admin/ });
    // React Query reintenta un 500 una vez (~1 s): ampliar la espera.
    const alert = await screen.findByRole("alert", undefined, { timeout: 4000 });
    expect(alert).toHaveTextContent(/no se pudo completar la operación/i);
    expect(screen.queryByText("F001-00012345")).not.toBeInTheDocument();
  });
});
