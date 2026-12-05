/**
 * IMP4-T05-fix · Regresiones de la auditoría adversaria en el lote.
 *
 * Cubre, con datos 100 % sintéticos y mockeando solo la capa HTTP:
 * - FIX-01 (D01): «Volver a cargar» sube de verdad el archivo elegido en una
 *   fila omitida/fallida, la reemplaza y «Guardar lote» la incluye.
 * - FIX-04 (D02): tras reconstruir el lote desde `sessionStorage` se reconcilia
 *   cada fila con la API; un documento borrado no reaparece y no se pide su
 *   miniatura.
 * - FIX-03 (D10): la primera llegada a `/unreadable-review` bajo `StrictMode`
 *   conserva un `ObjectURL` válido para la imagen.
 *
 * No se mockea el navegador salvo `URL.createObjectURL`, que jsdom no
 * implementa para `File`.
 */

import { StrictMode, type ReactNode } from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "../../frontend/node_modules/react-router-dom";

import type { ImportFolderSummary } from "../../frontend/src/shared/api/v1-planned-types";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { ApiError } from "../../frontend/src/shared/api/client";

const requestMock = vi.hoisted(() => vi.fn());
const requestBlobMock = vi.hoisted(() => vi.fn());
const requestWithProgressMock = vi.hoisted(() => vi.fn());
const storeUnreadableFileMock = vi.hoisted(() => vi.fn());
const takeUnreadableFileMock = vi.hoisted(() => vi.fn());

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: requestMock,
    requestBlob: requestBlobMock,
    requestWithProgress: requestWithProgressMock,
    storeUnreadableFile: storeUnreadableFileMock,
    takeUnreadableFile: takeUnreadableFileMock,
  };
});

import { ImportReviewView } from "../../frontend/src/features/library/ImportReviewView";
import { UnreadableReviewView } from "../../frontend/src/features/library/UnreadableReviewView";

const STORAGE_KEY = "doclenz.importReviewBatch";

function wrap(node: ReactNode, initialEntries: string[] = ["/import-review"], strict = false) {
  const tree = (
    <QueryProvider retry={0}>
      <MemoryRouter initialEntries={initialEntries}>
        <I18nProvider>{node}</I18nProvider>
      </MemoryRouter>
    </QueryProvider>
  );
  return strict ? <StrictMode>{tree}</StrictMode> : tree;
}

function makeFile(name: string, type = "image/png") {
  return new File(["contenido-sintetico"], name, { type });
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
    uploaded_by: "admin",
    can_delete: true,
    chunks: [],
    pages: [],
    fields: [],
    receipt,
  } as never;
}

/** Detalle que devuelve la subida de FIX-01. */
function uploadedDetail(id: string, receiptNumber = "B001-00000099") {
  return documentDetail(id, {
    id: "receipt-new",
    receipt_type: "boleta",
    receipt_number: receiptNumber,
    issuer_name: "Bodega Sintética",
    issue_date: "2026-11-20",
    total_amount: "25.90",
    validation_warnings_json: [],
  });
}

/**
 * El componente crea un `<input type="file">` fuera del DOM y llama a
 * `click()`. Se captura esa instancia para disparar el `change` como haría el
 * selector nativo, sin simular el diálogo del sistema operativo.
 */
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

beforeEach(() => {
  vi.clearAllMocks();
  sessionStorage.removeItem(STORAGE_KEY);
  window.localStorage.setItem("doclenz.locale", "es");
  let objectUrlCount = 0;
  Object.defineProperty(URL, "createObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(() => `blob:doclenz-mock-${++objectUrlCount}`),
  });
  Object.defineProperty(URL, "revokeObjectURL", {
    configurable: true,
    writable: true,
    value: vi.fn(),
  });
  requestBlobMock.mockResolvedValue({
    blob: new Blob(["miniatura-sintetica"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });
});

describe("IMP4-T05-fix · FIX-01 (D01) · «Volver a cargar» sube el archivo elegido", () => {
  const batch: ImportFolderSummary = {
    imported: 1,
    total_found: 3,
    imported_documents: ["doc-1"],
    skipped: [{ name: "foto.txt", reason: "UNSUPPORTED_MEDIA_TYPE" }],
    failed: [{ name: "imagen-borrosa.png", reason: "UNREADABLE_RECEIPT" }],
    imported_items: [importedItem("doc-1", "factura.pdf", "factura", "F001-00000001")],
  };

  function setupReconciliation() {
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
      if (method === "POST" && path === endpoints.confirmBatch()) {
        return Promise.resolve({ confirmed: 2, document_ids: ["doc-1", "doc-new"] });
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });
  }

  it("1. sube el archivo, reemplaza la fila fallida y «Guardar lote» la incluye", async () => {
    storeBatch(batch);
    setupReconciliation();
    requestWithProgressMock.mockResolvedValue(uploadedDetail("doc-new"));

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("imagen-borrosa.png")).toBeInTheDocument());

    const picker = captureFileInputClick();
    fireEvent.click(
      screen.getByRole("button", { name: /Volver a cargar imagen-borrosa\.png/ }),
    );
    const input = picker.read();
    expect(input).not.toBeNull();
    fireEvent.change(input!, { target: { files: [makeFile("boleta-sunat.png")] } });
    picker.restore();

    await waitFor(() => expect(requestWithProgressMock).toHaveBeenCalledTimes(1));
    const [method, path, form] = requestWithProgressMock.mock.calls[0] as [
      string,
      string,
      FormData,
    ];
    expect(method).toBe("POST");
    expect(path).toBe(endpoints.documents());
    expect(form.get("profile_id")).toBe("auto");
    expect(form.get("title")).toBe("boleta-sunat.png");
    expect(form.get("review_status")).toBe("draft");

    // La fila original desaparece y la nueva fila es real.
    await waitFor(() => expect(screen.queryByText("imagen-borrosa.png")).toBeNull());
    const newRow = screen.getByText("boleta-sunat.png").closest(".import-review-row")!;
    expect(within(newRow).getByText("Cargado correctamente")).toBeInTheDocument();
    expect(within(newRow).getByText("B001-00000099")).toBeInTheDocument();
    expect(within(newRow).getByText("Bodega Sintética")).toBeInTheDocument();
    expect(newRow.querySelector(".import-review-thumb")).not.toBeNull();
    expect(
      within(newRow).getByRole("button", { name: /Revisar boleta-sunat\.png/ }),
    ).toBeInTheDocument();
    expect(
      within(newRow).getByRole("button", { name: /Eliminar boleta-sunat\.png/ }),
    ).toBeInTheDocument();

    // Contadores: pasa a importado y deja de contar como fallido; el archivo
    // omitido se informa por separado (`B01`).
    expect(screen.getByText("Archivos encontrados: 3")).toBeInTheDocument();
    expect(screen.getByText("Importados: 2")).toBeInTheDocument();
    expect(screen.getByText("Omitidos: 1")).toBeInTheDocument();
    expect(screen.getByText("Fallidos: 0")).toBeInTheDocument();
    expect(screen.queryByText("Fallidos: 1")).toBeNull();

    // Aceptar todo el lote incluye el documento recién creado (IMP12-T02).
    fireEvent.click(screen.getByTestId("import-accept-all-bottom"));
    await waitFor(() =>
      expect(requestMock).toHaveBeenCalledWith("POST", endpoints.confirmBatch(), {
        document_ids: expect.arrayContaining(["doc-1", "doc-new"]),
      }),
    );
  });

  it("2. si la subida falla muestra el error visible y conserva la fila original", async () => {
    storeBatch(batch);
    setupReconciliation();
    requestWithProgressMock.mockRejectedValue(new ApiError(422, "UNREADABLE_RECEIPT"));

    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("imagen-borrosa.png")).toBeInTheDocument());

    const picker = captureFileInputClick();
    fireEvent.click(
      screen.getByRole("button", { name: /Volver a cargar imagen-borrosa\.png/ }),
    );
    fireEvent.change(picker.read()!, {
      target: { files: [makeFile("sigue-borrosa.png")] },
    });
    picker.restore();

    await waitFor(() =>
      expect(screen.getByRole("alert")).toHaveTextContent(
        "No se pudo leer la información del comprobante. Sube una imagen o PDF con mayor calidad.",
      ),
    );
    // La fila original (y sus contadores) permanecen intactos: 1 fallido real
    // y 1 omitido, contabilizados por separado (`B01`).
    expect(screen.getByText("imagen-borrosa.png")).toBeInTheDocument();
    expect(screen.queryByText("sigue-borrosa.png")).toBeNull();
    expect(screen.getByText("Fallidos: 1")).toBeInTheDocument();
    expect(screen.getByText("Omitidos: 1")).toBeInTheDocument();
    expect(screen.getByText("Importados: 1")).toBeInTheDocument();
  });
});

describe("IMP4-T05-fix · FIX-04 (D02) · F5 reconcilia con la BD y no resucita filas", () => {
  const batch: ImportFolderSummary = {
    imported: 2,
    total_found: 3,
    imported_documents: ["doc-1", "doc-2"],
    skipped: [],
    failed: [{ name: "carta.png", reason: "UNREADABLE_RECEIPT" }],
    imported_items: [
      importedItem("doc-1", "factura.pdf", "factura", "F001-00000001"),
      importedItem("doc-2", "boleta-eliminada.pdf", "boleta", "B001-00000002"),
    ],
  };

  it("3. elimina la fila con documento 404, ajusta contadores y no pide su miniatura", async () => {
    storeBatch(batch);
    requestMock.mockImplementation((method: string, path: string) => {
      if (method === "GET" && path === endpoints.document("doc-1")) {
        return Promise.resolve(
          documentDetail("doc-1", {
            id: "receipt-1",
            receipt_type: "factura",
            receipt_number: "F001-00000111",
            issuer_name: "Proveedor Sintético",
            issue_date: "2026-11-10",
            total_amount: "118.00",
            validation_warnings_json: [],
          }),
        );
      }
      if (method === "GET" && path === endpoints.document("doc-2")) {
        return Promise.reject(new ApiError(404, "not_found"));
      }
      return Promise.reject(new Error(`ruta inesperada: ${method} ${path}`));
    });

    const { unmount } = render(wrap(<ImportReviewView />));

    await waitFor(() => expect(screen.queryByText("boleta-eliminada.pdf")).toBeNull());
    expect(screen.getByText("factura.pdf")).toBeInTheDocument();
    expect(screen.getByText("carta.png")).toBeInTheDocument();
    expect(screen.getByText("Archivos encontrados: 2")).toBeInTheDocument();
    expect(screen.getByText("Importados: 1")).toBeInTheDocument();
    expect(screen.getByText("Fallidos: 1")).toBeInTheDocument();

    // La miniatura solo se pide para el documento que sigue existiendo.
    const previewCalls = requestBlobMock.mock.calls.map((call) => String(call[0]));
    expect(previewCalls.some((path) => path.includes("doc-1"))).toBe(true);
    expect(previewCalls.some((path) => path.includes("doc-2"))).toBe(false);

    // Los datos vigentes se actualizan y el lote persistido ya no contiene doc-2.
    expect(screen.getByText("F001-00000111")).toBeInTheDocument();
    await waitFor(() => {
      const persisted = JSON.parse(sessionStorage.getItem(STORAGE_KEY) ?? "{}") as ImportFolderSummary;
      expect(persisted.imported_documents).toEqual(["doc-1"]);
      expect(persisted.imported).toBe(1);
      expect(persisted.total_found).toBe(2);
    });

    // F5 (remontaje): no se vuelve a consultar el documento eliminado.
    unmount();
    requestMock.mockClear();
    render(wrap(<ImportReviewView />));
    await waitFor(() => expect(screen.getByText("factura.pdf")).toBeInTheDocument());
    expect(screen.queryByText("boleta-eliminada.pdf")).toBeNull();
    const probed = requestMock.mock.calls.map((call) => String(call[1]));
    expect(probed).not.toContain(endpoints.document("doc-2"));
  });
});

describe("IMP4-T05-fix · FIX-03 (D10) · primera vista de /unreadable-review", () => {
  const recoveredFile = new File(["contenido-sintetico"], "borrosa.png", {
    type: "image/png",
  });

  it("4. bajo StrictMode mantiene un ObjectURL válido y no marca archivo ausente", async () => {
    let consumed = false;
    takeUnreadableFileMock.mockImplementation(() => {
      if (consumed) return null;
      consumed = true;
      return recoveredFile;
    });

    const { unmount } = render(
      wrap(<UnreadableReviewView />, ["/unreadable-review?file=clave-unica"], true),
    );

    await waitFor(() => expect(screen.getByText("borrosa.png")).toBeInTheDocument());
    expect(
      screen.queryByText("No se encontró el archivo para revisar."),
    ).toBeNull();

    const image = document.querySelector(".unreadable-image") as HTMLImageElement | null;
    expect(image).not.toBeNull();
    const finalUrl = image?.getAttribute("src");
    expect(finalUrl).toBeTruthy();

    // El URL que queda en el `<img>` no se revoca durante el montaje: la
    // imagen puede cargar. (StrictMode puede revocar el primer URL efímero.)
    const revokeMock = URL.revokeObjectURL as unknown as ReturnType<typeof vi.fn>;
    expect(revokeMock).not.toHaveBeenCalledWith(finalUrl);
    expect((URL.createObjectURL as unknown as ReturnType<typeof vi.fn>)).toHaveBeenCalled();

    unmount();
    expect(revokeMock).toHaveBeenCalledWith(finalUrl);
  });
});
