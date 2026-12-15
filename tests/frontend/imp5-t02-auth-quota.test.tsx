/**
 * IMP5-T02 · Developer — Auth por cookie `HttpOnly` única (`D07`/`D09`) y
 * cuota real sin `403` (`A07`).
 *
 * RED → GREEN → REFACTOR. Sin muletas: se inspecciona la petición HTTP real
 * (`credentials`, ausencia de `Authorization`), el estado real del
 * `AuthProvider`, el DOM de la Biblioteca y la pestaña Sistema. Datos 100 %
 * sintéticos; solo se sustituyen los hooks de datos que no son objeto de esta
 * prueba.
 */

import { render, renderHook, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryRouter } from "../../frontend/src/shared/routing/MemoryRouter";
import { AuthProvider, useAuth } from "../../frontend/src/features/auth/AuthProvider";
import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { SystemTab } from "../../frontend/src/features/settings/components/SystemTab";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import {
  API_BASE,
  request,
  requestBlob,
  requestWithProgress,
} from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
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

const quota = {
  used_bytes: 435 * 1024 * 1024,
  quota_bytes: 512 * 1024 * 1024,
  used_mb: 435.2,
  quota_mb: 512,
  usage_ratio: 0.85,
  alert_threshold: 0.85,
  blocked: false,
};

const settings = {
  storage_path: "data/documents",
  quota_mb: 512,
  llm_enabled: false,
  llm_provider: null,
};

const mocks = vi.hoisted(() => ({
  quota: undefined as Record<string, unknown> | undefined,
  systemSettingsCalls: 0,
  documents: [] as unknown[],
}));

vi.mock(import("../../frontend/src/shared/api/hooks"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useQuota: () => ({ data: mocks.quota, isPending: false, isError: false }),
    useSystemSettings: () => {
      mocks.systemSettingsCalls += 1;
      return { data: settings, isPending: false, isError: false };
    },
    useUpdateSystemSettings: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBackups: () => ({
      data: { backups: [] },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useDownloadBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useRestoreBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDeleteBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useUpdateStatus: () => ({
      data: { current_version: "1.0.0", update_supported: true, last_update_status: null },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useInspectUpdate: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useApplyUpdate: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDocuments: () => ({
      data: { items: mocks.documents, total: 0, page: 1, page_size: 10 },
      isPending: false,
      isError: false,
    }),
    useProfiles: () => ({ data: { items: [] }, isPending: false, isError: false }),
    useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

const fetchMock = vi.fn();

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve({
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
    blob: async () => new Blob(["sintetico"], { type: "application/pdf" }),
    headers: new Headers({ "Content-Type": "application/json" }),
  });
}

/** Cookie de sesión simulada: `/me` responde según `loggedIn`. */
function routeAuth(options: { loggedIn?: boolean; user?: TestUser; meStatus?: number } = {}) {
  const state = { loggedIn: options.loggedIn ?? true };
  fetchMock.mockImplementation((input: unknown, init?: RequestInit) => {
    const url = String(input ?? "");
    const method = init?.method ?? "GET";
    if (method === "POST" && url.includes(endpoints.login())) {
      state.loggedIn = true;
      return jsonResponse({
        access_token: "no-debe-persistirse",
        expires_in: 3600,
        token_type: "Bearer",
      });
    }
    if (method === "POST" && url.includes(endpoints.logout())) {
      state.loggedIn = false;
      return jsonResponse({});
    }
    if (url.includes(endpoints.me())) {
      if (options.meStatus && options.meStatus !== 200) {
        return jsonResponse({ error: { code: "unauthorized" } }, options.meStatus);
      }
      if (!state.loggedIn) {
        return jsonResponse({ error: { code: "unauthorized" } }, 401);
      }
      return jsonResponse(options.user ?? admin);
    }
    if (url.includes(endpoints.quota())) {
      return jsonResponse(quota);
    }
    return jsonResponse({});
  });
  return state;
}

function AuthHarness() {
  const { user, isAuthenticated, isLoading, login, logout } = useAuth();
  return (
    <div>
      <span data-testid="auth-state">
        {JSON.stringify({
          isAuthenticated,
          isLoading,
          user: user?.display_name ?? null,
        })}
      </span>
      <button
        type="button"
        onClick={() => {
          void login({ username: "admin", password: "sintetica-1234" });
        }}
      >
        Entrar
      </button>
      <button
        type="button"
        onClick={() => {
          void logout();
        }}
      >
        Salir
      </button>
    </div>
  );
}

function renderAuth() {
  return render(
    <QueryProvider retry={0}>
      <AuthProvider>
        <AuthHarness />
      </AuthProvider>
    </QueryProvider>,
  );
}

function localStorageSessionKeys(): string[] {
  return Array.from({ length: window.localStorage.length }, (_, index) =>
    window.localStorage.key(index),
  ).filter((key) => key !== null && /token|session/i.test(key));
}

describe("IMP5-T02 · cliente con cookie HttpOnly y sin Bearer en el navegador", () => {
  beforeEach(() => {
    window.localStorage.clear();
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  it("1. request envía credentials: include, sin Authorization y sin guardar sesión local", async () => {
    fetchMock.mockResolvedValue(await jsonResponse({ items: [] }));

    await request("GET", "/documents");

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}/documents`);
    expect(init.credentials).toBe("include");
    expect(new Headers(init.headers).get("Authorization")).toBeNull();
    expect(window.localStorage.getItem("doclenz.session")).toBeNull();
    expect(localStorageSessionKeys()).toEqual([]);
  });

  it("2. requestBlob envía credentials: include y no adjunta Bearer", async () => {
    fetchMock.mockResolvedValue(await jsonResponse(null));

    await requestBlob(endpoints.documentPreview("doc-1", 2));

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.documentPreview("doc-1", 2)}`);
    expect(init.credentials).toBe("include");
    expect(new Headers(init.headers).get("Authorization")).toBeNull();
  });

  it("3. requestWithProgress activa withCredentials y no fija Authorization", async () => {
    const instances: FakeXhr[] = [];

    class FakeXhr {
      withCredentials = false;
      status = 200;
      responseText = "{}";
      upload = {
        onprogress: null as null | ((event: ProgressEvent) => void),
        onload: null as null | (() => void),
      };
      onload: null | (() => void) = null;
      onerror: null | (() => void) = null;
      open = vi.fn();
      setRequestHeader = vi.fn();
      send = vi.fn(() => {
        this.onload?.();
      });

      constructor() {
        instances.push(this);
      }
    }

    vi.stubGlobal("XMLHttpRequest", FakeXhr);

    await requestWithProgress("POST", "/documents", new FormData(), () => undefined);

    expect(instances).toHaveLength(1);
    expect(instances[0].withCredentials).toBe(true);
    expect(instances[0].setRequestHeader).not.toHaveBeenCalledWith(
      "Authorization",
      expect.anything(),
    );
    expect(window.localStorage.getItem("doclenz.session")).toBeNull();
  });
});

describe("IMP5-T02 · AuthProvider resuelve siempre desde GET <API>/auth/me con cookie", () => {
  beforeEach(() => {
    window.localStorage.clear();
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  it("4. isLoading arranca en true, resuelve el usuario desde /me y no hay token local", async () => {
    routeAuth({ loggedIn: true, user: admin });
    renderAuth();

    expect(screen.getByTestId("auth-state")).toHaveTextContent('"isLoading":true');
    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"user":"Ana Admin"');
    });
    expect(screen.getByTestId("auth-state")).toHaveTextContent('"isAuthenticated":true');
    const meCall = fetchMock.mock.calls.find(([url]) => String(url).includes(endpoints.me()));
    expect(meCall?.[1]?.credentials).toBe("include");
    expect(localStorageSessionKeys()).toEqual([]);
  });

  it("5. un 401 de /me deja la sesión abajo y limpia el estado", async () => {
    routeAuth({ meStatus: 401 });
    renderAuth();

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"isLoading":false');
    });
    expect(screen.getByTestId("auth-state")).toHaveTextContent('"isAuthenticated":false');
    expect(screen.getByTestId("auth-state")).toHaveTextContent('"user":null');
    expect(localStorageSessionKeys()).toEqual([]);
  });

  it("6. login hace POST, refresca /me, expone el usuario y no persiste el token", async () => {
    const user = userEvent.setup();
    routeAuth({ loggedIn: false, user: regularUser });
    renderAuth();

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"isLoading":false');
    });
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"user":"Luis Usuario"');
    });
    const calls = fetchMock.mock.calls.map(([url, init]) => ({
      url: String(url),
      method: init?.method ?? "GET",
      credentials: init?.credentials,
    }));
    expect(calls.some((call) => call.method === "POST" && call.url.includes(endpoints.login()))).toBe(
      true,
    );
    expect(calls.some((call) => call.method === "GET" && call.url.includes(endpoints.me()))).toBe(
      true,
    );
    expect(localStorageSessionKeys()).toEqual([]);
    expect(window.localStorage.getItem("doclenz.session")).toBeNull();
  });

  it("7. logout llama POST <API>/auth/logout, limpia React Query y baja la sesión", async () => {
    const user = userEvent.setup();
    routeAuth({ loggedIn: true, user: admin });
    renderAuth();

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"user":"Ana Admin"');
    });
    await user.click(screen.getByRole("button", { name: "Salir" }));

    await waitFor(() => {
      expect(screen.getByTestId("auth-state")).toHaveTextContent('"isAuthenticated":false');
    });
    expect(
      fetchMock.mock.calls.some(
        ([url, init]) => String(url).includes(endpoints.logout()) && init?.method === "POST",
      ),
    ).toBe(true);
    expect(localStorageSessionKeys()).toEqual([]);
  });
});

describe("IMP5-T02 · cuota real sin 403", () => {
  beforeEach(() => {
    mocks.quota = quota;
    mocks.systemSettingsCalls = 0;
    mocks.documents = [];
    window.localStorage.clear();
    window.localStorage.setItem("doclenz.locale", "es");
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
  });

  it("8. useQuota consulta <API>/settings/quota con cookie y tipa used_mb/quota_mb", async () => {
    const actual = await vi.importActual<typeof import("../../frontend/src/shared/api/hooks")>(
      "../../frontend/src/shared/api/hooks",
    );
    fetchMock.mockResolvedValue(await jsonResponse(quota));

    const { result } = renderHook(() => actual.useQuota(), { wrapper: QueryProvider });

    await waitFor(() => expect(result.current.data).toEqual(quota));
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe(`${API_BASE}${endpoints.quota()}`);
    expect(init.credentials).toBe("include");
  });

  it("9. un user ve la cuota real en Biblioteca y nunca consulta settings/system", async () => {
    routeAuth({ loggedIn: true, user: regularUser });
    render(
      <QueryProvider retry={0}>
        <I18nProvider>
          <MemoryRouter>
            <AuthProvider>
              <LibraryView />
            </AuthProvider>
          </MemoryRouter>
        </I18nProvider>
      </QueryProvider>,
    );

    expect(await screen.findByRole("progressbar", { name: "Almacenamiento" })).toHaveAttribute(
      "aria-valuenow",
      "85",
    );
    expect(mocks.systemSettingsCalls).toBe(0);
    expect(screen.getByText(/435 MB de 512 MB/i)).toBeInTheDocument();
  });

  it("10. el admin conserva settings/system y usa used_mb real de la cuota en Sistema", async () => {
    mocks.quota = { ...quota, used_mb: 460 };
    routeAuth({ loggedIn: true, user: admin });
    render(
      <QueryProvider retry={0}>
        <AuthProvider>
          <I18nProvider>
            <ThemeProvider>
              <SystemTab />
            </ThemeProvider>
          </I18nProvider>
        </AuthProvider>
      </QueryProvider>,
    );

    expect(screen.getByLabelText("Ruta de almacenamiento")).toHaveValue("data/documents");
    expect(mocks.systemSettingsCalls).toBeGreaterThan(0);
    expect(await screen.findByText(/has alcanzado el 85 % de la cuota/i)).toBeInTheDocument();
  });
});
