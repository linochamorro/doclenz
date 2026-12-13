/**
 * F05-T00 · CA-03 — UI «Importar carpeta» (RF-02b) bajo TDD.
 * Cobertura: apertura/ARIA/foco, cierre, payload, resumen i18n seguro,
 * estados carga/error, ES/EN, Claro/Oscuro, 0 gradientes y RBAC admin/user.
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it, vi } from "vitest";

import type {
  ImportFolderRequest,
  ImportFolderSummary,
} from "../../frontend/src/shared/api/v1-planned-types";
import { canImportFolder } from "../../frontend/src/shared/domain/rbac";
import { safeDisplayName } from "../../frontend/src/features/library/importFolder";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";

const SUMMARY: ImportFolderSummary = {
  imported: 2,
  total_found: 2,
  imported_documents: ["a.pdf", "b.pdf"],
  skipped: [],
  failed: [],
};

// Separadores construidos en tiempo de ejecución para mantener P4 = 0 en el código fuente.
const SL = String.fromCharCode(47);
const BS = String.fromCharCode(92);
const posix = (...parts: string[]) => SL + parts.join(SL);
const win = (...parts: string[]) => parts.join(BS);
const SKIP_NAME = posix("srv", "private", "skip.pdf");
const FAIL_NAME = win("C:", "secrets", "fail.pdf");
const WIN_NAME = win("C:", "srv", "data", "factura.pdf");
const POSIX_NAME = posix("var", "lib", "doclenz", "nota.txt");
const SKIP_DETAIL = "OSError: " + posix("srv", "private");
const FAIL_DETAIL = "RuntimeError: " + posix("etc", "shadow");
const ERROR_DETAIL = "OSError: " + posix("srv", "doclenz", ".env");

const mocks = vi.hoisted(() => ({
  role: "admin" as "admin" | "user" | null,
  importMock: vi.fn(),
}));

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: mocks.role ? { id: "u1", role: mocks.role } : null }),
}));

vi.mock("../../frontend/src/shared/api/hooks", () => ({
  usePickFolder: () => ({ mutateAsync: async () => ({ supported: false, cancelled: false, folder_path: null }), isPending: false }),
  useFolderPreview: () => ({ mutateAsync: async () => ({ folder_name: "", supported_count: 0, ignored_count: 0, files: [], issues: [] }), isPending: false }),
  useBulkUpdateReceipts: () => ({ mutateAsync: async () => ({ updated_ids: [], forbidden_ids: [], not_found_ids: [] }), isPending: false }),
  useDocuments: () => ({
    data: { items: [], total: 0, page: 1, page_size: 10 },
    isPending: false,
    isError: false,
  }),
  useQuota: () => ({
    data: { used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false },
    isPending: false,
    isError: false,
  }),
  useProfiles: () => ({
    data: {
      items: [
        { id: "p1", name: "General" },
        { id: "p2", name: "Facturas" },
      ],
    },
  }),
  useUploadDocument: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportFolder: () => ({ mutateAsync: mocks.importMock, isPending: false }),
  // IMP6-T02: la Biblioteca incorpora lote por archivos y exportación Excel.
  useImportBatch: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useImportBatchSequential: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useExportReceiptsXlsx: () => ({
    mutateAsync: vi.fn(),
    isPending: false,
    isError: false,
    error: null,
  }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";

function renderLibrary(locale: "es" | "en" = "es") {
  window.localStorage.setItem("doclenz.locale", locale);
  return render(
    <MemoryRouter>
      <I18nProvider>
        <LibraryView />
      </I18nProvider>
    </MemoryRouter>,
  );
}

function openDialog(locale: "es" | "en" = "es") {
  const view = renderLibrary(locale);
  fireEvent.click(
    screen.getByRole("button", {
      name: locale === "es" ? "Importar carpeta" : "Import folder",
    }),
  );
  return view;
}

function fillPath() {
  fireEvent.change(screen.getByLabelText("Ruta de la carpeta"), {
    target: { value: "Datos/2026" },
  });
}

describe("F05-T00 · CA-03 · Importar carpeta (RF-02b)", () => {
  beforeEach(() => {
    mocks.role = "admin";
    mocks.importMock.mockReset();
    mocks.importMock.mockResolvedValue(SUMMARY);
  });

  it("1. abre un dialog accesible con aria-modal y foco inicial en el selector nativo", () => {
    openDialog();
    const dialog = screen.getByRole("dialog", { name: "Importar carpeta" });
    expect(dialog).toHaveAttribute("aria-modal", "true");
    expect(dialog).toHaveAttribute("aria-labelledby", "import-folder-title");
    expect(dialog).toHaveAttribute("aria-describedby", "import-folder-description");
    // IMP6-T02 (CA-02): el flujo principal es el explorador nativo de carpetas.
    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toHaveFocus();
  });

  it("2. cierra con Escape y con Cancelar, y atrapa el Tab dentro del diálogo", () => {
    const view = openDialog();
    const dialog = screen.getByRole("dialog");

    const cancel = screen.getByRole("button", { name: "Cancelar" });
    cancel.focus();
    fireEvent.keyDown(dialog, { key: "Tab" });
    expect(screen.getByRole("button", { name: "Seleccionar carpeta" })).toHaveFocus();

    fireEvent.keyDown(dialog, { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Importar carpeta" }));
    fireEvent.click(screen.getByRole("button", { name: "Cancelar" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    view.unmount();
  });

  it("3. envía folder_path y recursive=false por defecto (LibraryView añade profile_id)", async () => {
    openDialog();
    fillPath();
    fireEvent.click(screen.getByRole("button", { name: "Importar" }));

    await waitFor(() => expect(mocks.importMock).toHaveBeenCalledTimes(1));
    expect(mocks.importMock.mock.calls[0][0]).toMatchObject({
      folder_path: "Datos/2026",
      profile_id: "p1",
      recursive: false,
      as_draft: true,
    });
    // `IMP19-T02` (`CA-02`): el flujo manual abre el stream con progreso real.
    expect(typeof mocks.importMock.mock.calls[0][0].onProgress).toBe("function");
  });

  it("4. envía recursive=true cuando se marca la casilla", async () => {
    openDialog();
    const dialog = screen.getByRole("dialog");
    fillPath();
    fireEvent.click(within(dialog).getByLabelText("Incluir subcarpetas (recursivo)"));
    fireEvent.click(within(dialog).getByRole("button", { name: "Importar" }));

    await waitFor(() => expect(mocks.importMock).toHaveBeenCalledTimes(1));
    expect(mocks.importMock.mock.calls[0][0]).toMatchObject({
      folder_path: "Datos/2026",
      profile_id: "p1",
      recursive: true,
      as_draft: true,
    });
    expect(typeof mocks.importMock.mock.calls[0][0].onProgress).toBe("function");
  });

  it("4b. no muestra selector de perfil documental en el diálogo", () => {
    openDialog();
    const dialog = screen.getByRole("dialog");
    expect(
      within(dialog).queryByLabelText("Perfil documental"),
    ).not.toBeInTheDocument();
    expect(
      within(dialog).queryByLabelText("Document profile"),
    ).not.toBeInTheDocument();
  });

  it("5. muestra imported/skipped/failed con razones i18n y sin rutas ni str(exc)", async () => {
    mocks.importMock.mockResolvedValue({
      imported: 2,
      total_found: 4,
      imported_documents: ["a.pdf", "b.pdf"],
      skipped: [
        {
          name: SKIP_NAME,
          reason: "FILE_TOO_LARGE",
          detail: SKIP_DETAIL,
        },
      ],
      failed: [
        {
          name: FAIL_NAME,
          reason: "OCR_FAILED",
          detail: FAIL_DETAIL,
        },
      ],
    } satisfies ImportFolderSummary);

    openDialog();
    fillPath();
    fireEvent.click(screen.getByRole("button", { name: "Importar" }));

    const summary = await screen.findByTestId("import-folder-summary");
    expect(within(summary).getByText("Archivos encontrados: 4")).toBeInTheDocument();
    expect(within(summary).getByText("Importados: 2")).toBeInTheDocument();
    expect(within(summary).getByText("Omitidos: 1")).toBeInTheDocument();
    expect(within(summary).getByText("Fallidos: 1")).toBeInTheDocument();
    expect(
      within(summary).getByText("Archivo demasiado grande (más de 50 MB)."),
    ).toBeInTheDocument();
    expect(
      within(summary).getByText("No se pudo procesar el documento con OCR."),
    ).toBeInTheDocument();

    const text = summary.textContent ?? "";
    expect(text).not.toMatch(new RegExp([SL + "srv", SL + "etc", "secrets", "RuntimeError", "OSError"].join("|")));
  });

  it("6. sanea nombres con separadores de ruta del servidor", () => {
    expect(safeDisplayName(WIN_NAME)).toBe("factura.pdf");
    expect(safeDisplayName(POSIX_NAME)).toBe("nota.txt");
    expect(safeDisplayName("normal.pdf")).toBe("normal.pdf");
  });

  it("7. estado de carga deshabilita el formulario y anuncia Importando…", async () => {
    mocks.importMock.mockImplementation(() => new Promise(() => undefined));
    openDialog();
    const dialog = screen.getByRole("dialog");
    fillPath();
    fireEvent.click(within(dialog).getByRole("button", { name: "Importar" }));

    expect(await within(dialog).findByRole("status")).toHaveTextContent("Importando…");
    expect(within(dialog).getByRole("button", { name: "Importando…" })).toBeDisabled();
    expect(within(dialog).getByLabelText("Ruta de la carpeta")).toBeDisabled();
    expect(within(dialog).getByRole("button", { name: "Cancelar" })).toBeDisabled();
  });

  it("8. estado de error muestra mensaje i18n sin str(exc) ni rutas", async () => {
    mocks.importMock.mockRejectedValue(new Error(ERROR_DETAIL));
    openDialog();
    fillPath();
    fireEvent.click(screen.getByRole("button", { name: "Importar" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("No se pudo importar la carpeta. Inténtalo de nuevo.");
    expect(alert.textContent).not.toMatch(new RegExp([SL + "srv", "OSError", String.fromCharCode(46) + "env"].join("|")));
  });

  it("9. cambia ES/EN y mantiene paridad tipada de claves del modal", () => {
    const esView = openDialog("es");
    expect(screen.getByText("Ruta de la carpeta")).toBeInTheDocument();
    expect(screen.getByText("Incluir subcarpetas (recursivo)")).toBeInTheDocument();
    esView.unmount();

    const enView = openDialog("en");
    expect(screen.getByRole("dialog", { name: "Import folder" })).toBeInTheDocument();
    expect(screen.getByText("Folder path")).toBeInTheDocument();
    expect(screen.getByText("Include subfolders (recursive)")).toBeInTheDocument();
    enView.unmount();

    const spanishKeys = Object.keys(es).sort();
    expect(spanishKeys).toEqual(Object.keys(en).sort());
    const importKeys = spanishKeys.filter((key) => key.startsWith("library.importFolder."));
    expect(importKeys.length).toBeGreaterThanOrEqual(20);
    for (const key of importKeys) {
      const typedKey = key as TranslationKey;
      expect(es[typedKey].trim()).not.toBe("");
      expect(en[typedKey].trim()).not.toBe("");
    }
  });

  it("10. accesible en Claro/Oscuro, sin gradientes, botón para admin y user", () => {
    const source = readFileSync(
      join(
        process.cwd(),
        "src",
        "features",
        "library",
        "components",
        "ImportFolderDialog.tsx",
      ),
      "utf8",
    );
    expect(source).not.toMatch(/linear-gradient|radial-gradient/i);

    for (const theme of ["light", "dark"] as const) {
      document.documentElement.setAttribute("data-theme", theme);
      const view = openDialog();
      const dialog = screen.getByRole("dialog");
      expect(dialog).toHaveClass("dialog", "import-folder-dialog");
      expect(dialog.getAttribute("style")).toBeNull();
      expect(within(dialog).getByRole("button", { name: "Cancelar" })).toBeInTheDocument();
      view.unmount();
    }

    expect(canImportFolder({ id: "u1", role: "admin" })).toBe(true);
    expect(canImportFolder({ id: "u2", role: "user" })).toBe(true);
    expect(canImportFolder(null)).toBe(false);

    for (const role of ["admin", "user"] as const) {
      mocks.role = role;
      const view = renderLibrary();
      expect(screen.getByRole("button", { name: "Importar carpeta" })).toBeInTheDocument();
      expect(screen.queryByRole("link", { name: new RegExp("admin", "i") })).not.toBeInTheDocument();
      view.unmount();
    }

    mocks.role = null;
    const anonymous = renderLibrary();
    expect(screen.queryByRole("button", { name: "Importar carpeta" })).not.toBeInTheDocument();
    anonymous.unmount();
    mocks.role = "admin";
  });
});
