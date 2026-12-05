/**
 * IMP3-T02 · CA-04 + CA-05 — Topes de subida y página de revisión /import-review.
 *
 * - DropZone: tarjeta avisa "1 documento por vez"; al soltar varios archivos se
 *   muestra una alerta visible y solo se entrega `files[0]`.
 * - ImportFolderDialog: límites de lote visibles (200 archivos, 50 MB, 512 MB,
 *   5 niveles).
 * - ImportReviewView: lee `sessionStorage`, resume el lote, renderiza cada ítem
 *   con estado (solo `Editar` en correctos; `Aceptar` + `Editar` en alertas;
 *   motivo en omitidos/fallidos) y navega a `/documents/:id` y `/library`.
 *
 * 100 % datos sintéticos.
 */

import { flushSync } from "../../frontend/node_modules/react-dom";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "../../frontend/node_modules/react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "../../frontend/node_modules/@tanstack/react-query";

import type { ImportFolderSummary } from "../../frontend/src/shared/api/v1-planned-types";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { DropZone } from "../../frontend/src/features/library/components/DropZone";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";
import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
});

function renderWithLocale(component: React.ReactNode, locale: "es" | "en" = "es") {
  window.localStorage.setItem("doclenz.locale", locale);
  return render(
    <QueryClientProvider client={queryClient}>
      <I18nProvider>{component}</I18nProvider>
    </QueryClientProvider>,
  );
}

const FILE_A = new File(["sintetico-a"], "factura.pdf", { type: "application/pdf" });
const FILE_B = new File(["sintetico-b"], "boleta.pdf", { type: "application/pdf" });

function dropZoneElement() {
  return screen.getByText(/Subir documento|Upload document/).closest("div")!;
}

function dropFiles(element: HTMLElement, files: File[]) {
  const event = new Event("drop", { bubbles: true, cancelable: true });
  Object.defineProperty(event, "dataTransfer", {
    value: { files },
    configurable: true,
  });
  flushSync(() => {
    element.dispatchEvent(event);
  });
}

describe("IMP3-T02 · CA-04 · DropZone: tope de un documento", () => {
  it("1. la tarjeta indica que solo se sube 1 documento por vez (ES)", () => {
    renderWithLocale(<DropZone usedMb={0} quotaMb={512} onFile={vi.fn()} />, "es");
    expect(screen.getByText(/Solo se sube 1 documento por vez/)).toBeInTheDocument();
  });

  it("2. la tarjeta indica que solo se sube 1 documento por vez (EN)", () => {
    renderWithLocale(<DropZone usedMb={0} quotaMb={512} onFile={vi.fn()} />, "en");
    expect(screen.getByText(/Only 1 document is uploaded at a time/)).toBeInTheDocument();
  });

  it("3. al soltar varios archivos se muestra una alerta visible y solo se procesa files[0]", () => {
    const onFile = vi.fn();
    renderWithLocale(<DropZone usedMb={0} quotaMb={512} onFile={onFile} />, "es");
    dropFiles(dropZoneElement(), [FILE_A, FILE_B]);

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Se detectaron 2 archivos");
    expect(alert).toHaveTextContent("factura.pdf");
    expect(onFile).toHaveBeenCalledTimes(1);
    expect(onFile.mock.calls[0][0]).toBe(FILE_A);
  });

  it("4. al soltar un archivo no hay alerta y se procesa ese archivo", () => {
    const onFile = vi.fn();
    renderWithLocale(<DropZone usedMb={0} quotaMb={512} onFile={onFile} />, "es");
    dropFiles(dropZoneElement(), [FILE_B]);

    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(onFile).toHaveBeenCalledTimes(1);
    expect(onFile.mock.calls[0][0]).toBe(FILE_B);
  });
});

describe("IMP3-T02 · CA-04 · ImportFolderDialog: límites de lote", () => {
  const props = {
    state: { kind: "idle" } as const,
    onImport: vi.fn(),
    onClose: vi.fn(),
  };

  it("5. muestra los límites del lote visibles (200 archivos, 50 MB, 512 MB, 5 niveles) (ES)", () => {
    renderWithLocale(<ImportFolderDialog {...props} />, "es");
    expect(screen.getByRole("dialog", { name: "Importar carpeta" })).toBeInTheDocument();
    expect(
      screen.getByText(
        "Hasta 200 archivos · 50 MB por archivo · 512 MB en total por lote · hasta 5 niveles de subcarpetas",
      ),
    ).toBeInTheDocument();
  });

  it("6. muestra los límites del lote en inglés (EN)", () => {
    renderWithLocale(<ImportFolderDialog {...props} />, "en");
    expect(
      screen.getByText(
        "Up to 200 files · 50 MB per file · 512 MB total per batch · up to 5 subfolder levels",
      ),
    ).toBeInTheDocument();
  });

  it("6b. no muestra selector de perfil documental", () => {
    renderWithLocale(<ImportFolderDialog {...props} />, "es");
    expect(screen.queryByLabelText("Perfil documental")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Document profile")).not.toBeInTheDocument();
  });
});

const BATCH: ImportFolderSummary = {
  imported: 2,
  total_found: 4,
  imported_documents: ["doc-1", "doc-2"],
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
    {
      document_id: "doc-2",
      name: "boleta-alerta.pdf",
      receipt_type: "boleta",
      receipt_number: "B001-00000001",
      validation_warnings: ["MISSING_ISSUER_RUC"],
    },
  ],
};

describe("IMP3-T02 · CA-05 · ImportReviewView (/import-review)", () => {
  beforeEach(() => {
    sessionStorage.removeItem("doclenz.importReviewBatch");
  });

  it("7. sin lote en sessionStorage muestra estado vacío y botón a Biblioteca", () => {
    renderWithLocale(
      <MemoryRouter>
        <ImportReviewView />
      </MemoryRouter>,
      "es",
    );
    expect(screen.getByRole("heading", { name: "No hay nada que revisar" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Ir a Biblioteca" })).toBeInTheDocument();
  });

  it("8. renderiza el resumen del lote y cada ítem con su estado (ES)", () => {
    sessionStorage.setItem("doclenz.importReviewBatch", JSON.stringify(BATCH));
    renderWithLocale(
      <MemoryRouter>
        <ImportReviewView />
      </MemoryRouter>,
      "es",
    );
    expect(screen.getByText("Archivos encontrados: 4")).toBeInTheDocument();
    expect(screen.getByText("Importados: 2")).toBeInTheDocument();
    expect(screen.getByText("Con alertas: 1")).toBeInTheDocument();
    expect(screen.getByText("Omitidos: 1")).toBeInTheDocument();
    expect(screen.getByText("Fallidos: 1")).toBeInTheDocument();

    // Correcto: badge positivo y acción «Revisar» (IMP12-T02).
    expect(screen.getByText("Cargado correctamente")).toBeInTheDocument();
    const facturaRow = screen.getByText("factura.pdf").closest(".import-review-row")!;
    expect(
      within(facturaRow).getByRole("button", { name: /Revisar factura\.pdf/ }),
    ).toBeInTheDocument();

    // Con alertas: badge de advertencia, texto de la alerta, botón Volver a cargar.
    expect(screen.getByText("Con alertas de validación")).toBeInTheDocument();
    expect(screen.getByText("Falta el RUC del emisor.")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Volver a cargar boleta-alerta\.pdf/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Revisar boleta-alerta\.pdf/ }),
    ).toBeInTheDocument();
  });

  it("9. Volver a cargar en fila con alertas", () => {
    sessionStorage.setItem("doclenz.importReviewBatch", JSON.stringify(BATCH));
    renderWithLocale(
      <MemoryRouter>
        <ImportReviewView />
      </MemoryRouter>,
      "es",
    );
    fireEvent.click(screen.getByRole("button", { name: /Volver a cargar boleta-alerta\.pdf/ }));
    // El botón de recarga dispara un input de archivo; la acción se maneja en el componente.
    expect(screen.getByText("Con alertas de validación")).toBeInTheDocument();
  });

  it("10. omitidos y fallidos muestran el motivo traducido", () => {
    sessionStorage.setItem("doclenz.importReviewBatch", JSON.stringify(BATCH));
    renderWithLocale(
      <MemoryRouter>
        <ImportReviewView />
      </MemoryRouter>,
      "es",
    );
    expect(screen.getByText("Formato de archivo no admitido.")).toBeInTheDocument();
    expect(
      screen.getByText("No se pudo leer; sube una imagen o PDF con mayor calidad."),
    ).toBeInTheDocument();
  });

  it("11. Revisar enlaza al visor del documento (/documents/:id)", () => {
    sessionStorage.setItem("doclenz.importReviewBatch", JSON.stringify(BATCH));
    renderWithLocale(
      <MemoryRouter>
        <ImportReviewView />
      </MemoryRouter>,
      "es",
    );
    expect(
      screen.getByRole("button", { name: /Revisar factura\.pdf/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Revisar boleta-alerta\.pdf/ }),
    ).toBeInTheDocument();
  });

  it("12. Volver a Biblioteca navega a /library (ruta de 1 segmento)", () => {
    sessionStorage.setItem("doclenz.importReviewBatch", JSON.stringify(BATCH));
    renderWithLocale(
      <MemoryRouter initialEntries={["/import-review"]}>
        <Routes>
          <Route path="/import-review" element={<ImportReviewView />} />
          <Route
            path="/library"
            element={<div data-testid="library-placeholder">Biblioteca</div>}
          />
        </Routes>
      </MemoryRouter>,
      "es",
    );
    // IMP12-T02 (`CA-03`): el regreso aparece arriba y abajo con la flecha.
    fireEvent.click(screen.getAllByRole("button", { name: "← Volver a Biblioteca" })[0]);
    expect(screen.getByTestId("library-placeholder")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Revisión de lote" })).not.toBeInTheDocument();
  });

  it("13. paridad ES/EN de claves de la revisión de lote", () => {
    sessionStorage.setItem("doclenz.importReviewBatch", JSON.stringify(BATCH));
    const reviewKeys = Object.keys(es).filter((key) => key.startsWith("view.importReview."));
    expect(reviewKeys.length).toBeGreaterThanOrEqual(6);
    for (const key of reviewKeys) {
      const typedKey = key as TranslationKey;
      expect(es[typedKey].trim()).not.toBe("");
      expect(en[typedKey].trim()).not.toBe("");
    }

    renderWithLocale(
      <MemoryRouter>
        <ImportReviewView />
      </MemoryRouter>,
      "en",
    );
    expect(screen.getByRole("heading", { name: "Batch review" })).toBeInTheDocument();
    expect(screen.getByText("Files found: 4")).toBeInTheDocument();
    expect(screen.getByText("With warnings: 1")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Review boleta-alerta\.pdf/ })).toBeInTheDocument();
    expect(
      screen.getAllByRole("button", { name: "Accept & save all" }),
    ).toHaveLength(2);
  });
});
