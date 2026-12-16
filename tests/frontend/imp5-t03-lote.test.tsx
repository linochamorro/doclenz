/**
 * IMP5-T03 · Fase 1 (Developer) — lote `as_draft`, recarga real, errores con
 * rollback, contadores honestos, miniaturas revocadas, filtro de Biblioteca en
 * servidor, mapeo ES/EN de errores de importación/subida y `chunks` en tipos.
 *
 * Datos 100 % sintéticos. Solo se mockean la capa HTTP y el rol de sesión; los
 * hooks de React Query y los componentes se ejecutan de verdad.
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type {
  DocumentChunkDto,
  DocumentDetail,
  ImportFolderSummary,
} from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { ApiError } from "../../frontend/src/shared/api/client";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import {
  importRequestErrorKey,
  reasonTranslationKey,
} from "../../frontend/src/features/library/importFolder";
import { uploadErrorKey } from "../../frontend/src/features/receipts/receiptModel";

const requestMock = vi.hoisted(() => vi.fn());
const requestBlobMock = vi.hoisted(() => vi.fn());
const requestWithProgressMock = vi.hoisted(() => vi.fn());
const requestNdjsonStreamMock = vi.hoisted(() => vi.fn());

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: requestMock,
    requestBlob: requestBlobMock,
    requestWithProgress: requestWithProgressMock,
    // `P05BP-T01` (`L01`): estos casos cubren el flujo legado; el stream
    // moderno se prueba en `imp19-t02-import-stream.test.tsx`.
    requestNdjsonStream: requestNdjsonStreamMock,
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: { id: "u1", role: "admin" } }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";

const STORAGE_KEY = "doclenz.importReviewBatch";
const DOCUMENTS_PATH = endpoints.documents();

function wrap(node: ReactNode) {
  return (
    <QueryProvider retry={0}>
      <MemoryRouter>
        <I18nProvider>{node}</I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
}

function makeFile(name: string, type = "image/png") {
  return new File(["contenido-sintetico"], name, { type });
}

function makeDocument(id: string, profile: "boleta" | "factura" = "boleta") {
  return {
    id,
    title: `${id}.pdf`,
    profile_id: profile,
    document_date: "2026-11-10",
    status: "done",
    page_count: 1,
    uploaded_by: "u1",
    created_at: "2026-11-10T10:00:00Z",
    receipt: {
      id: `receipt-${id}`,
      receipt_type: profile,
      receipt_number: profile === "boleta" ? "B001-00000001" : "F001-00000001",
      issuer_name: "Emisor Sintético",
      issue_date: "2026-11-10",
      total_amount: "25.90",
      currency: "PEN",
      validation_warnings_json: [],
    },
  };
}

function documentDetail(
  id: string,
  receipt: Record<string, unknown> | null = {
    id: `receipt-${id}`,
    receipt_type: "boleta",
    receipt_number: "B001-00000001",
    issuer_name: "Emisor Sintético",
    issue_date: "2026-11-10",
    total_amount: "25.90",
    validation_warnings_json: [],
  },
) {
  return {
    id,
    title: id,
    original_filename: `${id}.png`,
    mime_type: "image/png",
    detected_format: "png",
    size_bytes: 123,
    ocr_status: "done",
    profile_id: "boleta",
    uploaded_by: "u1",
    can_delete: true,
    chunks: [],
    pages: [],
    fields: [],
    receipt,
  } as never;
}

function importedItem(
  documentId: string,
  name: string,
  receiptType: "boleta" | "factura",
  receiptNumber: string,
  warnings: string[] = [],
) {
  return {
    document_id: documentId,
    name,
    receipt_type: receiptType,
    receipt_number: receiptNumber,
    validation_warnings: warnings,
  };
}

function storeBatch(batch: ImportFolderSummary) {
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(batch));
}

/** Mock base para LibraryView: listado, cuota y catálogo de perfiles. */
function mockLibraryBase(
  listFor: (path: string) => { items: unknown[]; total: number; page: number; page_size: number },
) {
  requestMock.mockImplementation((method: string, path: string) => {
    if (method === "GET" && (path === DOCUMENTS_PATH || path.startsWith(`${DOCUMENTS_PATH}?`))) {
      return Promise.resolve(listFor(path));
    }
    if (method === "GET" && path === endpoints.quota()) {
      return Promise.resolve({ used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false });
    }
    if (method === "GET" && path === endpoints.profiles()) {
      return Promise.resolve({ items: [{ id: "boleta", name: "Boleta" }], total: 1 });
    }
    return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
  });
}

function captureFileInputClick() {
  let captured: HTMLInputElement | null = null;
  const spy = vi
    .spyOn(HTMLInputElement.prototype, "click")
    .mockImplementation(function capture(this: HTMLInputElement) {
      captured = this;
    });
  return {
    read: () => captured,
    restore: () => spy.mockRestore(),
  };
}

let objectUrlCount = 0;
let revokeMock: ReturnType<typeof vi.fn>;

beforeEach(() => {
  vi.clearAllMocks();
  requestNdjsonStreamMock.mockResolvedValue("unsupported");
  sessionStorage.removeItem(STORAGE_KEY);
  window.localStorage.setItem("doclenz.locale", "es");
  objectUrlCount = 0;
  revokeMock = vi.fn();
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(() => `blob:doclenz-t03-${++objectUrlCount}`),
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: revokeMock,
  });
  requestBlobMock.mockResolvedValue({
    blob: new Blob(["miniatura-sintetica"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("IMP5-T03 · A03 · lote como borrador", () => {
  it("1. `handleImport` envía as_draft=true y no publica documentos antes de «Guardar lote»", async () => {
    const summary: ImportFolderSummary = {
      imported: 1,
      total_found: 1,
      imported_documents: ["doc-draft"],
      skipped: [],
      failed: [],
      imported_items: [importedItem("doc-draft", "boleta.pdf", "boleta", "B001-00000001")],
    };
    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && (path === DOCUMENTS_PATH || path.startsWith(`${DOCUMENTS_PATH}?`))) {
        return Promise.resolve({ items: [], total: 0, page: 1, page_size: 10 });
      }
      if (method === "GET" && path === endpoints.quota()) {
        return Promise.resolve({ used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false });
      }
      if (method === "GET" && path === endpoints.profiles()) {
        return Promise.resolve({ items: [{ id: "boleta", name: "Boleta" }], total: 1 });
      }
      if (method === "POST" && path === endpoints.importFolder()) {
        return Promise.resolve(summary);
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });

    render(wrap(<LibraryView />));
    await screen.findByText("Todavía no hay documentos");
    fireEvent.click(screen.getByRole("button", { name: "Importar carpeta" }));
    fireEvent.change(screen.getByLabelText("Ruta de la carpeta"), {
      target: { value: "Datos/2026" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Importar" }));

    await waitFor(() =>
      expect(requestMock).toHaveBeenCalledWith("POST", endpoints.importFolder(), {
        folder_path: "Datos/2026",
        profile_id: "boleta",
        recursive: false,
        as_draft: true,
      }),
    );
    await waitFor(() =>
      expect(sessionStorage.getItem(STORAGE_KEY)).toContain("doc-draft"),
    );
    // El borrador no se pinta en la tabla de Biblioteca: sigue vacía.
    expect(screen.getByText("Todavía no hay documentos")).toBeInTheDocument();
    expect(screen.queryByText("B001-00000001")).not.toBeInTheDocument();
  });
});

describe("IMP5-T03 · A04 · «Volver a cargar» reemplaza sin descartar el archivo", () => {
  const batch: ImportFolderSummary = {
    imported: 1,
    total_found: 1,
    imported_documents: ["doc-1"],
    skipped: [],
    failed: [],
    imported_items: [importedItem("doc-1", "factura.pdf", "factura", "F001-00000001")],
  };

  function mockReviewRequests(overrides: { deleteReject?: boolean; confirmReject?: boolean } = {}) {
    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && path === endpoints.document("doc-1")) {
        return Promise.resolve(
          documentDetail("doc-1", {
            id: "receipt-1",
            receipt_type: "factura",
            receipt_number: "F001-00000001",
            issuer_name: "Proveedor Sintético",
            issue_date: "2026-11-05",
            total_amount: "118.00",
            validation_warnings_json: [],
          }),
        );
      }
      if (method === "DELETE" && path === endpoints.document("doc-1")) {
        return overrides.deleteReject
          ? Promise.reject(new ApiError(500, "DOCUMENT_DELETE_FAILED"))
          : Promise.resolve(undefined);
      }
      if (method === "POST" && path === endpoints.confirmBatch()) {
        return overrides.confirmReject
          ? Promise.reject(new ApiError(500, "DOCUMENT_CONFIRM_FAILED"))
          : Promise.resolve({ confirmed: 1, document_ids: ["doc-1"] });
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });
  }

  it("2. sube el nuevo archivo como draft y solo después elimina el documento anterior", async () => {
    storeBatch(batch);
    mockReviewRequests();
    let resolveUpload!: (value: unknown) => void;
    requestWithProgressMock.mockReturnValue(
      new Promise((resolve) => {
        resolveUpload = resolve;
      }),
    );

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("factura.pdf")).toBeInTheDocument());

    const picker = captureFileInputClick();
    fireEvent.click(screen.getByRole("button", { name: /Volver a cargar factura\.pdf/ }));
    fireEvent.change(picker.read()!, {
      target: { files: [makeFile("factura-corregida.pdf")] },
    });
    picker.restore();

    await waitFor(() => expect(requestWithProgressMock).toHaveBeenCalledTimes(1));
    const form = requestWithProgressMock.mock.calls[0][2] as FormData;
    expect(form.get("review_status")).toBe("draft");
    expect(form.get("title")).toBe("factura-corregida.pdf");

    // Mientras la subida no termina no se borra nada.
    expect(requestMock.mock.calls.some((call) => call[0] === "DELETE")).toBe(false);

    resolveUpload(
      documentDetail("doc-new", {
        id: "receipt-new",
        receipt_type: "factura",
        receipt_number: "F001-00000999",
        issuer_name: "Proveedor Corregido",
        issue_date: "2026-11-20",
        total_amount: "118.00",
        validation_warnings_json: [],
      }),
    );

    await waitFor(() =>
      expect(requestMock).toHaveBeenCalledWith("DELETE", endpoints.document("doc-1")),
    );
    await waitFor(() => expect(screen.queryByText("factura.pdf")).toBeNull());
    const newRow = screen.getByText("factura-corregida.pdf").closest(".import-review-row")!;
    expect(within(newRow).getByText("F001-00000999")).toBeInTheDocument();
    expect(within(newRow).getByText("Proveedor Corregido")).toBeInTheDocument();
  });

  it("3. si la subida falla conserva la fila y nunca elimina el documento", async () => {
    storeBatch(batch);
    mockReviewRequests();
    requestWithProgressMock.mockRejectedValue(new ApiError(422, "INVALID_IMAGE"));

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("factura.pdf")).toBeInTheDocument());

    const picker = captureFileInputClick();
    fireEvent.click(screen.getByRole("button", { name: /Volver a cargar factura\.pdf/ }));
    fireEvent.change(picker.read()!, {
      target: { files: [makeFile("imagen-danada.png")] },
    });
    picker.restore();

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "La imagen está dañada o no se pudo decodificar.",
      ),
    );
    expect(screen.getByText("factura.pdf")).toBeInTheDocument();
    expect(screen.queryByText("imagen-danada.png")).toBeNull();
    expect(requestMock.mock.calls.some((call) => call[0] === "DELETE")).toBe(false);
  });

  it("4. si falla eliminar el anterior avisa y conserva el archivo nuevo", async () => {
    storeBatch(batch);
    mockReviewRequests({ deleteReject: true });
    requestWithProgressMock.mockResolvedValue(
      documentDetail("doc-new", {
        id: "receipt-new",
        receipt_type: "factura",
        receipt_number: "F001-00000888",
        issuer_name: "Proveedor Corregido",
        issue_date: "2026-11-20",
        total_amount: "118.00",
        validation_warnings_json: [],
      }),
    );

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("factura.pdf")).toBeInTheDocument());

    const picker = captureFileInputClick();
    fireEvent.click(screen.getByRole("button", { name: /Volver a cargar factura\.pdf/ }));
    fireEvent.change(picker.read()!, {
      target: { files: [makeFile("factura-corregida.pdf")] },
    });
    picker.restore();

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "El archivo nuevo se cargó, pero no se pudo eliminar el anterior.",
      ),
    );
    expect(screen.getByText("factura-corregida.pdf")).toBeInTheDocument();
    expect(screen.getByText("F001-00000888")).toBeInTheDocument();
  });
});

describe("IMP5-T03 · M08 · errores explícitos y rollback de fila", () => {
  const batch: ImportFolderSummary = {
    imported: 1,
    total_found: 1,
    imported_documents: ["doc-1"],
    skipped: [],
    failed: [],
    imported_items: [importedItem("doc-1", "boleta.pdf", "boleta", "B001-00000001")],
  };

  function mockReview(deleteReject = false, confirmReject = false) {
    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && path === endpoints.document("doc-1")) {
        return Promise.resolve(documentDetail("doc-1"));
      }
      if (method === "DELETE" && path === endpoints.document("doc-1")) {
        return deleteReject
          ? Promise.reject(new ApiError(500, "DOCUMENT_DELETE_FAILED"))
          : Promise.resolve(undefined);
      }
      if (method === "POST" && path === endpoints.confirmBatch()) {
        return confirmReject
          ? Promise.reject(new ApiError(500, "DOCUMENT_CONFIRM_FAILED"))
          : Promise.resolve({ confirmed: 1, document_ids: ["doc-1"] });
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });
  }

  it("5. si falla «Eliminar» restaura la fila y muestra un aviso", async () => {
    storeBatch(batch);
    mockReview(true);

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("boleta.pdf")).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: /Eliminar boleta\.pdf/ }));

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "No se pudo eliminar el documento. La fila se restauró.",
      ),
    );
    expect(screen.getByText("boleta.pdf")).toBeInTheDocument();
    expect(screen.getByText("Importados: 1")).toBeInTheDocument();
  });

  it("6. si falla «Aceptar y guardar todo el lote» avisa y no navega fuera de la revisión", async () => {
    storeBatch(batch);
    mockReview(false, true);

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("boleta.pdf")).toBeInTheDocument());

    fireEvent.click(screen.getByTestId("import-accept-all-bottom"));

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "No se pudo guardar el lote. Inténtalo de nuevo.",
      ),
    );
    expect(screen.getByRole("heading", { name: "Revisión de lote" })).toBeInTheDocument();
  });
});

describe("IMP5-T03 · B01/B02/B06 · contadores, progreso y miniaturas", () => {
  const batch: ImportFolderSummary = {
    imported: 1,
    total_found: 3,
    imported_documents: ["doc-1"],
    skipped: [{ name: "foto.txt", reason: "UNSUPPORTED_EXTENSION" }],
    failed: [{ name: "borrosa.png", reason: "UNREADABLE_RECEIPT" }],
    imported_items: [importedItem("doc-1", "boleta.pdf", "boleta", "B001-00000001")],
  };

  function mockReview() {
    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && path === endpoints.document("doc-1")) {
        return Promise.resolve(documentDetail("doc-1"));
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });
  }

  it("7. «Omitidos» se contabiliza separado de «Fallidos»", async () => {
    storeBatch(batch);
    mockReview();

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("boleta.pdf")).toBeInTheDocument());

    expect(screen.getByText("Omitidos: 1")).toBeInTheDocument();
    expect(screen.getByText("Fallidos: 1")).toBeInTheDocument();
    expect(screen.queryByText("Fallidos: 2")).toBeNull();
  });

  it("8. el progreso del lote es indeterminado (no fijo en 0) y se anuncia", () => {
    render(
      <I18nProvider>
        <ImportFolderDialog state={{ kind: "loading" }} onImport={vi.fn()} onClose={vi.fn()} />
      </I18nProvider>,
    );
    const progress = screen.getByRole("progressbar");
    expect(progress).not.toHaveAttribute("aria-valuenow");
    expect(progress).toHaveAttribute("aria-valuetext", "Procesando carpeta…");
    expect(screen.getByText("Procesando carpeta…")).toBeInTheDocument();
  });

  it("9. revoca los ObjectURL de las miniaturas al desmontar", async () => {
    storeBatch(batch);
    mockReview();

    const view = render(wrap(<ImportReviewView />));
    await waitFor(() => expect(document.querySelector(".import-review-thumb")).not.toBeNull());
    const image = document.querySelector(".import-review-thumb") as HTMLImageElement;
    const url = image.getAttribute("src")!;
    expect(url).toMatch(/^blob:/);

    view.unmount();
    expect(revokeMock).toHaveBeenCalledWith(url);
  });

  it("10. revoca la miniatura del documento reemplazado", async () => {
    storeBatch(batch);
    mockReview();
    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && path === endpoints.document("doc-1")) {
        return Promise.resolve(documentDetail("doc-1"));
      }
      if (method === "DELETE" && path === endpoints.document("doc-1")) {
        return Promise.resolve(undefined);
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });
    requestWithProgressMock.mockResolvedValue(
      documentDetail("doc-new", {
        id: "receipt-new",
        receipt_type: "boleta",
        receipt_number: "B001-00000777",
        issuer_name: "Emisor Corregido",
        issue_date: "2026-11-20",
        total_amount: "25.90",
        validation_warnings_json: [],
      }),
    );

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(document.querySelector(".import-review-thumb")).not.toBeNull());
    const oldUrl = (
      document.querySelector(".import-review-thumb") as HTMLImageElement
    ).getAttribute("src")!;

    const picker = captureFileInputClick();
    fireEvent.click(screen.getByRole("button", { name: /Volver a cargar boleta\.pdf/ }));
    fireEvent.change(picker.read()!, { target: { files: [makeFile("boleta-nueva.pdf")] } });
    picker.restore();

    await waitFor(() => expect(screen.getByText("boleta-nueva.pdf")).toBeInTheDocument());
    await waitFor(() => expect(revokeMock).toHaveBeenCalledWith(oldUrl));
  });
});

describe("IMP5-T03 · M07 · filtro de Biblioteca en servidor", () => {
  it("11. envía profile_id, vuelve a la página 1 al filtrar y usa el mensaje de página vacía", async () => {
    const listFor = (path: string) => {
      if (path.includes("profile_id=boleta")) {
        return { items: [], total: 0, page: 1, page_size: 10 };
      }
      const page = path.includes("page=2") ? 2 : 1;
      return {
        items: Array.from({ length: 10 }, (_value, index) =>
          makeDocument(`doc-${page}-${index + 1}`),
        ),
        total: 25,
        page,
        page_size: 10,
      };
    };
    mockLibraryBase(listFor);

    render(wrap(<LibraryView />));
    await screen.findAllByText("B001-00000001");

    // Página 2: el listado se pide al servidor.
    fireEvent.click(screen.getByRole("button", { name: "Siguiente" }));
    await waitFor(() => {
      const last = String(requestMock.mock.calls.at(-1)?.[1] ?? "");
      expect(last).toContain("page=2");
    });
    expect(await screen.findByText("2 / 3")).toBeInTheDocument();

    // Al cambiar de filtro se vuelve a la página 1 y se filtra en servidor.
    fireEvent.click(screen.getByRole("button", { name: "Boletas" }));
    await waitFor(() =>
      expect(requestMock).toHaveBeenCalledWith(
        "GET",
        `${DOCUMENTS_PATH}?profile_id=boleta&page=1&page_size=10`,
        undefined,
        expect.anything(),
      ),
    );

    // Sin boletas en el resultado: mensaje de «sin resultados», nunca el de
    // biblioteca totalmente vacía.
    expect(await screen.findByText("Sin resultados")).toBeInTheDocument();
    expect(screen.queryByText("Todavía no hay documentos")).toBeNull();
  });
});

describe("IMP5-T03 · D08/U05 · errores de importación y de archivos", () => {
  it("12. mapea códigos de petición de importación a claves ES/EN específicas", () => {
    expect(importRequestErrorKey(new ApiError(422, "FOLDER_NOT_FOUND"))).toBe(
      "library.importFolder.error.folderNotFound",
    );
    expect(importRequestErrorKey(new ApiError(422, "NOT_A_DIRECTORY"))).toBe(
      "library.importFolder.error.notADirectory",
    );
    expect(importRequestErrorKey(new ApiError(403, "PROTECTED_PATH"))).toBe(
      "library.importFolder.error.protectedPath",
    );
    expect(importRequestErrorKey(new ApiError(403, "PATH_OUTSIDE_ALLOWED_ROOT"))).toBe(
      "library.importFolder.error.pathOutsideRoot",
    );
    // Código desconocido: se conserva el aviso genérico de red.
    expect(importRequestErrorKey(new Error("boom"))).toBe(
      "library.importFolder.error.network",
    );

    for (const key of [
      "library.importFolder.error.folderNotFound",
      "library.importFolder.error.notADirectory",
      "library.importFolder.error.protectedPath",
      "library.importFolder.error.pathOutsideRoot",
    ] as TranslationKey[]) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
    }
  });

  it("13. muestra el código real de la petición de importación en el diálogo", async () => {
    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && (path === DOCUMENTS_PATH || path.startsWith(`${DOCUMENTS_PATH}?`))) {
        return Promise.resolve({ items: [], total: 0, page: 1, page_size: 10 });
      }
      if (method === "GET" && path === endpoints.quota()) {
        return Promise.resolve({ used_mb: 0, quota_mb: 512, usage_ratio: 0, blocked: false });
      }
      if (method === "GET" && path === endpoints.profiles()) {
        return Promise.resolve({ items: [{ id: "boleta", name: "Boleta" }], total: 1 });
      }
      if (method === "POST" && path === endpoints.importFolder()) {
        return Promise.reject(new ApiError(422, "FOLDER_NOT_FOUND"));
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });

    render(wrap(<LibraryView />));
    await screen.findByText("Todavía no hay documentos");
    fireEvent.click(screen.getByRole("button", { name: "Importar carpeta" }));
    fireEvent.change(screen.getByLabelText("Ruta de la carpeta"), {
      target: { value: "Datos/inexistente" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Importar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "No se encontró la carpeta indicada.",
    );
  });

  it("14. mapea archivos corruptos o vacíos a mensajes claros (U05)", () => {
    expect(uploadErrorKey(new ApiError(422, "INVALID_UPLOAD"))).toBe(
      "receipt.error.INVALID_UPLOAD",
    );
    expect(uploadErrorKey(new ApiError(422, "INVALID_IMAGE"))).toBe(
      "receipt.error.INVALID_IMAGE",
    );
    expect(uploadErrorKey(new ApiError(413, "PDF_TOO_MANY_PAGES"))).toBe(
      "receipt.error.PDF_TOO_MANY_PAGES",
    );
    expect(uploadErrorKey(new ApiError(413, "FILE_TOO_LARGE"))).toBe(
      "receipt.error.FILE_TOO_LARGE",
    );
    expect(uploadErrorKey(new ApiError(413, "STORAGE_QUOTA_EXCEEDED"))).toBe(
      "receipt.error.STORAGE_QUOTA_EXCEEDED",
    );
    expect(uploadErrorKey(new ApiError(500, "OCURRENCIA_DESCONOCIDA"))).toBe(
      "receipt.error.UNKNOWN",
    );

    for (const key of [
      "receipt.error.INVALID_UPLOAD",
      "receipt.error.INVALID_IMAGE",
      "receipt.error.PDF_TOO_MANY_PAGES",
      "receipt.error.FILE_TOO_LARGE",
      "receipt.error.STORAGE_QUOTA_EXCEEDED",
      "receipt.error.UNKNOWN",
    ] as TranslationKey[]) {
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
    }
  });

  it("15. los códigos reales del lote también tienen traducción", () => {
    for (const code of [
      "INVALID_UPLOAD",
      "UNREADABLE_FILE",
      "NOT_A_REGULAR_FILE",
      "FOLDER_UNREADABLE",
      "PERSISTENCE_FAILED",
      "BATCH_TOO_LARGE",
      "BATCH_TIME_BUDGET_EXCEEDED",
    ]) {
      const key = reasonTranslationKey(code);
      expect(key).not.toBe("library.importFolder.reason.UNKNOWN");
      expect(es[key].trim()).not.toBe("");
      expect(en[key].trim()).not.toBe("");
    }
  });
});

describe("IMP5-T03 · tipos · chunks del documento", () => {
  it("16. DocumentDetail y DocumentChunkDto exponen los fragmentos del backend", () => {
    const chunk: DocumentChunkDto = {
      page_number: 1,
      chunk_index: 0,
      char_start: 0,
      char_end: 4,
      content: "hola",
    };
    const detail: DocumentDetail = {
      id: "doc-1",
      title: "doc-1",
      profile_id: "boleta",
      document_date: null,
      status: "done",
      page_count: 1,
      uploaded_by: "u1",
      created_at: "",
      pages: [],
      fields: [],
      chunks: [chunk],
    };
    expect(detail.chunks[0]).toEqual(chunk);
  });
});
