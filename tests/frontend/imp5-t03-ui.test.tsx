/**
 * IMP5-T03 (fase 2 Designer) — Equipo, Settings, Evals/i18n, móvil, Perfiles,
 * LoginRoute y diferidos (`D03`/`D06`/`U03`).
 *
 * Pruebas de comportamiento: estados por rol, límites de cuentas activas,
 * contrato de respaldo, i18n ES/EN sin mezcla, validaciones locales y limpieza
 * de restos legacy. La verificación real del overflow móvil (390×844) se
 * documenta con Playwright en las evidencias; aquí se fija la regla CSS que la
 * sostiene para evitar regresiones.
 */

import { readFileSync, existsSync } from "node:fs";
import { join } from "node:path";

import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type {
  EvalsMetrics,
  EvalsRun,
  SystemSettings,
  UserResponse,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ThemeProvider } from "../../frontend/src/shared/theme/ThemeProvider";

const metrics: EvalsMetrics = {
  ocr_cer: 0.01,
  ocr_wer: 0.02,
  extraction_accuracy: 0.9,
  recall_at_k: 0.8,
  mrr: 0.7,
  citation_accuracy: 0.95,
};

function makeRun(id: string, status = "completed"): EvalsRun {
  return {
    id,
    status,
    created_at: "2026-11-28T10:00:00Z",
    started_at: null,
    finished_at: null,
    summary: metrics,
  };
}

function member(
  id: string,
  options: { role?: string; active?: boolean } = {},
): UserResponse {
  return {
    id,
    role: options.role ?? "user",
    username: id,
    display_name: `Nombre ${id}`,
    email: `${id}@doclenz.local`,
    is_active: options.active ?? true,
    preferred_language: "es",
    preferred_theme: "light",
  } as UserResponse;
}

const mocks = vi.hoisted(() => ({
  auth: {
    user: null as { id: string; role: string; display_name?: string; username?: string } | null,
    isLoading: false,
  },
  users: [] as UserResponse[],
  createUser: vi.fn(),
  updateUser: vi.fn(),
  deleteUser: vi.fn(),
  settings: undefined as unknown,
  quota: {
    used_bytes: 1024,
    quota_bytes: 1024 * 1024 * 1024,
    used_mb: 10,
    quota_mb: 1024,
    usage_ratio: 0.01,
    alert_threshold: 0.85,
    blocked: false,
  },
  backup: vi.fn(),
  runs: [] as EvalsRun[],
  detail: undefined as EvalsRun | undefined,
  detailError: false,
  createRun: vi.fn(),
  answer: vi.fn(),
  updateReceipt: vi.fn(),
  reextractReceipt: vi.fn(),
  discardReceipt: vi.fn(),
}));

vi.mock("../../frontend/src/shared/api/hooks", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useHealthVersion: () => "1.0.1",
    useReceiptsSummary: () => ({
      data: {
        total_count: 0,
        boleta_count: 0,
        factura_count: 0,
        totals_by_currency: [],
        recent: [],
      },
      isPending: false,
      isError: false,
    }),
    useUsers: () => ({ data: mocks.users, isPending: false, isError: false }),
    useCreateUser: () => ({ mutateAsync: mocks.createUser, isPending: false }),
    useUpdateUser: () => ({ mutateAsync: mocks.updateUser, isPending: false }),
    useDeleteUser: () => ({ mutateAsync: mocks.deleteUser, isPending: false }),
    useSystemSettings: () => ({
      data: mocks.settings,
      isPending: false,
      isError: false,
    }),
    useQuota: () => ({ data: mocks.quota, isPending: false, isError: false }),
    useUpdateSystemSettings: () => ({ mutateAsync: vi.fn(), isPending: false }),
    // IMP16-T01 (CA-03): la ruta se cambia por picker; estas pruebas no lo usan.
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBackup: () => ({ mutateAsync: mocks.backup, isPending: false }),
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
    useEvalsRuns: () => ({
      data: { items: mocks.runs, total: mocks.runs.length },
      isPending: false,
      isError: false,
    }),
    useEvalsRun: () => ({
      data: mocks.detail,
      isPending: false,
      isError: mocks.detailError,
    }),
    useCreateEvalsRun: () => ({ mutateAsync: mocks.createRun, isPending: false }),
    useQueryAnswer: () => ({
      mutateAsync: mocks.answer,
      data: undefined,
      isPending: false,
      isError: false,
    }),
    useUpdateReceipt: () => ({ mutateAsync: mocks.updateReceipt, isPending: false }),
    useReextractReceipt: () => ({ mutateAsync: mocks.reextractReceipt, isPending: false }),
    // IMP16-T01 (CA-02): consulta informativa vacía en estas pruebas.
    useCheckDuplicates: () => ({
      mutateAsync: async () => ({ items: [] }),
      isPending: false,
    }),
    useConfirmBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useDiscardDraft: () => ({ mutateAsync: mocks.discardReceipt, isPending: false }),
    // Biblioteca (destino de `/profiles`).
    useDocuments: () => ({
      data: { items: [], total: 0, page: 1, page_size: 10 },
      isPending: false,
      isError: false,
    }),
    useProfiles: () => ({
      data: { items: [{ id: "factura", name: "Factura" }], total: 1 },
      isPending: false,
      isError: false,
    }),
    useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useImportFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  AuthProvider: ({ children }: { children: ReactNode }) => children,
  useAuth: () => ({
    user: mocks.auth.user,
    isAuthenticated: mocks.auth.user !== null,
    isLoading: mocks.auth.isLoading,
    login: vi.fn(),
    logout: vi.fn(),
  }),
}));

import { App } from "../../frontend/src/App";
import { EvalsView } from "../../frontend/src/features/evals/EvalsView";
import { QueryPanel } from "../../frontend/src/features/query/QueryPanel";
import { CitationLink } from "../../frontend/src/features/search/components/CitationLink";
import { SearchFilters, emptyFilters } from "../../frontend/src/features/search/components/SearchFilters";
import { SystemTab } from "../../frontend/src/features/settings/components/SystemTab";
import { TeamView } from "../../frontend/src/features/team/TeamView";
import { ReceiptEditor } from "../../frontend/src/features/viewer/ReceiptEditor";

function withProviders(node: ReactNode) {
  return (
    <I18nProvider>
      <ThemeProvider>{node}</ThemeProvider>
    </I18nProvider>
  );
}

const settings: SystemSettings = {
  storage_path: "data/documents",
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

const receiptSource = {
  id: "doc-9",
  receipt_type: "boleta",
  receipt_number: "B002-00000077",
  currency: "PEN",
  total_amount: "118.00",
  validation_warnings_json: [],
  items: [
    {
      line_number: 1,
      quantity: "1",
      unit: "UNIDAD",
      description: "Arroz extra 5 kg",
      unit_price: "118.00",
      line_total: "118.00",
    },
  ],
};

beforeEach(() => {
  window.localStorage.setItem("doclenz.locale", "es");
  mocks.auth.user = {
    id: "u-admin",
    role: "admin",
    display_name: "Administrator",
    username: "admin",
  };
  mocks.auth.isLoading = false;
  mocks.users = [];
  mocks.createUser.mockReset();
  mocks.createUser.mockResolvedValue({ id: "nuevo" });
  mocks.updateUser.mockReset();
  mocks.deleteUser.mockReset();
  mocks.settings = settings;
  mocks.backup.mockReset();
  mocks.runs = [makeRun("run-1")];
  mocks.detail = makeRun("run-1");
  mocks.detailError = false;
  mocks.createRun.mockReset();
  mocks.answer.mockReset();
  mocks.updateReceipt.mockReset();
  window.history.pushState({}, "", "/");
});

describe("IMP5-T03 · Equipo (M04/B03) — solo cuentas activas", () => {
  it("1. cuenta solo activos en «X de 4», muestra inactivas aparte y permite alta con menos de 4 activas", () => {
    mocks.users = [
      member("ana", { role: "admin" }),
      member("bruno"),
      member("carla", { active: false }),
      member("dario", { active: false }),
    ];
    render(withProviderTeam());

    expect(screen.getByText("2 de 4 activos")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Añadir usuario" })).toBeEnabled();

    const activas = screen.getByRole("table", { name: /cuentas activas/i });
    expect(within(activas).getByText("Nombre ana")).toBeInTheDocument();
    expect(within(activas).queryByText("Nombre carla")).not.toBeInTheDocument();

    const inactivas = screen.getByRole("region", { name: "Cuentas inactivas" });
    expect(within(inactivas).getByText("Nombre carla")).toBeInTheDocument();
    expect(within(inactivas).getByText("Nombre dario")).toBeInTheDocument();
  });

  it("2. con 4 activas bloquea el alta aunque existan inactivas", () => {
    mocks.users = [
      member("u1"),
      member("u2"),
      member("u3"),
      member("u4"),
      member("u5", { active: false }),
    ];
    render(withProviderTeam());

    expect(screen.getByText("4 de 4 activos")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Añadir usuario" })).toBeDisabled();
    expect(screen.getByRole("region", { name: "Cuentas inactivas" })).toBeInTheDocument();
  });

  it("3. exige contraseña de 12 caracteres con mensaje específico y no crea la cuenta", async () => {
    const user = userEvent.setup();
    mocks.users = [member("ana", { role: "admin" })];
    render(withProviderTeam());

    await user.click(screen.getByRole("button", { name: "Añadir usuario" }));
    await user.type(screen.getByLabelText("Usuario"), "nuevo");
    await user.type(screen.getByLabelText("Nombre visible"), "Nuevo Usuario");
    await user.type(screen.getByLabelText("Contraseña"), "corta123");
    await user.click(screen.getByRole("button", { name: "Crear" }));

    expect(
      screen.getByText("La contraseña debe tener al menos 12 caracteres."),
    ).toBeInTheDocument();
    expect(mocks.createUser).not.toHaveBeenCalled();
  });

  it("4. la cabecera tiene una sola «Acciones» y una columna «Activo» con título", () => {
    mocks.users = [member("ana", { role: "admin" }), member("bruno")];
    render(withProviderTeam());

    const headers = screen
      .getAllByRole("columnheader")
      .map((header) => header.textContent?.trim());
    expect(headers).toEqual([
      "Nombre visible",
      "Correo electrónico",
      "Rol",
      "Activo",
      "Acciones",
    ]);
    expect(headers.filter((header) => header === "Acciones")).toHaveLength(1);
  });
});

function withProviderTeam() {
  return withProviders(<TeamView />);
}

describe("IMP5-T03 · Settings (M03/B05) — respaldo y proveedor LLM", () => {
  it("5. muestra el respaldo real (backup_id + integridad) sin «undefined»", async () => {
    const user = userEvent.setup();
    mocks.backup.mockResolvedValue({
      backup_id: "bkp-123",
      artifact_name: "doclenz-backup-bkp-123.zip",
      size_bytes: 2048,
      sha256: "abcdef0123456789abcdef0123456789",
      objects_checked: 12,
      integrity_verified: true,
      retained: true,
    });
    render(withProviders(<SystemTab />));

    await user.click(screen.getByRole("button", { name: "Crear respaldo" }));
    await user.click(screen.getByRole("button", { name: "Confirmar" }));

    expect(await screen.findByText(/bkp-123/)).toBeInTheDocument();
    expect(screen.queryByText(/undefined/)).not.toBeInTheDocument();
    expect(screen.getByText(/Integridad verificada: Sí/)).toBeInTheDocument();
  });

  it("6. el panel de Proveedor LLM ya no se muestra en ES ni EN", () => {
    mocks.settings = {
      ...settings,
      llm_enabled: false,
      llm_provider: "disabled",
    } as unknown as SystemSettings;
    const esRender = render(withProviders(<SystemTab />));
    expect(screen.queryByText("Desactivado (modo local)")).not.toBeInTheDocument();
    expect(screen.queryByText("Proveedor LLM")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Respaldo" })).toBeInTheDocument();
    esRender.unmount();

    window.localStorage.setItem("doclenz.locale", "en");
    render(withProviders(<SystemTab />));
    expect(screen.queryByText("Disabled (local mode)")).not.toBeInTheDocument();
    expect(screen.queryByText("LLM provider")).not.toBeInTheDocument();
  });
});

describe("IMP5-T03 · Evals e i18n (M12/M13)", () => {
  it("7. diferencia el error de métricas del estado «sin métricas»", () => {
    mocks.detail = undefined;
    mocks.detailError = true;
    render(withProviders(<EvalsView />));

    expect(
      screen.getByRole("alert"),
    ).toHaveTextContent("No se pudieron cargar las métricas");
    expect(
      screen.queryByText("Esta corrida aún no tiene métricas."),
    ).not.toBeInTheDocument();
  });

  it("8. ofrece feedback al ejecutar una corrida (éxito y error)", async () => {
    const user = userEvent.setup();
    mocks.createRun.mockResolvedValue(makeRun("run-2"));
    const view = render(withProviders(<EvalsView />));

    await user.click(screen.getByRole("button", { name: "Ejecutar corrida" }));
    expect(await screen.findByText("Corrida completada y registrada.")).toBeInTheDocument();
    view.unmount();

    mocks.createRun.mockRejectedValue(new Error("boom"));
    render(withProviders(<EvalsView />));
    await user.click(screen.getByRole("button", { name: "Ejecutar corrida" }));
    expect(await screen.findByText("No se pudo ejecutar la corrida.")).toBeInTheDocument();
  });

  it("9. traduce estados de corrida y tipos de comprobante en ES/EN sin mezcla", () => {
    mocks.runs = [makeRun("run-1", "completed"), makeRun("run-2", "failed")];
    mocks.detail = makeRun("run-1", "completed");
    const esRender = render(withProviders(<EvalsView />));
    expect(screen.getByText("Completada")).toBeInTheDocument();
    expect(screen.getByText("Fallida")).toBeInTheDocument();
    expect(screen.queryByText("completed")).not.toBeInTheDocument();
    esRender.unmount();

    window.localStorage.setItem("doclenz.locale", "en");
    render(withProviders(<EvalsView />));
    expect(screen.getByText("Completed")).toBeInTheDocument();
    expect(screen.getByText("Failed")).toBeInTheDocument();
    expect(screen.queryByText("completed")).not.toBeInTheDocument();
  });

  it("9b. el tipo de comprobante en solo lectura se muestra traducido", () => {
    render(
      withProviders(
        <ReceiptEditor source={receiptSource} documentId="doc-9" mode="read" showActions={false} />,
      ),
    );

    expect(screen.getByText("Boleta")).toBeInTheDocument();
    expect(screen.queryByText("boleta")).not.toBeInTheDocument();
  });

  it("9c. la cita [comprobante, página, fragmento] se localiza completa en ES/EN", () => {
    const citation = "[Boleta B002-00000077, pág. 2, frag. 3]";
    const esRender = render(
      withProviders(
        <CitationLink
          documentId="doc-1"
          title="Boleta B002-00000077"
          page={2}
          citation={citation}
          chunkIndex={3}
        />,
      ),
    );
    const esLink = screen.getByRole("link");
    expect(esLink).toHaveTextContent("pág. 2");
    expect(esLink).toHaveTextContent("frag. 3");
    expect(esLink.getAttribute("href")).toContain(
      `/documents/${encodeURIComponent("doc-1")}?page=2&chunk=3`,
    );
    esRender.unmount();

    window.localStorage.setItem("doclenz.locale", "en");
    render(
      withProviders(
        <CitationLink
          documentId="doc-1"
          title="Boleta B002-00000077"
          page={2}
          citation={citation}
          chunkIndex={3}
        />,
      ),
    );
    const enLink = screen.getByRole("link");
    expect(enLink).toHaveTextContent("p. 2");
    expect(enLink).toHaveTextContent("chunk 3");
    expect(enLink.textContent ?? "").not.toMatch(/pág\.|frag\./);
  });
});

describe("IMP5-T03 · Perfiles retirados y limpieza (B07/B08)", () => {
  it("10. elimina el selector legacy «Perfil» de los filtros de búsqueda", () => {
    render(
      withProviders(
        <SearchFilters
          query=""
          filters={emptyFilters()}
          onQueryChange={() => undefined}
          onFiltersChange={() => undefined}
          onSubmit={() => undefined}
        />,
      ),
    );

    expect(screen.getByRole("combobox", { name: "Tipo de comprobante" })).toBeInTheDocument();
    expect(screen.queryByRole("combobox", { name: "Perfil" })).not.toBeInTheDocument();
    expect(screen.queryByText("Todos los perfiles")).not.toBeInTheDocument();
  });

  it("11. /profiles redirige a la Biblioteca y no queda código muerto de Perfiles", () => {
    window.history.pushState({}, "", "/profiles");
    render(<App />);

    expect(screen.getByRole("heading", { name: "Biblioteca" })).toBeInTheDocument();
    expect(
      existsSync(join(process.cwd(), "src/features/profiles/ProfilesView.tsx")),
    ).toBe(false);
  });

  it("12. LoginRoute respeta isLoading y no muestra el formulario antes de resolver la sesión", () => {
    window.history.pushState({}, "", "/login");
    mocks.auth.user = null;
    mocks.auth.isLoading = true;
    const loading = render(<App />);

    expect(screen.getByRole("status")).toHaveTextContent("Cargando…");
    expect(screen.queryByRole("heading", { name: "Iniciar sesión" })).not.toBeInTheDocument();
    loading.unmount();

    mocks.auth.isLoading = false;
    render(<App />);
    expect(screen.getByRole("heading", { name: "Iniciar sesión" })).toBeInTheDocument();
  });

  it("13. oculta la hamburguesa inerte en /login", () => {
    window.history.pushState({}, "", "/login");
    mocks.auth.user = null;
    render(<App />);

    expect(screen.getByRole("banner", { name: "Barra superior" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /abrir menú/i })).not.toBeInTheDocument();
  });
});

describe("IMP5-T03 · Diferidos D03/D06/U03", () => {
  it("14. D03: bloquea el guardado si un ítem no tiene descripción (nunca envía «-»)", async () => {
    const user = userEvent.setup();
    render(withProviders(<ReceiptEditor source={receiptSource} documentId="doc-9" />));

    const description = screen.getByLabelText("Descripción 1");
    await user.clear(description);
    await user.click(screen.getByRole("button", { name: "Guardar" }));

    expect(screen.getByText("Cada ítem necesita una descripción.")).toBeInTheDocument();
    expect(description).toHaveAttribute("aria-invalid", "true");
    expect(mocks.updateReceipt).not.toHaveBeenCalled();
  });

  it("15. U03: bloquea la pregunta vacía con aviso claro", async () => {
    const user = userEvent.setup();
    render(withProviders(<QueryPanel />));

    await user.click(screen.getByRole("button", { name: "Preguntar" }));

    expect(screen.getByText("Escribe una pregunta antes de enviar.")).toBeInTheDocument();
    expect(mocks.answer).not.toHaveBeenCalled();
  });

  it("16. D06: publica un favicon SVG enlazado desde index.html", () => {
    const indexHtml = readFileSync(join(process.cwd(), "index.html"), "utf8");
    expect(indexHtml).toMatch(/<link[^>]+rel="icon"[^>]*>/);
    expect(indexHtml).toMatch(/favicon\.svg/);

    const faviconPath = join(process.cwd(), "public/favicon.svg");
    expect(existsSync(faviconPath)).toBe(true);
    const svg = readFileSync(faviconPath, "utf8");
    expect(svg).toContain("<svg");
    expect(svg).not.toMatch(/(?:linear|radial)-gradient/i);
  });
});

describe("IMP5-T03 · M05 — reglas CSS anti-overflow móvil", () => {
  const css = readFileSync(join(process.cwd(), "src/styles.css"), "utf8");

  function rule(selector: string): string {
    const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const match = new RegExp(`${escaped}\\s*\\{([^}]*)\\}`).exec(css);
    return match?.[1] ?? "";
  }

  it("17. limita grids y contenedores con min-width 0 y scroll interno acotado", () => {
    expect(rule(".view")).toMatch(/min-width:\s*0/);
    expect(rule(".panel")).toMatch(/min-width:\s*0/);
    expect(rule(".table-scroll")).toMatch(/position:\s*relative/);
    expect(rule(".table-scroll")).toMatch(/min-width:\s*0/);
    expect(rule(".home-layout")).toMatch(/grid-template-columns:\s*minmax\(0,\s*1fr\)/);
    expect(rule(".home-cards")).toMatch(/minmax\(min\(160px,\s*100%\)/);
    expect(rule(".home-quick-links")).toMatch(/minmax\(min\(160px,\s*100%\)/);
  });

  it("18. loop 1: la barra superior acota el nombre largo a 320 px y mantiene el menú accesible", () => {
    // Reglas que impiden que `.topbar-actions` empuje el viewport (320×640).
    expect(rule(".topbar-actions")).toMatch(/min-width:\s*0/);
    expect(rule(".user-menu-trigger")).toMatch(/min-width:\s*0/);
    expect(rule(".user-menu-trigger")).toMatch(/max-width:\s*100%/);
    expect(rule(".brand-name")).toMatch(/flex:\s*0 0 auto/);
    expect(rule(".brand-name")).toMatch(/white-space:\s*nowrap/);
    expect(rule(".topbar-user-name")).toMatch(/min-width:\s*0/);
    expect(rule(".topbar-user-name")).toMatch(/overflow:\s*hidden/);
    expect(rule(".topbar-user-name")).toMatch(/text-overflow:\s*ellipsis/);
    expect(rule(".topbar-user-name")).toMatch(/white-space:\s*nowrap/);
    expect(css).toMatch(
      /@media \(max-width: 380px\)[\s\S]{0,200}?\.user-menu-trigger \.topbar-user-name\s*\{[^}]*display:\s*none/,
    );

    render(<App />);
    const trigger = screen.getByRole("button", { name: "Administrator" });
    expect(trigger).toHaveAttribute("aria-label", "Administrator");
    expect(trigger.querySelector(".topbar-user-name")).toHaveTextContent("Administrator");
    expect(trigger).toHaveAttribute("aria-haspopup", "menu");
  });
});
