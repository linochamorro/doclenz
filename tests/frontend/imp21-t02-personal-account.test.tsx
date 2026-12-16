/**
 * IMP21-T02 · CA-02 — «Datos de la cuenta» en Configuración → Personal.
 *
 * TDD RED → GREEN. Se monta `AuthProvider` real + `Topbar` + `PersonalTab` y
 * solo se intercepta `fetch` con respuestas sintéticas (sin backend real ni
 * datos reales). Verifica precarga, validaciones ES/EN, PATCH con cuerpo
 * recortado, refresco inmediato del Topbar, errores 409/422/500, estado
 * guardando, independencia de formularios y de idioma/tema.
 */

import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AuthProvider, useAuth } from "../../frontend/src/features/auth/AuthProvider";
import { PersonalTab } from "../../frontend/src/features/settings/components/PersonalTab";
import { Topbar } from "../../frontend/src/features/shell/Topbar";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { API_BASE } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import type { UserResponse } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { MemoryRouter } from "../../frontend/src/shared/routing/MemoryRouter";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";

interface AnyRecord {
  [key: string]: unknown;
}

const adminUser: UserResponse = {
  id: "u-admin",
  username: "admin",
  display_name: "Ana Admin",
  role: "admin",
  email: "ana@doclenz.test",
  is_active: true,
  preferred_language: "es",
  preferred_theme: "light",
};

const regularUser: UserResponse = {
  ...adminUser,
  id: "u-user",
  username: "luis",
  display_name: "Luis Usuario",
  role: "user",
  email: null,
};

const fetchMock = vi.fn();

function jsonResponse(body: unknown, status = 200): Promise<Response> {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
    blob: async () => new Blob(),
    headers: new Headers(),
  } as unknown as Response);
}

interface ApiState {
  user: UserResponse;
  patchCalls: AnyRecord[];
  meGetCalls: number;
  preferencesCalls: number;
}

interface ApiSetup {
  user?: UserResponse;
  onPatch?: (body: AnyRecord, state: ApiState) => Promise<Response> | Response;
}

function setupApi({ user = adminUser, onPatch }: ApiSetup = {}): ApiState {
  const state: ApiState = {
    user: { ...user },
    patchCalls: [],
    meGetCalls: 0,
    preferencesCalls: 0,
  };

  fetchMock.mockImplementation((input: unknown, init?: RequestInit) => {
    const url = String(input ?? "");
    const method = init?.method ?? "GET";
    if (method === "PATCH" && url === `${API_BASE}${endpoints.me()}`) {
      const body = JSON.parse(String(init?.body ?? "{}")) as AnyRecord;
      state.patchCalls.push(body);
      if (onPatch) {
        return onPatch(body, state);
      }
      const updated: UserResponse = {
        ...state.user,
        display_name: String(body.display_name),
        username: String(body.username),
        email: body.email === null || body.email === "" ? null : String(body.email),
      };
      state.user = updated;
      return jsonResponse(updated);
    }
    if (method === "GET" && url === `${API_BASE}${endpoints.me()}`) {
      state.meGetCalls += 1;
      return jsonResponse(state.user);
    }
    if (method === "PATCH" && url === `${API_BASE}${endpoints.preferences()}`) {
      state.preferencesCalls += 1;
      return jsonResponse({});
    }
    return jsonResponse({});
  });

  return state;
}

function Harness({ topbar = false }: { topbar?: boolean }) {
  return (
    <QueryProvider retry={0}>
      <I18nProvider>
        <ThemeProvider>
          <AuthProvider>
            <MemoryRouter>
              {topbar ? (
                <Topbar menuOpen={false} onToggleMenu={() => undefined} />
              ) : null}
              <PersonalTab />
            </MemoryRouter>
          </AuthProvider>
        </ThemeProvider>
      </I18nProvider>
    </QueryProvider>
  );
}

async function renderPersonal({
  user = adminUser,
  topbar = false,
  locale = "es",
  onPatch,
}: ApiSetup & { topbar?: boolean; locale?: "es" | "en" } = {}) {
  window.localStorage.setItem("doclenz.locale", locale);
  const state = setupApi({ user, onPatch });
  const view = render(<Harness topbar={topbar} />);
  await waitFor(() => {
    expect(screen.getByTestId("account-display-name")).toHaveValue(user.display_name);
  });
  return { view, state };
}

describe("IMP21-T02 · Datos de la cuenta en Configuración → Personal", () => {
  beforeEach(() => {
    window.localStorage.clear();
    window.localStorage.setItem("doclenz.locale", "es");
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  it("1. precarga los datos del admin, muestra la sección encima de contraseña y conserva labels/testids", async () => {
    await renderPersonal();

    const form = screen.getByTestId("account-form");
    expect(form).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Datos de la cuenta" })).toBeInTheDocument();
    expect(screen.getByTestId("account-display-name")).toHaveValue("Ana Admin");
    expect(screen.getByTestId("account-username")).toHaveValue("admin");
    expect(screen.getByTestId("account-email")).toHaveValue("ana@doclenz.test");

    expect(screen.getByLabelText("Nombre visible")).toBe(
      screen.getByTestId("account-display-name"),
    );
    expect(screen.getByLabelText("Usuario")).toBe(screen.getByTestId("account-username"));
    expect(screen.getByLabelText("Correo electrónico")).toBe(
      screen.getByTestId("account-email"),
    );
    expect(screen.getByTestId("account-display-name")).toHaveAttribute("autocomplete", "name");
    expect(screen.getByTestId("account-username")).toHaveAttribute("autocomplete", "username");
    expect(screen.getByTestId("account-email")).toHaveAttribute("autocomplete", "email");
    expect(screen.getByTestId("account-submit")).toHaveTextContent("Guardar datos");

    const accountHeading = screen.getByRole("heading", { name: "Datos de la cuenta" });
    const passwordHeading = screen.getByRole("heading", { name: "Cambiar contraseña" });
    expect(
      accountHeading.compareDocumentPosition(passwordHeading) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(form).not.toContainElement(
      screen.getByRole("heading", { name: "Cambiar contraseña" }),
    );
  });

  it("2. precarga los datos de un usuario normal y presenta la sección en inglés", async () => {
    await renderPersonal({ user: regularUser, locale: "en" });

    expect(screen.getByRole("heading", { name: "Account data" })).toBeInTheDocument();
    expect(screen.getByLabelText("Display name")).toHaveValue("Luis Usuario");
    expect(screen.getByLabelText("Username")).toHaveValue("luis");
    expect(screen.getByLabelText("Email")).toHaveValue("");
    expect(screen.getByTestId("account-submit")).toHaveTextContent("Save details");
    expect(screen.getByRole("heading", { name: "Change password" })).toBeInTheDocument();
  });

  it("3. valida en español nombre vacío, usuario corto y correo inválido con ARIA y sin PATCH", async () => {
    const user = userEvent.setup();
    const { state } = await renderPersonal();

    await user.clear(screen.getByTestId("account-display-name"));
    await user.clear(screen.getByTestId("account-username"));
    await user.type(screen.getByTestId("account-username"), "ab");
    await user.clear(screen.getByTestId("account-email"));
    await user.type(screen.getByTestId("account-email"), "sin-arroba");
    await user.click(screen.getByTestId("account-submit"));

    expect(screen.getByText("El nombre visible es obligatorio.")).toBeInTheDocument();
    expect(
      screen.getByText("El nombre de usuario debe tener al menos 3 caracteres."),
    ).toBeInTheDocument();
    expect(screen.getByText("Introduce un correo electrónico válido.")).toBeInTheDocument();
    expect(state.patchCalls).toHaveLength(0);

    const displayName = screen.getByTestId("account-display-name");
    expect(displayName).toHaveAttribute("aria-invalid", "true");
    const describedBy = displayName.getAttribute("aria-describedby") ?? "";
    expect(describedBy).toContain("account-display-name-error");
    const errorNode = document.getElementById("account-display-name-error");
    expect(errorNode).not.toBeNull();
    expect(errorNode).toHaveAttribute("role", "alert");
  });

  it("4. valida usuario con espacio/carácter inválido/longitud, nombre >120 y correo >254", async () => {
    const user = userEvent.setup();
    const { state } = await renderPersonal();
    const displayName = screen.getByTestId("account-display-name");
    const username = screen.getByTestId("account-username");
    const email = screen.getByTestId("account-email");

    await user.clear(username);
    await user.type(username, "ana admin");
    await user.click(screen.getByTestId("account-submit"));
    expect(
      screen.getByText("El nombre de usuario no puede contener espacios."),
    ).toBeInTheDocument();

    await user.clear(username);
    await user.type(username, "ab$c");
    await user.click(screen.getByTestId("account-submit"));
    expect(
      screen.getByText(
        "Usa solo letras, números, punto, guion y guion bajo, empezando por letra o número.",
      ),
    ).toBeInTheDocument();

    fireEvent.change(username, { target: { value: "a".repeat(65) } });
    await user.click(screen.getByTestId("account-submit"));
    expect(
      screen.getByText("El nombre de usuario no puede superar los 64 caracteres."),
    ).toBeInTheDocument();

    fireEvent.change(username, { target: { value: "ana.admin" } });
    fireEvent.change(displayName, { target: { value: "x".repeat(121) } });
    fireEvent.change(email, { target: { value: `${"y".repeat(250)}@x.test` } });
    await user.click(screen.getByTestId("account-submit"));
    expect(
      screen.getByText("El nombre visible no puede superar los 120 caracteres."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("El correo electrónico no puede superar los 254 caracteres."),
    ).toBeInTheDocument();
    expect(state.patchCalls).toHaveLength(0);
  });

  it("5. valida en inglés y permite guardar con correo vacío (se envía cadena vacía)", async () => {
    const user = userEvent.setup();
    const { state } = await renderPersonal({ locale: "en" });

    await user.clear(screen.getByTestId("account-display-name"));
    await user.clear(screen.getByTestId("account-username"));
    await user.type(screen.getByTestId("account-username"), "ab");
    await user.clear(screen.getByTestId("account-email"));
    await user.type(screen.getByTestId("account-email"), "no-es-correo");
    await user.click(screen.getByTestId("account-submit"));

    expect(screen.getByText("Display name is required.")).toBeInTheDocument();
    expect(screen.getByText("Username must be at least 3 characters.")).toBeInTheDocument();
    expect(screen.getByText("Enter a valid email address.")).toBeInTheDocument();
    expect(state.patchCalls).toHaveLength(0);

    await user.type(screen.getByTestId("account-display-name"), "Ana Admin");
    await user.clear(screen.getByTestId("account-username"));
    await user.type(screen.getByTestId("account-username"), "ana.admin");
    await user.clear(screen.getByTestId("account-email"));
    await user.click(screen.getByTestId("account-submit"));

    await waitFor(() => expect(state.patchCalls).toHaveLength(1));
    expect(state.patchCalls[0]).toEqual({
      display_name: "Ana Admin",
      username: "ana.admin",
      email: "",
    });
    expect(await screen.findByTestId("account-success")).toHaveTextContent(
      "Account details updated.",
    );
    expect(screen.getByTestId("account-email")).toHaveValue("");
  });

  it("6. envía PATCH api/v1/auth/me con valores recortados y conserva los valores normalizados del servidor", async () => {
    const user = userEvent.setup();
    const { state } = await renderPersonal({
      onPatch: (body, current) => {
        const updated: UserResponse = {
          ...current.user,
          display_name: "Ana Normalizada",
          username: "ana.normalizada",
          email: "ana@normalizada.test",
        };
        current.user = updated;
        return jsonResponse(updated);
      },
    });

    await user.clear(screen.getByTestId("account-display-name"));
    await user.type(screen.getByTestId("account-display-name"), "  Ana Editada  ");
    await user.clear(screen.getByTestId("account-username"));
    await user.type(screen.getByTestId("account-username"), "  ana.edit  ");
    await user.clear(screen.getByTestId("account-email"));
    await user.type(screen.getByTestId("account-email"), "  Ana@Example.test  ");
    await user.click(screen.getByTestId("account-submit"));

    await waitFor(() => expect(state.patchCalls).toHaveLength(1));
    expect(state.patchCalls[0]).toEqual({
      display_name: "Ana Editada",
      username: "ana.edit",
      email: "Ana@Example.test",
    });

    const patchCall = fetchMock.mock.calls.find(
      ([input, init]) =>
        String(input) === `${API_BASE}${endpoints.me()}` && init?.method === "PATCH",
    );
    expect(patchCall).toBeDefined();
    expect(patchCall?.[1]?.credentials).toBe("include");

    const success = await screen.findByTestId("account-success");
    expect(success).toHaveAttribute("role", "status");
    expect(success).toHaveTextContent("Datos de la cuenta actualizados.");
    expect(screen.getByTestId("account-display-name")).toHaveValue("Ana Normalizada");
    expect(screen.getByTestId("account-username")).toHaveValue("ana.normalizada");
    expect(screen.getByTestId("account-email")).toHaveValue("ana@normalizada.test");
  });

  it("7. al guardar actualiza AuthProvider y el Topbar al instante sin recargar ni reconsultar auth/me", async () => {
    const user = userEvent.setup();
    const { state } = await renderPersonal({ topbar: true });

    expect(await screen.findByRole("button", { name: "Ana Admin" })).toBeInTheDocument();
    const meGetsBefore = state.meGetCalls;

    await user.clear(screen.getByTestId("account-display-name"));
    await user.type(screen.getByTestId("account-display-name"), "Ana Actualizada");
    await user.click(screen.getByTestId("account-submit"));

    expect(await screen.findByRole("button", { name: "Ana Actualizada" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Ana Admin" })).not.toBeInTheDocument();
    expect(state.meGetCalls).toBe(meGetsBefore);
    expect(screen.getByTestId("account-success")).toBeInTheDocument();
  });

  it("8. USERNAME_TAKEN (409) muestra el mensaje específico, conserva el formulario y limpia el error al reintentar", async () => {
    const user = userEvent.setup();
    let attempts = 0;
    const { state } = await renderPersonal({
      onPatch: (body, current) => {
        attempts += 1;
        if (attempts === 1) {
          return jsonResponse({ detail: { code: "USERNAME_TAKEN" } }, 409);
        }
        const updated: UserResponse = {
          ...current.user,
          display_name: String(body.display_name),
          username: String(body.username),
          email: body.email === "" ? null : String(body.email),
        };
        current.user = updated;
        return jsonResponse(updated);
      },
    });

    await user.clear(screen.getByTestId("account-username"));
    await user.type(screen.getByTestId("account-username"), "admin");
    await user.click(screen.getByTestId("account-submit"));

    const error = await screen.findByTestId("account-error");
    expect(error).toHaveAttribute("role", "alert");
    expect(error).toHaveTextContent("Ese nombre de usuario ya está en uso.");
    expect(screen.getByTestId("account-username")).toHaveValue("admin");
    expect(screen.getByTestId("account-display-name")).toHaveValue("Ana Admin");
    expect(screen.queryByTestId("account-success")).not.toBeInTheDocument();

    await user.clear(screen.getByTestId("account-username"));
    await user.type(screen.getByTestId("account-username"), "ana.nueva");
    await user.click(screen.getByTestId("account-submit"));

    await waitFor(() => expect(state.patchCalls).toHaveLength(2));
    expect(await screen.findByTestId("account-success")).toBeInTheDocument();
    expect(screen.queryByTestId("account-error")).not.toBeInTheDocument();
  });

  it("9. EMAIL_TAKEN (409) muestra el mensaje específico de correo", async () => {
    const user = userEvent.setup();
    await renderPersonal({
      onPatch: () => jsonResponse({ detail: { code: "EMAIL_TAKEN" } }, 409),
    });

    await user.click(screen.getByTestId("account-submit"));

    const error = await screen.findByTestId("account-error");
    expect(error).toHaveAttribute("role", "alert");
    expect(error).toHaveTextContent("Ese correo electrónico ya está en uso.");
    expect(screen.getByTestId("account-email")).toHaveValue("ana@doclenz.test");
  });

  it("10. 422 (EMPTY_UPDATE y validación de esquema) muestra el mensaje de datos inválidos", async () => {
    const user = userEvent.setup();
    const { view } = await renderPersonal({
      onPatch: () => jsonResponse({ detail: { code: "EMPTY_UPDATE" } }, 422),
    });

    await user.click(screen.getByTestId("account-submit"));
    expect(await screen.findByTestId("account-error")).toHaveTextContent(
      "Revisa los datos de la cuenta e inténtalo de nuevo.",
    );

    view.unmount();
    setupApi({
      onPatch: () => jsonResponse({ detail: [{ loc: ["body"], msg: "invalid" }] }, 422),
    });
    render(<Harness />);
    await waitFor(() => {
      expect(screen.getByTestId("account-display-name")).toHaveValue("Ana Admin");
    });
    await user.click(screen.getByTestId("account-submit"));
    expect(await screen.findByTestId("account-error")).toHaveTextContent(
      "Revisa los datos de la cuenta e inténtalo de nuevo.",
    );
  });

  it("11. error genérico traducido sin filtrar detalles internos ni rutas", async () => {
    const user = userEvent.setup();
    await renderPersonal({
      onPatch: () =>
        jsonResponse(
          { detail: "secret-internal-detail private-file" },
          500,
        ),
    });

    await user.click(screen.getByTestId("account-submit"));

    const error = await screen.findByTestId("account-error");
    expect(error).toHaveAttribute("role", "alert");
    expect(error).toHaveTextContent("No se pudieron guardar los datos de la cuenta.");
    expect(error).not.toHaveTextContent("secret-internal-detail");
    expect(error).not.toHaveTextContent("private");
  });

  it("12. deshabilita el botón mientras guarda y lo restaura al terminar", async () => {
    const user = userEvent.setup();
    let resolvePatch: ((response: Response | Promise<Response>) => void) | null = null;
    await renderPersonal({
      onPatch: (_body, current) =>
        new Promise<Response>((resolve) => {
          resolvePatch = (response) => {
            void Promise.resolve(response).then(resolve);
          };
          current.user = {
            ...current.user,
            display_name: "Ana Guardada",
          };
        }),
    });

    await user.clear(screen.getByTestId("account-display-name"));
    await user.type(screen.getByTestId("account-display-name"), "Ana Guardada");
    const submit = screen.getByTestId("account-submit");
    await user.click(submit);

    expect(submit).toBeDisabled();
    expect(submit).toHaveTextContent("Guardando datos…");

    const updated: UserResponse = {
      ...adminUser,
      display_name: "Ana Guardada",
    };
    await act(async () => {
      resolvePatch?.(jsonResponse(updated));
    });

    await waitFor(() => expect(submit).not.toBeDisabled());
    expect(await screen.findByTestId("account-success")).toBeInTheDocument();
  });

  it("13. los formularios de cuenta y contraseña mantienen estados independientes", async () => {
    const user = userEvent.setup();
    await renderPersonal({
      onPatch: () => jsonResponse({ detail: { code: "USERNAME_TAKEN" } }, 409),
    });

    await user.type(screen.getByLabelText("Contraseña actual"), "actual-sintetica");
    await user.type(screen.getByLabelText("Nueva contraseña"), "nueva-sintetica-12");
    await user.click(screen.getByRole("button", { name: "Cambiar contraseña" }));
    expect(await screen.findByText("Contraseña actualizada.")).toBeInTheDocument();

    await user.click(screen.getByTestId("account-submit"));
    expect(await screen.findByTestId("account-error")).toHaveTextContent(
      "Ese nombre de usuario ya está en uso.",
    );
    expect(screen.getByText("Contraseña actualizada.")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Cambiar contraseña" }));
    expect(screen.getByText("Introduce la contraseña actual y la nueva.")).toBeInTheDocument();
    expect(screen.getByTestId("account-error")).toBeInTheDocument();
  });

  it("14. guardar datos conserva el idioma y el tema seleccionados", async () => {
    const user = userEvent.setup();
    await renderPersonal();

    await user.selectOptions(screen.getByRole("combobox", { name: "Idioma" }), "en");
    await user.selectOptions(screen.getByRole("combobox", { name: "Appearance" }), "dark");
    expect(document.documentElement.lang).toBe("en");
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");

    await user.click(screen.getByTestId("account-submit"));

    expect(await screen.findByTestId("account-success")).toHaveTextContent(
      "Account details updated.",
    );
    expect(document.documentElement.lang).toBe("en");
    expect(document.documentElement).toHaveAttribute("data-theme", "dark");
    expect(screen.getByRole("heading", { name: "Account data" })).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "Language" })).toHaveValue("en");
    expect(screen.getByRole("combobox", { name: "Appearance" })).toHaveValue("dark");
  });

  it("15. sincroniza los campos solo cuando cambia user.id y no pisa una edición en curso", async () => {
    const user = userEvent.setup();
    let authApi: ReturnType<typeof useAuth> | null = null;
    function AuthProbe() {
      authApi = useAuth();
      return null;
    }

    window.localStorage.setItem("doclenz.locale", "es");
    const state = setupApi();
    render(
      <QueryProvider retry={0}>
        <I18nProvider>
          <ThemeProvider>
            <AuthProvider>
              <MemoryRouter>
                <AuthProbe />
                <PersonalTab />
              </MemoryRouter>
            </AuthProvider>
          </ThemeProvider>
        </I18nProvider>
      </QueryProvider>,
    );

    await waitFor(() => {
      expect(screen.getByTestId("account-display-name")).toHaveValue("Ana Admin");
    });

    const displayName = screen.getByTestId("account-display-name");
    await user.clear(displayName);
    await user.type(displayName, "Borrador local");

    act(() => {
      authApi?.updateUser({ ...adminUser, display_name: "Cambio mismo id" });
    });
    expect(displayName).toHaveValue("Borrador local");

    act(() => {
      authApi?.updateUser({
        ...adminUser,
        id: "u-otro",
        display_name: "Beto Usuario",
        username: "beto",
        email: "beto@doclenz.test",
      });
    });
    expect(screen.getByTestId("account-display-name")).toHaveValue("Beto Usuario");
    expect(screen.getByTestId("account-username")).toHaveValue("beto");
    expect(screen.getByTestId("account-email")).toHaveValue("beto@doclenz.test");
    expect(state.patchCalls).toHaveLength(0);
  });

  it("16. CSS sobrio: formulario de cuenta acotado, sin gradientes y con estados de error accesibles", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);
    expect(css).toMatch(/\.settings-account-form[\s\S]*?max-width:\s*520px/);
    expect(css).toMatch(/\.field-error\s*\{/);
    expect(css).toMatch(/\.field input\[aria-invalid="true"\]/);
  });
});
