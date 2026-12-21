/**
 * IMP9-T01 · sesión de 8 h y retorno a la ruta interrumpida.
 *
 * Causa raíz: `RequireAuth` enviaba a `/login` sin recordar dónde estaba el
 * usuario y `LoginRoute` volvía siempre a `/`. Un lote de OCR que supera el
 * TTL perdía `/import-review` (y su resumen en `sessionStorage`) tras el login.
 *
 * Datos 100 % sintéticos; solo se simula `fetch` y la cookie de sesión.
 */

import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "../../frontend/src/App";
import { endpoints } from "../../frontend/src/shared/api/endpoints";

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

const emptySummary = {
  total_count: 0,
  boleta_count: 0,
  factura_count: 0,
  totals_by_currency: [],
  recent: [],
  generated_at: null,
};

/** Lote sintético guardado por `/import-review` antes de expirar la sesión. */
const batchSummary = {
  imported: 0,
  total_found: 1,
  imported_documents: [],
  skipped: [{ name: "lote-sintetico.pdf", reason: "UNREADABLE_RECEIPT" }],
  failed: [],
  imported_items: [],
};

const fetchMock = vi.fn();

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
    blob: async () => new Blob(),
    headers: new Headers({ "Content-Type": "application/json" }),
  });
}

/** Cookie simulada: `auth/me` responde 401 hasta que el login tiene éxito. */
function routeAuth() {
  const state = { loggedIn: false };
  fetchMock.mockImplementation((input: unknown, init?: RequestInit) => {
    const url = String(input ?? "");
    const method = init?.method ?? "GET";
    if (method === "POST" && url.includes(endpoints.login())) {
      state.loggedIn = true;
      return jsonResponse({
        access_token: "synthetic-token",
        expires_in: 28_800,
        token_type: "Bearer",
      });
    }
    if (url.includes(endpoints.me())) {
      return state.loggedIn
        ? jsonResponse(admin)
        : jsonResponse({ error: { code: "unauthorized" } }, 401);
    }
    if (url.includes(endpoints.receiptsSummary())) {
      return jsonResponse(emptySummary);
    }
    return jsonResponse({});
  });
}

async function submitCredentials() {
  const user = userEvent.setup();
  await screen.findByRole("heading", { name: "Iniciar sesión" });
  await user.type(screen.getByLabelText("Usuario"), "admin");
  await user.type(screen.getByLabelText("Contraseña"), "sintetica-1234");
  await user.click(screen.getByRole("button", { name: "Entrar" }));
}

describe("IMP9-T01 · sesión larga y retorno a la ruta interrumpida", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.localStorage.setItem("doclenz.locale", "es");
    window.sessionStorage.clear();
    window.history.pushState({}, "", "/login");
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  it("1. una ruta protegida sin sesión envía a /login con state.from", async () => {
    routeAuth();
    window.history.pushState({}, "", "/import-review?batch=sintetico-1");
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(window.location.pathname).toBe("/login");
    expect(window.history.state?.usr?.from).toBe("/import-review?batch=sintetico-1");
  });

  it("2. tras autenticarse vuelve a /import-review y conserva el resumen del lote", async () => {
    routeAuth();
    window.sessionStorage.setItem("doclenz.importReviewBatch", JSON.stringify(batchSummary));
    window.history.pushState({}, "", "/import-review");
    render(<App />);

    await submitCredentials();

    expect(await screen.findByRole("heading", { name: "Revisión de lote" })).toBeInTheDocument();
    await waitFor(() => expect(window.location.pathname).toBe("/import-review"));
    // El lote sobrevive al cierre de sesión: el resumen se hidrata del storage
    // en un efecto posterior al montaje de la vista.
    expect(await screen.findByText("lote-sintetico.pdf")).toBeInTheDocument();
  });

  // `IMP9-T02-A02`: el parser WHATWG convierte `\` en `/`, así que `/\evil` se
  // resolvería como origen externo; la guardia debe rechazarlo antes.
  it.each([
    "https://evil.example/steal",
    "//evil.example/steal",
    "/\\evil.example/steal",
    "\\\\evil.example/steal",
  ])("3. ignora un origen externo o ambiguo en state.from (%s)", async (from) => {
    routeAuth();
    window.history.pushState({ usr: { from } }, "", "/login");
    render(<App />);

    await submitCredentials();

    await waitFor(() => expect(window.location.pathname).toBe("/"));
    expect(await screen.findByRole("heading", { name: "Inicio" })).toBeInTheDocument();
  });

  it("4. rechaza una ruta interna con caracteres de control", async () => {
    routeAuth();
    window.history.pushState({ usr: { from: "/import-review\u0000evil" } }, "", "/login");
    render(<App />);

    await submitCredentials();

    await waitFor(() => expect(window.location.pathname).toBe("/"));
    expect(await screen.findByRole("heading", { name: "Inicio" })).toBeInTheDocument();
  });

  it("5. una visita directa a /login sigue volviendo a /", async () => {
    routeAuth();
    render(<App />);

    await submitCredentials();

    await waitFor(() => expect(window.location.pathname).toBe("/"));
    expect(await screen.findByRole("heading", { name: "Inicio" })).toBeInTheDocument();
  });

  it("6. conserva una ruta interna válida y su query en state.from", async () => {
    routeAuth();
    window.history.pushState({ usr: { from: "/import-review?x=1" } }, "", "/login");
    render(<App />);

    await submitCredentials();

    await waitFor(() => expect(window.location.pathname).toBe("/import-review"));
    expect(window.location.search).toBe("?x=1");
    expect(await screen.findByRole("heading", { name: "Revisión de lote" })).toBeInTheDocument();
  });

  it("7. la raíz `/` sigue siendo una ruta interna válida", async () => {
    routeAuth();
    window.history.pushState({ usr: { from: "/" } }, "", "/login");
    render(<App />);

    await submitCredentials();

    await waitFor(() => expect(window.location.pathname).toBe("/"));
    expect(await screen.findByRole("heading", { name: "Inicio" })).toBeInTheDocument();
  });
});
