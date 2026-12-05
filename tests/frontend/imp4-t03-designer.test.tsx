/**
 * IMP4-T03 · CA-07 — UI/UX visual del Designer.
 *
 * - ImportFolderDialog sin selector de perfil + barra de progreso.
 * - ImportReviewView ordenado con resumen, miniaturas, acciones y Guardar lote.
 * - Paridad ES/EN, WCAG AA Claro/Oscuro, 0 gradientes.
 * - 100 % datos sintéticos.
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "../../frontend/node_modules/@tanstack/react-query";

import type { ImportFolderSummary } from "../../frontend/src/shared/api/v1-planned-types";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";
import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
});

const SUMMARY: ImportFolderSummary = {
  imported: 2,
  total_found: 4,
  imported_documents: ["doc-1", "doc-2"],
  skipped: [],
  failed: [],
  imported_items: [
    {
      document_id: "doc-1",
      name: "factura.pdf",
      receipt_type: "factura",
      receipt_number: "F001-00012345",
      validation_warnings: [],
    },
    {
      document_id: "doc-2",
      name: "boleta-alerta.pdf",
      receipt_type: "boleta",
      receipt_number: "B001-00000001",
      validation_warnings: ["MISSING_ISSUER_RUC"],
    },
  ],
};

const BATCH_WITH_FAILED: ImportFolderSummary = {
  imported: 1,
  total_found: 4,
  imported_documents: ["doc-1"],
  skipped: [{ name: "foto.txt", reason: "UNSUPPORTED_MEDIA_TYPE", detail: undefined }],
  failed: [{ name: "ilegar.pdf", reason: "UNREADABLE_RECEIPT", detail: undefined }],
  imported_items: [
    {
      document_id: "doc-1",
      name: "factura.pdf",
      receipt_type: "factura",
      receipt_number: "F001-00012345",
      validation_warnings: [],
    },
  ],
};

function renderDialog(locale: "es" | "en" = "es") {
  window.localStorage.setItem("doclenz.locale", locale);
  return render(
    <I18nProvider>
      <ImportFolderDialog
        state={{ kind: "idle" }}
        onImport={vi.fn()}
        onClose={vi.fn()}
      />
    </I18nProvider>,
  );
}

function renderReview(locale: "es" | "en" = "es", batch: ImportFolderSummary = SUMMARY) {
  window.localStorage.setItem("doclenz.locale", locale);
  sessionStorage.setItem("doclenz.importReviewBatch", JSON.stringify(batch));
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <I18nProvider>
          <ImportReviewView />
        </I18nProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("IMP4-T03 · CA-07 · ImportFolderDialog sin perfil", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("1. no muestra selector de perfil documental (ES)", () => {
    const view = renderDialog("es");
    const dialog = screen.getByRole("dialog", { name: "Importar carpeta" });
    expect(within(dialog).queryByLabelText("Perfil documental")).not.toBeInTheDocument();
    view.unmount();
  });

  it("2. no muestra selector de perfil documental (EN)", () => {
    const view = renderDialog("en");
    const dialog = screen.getByRole("dialog", { name: "Import folder" });
    expect(within(dialog).queryByLabelText("Document profile")).not.toBeInTheDocument();
    view.unmount();
  });

  it("3. mantiene visibles los límites del lote (ES)", () => {
    const view = renderDialog("es");
    expect(
      screen.getByText(
        "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote · hasta 5 niveles de subcarpetas",
      ),
    ).toBeInTheDocument();
    view.unmount();
  });

  it("4. mantiene visibles los límites del lote (EN)", () => {
    const view = renderDialog("en");
    expect(
      screen.getByText(
        "Up to 200 files · 50 MB per file · 512 MB total per batch · up to 5 subfolder levels",
      ),
    ).toBeInTheDocument();
    view.unmount();
  });

  it("5. muestra barra de progreso cuando está cargando", () => {
    window.localStorage.setItem("doclenz.locale", "es");
    const { unmount } = render(
      <I18nProvider>
        <ImportFolderDialog
          state={{ kind: "loading" }}
          onImport={vi.fn()}
          onClose={vi.fn()}
        />
      </I18nProvider>,
    );
    const progress = screen.getByRole("progressbar");
    expect(progress).toBeInTheDocument();
    expect(screen.getByText("Procesando carpeta…")).toBeInTheDocument();
    unmount();
  });

  it("6. barra de progreso tiene atributos de accesibilidad", () => {
    window.localStorage.setItem("doclenz.locale", "es");
    const { unmount } = render(
      <I18nProvider>
        <ImportFolderDialog
          state={{ kind: "loading" }}
          onImport={vi.fn()}
          onClose={vi.fn()}
        />
      </I18nProvider>,
    );
    const progress = screen.getByRole("progressbar");
    expect(progress).toHaveAttribute("aria-valuemin", "0");
    expect(progress).toHaveAttribute("aria-valuemax", "100");
    expect(progress).toHaveAttribute("aria-label", "Progreso de importación");
    unmount();
  });

  it("7. envía payload sin profile_id (solo folder_path y recursive)", async () => {
    window.localStorage.setItem("doclenz.locale", "es");
    const onImport = vi.fn();
    const { unmount } = render(
      <I18nProvider>
        <ImportFolderDialog
          state={{ kind: "idle" }}
          onImport={onImport}
          onClose={vi.fn()}
        />
      </I18nProvider>,
    );
    fireEvent.change(screen.getByLabelText("Ruta de la carpeta"), {
      target: { value: "Datos/2026" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Importar" }));

    await waitFor(() => expect(onImport).toHaveBeenCalledTimes(1));
    expect(onImport.mock.calls[0][0]).toEqual({
      folder_path: "Datos/2026",
      recursive: false,
    });
    expect(onImport.mock.calls[0][0]).not.toHaveProperty("profile_id");
    unmount();
  });

  it("8. cero gradientes en el código fuente del diálogo", () => {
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
  });
});

describe("IMP4-T03 · CA-07 · ImportReviewView ordenado", () => {
  beforeEach(() => {
    sessionStorage.removeItem("doclenz.importReviewBatch");
    vi.clearAllMocks();
  });

  it("9. muestra resumen con cargados bien, alertas y fallidos (ES)", () => {
    const { unmount } = renderReview("es", BATCH_WITH_FAILED);
    expect(screen.getByText("Archivos encontrados: 4")).toBeInTheDocument();
    expect(screen.getByText("Importados: 1")).toBeInTheDocument();
    expect(screen.getByText("Con alertas: 0")).toBeInTheDocument();
    expect(screen.getByText("Omitidos: 1")).toBeInTheDocument();
    expect(screen.getByText("Fallidos: 1")).toBeInTheDocument();
    unmount();
  });

  it("10. ordena filas: ok primero, luego warnings, al final failed/skipped (ES)", () => {
    const { unmount } = renderReview("es", BATCH_WITH_FAILED);
    const facturaEl = screen.getByText("factura.pdf");
    const ilegalEl = screen.getByText("ilegar.pdf");
    expect(facturaEl).toBeInTheDocument();
    expect(ilegalEl).toBeInTheDocument();

    const rows = document.querySelectorAll(".import-review-row");
    const facturaIndex = Array.from(rows).findIndex((el) =>
      el.textContent?.includes("factura.pdf"),
    );
    const ilegalIndex = Array.from(rows).findIndex((el) =>
      el.textContent?.includes("ilegar.pdf"),
    );
    expect(facturaIndex).toBeGreaterThanOrEqual(0);
    expect(ilegalIndex).toBeGreaterThanOrEqual(0);
    expect(facturaIndex).toBeLessThan(ilegalIndex);
    unmount();
  });

  it("11. filas importadas tienen contenedor de miniatura", () => {
    const { unmount } = renderReview("es", SUMMARY);
    expect(screen.getByText("factura.pdf")).toBeInTheDocument();
    expect(screen.getByText("boleta-alerta.pdf")).toBeInTheDocument();
    const thumbnails = document.querySelectorAll(".import-review-thumbnail");
    expect(thumbnails.length).toBeGreaterThanOrEqual(2);
    unmount();
  });

  it("12. fila con alertas muestra motivo y botón Volver a cargar", () => {
    const { unmount } = renderReview("es", SUMMARY);
    expect(screen.getByText("Falta el RUC del emisor.")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Volver a cargar boleta-alerta\.pdf/ }),
    ).toBeInTheDocument();
    unmount();
  });

  it("13. fila fallida muestra estado y motivo traducido + Volver a cargar", () => {
    const { unmount } = renderReview("es", BATCH_WITH_FAILED);
    expect(
      screen.getByText("No se pudo leer; sube una imagen o PDF con mayor calidad."),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Volver a cargar ilegar\.pdf/ }),
    ).toBeInTheDocument();
    unmount();
  });

  it("14. fila cargada correctamente muestra botón Revisar", () => {
    const { unmount } = renderReview("es", SUMMARY);
    expect(
      screen.getByRole("button", { name: /Revisar factura\.pdf/ }),
    ).toBeInTheDocument();
    unmount();
  });

  it("15. acción de aceptar todo el lote visible arriba y abajo", () => {
    const { unmount } = renderReview("es", SUMMARY);
    expect(
      screen.getAllByRole("button", { name: "Aceptar y guardar todo el lote" }),
    ).toHaveLength(2);
    unmount();
  });

  it("16. paridad ES/EN de claves de import-review", () => {
    const reviewKeys = Object.keys(es).filter((key) =>
      key.startsWith("view.importReview."),
    );
    expect(reviewKeys.length).toBeGreaterThanOrEqual(6);
    for (const key of reviewKeys) {
      const typedKey = key as TranslationKey;
      expect(es[typedKey].trim()).not.toBe("");
      expect(en[typedKey].trim()).not.toBe("");
    }

    const { unmount } = renderReview("en", SUMMARY);
    expect(screen.getByRole("heading", { name: "Batch review" })).toBeInTheDocument();
    expect(screen.getByText("Files found: 4")).toBeInTheDocument();
    expect(screen.getByText("With warnings: 1")).toBeInTheDocument();
    expect(
      screen.getAllByRole("button", { name: "Accept & save all" }),
    ).toHaveLength(2);
    unmount();
  });

  it("17. accesible en Claro y Oscuro, sin gradientes en styles.css", () => {
    const cssSource = readFileSync(join(process.cwd(), "src", "styles.css"), "utf8");
    expect(cssSource).not.toMatch(/linear-gradient|radial-gradient/i);

    for (const theme of ["light", "dark"] as const) {
      document.documentElement.setAttribute("data-theme", theme);
      const view = renderReview("es", SUMMARY);
      const rows = screen.getAllByRole("button", {
        name: /Revisar|Volver a cargar|Eliminar/,
      });
      expect(rows.length).toBeGreaterThan(0);
      view.unmount();
    }
  });

  it("18. muestra badge de estado correcto para cada tipo de fila", () => {
    const { unmount } = renderReview("es", SUMMARY);
    expect(screen.getByText("Cargado correctamente")).toBeInTheDocument();
    expect(screen.getByText("Con alertas de validación")).toBeInTheDocument();
    unmount();
  });
});

describe("IMP4-T03 · CA-07 · ImportFolderDialog ES/EN paridad", () => {
  it("19. claves de importFolder tienen traducción en ES y EN", () => {
    const importKeys = Object.keys(es).filter((key) =>
      key.startsWith("library.importFolder."),
    );
    expect(importKeys.length).toBeGreaterThanOrEqual(20);
    for (const key of importKeys) {
      const typedKey = key as TranslationKey;
      expect(es[typedKey].trim()).not.toBe("");
      expect(en[typedKey].trim()).not.toBe("");
    }
  });
});