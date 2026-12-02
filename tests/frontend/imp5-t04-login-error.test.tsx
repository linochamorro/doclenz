/**
 * IMP5-T04 · `DEV-IMP5-T04-01` (S04) — regresión del login fallido.
 *
 * El envío del formulario no debe tocar `isLoading` (que representa solo la
 * resolución inicial de la cookie vía `auth/me`). Si el POST devuelve 401, la
 * vista de acceso debe seguir montada y mostrar el mensaje de credenciales.
 *
 * Datos 100 % sintéticos; solo se simula `fetch`.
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

/** Cookie simulada: `auth/me` responde según `loggedIn`. */
function routeAuth(options: { loginStatus: number; loggedIn?: boolean }) {
  const state = { loggedIn: options.loggedIn ?? false };
  fetchMock.mockImplementation((input: unknown, init?: RequestInit) => {
    const url = String(input ?? "");
    const method = init?.method ?? "GET";
    if (method === "POST" && url.includes(endpoints.login())) {
      if (options.loginStatus >= 400) {
        return jsonResponse({ error: { code: "invalid_credentials" } }, options.loginStatus);
      }
      state.loggedIn = true;
      return jsonResponse({
        access_token: "no-debe-persistirse",
        expires_in: 3600,
        token_type: "Bearer",
      });
    }
    if (url.includes(endpoints.me())) {
      if (!state.loggedIn) {
        return jsonResponse({ error: { code: "unauthorized" } }, 401);
      }
      return jsonResponse(admin);
    }
    if (url.includes(endpoints.receiptsSummary())) {
      return jsonResponse({
        total_count: 0,
        boleta_count: 0,
        factura_count: 0,
        totals_by_currency: [],
        recent: [],
        generated_at: null,
      });
    }
    return jsonResponse({});
  });
}

async function submitCredentials(username = "admin", password = "sintetica-1234") {
  const user = userEvent.setup();
  await screen.findByRole("heading", { name: "Iniciar sesión" });
  await user.type(screen.getByLabelText("Usuario"), username);
  await user.type(screen.getByLabelText("Contraseña"), password);
  await user.click(screen.getByRole("button", { name: "Entrar" }));
  return user;
}

describe("IMP5-T04 · login fallido conserva el mensaje de error", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.localStorage.setItem("doclenz.locale", "es");
    window.history.pushState({}, "", "/login");
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  it("1. un 401 en el POST deja visible el error y el formulario (sin spinner ni remontaje)", async () => {
    routeAuth({ loginStatus: 401 });
    render(<App />);

    await submitCredentials();

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Usuario o contraseña incorrectos.");
    expect(screen.getByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(screen.queryByText("Cargando.")).not.toBeInTheDocument();
    // El formulario no se remontó: conserva lo escrito y vuelve a estar activo.
    expect(screen.getByLabelText("Usuario")).toHaveValue("admin");
    await waitFor(() =>
      expect(screen.getByRole("button", { name: "Entrar" })).toBeEnabled(),
    );
    expect(window.location.pathname).toBe("/login");
  });

  it("2. un login correcto sigue navegando a la vista protegida", async () => {
    routeAuth({ loginStatus: 200 });
    render(<App />);

    await submitCredentials();

    expect(await screen.findByRole("navigation", { name: "Navegación" })).toBeInTheDocument();
    await waitFor(() => expect(window.location.pathname).toBe("/"));
  });
});
