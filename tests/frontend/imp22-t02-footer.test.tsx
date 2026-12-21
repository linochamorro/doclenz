/**
 * IMP22-T02 · Designer — `CA-02` Footer con versión del sistema y `CA-01`
 * polling de reconexión tolerante a fallos transitorios.
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - Footer en `/login` y en ruta autenticada muestra `DocLenz v<version>` desde
 *   `GET api/v1/health` (mock), con fallback a la versión de build mientras
 *   carga o si falla;
 * - cambio de versión tras invalidar/refrescar `keys.health` y tras confirmar
 *   una actualización desde Configuración → Sistema;
 * - ES/EN, estilos 360 px sin gradientes y contraste WCAG AA en ambos temas;
 * - polling de `SystemTab`: varios fetch rechazados seguidos, luego health 200
 *   y versión nueva confirmada (L05), y timeout solo al agotar los intentos.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { readFileSync } from "node:fs";
import { join } from "node:path";

import { act, fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { API_BASE } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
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

const settings = {
  storage_path: "data/documents",
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

const emptySummary = {
  total_count: 0,
  boleta_count: 0,
  factura_count: 0,
  totals_by_currency: [],
  recent: [],
  generated_at: null,
};

const inspection = {
  valid: true,
  current_version: "1.0.0",
  target_version: "1.1.0",
  file_count: 12,
  total_bytes: 2048,
  sha256_verified: true,
  is_same_version: false,
  is_downgrade: false,
};

const restarting = {
  status: "restarting" as const,
  previous_version: "1.0.0",
  target_version: "1.1.0",
  backup_created: true,
  restart_required: true,
};

const apiMocks = vi.hoisted(() => ({
  auth: {
    user: null as unknown,
    isAuthenticated: false,
    isLoading: false,
  },
  status: {
    current_version: "1.0.0",
    update_supported: true,
    last_update_status: null as "applied" | "restarting" | "failed" | null,
  },
  refetchStatus: vi.fn(),
  inspectUpdate: vi.fn(),
  applyUpdate: vi.fn(),
}));

const healthFetch = vi.fn();
const reloadSpy = vi.fn();

vi.mock("../../frontend/src/shared/api/hooks", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useSystemSettings: () => ({ data: settings, isPending: false, isError: false }),
    useQuota: () => ({
      data: {
        used_bytes: 0,
        quota_bytes: 1024 * 1024 * 1024,
        used_mb: 0,
        quota_mb: 1024,
        usage_ratio: 0,
        alert_threshold: 0.85,
        blocked: false,
      },
      isPending: false,
      isError: false,
    }),
    useUpdateSystemSettings: () => ({ mutateAsync: vi.fn(), isPending: false }),
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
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
      data: apiMocks.status,
      isPending: false,
      isError: false,
      refetch: apiMocks.refetchStatus,
    }),
    useInspectUpdate: () => ({ mutateAsync: apiMocks.inspectUpdate, isPending: false }),
    useApplyUpdate: () => ({ mutateAsync: apiMocks.applyUpdate, isPending: false }),
    useProfiles: () => ({ data: { items: [], total: 0 }, isPending: false, isError: false }),
    useReceiptsSummary: () => ({
      data: emptySummary,
      isPending: false,
      isError: false,
    }),
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  AuthProvider: ({ children }: { children: ReactNode }) => children,
  useAuth: () => ({
    ...apiMocks.auth,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

import { App } from "../../frontend/src/App";
import { Footer } from "../../frontend/src/features/shell/Footer";
import {
  SystemTab,
  UPDATE_HEALTH_POLL_INTERVAL_MS,
  UPDATE_HEALTH_POLL_MAX_ATTEMPTS,
} from "../../frontend/src/features/settings/components/SystemTab";
import { requestHealthRefresh } from "../../frontend/src/shared/api/hooks";

const BUILD_VERSION = (
  JSON.parse(readFileSync(join(process.cwd(), "package.json"), "utf8")) as { version: string }
).version;
const FALLBACK_TEXT = `DocLenz v${BUILD_VERSION}`;

function healthResponse(version: string) {
  return {
    ok: true,
    status: 200,
    json: async () => ({
      status: "ok",
      db_backend: "sqlite",
      llm_enabled: false,
      version,
    }),
  };
}

function Providers({ children }: { children: ReactNode }) {
  return (
    <QueryProvider retry={0}>
      <I18nProvider>
        <ThemeProvider>{children}</ThemeProvider>
      </I18nProvider>
    </QueryProvider>
  );
}

function wrap(node: ReactNode) {
  return render(<Providers>{node}</Providers>);
}

function setSignedOut() {
  apiMocks.auth = { user: null, isAuthenticated: false, isLoading: false };
}

function setSignedIn() {
  apiMocks.auth = { user: admin, isAuthenticated: true, isLoading: false };
}

function zipFile(name = "doclenz-update-v1.1.0.zip") {
  return new File(["zip-sintetico"], name, { type: "application/zip" });
}

async function startRestarting() {
  const view = wrap(<SystemTab reload={reloadSpy} />);
  fireEvent.change(screen.getByTestId("settings-update-file"), {
    target: { files: [zipFile()] },
  });
  await screen.findByTestId("update-inspect-card");

  vi.useFakeTimers();
  fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
  const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
  fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
  });
  expect(screen.getByTestId("update-restarting")).toHaveTextContent(
    "Aplicando actualización y reiniciando DocLenz…",
  );
  return { view };
}

async function flushMicrotasks(rounds = 8) {
  await act(async () => {
    for (let index = 0; index < rounds; index += 1) {
      await Promise.resolve();
    }
  });
}

async function tickPoll() {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(UPDATE_HEALTH_POLL_INTERVAL_MS);
  });
  await flushMicrotasks();
  // React Query notifica a los observadores en una macrotarea 0: se vacía
  // también para que el Footer refleje el nuevo `keys.health` bajo fake timers
  // sin avanzar el reloj del polling (evita disparar dos intentos por tick).
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1);
    });
    await flushMicrotasks();
  }
}

beforeEach(() => {
  sessionStorage.clear();
  window.localStorage.setItem("doclenz.locale", "es");
  window.localStorage.setItem("doclenz.theme", "light");
  reloadSpy.mockReset();
  window.history.pushState({}, "", "/");
  setSignedIn();
  apiMocks.status = { current_version: "1.0.0", update_supported: true, last_update_status: null };
  apiMocks.refetchStatus.mockReset();
  apiMocks.refetchStatus.mockImplementation(async () => {
    apiMocks.status = {
      current_version: "1.1.0",
      update_supported: true,
      last_update_status: "applied",
    };
    return { data: apiMocks.status };
  });
  apiMocks.inspectUpdate.mockReset();
  apiMocks.inspectUpdate.mockResolvedValue(inspection);
  apiMocks.applyUpdate.mockReset();
  apiMocks.applyUpdate.mockResolvedValue(restarting);
  healthFetch.mockReset();
  healthFetch.mockResolvedValue(healthResponse("1.0.2"));
  vi.stubGlobal("fetch", healthFetch);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("IMP22-T02 · CA-02 · Footer con versión del sistema", () => {
  it("1. consulta GET api/v1/health y muestra DocLenz v<version> junto al selector ES/EN", async () => {
    const view = wrap(<Footer />);

    const version = screen.getByTestId("footer-version");
    expect(await screen.findByText("DocLenz v1.0.2")).toBe(version);
    expect(healthFetch).toHaveBeenCalledWith(
      `${API_BASE}${endpoints.health()}`,
      expect.objectContaining({ credentials: "include" }),
    );
    expect(version).toHaveAttribute("aria-label", "Versión de DocLenz: v1.0.2");
    const footer = screen.getByRole("contentinfo", { name: "Pie de página" });
    expect(within(footer).getByRole("group", { name: "Idioma" })).toBeInTheDocument();
    expect(within(footer).getByRole("button", { name: "Español" })).toBeInTheDocument();
    expect(within(footer).getByRole("button", { name: "English" })).toBeInTheDocument();
    view.unmount();
  });

  it("2. mientras /health carga muestra el fallback de build sin bloquear la UI", () => {
    healthFetch.mockImplementation(() => new Promise(() => undefined));
    wrap(<Footer />);

    const version = screen.getByTestId("footer-version");
    expect(version).toHaveTextContent(FALLBACK_TEXT);
    expect(version.textContent).not.toContain("undefined");
    expect(screen.getByRole("button", { name: "English" })).toBeEnabled();
  });

  it("3. si /health falla mantiene el fallback de build limpio", async () => {
    healthFetch.mockRejectedValue(new Error("sin red"));
    wrap(<Footer />);

    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    const version = screen.getByTestId("footer-version");
    expect(version).toHaveTextContent(FALLBACK_TEXT);
    expect(version.textContent).not.toMatch(/undefined|v—/);
    expect(screen.getByRole("group", { name: "Idioma" })).toBeInTheDocument();
  });

  it("4. normaliza el prefijo v y cae al fallback si la versión viene vacía", async () => {
    healthFetch.mockResolvedValueOnce(healthResponse("v1.0.0"));
    const first = wrap(<Footer />);
    expect(await screen.findByText("DocLenz v1.0.0")).toBeInTheDocument();
    expect(screen.getByTestId("footer-version")).not.toHaveTextContent("vv1.0.0");
    first.unmount();

    healthFetch.mockResolvedValueOnce(healthResponse("   "));
    wrap(<Footer />);
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(screen.getByTestId("footer-version")).toHaveTextContent(FALLBACK_TEXT);
  });

  it("5. en /login sin sesión muestra la versión desde /health junto al selector ES/EN", async () => {
    setSignedOut();
    window.history.pushState({}, "", "/login");
    healthFetch.mockResolvedValue(healthResponse("1.0.2"));
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
    const footer = screen.getByRole("contentinfo", { name: "Pie de página" });
    expect(await within(footer).findByText("DocLenz v1.0.2")).toHaveAttribute(
      "data-testid",
      "footer-version",
    );
    expect(within(footer).getByRole("group", { name: "Idioma" })).toBeInTheDocument();
    expect(document.getElementById("app-sidebar")).not.toBeInTheDocument();
  });

  it("6. en una ruta autenticada el Footer conserva DocLenz v<version> y ES/EN", async () => {
    setSignedIn();
    window.history.pushState({}, "", "/");
    healthFetch.mockResolvedValue(healthResponse("1.0.2"));
    render(<App />);

    expect(await screen.findByRole("heading", { name: "Inicio" })).toBeInTheDocument();
    const footer = screen.getByRole("contentinfo", { name: "Pie de página" });
    expect(await within(footer).findByText("DocLenz v1.0.2")).toBeInTheDocument();
    expect(within(footer).getByRole("group", { name: "Idioma" })).toBeInTheDocument();
  });

  it("7. cambio de versión al refrescar keys.health sin recargar ni remontar", async () => {
    healthFetch.mockResolvedValueOnce(healthResponse("1.0.1"));
    healthFetch.mockResolvedValueOnce(healthResponse("1.0.2"));
    wrap(<Footer />);

    expect(await screen.findByText("DocLenz v1.0.1")).toBeInTheDocument();
    act(() => {
      requestHealthRefresh();
    });

    expect(await screen.findByText("DocLenz v1.0.2")).toBeInTheDocument();
    const healthCalls = healthFetch.mock.calls.filter(([url]) =>
      String(url).includes(endpoints.health()),
    );
    expect(healthCalls).toHaveLength(2);
  });

  it("8. ES/EN completo: el selector traduce su etiqueta y la versión sigue visible", async () => {
    window.localStorage.setItem("doclenz.locale", "es");
    const user = userEvent.setup();
    wrap(<Footer />);

    expect(await screen.findByText("DocLenz v1.0.2")).toBeInTheDocument();
    expect(screen.getByRole("group", { name: "Idioma" })).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "English" }));

    const footer = screen.getByRole("contentinfo", { name: "Footer" });
    expect(within(footer).getByRole("group", { name: "Language" })).toBeInTheDocument();
    expect(within(footer).getByTestId("footer-version")).toHaveTextContent("DocLenz v1.0.2");
    expect(within(footer).getByTestId("footer-version")).toHaveAttribute(
      "aria-label",
      "DocLenz version: v1.0.2",
    );
    expect(document.documentElement).toHaveAttribute("lang", "en");
  });

  it("9. CSS del Footer: dos extremos, flex-wrap, min-width 0, 48 px, sin gradientes y contraste AA", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    const footerRule = css.match(/\.footer\s*\{([\s\S]*?)\n\}/);
    expect(footerRule, "bloque .footer").not.toBeNull();
    const footer = footerRule![1];
    expect(footer).toMatch(/display:\s*flex/);
    expect(footer).toMatch(/flex-wrap:\s*wrap/);
    expect(footer).toMatch(/align-items:\s*center/);
    expect(footer).toMatch(/justify-content:\s*space-between/);
    expect(footer).toMatch(/min-height:\s*48px/);
    expect(footer).toMatch(/min-width:\s*0/);

    const versionRule = css.match(/\.footer-version\s*\{([\s\S]*?)\n\}/);
    expect(versionRule, "bloque .footer-version").not.toBeNull();
    const version = versionRule![1];
    expect(version).toMatch(/min-width:\s*0/);
    expect(version).toMatch(/overflow-wrap:\s*anywhere/);
    expect(version).toMatch(/color:\s*var\(--color-muted-foreground\)/);
    expect(version).toMatch(/font-size:\s*13px/);
    expect(version).not.toMatch(/gradient\(/i);

    expect(css).toMatch(/\.footer\s+\.language-switch\s*\{[^}]*max-width:\s*100%/);
    expect(css).not.toMatch(/linear-gradient|radial-gradient/i);

    function tokens(selector: string): Record<string, string> {
      const start = css.indexOf(`${selector} {`);
      expect(start).toBeGreaterThanOrEqual(0);
      const block = css.slice(start, css.indexOf("}", start));
      const found: Record<string, string> = {};
      for (const match of block.matchAll(/--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) {
        found[match[1]] = match[2];
      }
      return found;
    }
    function channel(value: number): number {
      const normalized = value / 255;
      return normalized <= 0.03928
        ? normalized / 12.92
        : ((normalized + 0.055) / 1.055) ** 2.4;
    }
    function luminance(hex: string): number {
      const clean = hex.slice(1);
      const [r, g, b] = [0, 2, 4].map((offset) =>
        channel(parseInt(clean.slice(offset, offset + 2), 16)),
      );
      return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    }
    function ratio(fg: string, bg: string): number {
      const [lighter, darker] = [luminance(fg), luminance(bg)].sort((a, b) => b - a);
      return (lighter + 0.05) / (darker + 0.05);
    }
    const light = tokens(":root");
    const dark = tokens('[data-theme="dark"]');
    expect(ratio(light["color-muted-foreground"], light["color-surface"])).toBeGreaterThanOrEqual(4.5);
    expect(ratio(dark["color-muted-foreground"], dark["color-surface"])).toBeGreaterThanOrEqual(4.5);
  });

  it("10. i18n: claves footer.version.label en paridad ES/EN", () => {
    const dictionaries = readFileSync(
      join(process.cwd(), "src", "shared", "i18n", "dictionaries.ts"),
      "utf8",
    );
    expect(dictionaries).toContain('"footer.version.label": "Versión de DocLenz: {version}"');
    expect(dictionaries).toContain('"footer.version.label": "DocLenz version: {version}"');
  });
});

describe("IMP22-T02 · CA-01 · polling de reconexión tolerante", () => {
  it("11. constantes: ventana ~90 s con intervalo 1.5 s y 60 intentos", () => {
    expect(UPDATE_HEALTH_POLL_INTERVAL_MS).toBe(1500);
    expect(UPDATE_HEALTH_POLL_MAX_ATTEMPTS).toBe(60);
    expect(UPDATE_HEALTH_POLL_INTERVAL_MS * UPDATE_HEALTH_POLL_MAX_ATTEMPTS).toBeGreaterThanOrEqual(
      90000,
    );
  });

  it("12. varios fetch rechazados seguidos no marcan error; luego health 200 + versión nueva", async () => {
    healthFetch
      .mockRejectedValueOnce(new Error("reinicio 1"))
      .mockRejectedValueOnce(new Error("reinicio 2"))
      .mockRejectedValueOnce(new Error("reinicio 3"))
      .mockResolvedValueOnce(healthResponse("1.1.0"));

    const { view } = await startRestarting();

    for (let attempt = 0; attempt < 3; attempt += 1) {
      await tickPoll();
      expect(screen.getByTestId("update-restarting")).toBeInTheDocument();
      expect(screen.queryByTestId("update-apply-error")).not.toBeInTheDocument();
      expect(screen.queryByText(/no volvió a responder a tiempo/i)).not.toBeInTheDocument();
    }
    expect(healthFetch).toHaveBeenCalledTimes(3);
    expect(apiMocks.refetchStatus).not.toHaveBeenCalled();

    await tickPoll();
    expect(healthFetch).toHaveBeenCalledTimes(4);
    expect(apiMocks.refetchStatus).toHaveBeenCalledTimes(1);
    // `IMP24-T02` (`CA-01`): al completar, la barra queda al 100 % junto al banner.
    expect(screen.getByTestId("update-restarting")).toHaveAttribute("data-stage", "completed");
    expect(screen.getByTestId("update-progress-label")).toHaveTextContent(
      "Actualización completada (100 %).",
    );
    expect(screen.getByTestId("update-applied")).toHaveTextContent(
      "Actualización aplicada. Nueva versión: v1.1.0.",
    );
    expect(screen.getByTestId("update-current-version")).toHaveTextContent(
      "Versión actual: v1.1.0",
    );
    view.unmount();
  });

  it("13. al confirmar versión nueva desde SystemTab invalida keys.health y refresca el Footer", async () => {
    window.localStorage.setItem("doclenz.locale", "es");
    healthFetch.mockResolvedValue(healthResponse("1.0.0"));
    const view = render(
      <Providers>
        <Footer />
        <SystemTab reload={reloadSpy} />
      </Providers>,
    );

    expect(await screen.findByText("DocLenz v1.0.0")).toBeInTheDocument();

    fireEvent.change(screen.getByTestId("settings-update-file"), {
      target: { files: [zipFile()] },
    });
    await screen.findByTestId("update-inspect-card");

    vi.useFakeTimers();
    healthFetch.mockClear();
    healthFetch
      .mockRejectedValueOnce(new Error("caído 1"))
      .mockRejectedValueOnce(new Error("caído 2"))
      .mockRejectedValueOnce(new Error("caído 3"))
      .mockResolvedValue(healthResponse("1.1.0"));

    fireEvent.click(screen.getByRole("button", { name: "Aplicar actualización" }));
    const dialog = screen.getByRole("dialog", { name: "Confirmar actualización del sistema" });
    fireEvent.click(within(dialog).getByRole("button", { name: "Sí, aplicar actualización" }));
    await flushMicrotasks();
    expect(screen.getByTestId("update-restarting")).toBeInTheDocument();

    await tickPoll();
    await tickPoll();
    await tickPoll();
    expect(screen.getByTestId("update-restarting")).toBeInTheDocument();
    expect(screen.getByTestId("footer-version")).toHaveTextContent("DocLenz v1.0.0");

    await tickPoll();
    // 4 llamadas del sondeo + 1 refetch del Footer al invalidar `keys.health`.
    expect(healthFetch).toHaveBeenCalledTimes(5);
    expect(apiMocks.refetchStatus).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("update-applied")).toHaveTextContent(
      "Actualización aplicada. Nueva versión: v1.1.0.",
    );
    expect(screen.getByTestId("footer-version")).toHaveTextContent("DocLenz v1.1.0");
    view.unmount();
  });

  it("14. al agotar los 60 intentos (90 s) muestra restartTimeout sin error prematuro antes", async () => {
    healthFetch.mockRejectedValue(new Error("servidor caído"));
    const { view } = await startRestarting();

    for (let attempt = 0; attempt < UPDATE_HEALTH_POLL_MAX_ATTEMPTS - 1; attempt += 1) {
      await tickPoll();
    }
    expect(screen.getByTestId("update-restarting")).toBeInTheDocument();
    expect(screen.queryByTestId("update-apply-error")).not.toBeInTheDocument();

    await tickPoll();
    expect(healthFetch).toHaveBeenCalledTimes(UPDATE_HEALTH_POLL_MAX_ATTEMPTS);
    expect(screen.queryByTestId("update-restarting")).not.toBeInTheDocument();
    expect(screen.getByTestId("update-apply-error")).toHaveAttribute("role", "alert");
    expect(screen.getByTestId("update-apply-error")).toHaveTextContent(
      "DocLenz no volvió a responder a tiempo. Verifica el estado del servicio y recarga la página.",
    );
    view.unmount();
  });
});
