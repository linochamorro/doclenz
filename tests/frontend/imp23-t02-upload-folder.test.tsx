/**
 * IMP23-T02 · Designer — `CA-02`: `OCR_MODEL_UNAVAILABLE` en carga individual,
 * importación de carpeta/lote y revisión de lote.
 *
 * RED → GREEN con datos 100 % sintéticos:
 * - `uploadErrorKey` / `importRequestErrorKey` / `reasonTranslationKey`
 *   traducen el código estable sin caer en «Archivo ilegible».
 * - Biblioteca: una carga individual con 503 `OCR_MODEL_UNAVAILABLE` muestra
 *   el mensaje accionable ES/EN y NO navega a `/unreadable-review`.
 * - Carpeta: el evento de stream `{"type":"error","code":"OCR_MODEL_UNAVAILABLE"}`
 *   y el error HTTP 503 muestran el mensaje específico sin navegar a la revisión.
 * - Lote secuencial: el primer archivo con 503 aborta con el mensaje claro.
 * - Un ítem fallido con `reason: "OCR_MODEL_UNAVAILABLE"` se traduce al
 *   mensaje del motor OCR, nunca al de archivo ilegible.
 *
 * No usa rutas del host ni toca `temporary/`.
 */

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter, Route, Routes, useLocation } from "../../frontend/node_modules/react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import { en, es, type TranslationKey } from "../../frontend/src/shared/i18n/dictionaries";
import { I18nProvider } from "../../frontend/src/shared/i18n/I18nProvider";
import {
  importRequestErrorKey,
  reasonTranslationKey,
} from "../../frontend/src/features/library/importFolder";
import { uploadErrorKey } from "../../frontend/src/features/receipts/receiptModel";

const requestMock = vi.hoisted(() => vi.fn());
const requestWithProgressMock = vi.hoisted(() => vi.fn());
const requestBlobMock = vi.hoisted(() => vi.fn());

vi.mock(import("../../frontend/src/shared/api/client"), async (importOriginal) => {
  const actual = await importOriginal<typeof import("../../frontend/src/shared/api/client")>();
  return {
    ...actual,
    request: requestMock,
    requestWithProgress: requestWithProgressMock,
    requestBlob: requestBlobMock,
  };
});

vi.mock("../../frontend/src/features/auth/AuthProvider", () => ({
  useAuth: () => ({ user: { id: "u-admin", role: "admin" } }),
}));

import { LibraryView } from "../../frontend/src/features/library/LibraryView";
import { ImportFolderDialog } from "../../frontend/src/features/library/components/ImportFolderDialog";

const OCR_ES =
  "El motor OCR local no está disponible. Reinstala o actualiza DocLenz para aprovisionar los modelos.";
const OCR_EN =
  "The local OCR engine is unavailable. Reinstall or update DocLenz to provision the required models.";
const UNREADABLE_ES =
  "No se pudo leer la información del comprobante. Sube una imagen o PDF con mayor calidad.";

function LocationProbe() {
  return <div data-testid="imp23-location">{useLocation().pathname}</div>;
}

function wrap(node: ReactNode, initialEntry = "/library") {
  return render(
    <QueryProvider retry={0}>
      <MemoryRouter initialEntries={[initialEntry]}>
        <I18nProvider>
          <Routes>
            <Route
              path="/library"
              element={
                <>
                  {node}
                  <LocationProbe />
                </>
              }
            />
            <Route
              path="/unreadable-review"
              element={
                <>
                  <div data-testid="imp23-unreadable-route" />
                  <LocationProbe />
                </>
              }
            />
            <Route
              path="/import-review"
              element={
                <>
                  <div data-testid="imp23-review-route" />
                  <LocationProbe />
                </>
              }
            />
          </Routes>
        </I18nProvider>
      </MemoryRouter>
    </QueryProvider>,
  );
}

function mockLibraryBase() {
  requestMock.mockImplementation((method: string, path: string) => {
    if (method === "GET" && path.startsWith(endpoints.documents())) {
      return Promise.resolve({ items: [], total: 0, page: 1, page_size: 10 });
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

function uploadFileThroughInput(file: File) {
  const input = document.getElementById("dropzone-file-input") as HTMLInputElement;
  expect(input).not.toBeNull();
  Object.defineProperty(input, "files", { configurable: true, value: [file] });
  fireEvent.change(input);
}

function pickFolder(files: File[]) {
  const input = screen.getByTestId("import-folder-input") as HTMLInputElement;
  Object.defineProperty(input, "files", { configurable: true, value: files });
  fireEvent.change(input);
}

function folderFile(name: string, relativePath: string): File {
  const file = new File(["contenido-sintetico"], name, { type: "image/png" });
  Object.defineProperty(file, "webkitRelativePath", { configurable: true, value: relativePath });
  return file;
}

/** Respuesta NDJSON mínima con un lector síncrono controlado por el test. */
function ndjsonResponse(lines: string[]): Response {
  const encoder = new TextEncoder();
  const chunks = lines.map((line) => encoder.encode(`${line}\n`));
  let index = 0;
  const reader = {
    read: async () => {
      if (index < chunks.length) {
        const value = chunks[index++];
        return { done: false, value };
      }
      return { done: true, value: undefined };
    },
    releaseLock: () => undefined,
    cancel: async () => undefined,
  };
  return {
    ok: true,
    status: 200,
    headers: {
      get: (name: string) =>
        name.toLowerCase() === "content-type" ? "application/x-ndjson; charset=utf-8" : null,
    },
    body: { getReader: () => reader },
    json: async () => null,
  } as unknown as Response;
}

function jsonErrorResponse(status: number, code: string): Response {
  return {
    ok: false,
    status,
    headers: { get: () => "application/json" },
    body: null,
    json: async () => ({ detail: { code } }),
  } as unknown as Response;
}

beforeEach(() => {
  vi.clearAllMocks();
  window.localStorage.setItem("doclenz.locale", "es");
  sessionStorage.clear();
  mockLibraryBase();
  requestWithProgressMock.mockReset();
  requestBlobMock.mockResolvedValue({
    blob: new Blob(["miniatura"], { type: "image/png" }),
    filename: null,
    contentType: "image/png",
  });
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("IMP23-T02 · CA-02 · mapeo i18n de OCR_MODEL_UNAVAILABLE", () => {
  it("1. claves ES/EN accionables y sin confundirse con archivo ilegible", () => {
    expect(es["receipt.error.OCR_MODEL_UNAVAILABLE"]).toBe(OCR_ES);
    expect(en["receipt.error.OCR_MODEL_UNAVAILABLE"]).toBe(OCR_EN);
    expect(es["library.importFolder.reason.OCR_MODEL_UNAVAILABLE"]).toBe(OCR_ES);
    expect(en["library.importFolder.reason.OCR_MODEL_UNAVAILABLE"]).toBe(OCR_EN);
    expect(es["library.importFolder.error.ocrUnavailable"]).toBe(OCR_ES);
    expect(en["library.importFolder.error.ocrUnavailable"]).toBe(OCR_EN);

    for (const key of [
      "receipt.error.OCR_MODEL_UNAVAILABLE",
      "library.importFolder.reason.OCR_MODEL_UNAVAILABLE",
      "library.importFolder.error.ocrUnavailable",
    ] as TranslationKey[]) {
      expect(es[key]).not.toBe("");
      expect(en[key]).not.toBe("");
      expect(es[key]).not.toBe(en[key]);
      expect(es[key].toLowerCase()).not.toContain("ilegible");
      expect(en[key].toLowerCase()).not.toContain("unreadable");
    }
    expect(es["receipt.error.OCR_MODEL_UNAVAILABLE"]).not.toBe(
      es["receipt.error.UNREADABLE_RECEIPT"],
    );
    expect(es["receipt.error.OCR_MODEL_UNAVAILABLE"]).toMatch(/Reinstala o actualiza DocLenz/);
    expect(en["receipt.error.OCR_MODEL_UNAVAILABLE"]).toMatch(/Reinstall or update DocLenz/);
  });

  it("2. mappers conservan el resto de códigos y traducen OCR_MODEL_UNAVAILABLE", () => {
    expect(uploadErrorKey(new ApiError(503, "OCR_MODEL_UNAVAILABLE"))).toBe(
      "receipt.error.OCR_MODEL_UNAVAILABLE",
    );
    expect(uploadErrorKey(new ApiError(422, "UNREADABLE_RECEIPT"))).toBe(
      "receipt.error.UNREADABLE_RECEIPT",
    );
    expect(uploadErrorKey(new ApiError(422, "NOT_A_RECEIPT"))).toBe(
      "receipt.error.NOT_A_RECEIPT",
    );

    expect(importRequestErrorKey(new ApiError(503, "OCR_MODEL_UNAVAILABLE"))).toBe(
      "library.importFolder.error.ocrUnavailable",
    );
    // Evento de stream: `useImportFolder` lanza 502 con el `code` del evento.
    expect(importRequestErrorKey(new ApiError(502, "OCR_MODEL_UNAVAILABLE"))).toBe(
      "library.importFolder.error.ocrUnavailable",
    );
    expect(importRequestErrorKey(new ApiError(422, "FOLDER_NOT_FOUND"))).toBe(
      "library.importFolder.error.folderNotFound",
    );

    expect(reasonTranslationKey("OCR_MODEL_UNAVAILABLE")).toBe(
      "library.importFolder.reason.OCR_MODEL_UNAVAILABLE",
    );
    expect(reasonTranslationKey("UNREADABLE_RECEIPT")).toBe(
      "library.importFolder.reason.UNREADABLE_RECEIPT",
    );
  });
});

describe("IMP23-T02 · CA-02 · carga individual en Biblioteca", () => {
  it("3. 503 OCR_MODEL_UNAVAILABLE muestra el mensaje ES y no navega a /unreadable-review", async () => {
    requestWithProgressMock.mockRejectedValue(new ApiError(503, "OCR_MODEL_UNAVAILABLE"));
    wrap(<LibraryView />);

    await screen.findByText("Todavía no hay documentos");
    uploadFileThroughInput(new File(["sintetico"], "boleta-sintetica.png", { type: "image/png" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(OCR_ES);
    expect(alert).not.toHaveTextContent(UNREADABLE_ES);
    expect(screen.queryByText(/Archivo ilegible/i)).not.toBeInTheDocument();
    expect(screen.getByTestId("imp23-location")).toHaveTextContent("/library");
    expect(screen.queryByTestId("imp23-unreadable-route")).not.toBeInTheDocument();
    expect(requestWithProgressMock).toHaveBeenCalledTimes(1);
  });

  it("4. 503 OCR_MODEL_UNAVAILABLE muestra el mensaje EN sin navegar", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    requestWithProgressMock.mockRejectedValue(new ApiError(503, "OCR_MODEL_UNAVAILABLE"));
    wrap(<LibraryView />);

    await screen.findByText("No documents yet");
    uploadFileThroughInput(new File(["sintetico"], "receipt-synthetic.png", { type: "image/png" }));

    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(OCR_EN);
    expect(screen.queryByText(/Unreadable file/i)).not.toBeInTheDocument();
    expect(screen.getByTestId("imp23-location")).toHaveTextContent("/library");
    expect(screen.queryByTestId("imp23-unreadable-route")).not.toBeInTheDocument();
  });

  it("5. un rechazo UNREADABLE_RECEIPT real sigue yendo a /unreadable-review", async () => {
    requestWithProgressMock.mockRejectedValue(new ApiError(422, "UNREADABLE_RECEIPT"));
    wrap(<LibraryView />);

    await screen.findByText("Todavía no hay documentos");
    uploadFileThroughInput(new File(["sintetico"], "borrosa.png", { type: "image/png" }));

    await waitFor(() =>
      expect(screen.getByTestId("imp23-location")).toHaveTextContent("/unreadable-review"),
    );
    expect(screen.getByTestId("imp23-unreadable-route")).toBeInTheDocument();
  });
});

describe("IMP23-T02 · CA-02 · importar carpeta y lote", () => {
  it("6. evento de stream OCR_MODEL_UNAVAILABLE muestra el mensaje claro en el diálogo", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        ndjsonResponse([
          '{"type":"progress","processed":0,"total":2,"current_name":"uno.png"}',
          '{"type":"error","code":"OCR_MODEL_UNAVAILABLE"}',
        ]),
      );
    vi.stubGlobal("fetch", fetchMock);
    wrap(<LibraryView />);

    await screen.findByText("Todavía no hay documentos");
    fireEvent.click(screen.getByRole("button", { name: "Importar carpeta" }));
    fireEvent.click(screen.getByText("Escribir una ruta manualmente"));
    fireEvent.change(screen.getByLabelText("Ruta de la carpeta"), {
      target: { value: "lotes/sinteticos" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Importar" }));

    const dialog = await screen.findByRole("dialog");
    await waitFor(() => expect(within(dialog).getByRole("alert")).toHaveTextContent(OCR_ES));
    expect(
      within(dialog).queryByText((content) => content.toLowerCase().includes("ilegible")),
    ).not.toBeInTheDocument();
    expect(within(dialog).getByRole("alert")).not.toHaveTextContent(
      "No se pudo importar la carpeta. Inténtalo de nuevo.",
    );
    expect(screen.getByTestId("imp23-location")).toHaveTextContent("/library");
    expect(screen.queryByTestId("imp23-review-route")).not.toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("7. error HTTP 503 de la petición de carpeta muestra el mensaje EN", async () => {
    window.localStorage.setItem("doclenz.locale", "en");
    const fetchMock = vi.fn().mockResolvedValue(jsonErrorResponse(503, "OCR_MODEL_UNAVAILABLE"));
    vi.stubGlobal("fetch", fetchMock);
    wrap(<LibraryView />);

    await screen.findByText("No documents yet");
    fireEvent.click(screen.getByRole("button", { name: "Import folder" }));
    fireEvent.click(screen.getByText("Enter a path manually"));
    fireEvent.change(screen.getByLabelText("Folder path"), {
      target: { value: "batches/synthetic" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Import" }));

    const dialog = await screen.findByRole("dialog");
    await waitFor(() => expect(within(dialog).getByRole("alert")).toHaveTextContent(OCR_EN));
    expect(screen.getByTestId("imp23-location")).toHaveTextContent("/library");
    expect(screen.queryByTestId("imp23-review-route")).not.toBeInTheDocument();
  });

  it("8. lote secuencial: 503 OCR_MODEL_UNAVAILABLE en el primer archivo aborta con mensaje claro", async () => {
    requestWithProgressMock.mockRejectedValue(new ApiError(503, "OCR_MODEL_UNAVAILABLE"));
    wrap(<LibraryView />);

    await screen.findByText("Todavía no hay documentos");
    fireEvent.click(screen.getByRole("button", { name: "Importar carpeta" }));
    pickFolder([folderFile("boleta-uno.png", "Datos/boleta-uno.png")]);
    expect(screen.getByRole("button", { name: "Importar" })).toBeEnabled();
    fireEvent.click(screen.getByRole("button", { name: "Importar" }));

    const dialog = await screen.findByRole("dialog");
    await waitFor(() => expect(within(dialog).getByRole("alert")).toHaveTextContent(OCR_ES));
    expect(requestWithProgressMock).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId("imp23-location")).toHaveTextContent("/library");
    expect(screen.queryByTestId("imp23-review-route")).not.toBeInTheDocument();
  });

  it("9. un ítem fallido con reason OCR_MODEL_UNAVAILABLE no se muestra como archivo ilegible", () => {
    render(
      <I18nProvider>
        <ImportFolderDialog
          state={{
            kind: "success",
            summary: {
              imported: 0,
              total_found: 2,
              imported_documents: [],
              imported_items: [],
              skipped: [],
              failed: [
                { name: "boleta-uno.png", reason: "OCR_MODEL_UNAVAILABLE" },
                { name: "boleta-dos.png", reason: "UNREADABLE_RECEIPT" },
              ],
            },
          }}
          onImport={vi.fn()}
          onImportBatch={vi.fn()}
          onClose={vi.fn()}
        />
      </I18nProvider>,
    );

    const failedList = screen.getByRole("list", { name: "Archivos fallidos" });
    expect(within(failedList).getByText(OCR_ES)).toBeInTheDocument();
    expect(within(failedList).getByText("No se pudo leer; sube una imagen o PDF con mayor calidad.")).toBeInTheDocument();
    expect(within(failedList).getAllByText(OCR_ES)).toHaveLength(1);
  });
});
