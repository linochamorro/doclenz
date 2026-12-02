/**
 * IMP7-T02 · Fase Developer — capa API de lote secuencial con progreso real
 * (`CA-02`), detección de duplicados y reemplazo explícito (`CA-03`).
 *
 * RED → GREEN: estas pruebas fijan URL/método, subida **de un archivo por
 * petición y en orden**, pre-filtro en cliente, agregación aritmética del
 * resumen, progreso monótono 0→total, error global de lote y el reenvío de
 * `replace_pairs` antes de que exista la implementación. Datos 100 %
 * sintéticos.
 */

import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../frontend/src/shared/api/client";
import { endpoints } from "../../frontend/src/shared/api/endpoints";
import {
  aggregateBatchSummary,
  useCheckDuplicates,
  useConfirmBatch,
  useImportBatchSequential,
} from "../../frontend/src/shared/api/hooks";
import { QueryProvider } from "../../frontend/src/shared/api/QueryProvider";
import type {
  BatchProgress,
  DuplicateCheckResponse,
  ImportBatchSummary,
} from "../../frontend/src/shared/api/v1-planned-types";

/* --------------------------- XHR en cola (manual) ---------------------------- */

/**
 * Cada `send` se queda en cola hasta que la prueba llama `respond`/`failNetwork`.
 * Así se demuestra que la segunda petición no sale hasta resolver la primera.
 */
class QueuedXhr {
  upload: {
    onprogress: ((event: ProgressEvent) => void) | null;
    onload: (() => void) | null;
  } = { onprogress: null, onload: null };
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;
  status = 0;
  responseText = "";
  withCredentials = false;
  method = "";
  url = "";
  body: FormData | null = null;

  open(method: string, url: string): void {
    this.method = method;
    this.url = url;
  }

  send(body?: Document | XMLHttpRequestBodyInit | null): void {
    this.body = body as FormData;
    xhrQueue.push(this);
  }
}

const xhrQueue: QueuedXhr[] = [];

function respond(index: number, status: number, body: unknown): void {
  const xhr = xhrQueue[index];
  if (!xhr) {
    throw new Error(`No existe la petición ${index} en la cola`);
  }
  xhr.status = status;
  xhr.responseText = JSON.stringify(body);
  xhr.upload.onload?.();
  xhr.onload?.();
}

function failNetwork(index: number): void {
  xhrQueue[index]?.onerror?.();
}

/** Nombres enviados, en el orden real en que salieron las peticiones. */
function sentNames(): string[] {
  return xhrQueue.map((xhr) => {
    const body = xhr.body;
    const file = body?.getAll("files")[0];
    return file instanceof File ? file.name : "";
  });
}

/* ------------------------------- Utilidades ---------------------------------- */

function fileOf(name: string, size = 1024): File {
  const file = new File(["contenido-sintetico"], name, { type: "application/pdf" });
  Object.defineProperty(file, "size", { configurable: true, value: size });
  return file;
}

function partSummary(file: File, id: string): ImportBatchSummary {
  return {
    imported: 1,
    total_found: 1,
    imported_documents: [id],
    skipped: [],
    failed: [],
    imported_items: [
      {
        document_id: id,
        name: file.name,
        receipt_type: "boleta",
        receipt_number: "B001-00000001",
        validation_warnings: [],
      },
    ],
    batch_id: `batch-${id}`,
    document_ids: [id],
  };
}

function jsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    headers: new Headers({ "Content-Type": "application/json" }),
    json: async () => payload,
  } as Response;
}

/** Compone la ruta relativa con el mismo formato que `endpoints`. */
function rel(...parts: string[]): string {
  return `/${parts.join("/")}`;
}

function apiPath(...parts: string[]): string {
  return `/api/v1${rel(...parts)}`;
}

const MIB = 1024 * 1024;

beforeEach(() => {
  xhrQueue.length = 0;
  vi.stubGlobal("XMLHttpRequest", QueuedXhr);
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

/* ---------------------------- Rutas de la capa API ---------------------------- */

describe("IMP7-T02 — endpoints de duplicados", () => {
  it("1. expone la ruta relativa de check-duplicates", () => {
    expect(endpoints.checkDuplicates()).toBe(rel("documents", "check-duplicates"));
  });
});

/* ----------------------- useImportBatchSequential ---------------------------- */

describe("IMP7-T02 — useImportBatchSequential", () => {
  it("2. sube un archivo por petición, en orden y sin paralelismo, y agrega el resumen", async () => {
    const files = [fileOf("uno.pdf"), fileOf("dos.pdf"), fileOf("tres.pdf")];
    const { result } = renderHook(() => useImportBatchSequential(), {
      wrapper: QueryProvider,
    });

    let promise: Promise<ImportBatchSummary> | undefined;
    act(() => {
      promise = result.current.mutateAsync({ files });
    });

    await waitFor(() => expect(xhrQueue).toHaveLength(1));
    expect(sentNames()).toEqual(["uno.pdf"]);
    expect(xhrQueue[0].method).toBe("POST");
    expect(xhrQueue[0].url).toBe(apiPath("documents", "import-batch"));
    expect(xhrQueue[0].withCredentials).toBe(true);
    expect(xhrQueue[0].body?.getAll("files")).toHaveLength(1);
    expect(xhrQueue[0].body?.get("as_draft")).toBe("true");

    respond(0, 200, partSummary(files[0], "doc-1"));

    await waitFor(() => expect(xhrQueue).toHaveLength(2));
    expect(sentNames()).toEqual(["uno.pdf", "dos.pdf"]);
    respond(1, 200, partSummary(files[1], "doc-2"));

    await waitFor(() => expect(xhrQueue).toHaveLength(3));
    expect(sentNames()).toEqual(["uno.pdf", "dos.pdf", "tres.pdf"]);
    respond(2, 200, partSummary(files[2], "doc-3"));

    let summary: ImportBatchSummary | undefined;
    await act(async () => {
      summary = await promise;
    });

    expect(summary?.imported).toBe(3);
    expect(summary?.total_found).toBe(3);
    expect(summary?.imported_documents).toEqual(["doc-1", "doc-2", "doc-3"]);
    expect(summary?.imported_items).toHaveLength(3);
    // El lote agregado conserva la identidad del primer éxito.
    expect(summary?.batch_id).toBe("batch-doc-1");
  });

  it("3. un fallo intermedio (422 NOT_A_RECEIPT) se registra y no aborta el resto", async () => {
    const files = [fileOf("ok-1.pdf"), fileOf("rechazada.pdf"), fileOf("ok-2.pdf")];
    const { result } = renderHook(() => useImportBatchSequential(), {
      wrapper: QueryProvider,
    });

    let promise: Promise<ImportBatchSummary> | undefined;
    act(() => {
      promise = result.current.mutateAsync({ files });
    });

    await waitFor(() => expect(xhrQueue).toHaveLength(1));
    respond(0, 200, partSummary(files[0], "doc-1"));

    await waitFor(() => expect(xhrQueue).toHaveLength(2));
    respond(1, 422, { detail: { code: "NOT_A_RECEIPT" } });

    // Sigue con el tercero: el fallo individual no aborta el lote.
    await waitFor(() => expect(xhrQueue).toHaveLength(3));
    respond(2, 200, partSummary(files[2], "doc-3"));

    let summary: ImportBatchSummary | undefined;
    await act(async () => {
      summary = await promise;
    });

    expect(summary?.failed).toEqual([{ name: "rechazada.pdf", reason: "NOT_A_RECEIPT" }]);
    expect(summary?.imported).toBe(2);
    expect(summary?.imported_documents).toEqual(["doc-1", "doc-3"]);
    // Cuadre aritmético: importados + omitidos + fallidos = encontrados.
    expect(summary!.imported + summary!.skipped.length + summary!.failed.length).toBe(
      summary!.total_found,
    );
  });

  it("4. ignora por extensión/tamaño sin petición y mantiene el cuadre del resumen", async () => {
    const files = [fileOf("notas.txt"), fileOf("enorme.pdf", 51 * MIB), fileOf("valida.png")];
    const { result } = renderHook(() => useImportBatchSequential(), {
      wrapper: QueryProvider,
    });

    let promise: Promise<ImportBatchSummary> | undefined;
    act(() => {
      promise = result.current.mutateAsync({ files });
    });

    await waitFor(() => expect(xhrQueue).toHaveLength(1));
    // Solo el archivo soportado y dentro de tamaño viaja al backend.
    expect(sentNames()).toEqual(["valida.png"]);
    respond(0, 200, partSummary(files[2], "doc-1"));

    let summary: ImportBatchSummary | undefined;
    await act(async () => {
      summary = await promise;
    });

    expect(summary?.skipped).toEqual([
      { name: "notas.txt", reason: "UNSUPPORTED_EXTENSION" },
      { name: "enorme.pdf", reason: "FILE_TOO_LARGE" },
    ]);
    expect(summary?.imported).toBe(1);
    expect(summary?.total_found).toBe(3);
    expect(summary!.imported + summary!.skipped.length + summary!.failed.length).toBe(
      summary!.total_found,
    );
  });

  it("5. más de 200 archivos lanza TOO_MANY_FILES sin enviar nada", async () => {
    const files = Array.from({ length: 201 }, (_, index) => fileOf(`archivo-${index}.pdf`));
    const { result } = renderHook(() => useImportBatchSequential(), {
      wrapper: QueryProvider,
    });

    await act(async () => {
      await expect(result.current.mutateAsync({ files })).rejects.toMatchObject({
        code: "TOO_MANY_FILES",
      });
    });
    expect(xhrQueue).toHaveLength(0);
  });

  it("6. más de 512 MB en total lanza BATCH_TOO_LARGE sin enviar nada", async () => {
    // 11 × 50 MB = 550 MB (> 512 MB) con cada archivo dentro del límite.
    const files = Array.from({ length: 11 }, (_, index) => fileOf(`bloque-${index}.pdf`, 50 * MIB));
    const { result } = renderHook(() => useImportBatchSequential(), {
      wrapper: QueryProvider,
    });

    await act(async () => {
      await expect(result.current.mutateAsync({ files })).rejects.toMatchObject({
        code: "BATCH_TOO_LARGE",
      });
    });
    expect(xhrQueue).toHaveLength(0);
  });

  it("7. aborta solo si el primer archivo falla por cuota global", async () => {
    const files = [fileOf("uno.pdf"), fileOf("dos.pdf")];
    const { result } = renderHook(() => useImportBatchSequential(), {
      wrapper: QueryProvider,
    });

    let promise: Promise<ImportBatchSummary> | undefined;
    act(() => {
      promise = result.current.mutateAsync({ files });
    });

    await waitFor(() => expect(xhrQueue).toHaveLength(1));
    respond(0, 413, { detail: { code: "STORAGE_QUOTA_EXCEEDED" } });

    await act(async () => {
      await expect(promise).rejects.toBeInstanceOf(ApiError);
    });
    // El segundo archivo nunca se intenta: el lote está bloqueado por cuota.
    expect(xhrQueue).toHaveLength(1);
  });

  it("8. progreso monótono de 0 a total con nombre saneable y cierre en 100 %", async () => {
    const files = [fileOf("uno.pdf"), fileOf("dos.pdf"), fileOf("tres.pdf")];
    const progress: BatchProgress[] = [];
    const { result } = renderHook(() => useImportBatchSequential(), {
      wrapper: QueryProvider,
    });

    let promise: Promise<ImportBatchSummary> | undefined;
    act(() => {
      promise = result.current.mutateAsync({
        files,
        onProgress: (next) => progress.push(next),
      });
    });

    await waitFor(() => expect(xhrQueue).toHaveLength(1));
    respond(0, 200, partSummary(files[0], "doc-1"));
    await waitFor(() => expect(xhrQueue).toHaveLength(2));
    respond(1, 200, partSummary(files[1], "doc-2"));
    await waitFor(() => expect(xhrQueue).toHaveLength(3));
    respond(2, 200, partSummary(files[2], "doc-3"));

    await act(async () => {
      await promise;
    });

    const processed = progress.map((entry) => entry.processed);
    expect(processed[0]).toBe(0);
    expect(processed[processed.length - 1]).toBe(3);
    expect(processed).toEqual([...processed].sort((a, b) => a - b));
    expect(progress.some((entry) => entry.currentName === "dos.pdf")).toBe(true);
    expect(progress[progress.length - 1]).toEqual({ processed: 3, total: 3, currentName: "" });
    expect(progress.every((entry) => entry.total === 3)).toBe(true);
  });
});

/* ---------------------------- Agregación pura -------------------------------- */

describe("IMP7-T02 — aggregateBatchSummary", () => {
  it("9. suma importados/omitidos/fallidos y conserva el cuadre", () => {
    const files = [fileOf("uno.pdf"), fileOf("dos.pdf")];
    const summary = aggregateBatchSummary(
      [partSummary(files[0], "doc-1")],
      {
        skipped: [{ name: "notas.txt", reason: "UNSUPPORTED_EXTENSION" }],
        failed: [{ name: "dos.pdf", reason: "OCR_FAILED" }],
        totalFound: 3,
      },
    );

    expect(summary.imported).toBe(1);
    expect(summary.imported_documents).toEqual(["doc-1"]);
    expect(summary.batch_id).toBe("batch-doc-1");
    expect(summary.total_found).toBe(3);
    expect(summary.imported + summary.skipped.length + summary.failed.length).toBe(3);
  });
});

/* ------------------------------ Duplicados ----------------------------------- */

describe("IMP7-T02 — useCheckDuplicates", () => {
  it("10. envía {document_ids} al endpoint correcto y devuelve los items", async () => {
    const payload: DuplicateCheckResponse = {
      items: [
        {
          document_id: "draft-1",
          receipt_type: "factura",
          series: "F001",
          correlative: "00000123",
          matches: [
            {
              document_id: "confirmed-9",
              receipt_number: "F001-00000123",
              issuer_name: "Nexo S.A.C.",
              issue_date: "2026-12-01",
              total_amount: "118.00",
              can_replace: true,
            },
          ],
          batch_duplicate_ids: [],
        },
      ],
    };
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(payload));
    vi.stubGlobal("fetch", fetchMock);
    const { result } = renderHook(() => useCheckDuplicates(), { wrapper: QueryProvider });

    let returned: DuplicateCheckResponse | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync({ document_ids: ["draft-1"] });
    });

    const call = fetchMock.mock.calls[0];
    expect(String(call[0])).toBe(apiPath("documents", "check-duplicates"));
    expect(call[1]?.method).toBe("POST");
    expect(call[1]?.credentials).toBe("include");
    expect(JSON.parse(String(call[1]?.body))).toEqual({ document_ids: ["draft-1"] });
    expect(returned?.items).toHaveLength(1);
    expect(returned?.items[0].matches[0]).toMatchObject({
      document_id: "confirmed-9",
      can_replace: true,
    });
  });
});

/* ------------------------------ confirm-batch -------------------------------- */

describe("IMP7-T02 — useConfirmBatch", () => {
  it("11. reenvía replace_pairs sin filtrar y conserva la respuesta", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse({ confirmed: 1, document_ids: ["nuevo-1"], ignored_ids: [] }));
    vi.stubGlobal("fetch", fetchMock);
    const { result } = renderHook(() => useConfirmBatch(), { wrapper: QueryProvider });

    const replacePairs = [{ document_id: "nuevo-1", replace_document_id: "viejo-9" }];
    let returned: { confirmed: number; document_ids: string[] } | undefined;
    await act(async () => {
      returned = await result.current.mutateAsync({
        document_ids: ["nuevo-1"],
        replace_pairs: replacePairs,
      });
    });

    const call = fetchMock.mock.calls[0];
    expect(String(call[0])).toBe(apiPath("documents", "confirm-batch"));
    expect(JSON.parse(String(call[1]?.body))).toEqual({
      document_ids: ["nuevo-1"],
      replace_pairs: replacePairs,
    });
    expect(returned).toMatchObject({ confirmed: 1, document_ids: ["nuevo-1"] });
  });

  it("12. sin replace_pairs mantiene el cuerpo de compatibilidad", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(jsonResponse({ confirmed: 2, document_ids: ["a", "b"], ignored_ids: [] }));
    vi.stubGlobal("fetch", fetchMock);
    const { result } = renderHook(() => useConfirmBatch(), { wrapper: QueryProvider });

    await act(async () => {
      await result.current.mutateAsync({ document_ids: ["a", "b"] });
    });

    const body = JSON.parse(String(fetchMock.mock.calls[0][1]?.body)) as Record<string, unknown>;
    expect(body).toEqual({ document_ids: ["a", "b"] });
  });
});
