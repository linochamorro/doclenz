/**
 * `IMP14-T02` · Pase A · Diseño — `CA-01`, `CA-02` y `CA-03`.
 *
 * RED → GREEN de la capa visual:
 * - `/search` ya no expone «Consulta / Preguntar».
 * - Evals explica qué es, qué mide cada grupo, en qué dirección se lee y
 *   muestra el historial con ID `AAAAMMDD-XX` y fecha `YYYY-MM-DD HH:MM`.
 * - Respaldo declara alcance y exclusiones; Recuperación exige un diálogo de
 *   advertencia destacado con botones exactos.
 *
 * Todo el contenido es sintético; no se usan comprobantes reales.
 */

import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";

import type { components } from "../../frontend/src/shared/api/schema";
import type {
  EvalsMetrics,
  EvalsRun,
  SystemSettings,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { en, es } from "../../frontend/src/shared/i18n/dictionaries";

type Artifact = components["schemas"]["BackupArtifact"];

const metrics: EvalsMetrics = {
  ocr_cer: 0.0312,
  ocr_wer: 0.084,
  extraction_accuracy: 0.921,
  recall_at_k: 0.87,
  mrr: 0.64,
  citation_accuracy: 0.95,
};

function makeRun(id: string, createdAt = "2026-12-07T15:04:00Z"): EvalsRun {
  return {
    id,
    status: "completed",
    created_at: createdAt,
    started_at: null,
    finished_at: null,
    summary: metrics,
  };
}

const settings: SystemSettings = {
  storage_path: "data/documents",
  quota_mb: 1024,
  llm_enabled: false,
  llm_provider: null,
};

const artifacts: Artifact[] = [
  {
    filename: "doclenz-backup-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip",
    created_at: "2026-12-06T10:00:00+00:00",
    size_bytes: 2048,
  },
];

const mocks = vi.hoisted(() => ({
  runs: [] as EvalsRun[],
  detail: null as EvalsRun | null,
  restore: vi.fn(),
  restorePending: false,
  refetchBackups: vi.fn(),
}));

vi.mock("../../frontend/src/shared/api/hooks", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/hooks")>();
  return {
    ...actual,
    useSearch: () => ({ data: undefined, isPending: false, isError: false }),
    useProfiles: () => ({ data: { items: [], total: 0 }, isPending: false, isError: false }),
    useExportReceiptsXlsx: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBulkUpdateReceipts: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useQueryAnswer: () => ({
      mutateAsync: vi.fn(),
      data: undefined,
      isPending: false,
      isError: false,
    }),
    useEvalsRuns: () => ({
      data: { items: mocks.runs, total: mocks.runs.length },
      isPending: false,
      isError: false,
    }),
    useEvalsRun: () => ({ data: mocks.detail, isPending: false, isError: false }),
    useCreateEvalsRun: () => ({ mutateAsync: vi.fn(), isPending: false }),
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
    // IMP16-T01 (CA-03): la ruta se cambia por picker; estas pruebas no lo usan.
    usePickFolder: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useBackups: () => ({
      data: { backups: artifacts },
      isPending: false,
      isError: false,
      refetch: mocks.refetchBackups,
    }),
    useDownloadBackup: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useRestoreBackup: () => ({
      mutateAsync: mocks.restore,
      isPending: mocks.restorePending,
    }),
    useDeleteBackup: () => ({ mutateAsync: vi.fn(), isPending: false, variables: undefined }),
    useUpdateStatus: () => ({
      data: { current_version: "1.0.0", update_supported: true, last_update_status: null },
      isPending: false,
      isError: false,
      refetch: vi.fn(),
    }),
    useInspectUpdate: () => ({ mutateAsync: vi.fn(), isPending: false }),
    useApplyUpdate: () => ({ mutateAsync: vi.fn(), isPending: false }),
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../../frontend/src/features/auth/AuthProvider")
  >();
  return {
    ...actual,
    useAuth: () => ({
      user: { id: "u-admin", role: "admin" },
      isAuthenticated: true,
      isLoading: false,
      login: vi.fn(),
      logout: vi.fn(),
    }),
  };
});

import { EvalsView } from "../../frontend/src/features/evals/EvalsView";
import { SearchView } from "../../frontend/src/features/search/SearchView";
import { SystemTab } from "../../frontend/src/features/settings/components/SystemTab";

function renderSearch() {
  return render(
    <MemoryRouter initialEntries={["/search"]}>
      <I18nProvider>
        <SearchView />
      </I18nProvider>
    </MemoryRouter>,
  );
}

function renderEvals() {
  return render(
    <I18nProvider>
      <EvalsView />
    </I18nProvider>,
  );
}

function renderSystem() {
  return render(
    <I18nProvider>
      <SystemTab />
    </I18nProvider>,
  );
}

/** Abre el diálogo de Recuperación con un respaldo local seleccionado. */
async function openRestoreDialog(locale: "es" | "en" = "es") {
  const user = userEvent.setup();
  window.localStorage.setItem("doclenz.locale", locale);
  renderSystem();

  const comboboxName = locale === "es" ? "Respaldo local" : "Local backup";
  const restoreAction = locale === "es" ? "Restaurar" : "Restore";
  await user.selectOptions(screen.getByRole("combobox", { name: comboboxName }), artifacts[0].filename);
  await user.click(screen.getByRole("button", { name: restoreAction }));

  return { user, dialog: screen.getByRole("dialog") };
}

describe("IMP14-T02 · CA-01 · Búsqueda sin «Consulta / Preguntar»", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
  });

  it("1. no renderiza el panel Consulta ni el botón Preguntar, y conserva búsqueda y filtros", () => {
    renderSearch();

    expect(screen.queryByRole("heading", { name: "Consulta" })).not.toBeInTheDocument();
    expect(screen.queryByRole("textbox", { name: "Pregunta" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Preguntar" })).not.toBeInTheDocument();
    expect(screen.queryByText("Consulta")).not.toBeInTheDocument();

    // La búsqueda real sigue completa.
    expect(screen.getByRole("textbox", { name: "Texto de búsqueda" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Buscar" })).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "Tipo de comprobante" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "← Atrás" })).toBeInTheDocument();
  });
});

describe("IMP14-T02 · CA-02 · Evals explicativo", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.runs = [makeRun("20261207-01")];
    mocks.detail = makeRun("20261207-01");
  });

  it("2. explica que es una prueba automática con comprobantes sintéticos y sin datos reales", () => {
    renderEvals();

    const intro = screen.getByRole("region", { name: "¿Qué es Evals?" });
    expect(
      within(intro).getByText(/prueba automática de calidad/i),
    ).toBeInTheDocument();
    expect(within(intro).getByText(/comprobantes de ejemplo sintéticos/i)).toBeInTheDocument();
    expect(
      within(intro).getByText(/no modifica ni usa tus comprobantes reales/i),
    ).toBeInTheDocument();
  });

  it("3. cada grupo describe qué mide y en qué dirección se lee", () => {
    renderEvals();

    const ocr = screen.getByRole("heading", { name: "OCR" }).closest("section");
    expect(ocr).not.toBeNull();
    expect(within(ocr as HTMLElement).getByText(/caracteres y palabras/i)).toBeInTheDocument();
    expect(within(ocr as HTMLElement).getByText("Más bajo, mejor")).toBeInTheDocument();

    for (const [heading, description] of [
      ["Extracción", /datos \(RUC, fecha, montos, ítems\)/i],
      ["Recuperación", /encontrar y ubicar primero el comprobante correcto/i],
      ["Citas", /enlace entre cada resultado y el texto real/i],
    ] as const) {
      const group = screen.getByRole("heading", { name: heading }).closest("section");
      expect(group).not.toBeNull();
      expect(within(group as HTMLElement).getByText(description)).toBeInTheDocument();
      expect(within(group as HTMLElement).getByText("Más alto, mejor")).toBeInTheDocument();
    }
  });

  it("4. el historial muestra el ID AAAAMMDD-XX sin cortes y la fecha DD-MM-AAAA HH:MM", () => {
    renderEvals();

    const row = screen.getByRole("row", { name: /20261207-01/ });
    const id = within(row).getByRole("button", { name: "20261207-01" });
    expect(id).toHaveClass("evals-run-id");

    const created = within(row).getByText(/^\d{2}-\d{2}-\d{4} \d{2}:\d{2}$/);
    expect(created).toHaveClass("evals-run-created");
    expect(created.textContent).not.toMatch(/[TZ]/);
  });

  it("5. conserva legible un ID histórico con formato UUID", () => {
    const uuid = "f47ac10b-58cc-4372-a567-0e02b2c3d479";
    mocks.runs = [makeRun(uuid)];
    mocks.detail = makeRun(uuid);
    renderEvals();

    const id = screen.getByRole("button", { name: uuid });
    expect(id).toHaveClass("evals-run-id");
    expect(id.textContent).toBe(uuid);
  });

  it("6. los textos nuevos existen en ES/EN y no son iguales entre idiomas", () => {
    for (const key of [
      "evals.intro.title",
      "evals.intro.description",
      "evals.intro.synthetic",
      "evals.checks.title",
      "evals.group.ocr.description",
      "evals.group.extraction.description",
      "evals.group.retrieval.description",
      "evals.group.citations.description",
      "evals.direction.lower",
      "evals.direction.higher",
      "evals.history.created",
    ] as const) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
    }
  });

  it("7. el historial y las tarjetas se traducen al inglés", () => {
    window.localStorage.setItem("doclenz.locale", "en");
    renderEvals();

    expect(screen.getByRole("region", { name: "What is Evals?" })).toBeInTheDocument();
    expect(screen.getByText(/synthetic sample receipts/i)).toBeInTheDocument();
    expect(screen.getByText(/does not modify or use your real receipts/i)).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Date and time" })).toBeInTheDocument();
    const ocr = screen.getByRole("heading", { name: "OCR" }).closest("section");
    expect(within(ocr as HTMLElement).getByText("Lower is better")).toBeInTheDocument();
  });
});

describe("IMP14-T02 · CA-03 · Respaldo y advertencia de Recuperación", () => {
  beforeEach(() => {
    window.localStorage.setItem("doclenz.locale", "es");
    mocks.restore.mockReset();
    mocks.restore.mockResolvedValue({
      restored_documents: 3,
      restored_receipts: 4,
      pre_restore_backup: "doclenz-backup-preventivo.zip",
    });
    mocks.restorePending = false;
  });

  it("8. el Respaldo declara alcance operativo y excluye configuraciones locales", () => {
    renderSystem();

    expect(screen.getByText(/toda la base de datos operativa/i)).toBeInTheDocument();
    expect(screen.getByText(/todos los comprobantes originales/i)).toBeInTheDocument();
    expect(
      screen.getByText(/no incluye las configuraciones locales del sistema/i),
    ).toBeInTheDocument();
  });

  it("9. la Recuperación abre un diálogo destacado con la advertencia completa", async () => {
    const { dialog } = await openRestoreDialog();

    const warning = screen.getByTestId("restore-overwrite-warning");
    expect(warning).toHaveClass("restore-warning");
    expect(within(dialog).getByText(/esta acción reemplaza tus datos actuales/i)).toBeInTheDocument();
    expect(
      within(dialog).getByText(
        /sobrescribirá por completo la base de datos y los comprobantes actuales/i,
      ),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByText(/configuraciones locales \(ruta de almacenamiento y cuota\) se conservarán/i),
    ).toBeInTheDocument();
    expect(within(dialog).getByText(/respaldo preventivo/i)).toBeInTheDocument();
    expect(
      within(dialog).getByText(
        "¿Estás seguro de que deseas sobrescribir la base de datos actual y restaurar esta copia de seguridad?",
      ),
    ).toBeInTheDocument();
  });

  it("10. los botones del diálogo son exactamente «Cancelar» y «Sí, sobrescribir y restaurar»", async () => {
    const { user, dialog } = await openRestoreDialog();

    const cancel = within(dialog).getByRole("button", { name: "Cancelar" });
    const confirm = within(dialog).getByRole("button", {
      name: "Sí, sobrescribir y restaurar",
    });
    expect(cancel).toBeInTheDocument();
    expect(confirm).toBeInTheDocument();

    await user.click(cancel);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(mocks.restore).not.toHaveBeenCalled();
  });

  it("11. confirmar restaura el respaldo elegido y conserva focus trap/Escape", async () => {
    const { user, dialog } = await openRestoreDialog();

    // El foco inicial queda dentro del diálogo y en la acción segura.
    expect(within(dialog).getByRole("button", { name: "Cancelar" })).toHaveFocus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Restaurar" }));
    await user.click(
      within(screen.getByRole("dialog")).getByRole("button", {
        name: "Sí, sobrescribir y restaurar",
      }),
    );
    await waitFor(() =>
      expect(mocks.restore).toHaveBeenCalledWith({ backupName: artifacts[0].filename }),
    );
  });

  it("12. el diálogo equivalente en inglés usa «Cancel» y «Yes, overwrite and restore»", async () => {
    const { dialog } = await openRestoreDialog("en");

    expect(
      within(dialog).getByText(/completely overwrite the current database and receipts/i),
    ).toBeInTheDocument();
    expect(within(dialog).getByText(/your local settings/i)).toBeInTheDocument();
    expect(within(dialog).getByRole("button", { name: "Cancel" })).toBeInTheDocument();
    expect(
      within(dialog).getByRole("button", { name: "Yes, overwrite and restore" }),
    ).toBeInTheDocument();
  });

  it("13. el CSS garantiza que ID y fecha del historial no se corten", () => {
    const css = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    const idRule = css.match(/\.evals-run-id\s*\{[^}]*\}/)?.[0] ?? "";
    const createdRule = css.match(/\.evals-run-created\s*\{[^}]*\}/)?.[0] ?? "";
    expect(idRule).toMatch(/white-space:\s*nowrap/);
    expect(createdRule).toMatch(/white-space:\s*nowrap/);
    expect(css).not.toMatch(/linear-gradient|radial-gradient/);
  });
});
